"""Integrate only validated reports from the two expected roles."""
import json
import time
from pathlib import Path

from team import CASES, EXPECTED, ROLES, BRIEFS, LIMITS, source, verify


def reconcile(claims):
    if set(claims) != set(ROLES):
        raise ValueError("missing role")
    a, b = (claims[r] for r in ROLES)
    if a.order != b.order or (a.role, b.role) != ROLES:
        raise ValueError("mismatched claims")
    clash = a.status != b.status
    return dict(order=a.order, evidence=[a.ref, b.ref], proposed=[a.status, b.status],
                decision="conflict" if clash else a.status,
                reason="sources disagree, withhold status and request review" if clash else "both sources match",
                tokens=a.tokens+b.tokens)


def combine(reports):
    if set(reports) != set(ROLES) or len({r["session"] for r in reports.values()}) != 2:
        raise ValueError("need two sessions")
    overlap = min(r["finished"] for r in reports.values()) - max(r["ready"] for r in reports.values())
    if overlap <= 0:
        raise ValueError("no parallel model time")
    checked = {}
    for role in ROLES:
        r = reports[role]
        if (r["role"] != role or r["branch"] != BRIEFS[role]["branch"]
                or r["tool"] != BRIEFS[role]["tool"]
                or not 0 < r["finished"]-r["started"] <= LIMITS["seconds_per_session"]):
            raise ValueError("invalid metadata")
        checked[role] = {k: verify(raw, role, k)
                         for k, raw in zip(CASES, r["findings"], strict=True)}
    return overlap, [reconcile({r: checked[r][k] for r in ROLES}) for k in CASES]


def read(root):
    return {r: json.loads((root / (r+".json")).read_text()) for r in ROLES}


def compare(root):
    t0 = time.perf_counter()
    overlap, merged = combine(read(root))
    review_ms = round((time.perf_counter()-t0)*1000, 3)
    single = json.loads((root / "single.json").read_text())
    rules = []
    for k in CASES:
        a, b = (source(r, k) for r in ROLES)
        rules.append(dict(order=k, decision=a if a == b else "conflict", tokens=0))

    def grade(rows):
        assert [r["order"] for r in rows] == CASES
        return dict(correct=sum(row["decision"] == EXPECTED[row["order"]] for row in rows),
                    tokens=sum(row["tokens"] for row in rows),
                    referrals=sum(row["decision"] == "conflict" for row in rows))
    return dict(overlap_seconds=round(overlap, 3), automatic_review_ms=review_ms,
                single=grade(single), team=grade(merged), rules=grade(rules), merged=merged)


if __name__ == "__main__":
    root = Path(__file__).parent / "evidence"
    report = compare(root)
    (root / "merged.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report)
