"""Fit just the factual support check. No dataset text goes into traces."""
import hashlib
import json
import re
import sys
from pathlib import Path
from statistics import mean

SHA = "7ff6f3f4d044223bd6922c5434d27bf28473950346fcfc2a3b7352c19163690e"


def evidence_prompt(q, text, draft):
    # Retrieve the most lexically relevant sentence for a long document.
    words = set(re.findall(r"\w+", draft.lower()))
    parts = re.split(r"(?<=[.!?])\s+", text)
    excerpt = max(parts, key=lambda s: len(words.intersection(re.findall(r"\w+", s.lower()))))
    def shorten(s, n):
        return q.tok.decode(q.encode(s)[:n])
    return ("<|im_start|>system\nFact checker. Is every claim supported by the evidence? "
            "Y = supported. N = unsupported. Answer one letter.<|im_end|>\n"
            "<|im_start|>user\nEvidence: " + shorten(excerpt, 72) +
            "\nSummary: " + shorten(draft, 60) + "<|im_end|>\n<|im_start|>assistant\n")


def margin(q, ids):
    import numpy as np
    tokens = np.array([ids], dtype=np.int64)
    feed = dict(q.past, input_ids=tokens, attention_mask=np.ones_like(tokens),
                position_ids=np.arange(len(ids), dtype=np.int64)[None, :])
    logits = q.session.run(["logits"], feed)[0][0, -1]
    return round(float(logits[q.tok.token_to_id("Y")] - logits[q.tok.token_to_id("N")]), 5)


def metrics(rows, threshold):
    yes = [r["margin"] >= threshold for r in rows if r["consistent"]]
    no = [r["margin"] < threshold for r in rows if not r["consistent"]]
    return dict(n=len(rows), tp=sum(yes), tn=sum(no), fp=len(no)-sum(no), fn=len(yes)-sum(yes),
                balanced_accuracy=round((mean(yes) + mean(no)) / 2, 4))


def summarize(rows):
    fit, test = rows[:40], rows[40:]
    thresholds = {0, *(r["margin"] for r in fit)}
    best = max(sorted(thresholds), key=lambda t: (metrics(fit, t)["balanced_accuracy"], -abs(t)))
    return dict(threshold=best, fit_before=metrics(fit, 0), fit=metrics(fit, best),
                held_out_before=metrics(test, 0), held_out=metrics(test, best))


def run(path, output):
    import pyarrow.parquet as pq
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04-agent"))
    from model import Qwen
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA
    rows = []
    q = Qwen()
    for i, doc in enumerate(pq.read_table(path).to_pylist()):
        # One summary per distinct article, alternating low and high human ratings.
        j = next((k for k, v in enumerate(doc["consistency"]) if (v >= 4.5) == bool(len(rows) % 2)), None)
        if j is None:
            continue
        score = doc["consistency"][j]
        ids = q.encode(evidence_prompt(q, doc["text"], doc["machine_summaries"][j]))
        rows.append(dict(article=i, id=doc["id"], summary=j, human=score, consistent=score >= 4.5,
                         margin=margin(q, ids), tokens=len(ids) + 1))
        print(len(rows), rows[-1]["margin"], flush=True)
        if len(rows) == 50:
            break
    assert len({r["id"] for r in rows}) == 50
    stats = summarize(rows)
    print(stats)
    output.write_text(json.dumps(dict(source_sha256=SHA, model=q.name, **stats, ratings=rows), indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
