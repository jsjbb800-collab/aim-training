import json
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from calibrate import summarize
from evaluator import evaluate, optimize, propose
from exercise import faulty
from orchestrator import Ledger, Supervisor, CAP, transient, ToolError
from router import source, finding, expected, TASKS
from model import Router

ROOT = Path(__file__).parent / "evidence"


class Fake(Router):
    name = "scripted"


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q = Fake()

    def setUp(self):
        self.bot = Supervisor(self.q)
        self.addCleanup(self.bot.close)
        judge = patch("evaluator.margin", return_value=1.)
        judge.start()
        self.addCleanup(judge.stop)
        # A12 has matching transit records.
        choose = patch.object(self.q, "choose", return_value="T", create=True)
        choose.start()
        self.addCleanup(choose.stop)

    def run_case(self, **opts):
        return self.bot.run("A12", "compare", **opts)

    def test_retry_and_failure_classes(self):
        for code in [408, 429, 503, 529]:
            self.assertTrue(transient(code))
        for code in [400, 401, 403, 404]:
            trace = self.run_case(read=faulty(code))
            self.assertEqual(trace["used"]["retries"], 0)
            self.assertEqual(trace["synthesis"]["failed"]["carrier"], f"permanent_{code}")
        trace = self.run_case(read=faulty(429))
        self.assertEqual(trace["synthesis"]["status"], "verified")
        self.assertEqual(trace["used"]["retries"], 1)
        self.assertGreaterEqual(next(e["seconds"] for e in trace["events"] if e["event"]=="backoff"), .075)

    def test_retry_after_too_long(self):
        def delay(role, key):
            raise ToolError(429, 999)
        t = self.run_case(read=delay)
        self.assertEqual(t["used"]["retries"], 0)
        self.assertEqual(t["synthesis"]["status"], "escalate")

    def test_global_retry_bound_and_breaker(self):
        def down(role, key):
            raise ToolError(503)
        t = self.run_case(read=down)
        self.assertEqual(t["used"]["retries"], 1)
        role = next(r for r, b in self.bot.breakers.items() if b.failures == 2)
        self.assertEqual(self.run_case()["synthesis"]["failed"][role], "circuit_open")
        self.bot.breakers[role].reopen_at = 0
        t = self.run_case()
        self.assertIn("half_open", [e.get("circuit") for e in t["events"]])
        self.assertEqual(self.bot.breakers[role].failures, 0)

    def test_caps_and_scope(self):
        for params in [dict(concurrency=3), dict(retries=2), dict(worker_steps=4), dict(seconds=-1)]:
            with self.assertRaises(ValueError):
                self.run_case(**params)
        with self.assertRaises(PermissionError):
            self.bot.run("A13", "compare")
        with self.assertRaises(ValueError):
            self.bot.run("A12", "delegate")
        for dim, value in [("cost_units", 1), ("worker_steps", 1), ("steps", 0), ("tokens", 1)]:
            trace = self.run_case(**{dim: value})
            self.assertEqual(trace["synthesis"]["status"], "escalate")
            self.assertIn(dim, trace["synthesis"]["failed"].values())

    def test_timeout_keeps_named_partial(self):
        def slow(role, order):
            if role == "carrier":
                time.sleep(.3)
            return source(role, order)
        t = self.run_case(read=slow, worker_seconds=.1)
        self.assertEqual(t["synthesis"]["status"], "partial")
        self.assertEqual(t["synthesis"]["failed"], {"carrier":"worker_timeout"})
        self.assertNotIn("carrier", t["synthesis"]["verified_extract"])

    def test_deadline_during_judging(self):
        with patch("evaluator.margin", side_effect=lambda *_: time.sleep(.4)):
            t = self.run_case(seconds=.15)
        self.assertLess(t["elapsed"], .35)
        self.assertEqual(t["synthesis"]["failed"]["evaluator"], "time")
        self.assertEqual(t["synthesis"]["status"], "partial")

    def test_budget_returns_best_available(self):
        t = self.run_case(steps=6)
        self.assertEqual(t["synthesis"]["best_draft"], t["rounds"][0]["draft"])
        self.assertEqual(t["synthesis"]["failed"]["evaluator"], "steps")
        t = self.run_case(concurrency=1, tokens=60)
        self.assertTrue(t["synthesis"]["verified_extract"])
        self.assertEqual(t["synthesis"]["status"], "partial")

    def test_untrusted_claims(self):
        f = finding(self.q, "crm", "A12", "in_transit")
        self.assertFalse(evaluate(self.q, {"crm":f}, {"other":f}, Ledger(CAP))["valid"])
        self.assertFalse(evaluate(self.q, {"crm":f}, {"crm":f.model_copy(update={"ref":"bad"})},
                                  Ledger(CAP))["valid"])

    def test_best_beats_last_and_no_upgrade(self):
        with patch("evaluator.margin", side_effect=[1, -5]):
            t = self.run_case()
        self.assertEqual([r["score"] for r in t["rounds"]], [85,80])
        self.assertEqual(t["synthesis"]["best_draft"], t["rounds"][0]["draft"])
        self.assertEqual(t["synthesis"]["status"], "review")
        self.assertEqual(t["synthesis"]["confidence"], "needs_review")

    def test_no_improvement(self):
        f = {r:finding(self.q, r, "A12", "in_transit") for r in ("crm","carrier")}
        rounds = []
        optimize(self.q, f, Ledger(CAP), rounds, revise=lambda data, first: propose(data, True))
        self.assertEqual(len(rounds), 2)

    def test_calibration(self):
        data = json.loads((ROOT/"calibration.json").read_text())
        self.assertEqual(len({r["id"] for r in data["ratings"]}), 50)
        for k,v in summarize(data["ratings"]).items():
            self.assertEqual(data[k], v)
