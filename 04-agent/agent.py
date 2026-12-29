"""Bounded order agent. Single process, one writer per trusted local checkpoint."""
import argparse
import json
import re
import signal
import time
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from model import PREFIX, SUFFIX, Qwen
from tools import Identity, Result, Store, auditor, digest, verified_answer, verify_audit

Stop = Literal["complete", "step_limit", "token_limit", "timeout", "no_progress",
               "human", "paused", "error"]


class Budget(BaseModel):
    steps: int = Field(default=6, ge=1)
    tokens: int = Field(default=1800, ge=1)
    seconds: float = Field(default=30, gt=0)
    context: int = Field(default=640, ge=1)


class Step(BaseModel):
    action: Literal["route", "verify", "audit", "handoff", "send"]
    done_when: str
    done: bool = False


def step(action, check):
    return Step(action=action, done_when=check)


class State(BaseModel):
    trace_id: str = Field(default_factory=lambda: uuid4().hex)
    who: Identity = Identity()
    query: str = Field(max_length=200)
    model: str
    seed: int = 42
    budget: Budget = Budget()
    plan: list[Step] = [step("route", "One scoped lookup or explicit referral"),
                        step("verify", "Answer matches verified order and ETA")]
    mode: Literal["plan", "execute"] = "plan"
    turn: int = 0
    tokens: int = 0
    elapsed_ms: float = 0
    stop: Stop | None = None
    reason: str = ""
    order: str | None = None
    fact: Result | None = None
    answer: str | None = None
    stale: list[str] = []
    feedback: list[str] = []
    events: list[dict] = []


class Halt(Exception):
    pass


