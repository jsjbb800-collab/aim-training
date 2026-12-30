"""A constrained aggregator, a separate support prompt and deterministic gates."""
import json
from pathlib import Path

from calibrate import evidence_prompt, margin

CAL = json.loads((Path(__file__).parent/"evidence/calibration.json").read_text())
THRESHOLD = CAL["threshold"]


def render(facts):
    return " | ".join(f"{role} reports {f.status} [{f.ref}]" for role, f in sorted(facts.items()))


def propose(facts, first=False):
    # A fast first draft uses the first verified source. Feedback can add the rest.
    names = sorted(facts)
    if first:
        names = names[:1]
    return {name: facts[name] for name in names}


def evaluate(q, facts, draft, budget):
    if not draft or any(facts.get(k) != v for k, v in draft.items()):
        return dict(score=0, valid=False, feedback="remove unsupported claims", draft="")
    text = render(draft)
    missing = sorted(facts.keys() - draft.keys())
    ids = q.encode(evidence_prompt(q, render(facts), text))
    budget.charge("judge", tokens=len(ids)+1)
    delta = margin(q, ids)
    budget.check()
    support = delta >= THRESHOLD
    # No model score may override missing provenance or incomplete coverage.
    score = 50 + 30 * len(draft)/len(facts) + 20 * support
    return dict(score=score, valid=True, complete=not missing, support=support,
                margin=delta, threshold=THRESHOLD, draft=text,
                feedback=("add " + ",".join(missing) if missing else
                          "accepted" if support else "check support manually"))


def optimize(q, facts, budget, rounds, revise=propose):
    best = None
    if not facts:
        return None
    for i in range(3):
        candidate = revise(facts, first=(i == 0))
        result = evaluate(q, facts, candidate, budget)
        rounds.append(result)
        if not result["valid"] or (best and result["score"] <= best["score"]):
            break
        best = result
        if result["score"] >= 90 and result["complete"]:
            break
        if result["feedback"].startswith("add "):
            budget.charge("revise")
        else:
            break  # Repeating the same claims cannot fix weak support.
    return best
