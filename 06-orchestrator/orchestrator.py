"""Small read-only supervisor. One request owns a ledger and at most two workers."""
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
from threading import Lock
import random
import time
from uuid import uuid4

from router import CAP, CASES, ROLES, finding, source, verify
from team import prompt
from evaluator import optimize, render


class Limit(Exception):
    pass


class ToolError(Exception):
    def __init__(self, code, retry_after=0.0):
        self.code, self.retry_after = code, retry_after
        super().__init__(str(code))


class Ledger:
    def __init__(self, limits):
        self.lock = Lock()
        self.start = time.monotonic()
        self.end = self.start + limits["seconds"]
        self.limits = limits
        self.used = dict(tokens=0, steps=0, cost_units=0, retries=0)
        self.events = []
        self.closed = False

    def check(self):
        if self.closed or time.monotonic() >= self.end:
            raise Limit("time")

    def log(self, kind, **fields):
        with self.lock:
            if not self.closed:
                self.events.append(dict(event=kind, ms=round((time.monotonic()-self.start)*1000, 3),
                                        **fields))

    def charge(self, action, tokens=0, retry=False):
        with self.lock:
            self.check()
            # One simulated credit per token. Two per read, including failed reads.
            new = dict(tokens=self.used["tokens"]+tokens, steps=self.used["steps"]+1,
                       cost_units=self.used["cost_units"]+tokens+2*action.startswith("read:"),
                       retries=self.used["retries"]+int(retry))
            for key, n in new.items():
                if n > self.limits[key]:
                    raise Limit(key)
            self.used = new
            self.events.append(dict(event="reserve", action=action, tokens=tokens, retry=retry))

    def close(self):
        with self.lock:
            self.closed = True


@dataclass
class Breaker:
    failures: int = 0
    reopen_at: float = 0

    def before(self):
        if time.monotonic() < self.reopen_at:
            raise Limit("circuit_open")
        return "half_open" if self.failures >= 2 else "closed"

    def result(self, success):
        self.failures = 0 if success else self.failures + 1
        self.reopen_at = time.monotonic()+5 if self.failures >= 2 else 0


def transient(code):
    return code in (408, 429) or 500 <= code < 600


def work(q, role, order, budget, read, breaker, deadline):
    steps = 0
    def step(name, **charges):
        nonlocal steps
        if time.monotonic() >= deadline:
            raise Limit("worker_timeout")
        if steps >= budget.limits["worker_steps"]:
            raise Limit("worker_steps")
        budget.charge(name+":"+role, **charges)
        steps += 1

    for attempt in range(2):
        state = breaker.before()
        step("read", retry=attempt == 1)
        budget.log("read", role=role, attempt=attempt+1, circuit=state)
        try:
            value = read(role, order)
        except (TimeoutError, ToolError) as err:
            code = getattr(err, "code", 408)
            budget.log("error", role=role, code=code, transient=transient(code))
            if not transient(code):
                raise Limit(f"permanent_{code}")
            breaker.result(False)
            if attempt:
                raise Limit(f"exhausted_{code}")
            delay = max(getattr(err, "retry_after", 0),
                        0.05 * 2**attempt + random.uniform(0, 0.015))
            if time.monotonic()+delay >= deadline:
                raise Limit("retry_after_exceeds_deadline")
            budget.log("backoff", role=role, seconds=delay)
            time.sleep(delay)
        else:
            if time.monotonic() >= deadline:
                raise Limit("worker_timeout")
            breaker.result(True)
            break
    if value not in ("delivered", "in_transit"):
        raise Limit("invalid_tool_data")
    tokens = len(q.encode(prompt(role, value))) + 1
    step("model", tokens=tokens)
    message = finding(q, role, order, value).model_dump()
    if time.monotonic() >= deadline:
        raise Limit("worker_timeout")
    return message


def plan(order, intent):
    if order not in CASES:
        raise PermissionError("order outside demo scope")
    if intent in ROLES:
        return (intent,)
    if intent == "compare":
        return ROLES
    raise ValueError("unknown intent")


class Supervisor:
    def __init__(self, q):
        self.q = q
        self.breakers = {role: Breaker() for role in ROLES}
        self.pool = ThreadPoolExecutor(max_workers=2)

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)

    def run(self, order, intent, *, read=source, **overrides):
        if not overrides.keys() <= CAP.keys() or any(not 0 <= v <= CAP[k] for k, v in overrides.items()):
            raise ValueError("budgets may only be lowered")
        cap = CAP | overrides
        if cap["concurrency"] not in (1, 2):
            raise ValueError("concurrency")
        roles = plan(order, intent)
        budget = Ledger(cap)
        facts, failed, rounds = {}, {}, []
        run_id = uuid4().hex
        budget.log("plan", roles=list(roles), intent=intent)
        for i in range(0, len(roles), cap["concurrency"]):
            deadline = min(budget.end, time.monotonic() + cap["worker_seconds"])
            jobs = {r: self.pool.submit(work, self.q, r, order, budget, read, self.breakers[r], deadline)
                    for r in roles[i:i+cap["concurrency"]]}
            done, pending = wait(jobs.values(), timeout=max(0, deadline-time.monotonic()))
            for role, job in jobs.items():
                if job in pending:
                    job.cancel()
                    failed[role] = "worker_timeout"
                    continue
                try:
                    facts[role] = verify(job.result(), role, order)
                    budget.log("verified", role=role, ref=facts[role].ref)
                except Limit as e:
                    failed[role] = str(e)
                except Exception as e:
                    failed[role] = type(e).__name__
        best = None
        if facts:
            job = self.pool.submit(optimize, self.q, facts, budget, rounds)
            try:
                best = job.result(timeout=max(0, budget.end-time.monotonic()))
            except TimeoutError:
                job.cancel()
                failed["evaluator"] = "time"
            except Limit as e:
                failed["evaluator"] = str(e)
            except Exception as e:
                failed["evaluator"] = type(e).__name__
            rounds = list(rounds)
            if not best:
                best = max((r for r in rounds if r["valid"]), key=lambda r:r["score"], default=None)
        budget.close()
        values = {f.status for f in facts.values()}
        if failed:
            status = "partial" if facts else "escalate"
        elif len(values) > 1:
            status = "conflict"
        elif not best or not best["complete"] or best["score"] < 90:
            status = "review"
        else:
            status = "verified"
        decision = (next(iter(values)) if status == "verified" else status)
        return dict(run=run_id, order=order, intent=intent, model=self.q.name, cap=cap,
                    used=budget.used, elapsed=round(time.monotonic()-budget.start, 4),
                    events=budget.events, workers={r:f.model_dump() for r,f in facts.items()},
                    synthesis=dict(status=status, decision=decision, failed=failed,
                                   confidence="checked" if status=="verified" else "needs_review",
                                   best_draft=best["draft"] if best else None,
                                   verified_extract=render(facts),
                                   available_refs=[f.ref for f in facts.values()]),
                    rounds=rounds)