class Agent:
    def __init__(self, model, root, who=Identity()):
        self.model, self.root = model, Path(root)
        self.root.mkdir(exist_ok=True, parents=True)
        self.store = Store(self.root, who)

    def save(self, s):
        path = self.root / f"{s.trace_id}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(s.model_dump_json(indent=2) + "\n")
        tmp.replace(path)

    def load(self, trace_id):
        if not re.fullmatch("[0-9a-f]{32}", trace_id):
            raise ValueError("invalid trace ID")
        s = State.model_validate_json((self.root / f"{trace_id}.json").read_text())
        if s.trace_id != trace_id or s.who != self.store.who or s.model != self.model.name:
            raise PermissionError("wrong checkpoint owner or model")
        return s

    def log(self, event, **data):
        self.s.events.append(dict(turn=self.s.turn, event=event, **data))

    def tool(self, name, args, call):
        start = time.monotonic()
        try:
            value = call()
            result = value.model_dump(mode="json") if isinstance(value, BaseModel) else value
            self.log("tool", name=name, args=args, result=result,
                     bytes=len(json.dumps(result, ensure_ascii=False).encode()),
                     ms=round(1000 * (time.monotonic() - start), 3))
            return value
        except Exception as e:
            self.log("tool_error", name=name, args=args, error=type(e).__name__,
                     ms=round(1000 * (time.monotonic() - start), 3))
            raise

    def infer(self, prompt, options, role="parent"):
        s = self.s
        ids = self.model.encode(prompt)
        if len(ids) + 1 > min(s.budget.context, s.budget.tokens - s.tokens):
            raise Halt("token_limit", f"{role} needs {len(ids)+1} tokens")
        s.tokens += len(ids) + 1  # reserve one generated token before calling
        start = time.monotonic()
        letter = self.model.choose(ids, options, s.seed + s.turn)
        self.log("model", role=role, options=options, choice=letter, input=len(ids),
                 output=1, ms=round(1000 * (time.monotonic() - start), 3))
        if letter not in options:
            raise PermissionError("unlisted action")
        return letter

    def prompt(self):
        s = self.s
        # The authoritative fact lives outside the evictable transcript.
        def render():
            parts = [*s.stale, s.query]
            if s.fact:
                parts += ["Lookup: verified shipment " + str(s.fact.status)]
            return PREFIX + "\n".join(parts + s.feedback[-1:]) + SUFFIX

        before = len(self.model.encode(render()))
        if before >= 0.75 * s.budget.context and s.stale:
            removed = len(s.stale)
            s.stale.clear()
            self.log("compact", before=before, after=len(self.model.encode(render())),
                     removed=removed, limit=s.budget.context)
        return render()

    def replan(self, reason, *steps):
        s = self.s
        s.plan = [p for p in s.plan if p.done] + list(steps)
        self.log("replan", reason=reason, next=[p.action for p in steps])

    def correction(self, message):
        self.s.feedback.append(message)
        self.log("rejected", feedback=message)
        if len(self.s.feedback) >= 3:
            raise Halt("no_progress", "three rejected proposals")

    def handoff(self, reason):
        self.replan(reason, step("handoff", "Record explicit referral with reason"))
        self.s.plan[-1].done = True
        raise Halt("human", reason)

    def advance(self, current, approval):
        s = self.s
        if current.action == "send":
            self.send(current, approval)
        elif current.action == "audit":
            self.log("delegate", order=s.order, tools=["read_log"], rows=42)
            report = self.tool("auditor", {"order": s.order},
                               lambda: auditor(s.order, s.who, self.infer))
            if not verify_audit(report, s.order, s.who):
                self.correction("Audit inconsistent with CRM and Carrier rows 41/42")
                self.handoff("audit_rejected")
            self.log("verified", refs=list(report.refs))
            current.done = True
        elif current.action == "handoff":
            current.done = True
            raise Halt("human", s.fact.outcome)
        else:
            ids = re.findall(r"\b[A-Z][0-9]{2}\b", s.query)
            if len(ids) != 1:
                self.handoff("need_one_order")
            if re.search(r"\b(cancel|refund|delete|hủy|huỷ|hoàn tiền|xóa)\b", s.query, re.I):
                self.handoff("unsupported_action")
            action = self.infer(self.prompt(), "AD" if not s.fact else "BD")
            if action == "D":
                self.handoff("model_referred")
            elif action == "A":
                s.order = ids[0]
                s.fact = self.tool("lookup", {"order_id": s.order},
                                   lambda: self.store.status(s.order))
                current.done = True
                if s.fact.outcome != "found":
                    extra = [step("audit", "Verify verdict against two source rows")] if (
                        s.fact.outcome == "conflict") else []
                    self.replan(s.fact.outcome, *extra, step("handoff", "Record referral reason"))
            else:
                pref = self.tool("recall", {}, self.store.recall)
                try:
                    s.answer = self.check_answer(pref.language if pref else "vi")
                except ValueError as e:
                    self.correction(str(e))
                    return
                current.done = True
                raise Halt("complete", "verified draft")

    def check_answer(self, language):
        s = self.s
        candidate = verified_answer(s.fact, language)
        actual = self.tool("read_back", {"order_id": s.order}, lambda: self.store.status(s.order))
        if actual != s.fact or verified_answer(actual, language) != candidate:
            raise ValueError("Source changed. Reject draft and recheck order status.")
        return candidate

    def send(self, current, approval):
        s = self.s
        key = f"{s.trace_id}:send"
        if not s.answer or s.answer not in [verified_answer(s.fact, lang) for lang in ("vi", "en")]:
            raise PermissionError("draft mismatch")
        if s.mode != "execute" or approval != digest(key, s.answer):
            self.log("blocked", tool="dispatch", mode=s.mode, key=key)
            raise Halt("human", "approval_required")
        if self.tool("read_back", {"order_id": s.order}, lambda: self.store.status(s.order)) != s.fact:
            self.handoff("stale_draft")
        self.tool("dispatch", {"key": key},
                  lambda: self.store.dispatch(key, s.answer, mode=s.mode, approval=approval))
        current.done = True
        raise Halt("complete", "outbox verified")

    def run(self, s, *, pause_after=None, request_send=False, approval=None):
        if s.who != self.store.who or s.model != self.model.name:
            raise PermissionError("wrong owner or model")
        self.s = s
        if request_send and s.stop == "complete" and s.reason == "verified draft":
            s.plan.append(step("send", "Approved payload read back by unique key"))
        elif approval and s.reason == "approval_required":
            s.mode = "execute"
        elif s.stop not in (None, "paused"):
            return s
        if s.stop:
            self.log("resume", previous=s.stop)
        s.stop, s.reason = None, ""
        self.save(s)
        start = time.monotonic()
        spent = s.elapsed_ms

        def elapsed():
            return spent + 1000 * (time.monotonic() - start)

        def timeout(*_):
            raise Halt("timeout", "wall clock expired")

        previous = signal.signal(signal.SIGALRM, timeout)
        try:
            while True:
                remaining = s.budget.seconds - elapsed() / 1000
                if remaining <= 0:
                    timeout()
                if s.turn >= s.budget.steps:
                    raise Halt("step_limit", "turn budget exhausted")
                signal.setitimer(signal.ITIMER_REAL, remaining)
                s.turn += 1
                current = next(p for p in s.plan if not p.done)
                self.advance(current, approval)
                signal.setitimer(signal.ITIMER_REAL, 0)
                s.elapsed_ms = round(elapsed(), 3)
                if pause_after == s.turn:
                    raise Halt("paused", "checkpoint requested")
                self.save(s)
        except Halt as h:
            s.stop, s.reason = h.args
        except PermissionError as e:
            self.log("blocked", reason=str(e))
            s.stop, s.reason = "human", "policy_denied"
        except Exception as e:
            s.stop, s.reason = "error", type(e).__name__
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
        s.elapsed_ms = round(elapsed(), 3)
        self.log("stop", stop=s.stop, reason=s.reason, tokens=s.tokens, ms=s.elapsed_ms)
        self.save(s)
        return s


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--query")
    source.add_argument("--resume")
    parser.add_argument("--pause-after", type=int)
    parser.add_argument("--request-send", action="store_true")
    parser.add_argument("--approve", help="human-confirmed draft digest")
    args = parser.parse_args()
    bot = Agent(Qwen(), "runs")
    state = bot.load(args.resume) if args.resume else State(query=args.query, model=bot.model.name)
    bot.run(state, pause_after=args.pause_after, request_send=args.request_send, approval=args.approve)
    print(state.model_dump_json(indent=2))
    if state.reason == "approval_required":
        print("Review this local draft before approving:", state.answer,
              digest(f"{state.trace_id}:send", state.answer))
