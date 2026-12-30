"""One-worker routing baseline. Compare with fan-out on the same manifest."""
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "05-multi-agent"))
from team import CASES, EXPECTED, ROLES, Qwen, source, finding, verify

# The two source-specific questions require no cross-check.
TASKS = [(k, "compare") for k in CASES] + [("A15", "crm"), ("A15", "carrier")]
CAP = dict(tokens=512, steps=12, cost_units=512, seconds=25, concurrency=2,
           worker_steps=3, worker_seconds=10, retries=1)


def expected(k, intent):
    return EXPECTED[k] if intent == "compare" else source(intent, k)


def baseline(q, k, intent):
    start = time.monotonic()
    role = "crm" if intent == "compare" else intent
    row = finding(q, role, k, source(role, k))
    verify(row.model_dump(), role, k)
    elapsed = round(time.monotonic()-start, 4)
    assert elapsed <= CAP["worker_seconds"] and row.tokens <= min(CAP["tokens"], CAP["cost_units"])
    return dict(order=k, intent=intent, worker=role, ref=row.ref, decision=row.status,
                tokens=row.tokens, seconds=elapsed, correct=row.status == expected(k, intent))


if __name__ == "__main__":
    q = Qwen()
    rows = [baseline(q, *task) for task in TASKS]
    report = dict(model=q.name, cap=CAP, rows=rows, correct=sum(r["correct"] for r in rows),
                  tokens=sum(r["tokens"] for r in rows))
    print(report)
    Path("routing.json").write_text(json.dumps(report, indent=2)+"\n")
