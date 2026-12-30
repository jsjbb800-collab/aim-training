"""Read back both benchmarks, regrade final answers and independently total costs."""
import json
from pathlib import Path
import unittest

from router import TASKS, CAP, expected, verify
from evaluator import render

ROOT = Path(__file__).parent / "evidence"


def load(name):
    return json.loads((ROOT/(name+".json")).read_text())


class Evidence(unittest.TestCase):
    def test_fair_comparison(self):
        a, b = load("routing"), load("summary")
        self.assertEqual(a["cap"], b["cap"])
        self.assertEqual(a["cap"], CAP)
        for (k, intent), simple, full in zip(TASKS, a["rows"], b["rows"], strict=True):
            self.assertEqual((k, intent), (simple["order"], simple["intent"]))
            self.assertEqual(simple["correct"], simple["decision"] == expected(k, intent))
            self.assertLessEqual(simple["tokens"]+2, CAP["cost_units"])
            self.assertEqual(full["name"], k+"-"+intent)
            trace = load(full["name"])
            self.assertEqual(trace["synthesis"]["decision"], expected(k, intent))
            self.assertEqual(full["tokens"], trace["used"]["tokens"])
            self.assertTrue(full["correct"])
        for report in (a, b):
            for key in ("tokens","correct"):
                self.assertEqual(report[key], sum(r[key] for r in report["rows"]))
        self.assertGreater(b["correct"], a["correct"])

    def test_traces(self):
        names = [r["name"] for r in load("summary")["rows"]]
        for name in names+["recover","denied","down","circuit","step_limit","low_tokens"]:
            t = load(name)
            reservations = [e for e in t["events"] if e["event"]=="reserve"]
            tok = sum(e["tokens"] for e in reservations)
            reads = sum(e["action"].startswith("read:") for e in reservations)
            self.assertEqual(t["used"], dict(tokens=tok, cost_units=tok+2*reads, steps=len(reservations),
                                             retries=sum(e["retry"] for e in reservations)))
            for k,v in t["used"].items():
                self.assertLessEqual(v,t["cap"][k])
            self.assertLessEqual(t["elapsed"], t["cap"]["seconds"])
            self.assertLessEqual(len(t["rounds"]), 3)
            facts = {r:verify(raw, r, t["order"]) for r,raw in t["workers"].items()}
            self.assertEqual(render(facts), t["synthesis"]["verified_extract"])
            if t["rounds"]:
                best = max(t["rounds"], key=lambda x:x["score"])
                self.assertEqual(t["synthesis"]["best_draft"], best["draft"])

    def test_faults(self):
        self.assertEqual(load("recover")["used"]["retries"],1)
        self.assertEqual(load("recover")["synthesis"]["decision"],"conflict")
        for name, role, reason in [("denied","carrier","permanent_403"),
                                   ("down","carrier","exhausted_503"),
                                   ("circuit","carrier","circuit_open"),
                                   ("step_limit","evaluator","steps"),
                                   ("low_tokens","carrier","tokens")]:
            result = load(name)["synthesis"]
            self.assertEqual(result["failed"][role], reason)
            self.assertEqual(result["status"],"partial")
