"""Compare two routes and inject tool faults. Never touches a live service."""
import json
from pathlib import Path

from router import Qwen, TASKS, CAP, expected, source
from orchestrator import Supervisor, ToolError


def faulty(*codes):
    seq = iter(codes)
    def read(role, order):
        code = next(seq, None) if role == "carrier" else None
        if code:
            raise ToolError(code, 0.075 if code == 429 else 0)
        return source(role, order)
    return read


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    bot = Supervisor(Qwen())
    rows = []
    def save(name, trace):
        (out/(name+".json")).write_text(json.dumps(trace, indent=2)+"\n")
        print(name, trace["synthesis"], trace["used"], flush=True)
    try:
        for order, intent in TASKS:
            trace = bot.run(order, intent)
            name = f"{order}-{intent}"
            save(name, trace)
            rows.append(dict(name=name, correct=trace["synthesis"]["decision"] == expected(order, intent),
                             tokens=trace["used"]["tokens"], seconds=trace["elapsed"]))
        report = dict(cap=CAP, rows=rows, correct=sum(r["correct"] for r in rows),
                      tokens=sum(r["tokens"] for r in rows))
        (out/"summary.json").write_text(json.dumps(report, indent=2)+"\n")
        for name, kwargs in [("recover", dict(read=faulty(429))), ("denied", dict(read=faulty(403))),
                             ("low_tokens", dict(tokens=60, concurrency=1)),
                             ("step_limit", dict(steps=6)), ("down", dict(read=faulty(503, 503))),
                             ("circuit", {})]:
            save(name, bot.run("A15", "compare", **kwargs))
    finally:
        bot.close()


if __name__ == "__main__":
    import sys
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("runs"))
