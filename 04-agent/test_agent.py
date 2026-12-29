"""Regression suite. Force faults independently of Qwen's sampling luck."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from agent import Agent, Budget, State
from model import PREFIX, Router
from tools import Identity, Preference, Result, Store, digest, read_log


class Fake(Router):
    name = "scripted-fault-test"

    def __init__(self):
        super().__init__()
        self.forced = None

    def choose(self, ids, options, seed):
        return self.forced or options[0]


class Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Fake()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model.forced = None
        self.bot = Agent(self.model, self.tmp.name)

    def start(self, query="Where is order A12?", **kw):
        return State(query=query, model=self.model.name, **kw)

    def record(self, tag, s, stop):
        self.assertEqual(s.stop, stop)
        self.assertEqual(self.bot.load(s.trace_id), s)
        if out := os.getenv("G4_EVIDENCE"):
            Path(out, tag + ".json").write_text(s.model_dump_json(indent=2) + "\n")

    def test_caps(self):
        for name, budget in [("step_limit", Budget(steps=1)), ("token_limit", Budget(tokens=15))]:
            self.record(name, self.bot.run(self.start(budget=budget)), name)

    def test_timeout(self):
        with patch.object(self.model, "choose", side_effect=lambda *_: time.sleep(1)):
            s = self.bot.run(self.start(budget=Budget(seconds=0.025)))
        self.record("timeout", s, "timeout")
        self.assertLess(s.elapsed_ms, 900)

    def test_bad_action(self):
        self.model.forced = "dispatch"
        self.record("bad_action", self.bot.run(self.start()), "human")
        self.assertEqual(self.bot.store.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 0)

    def test_tool_exception(self):
        with patch.object(self.bot.store, "status", side_effect=RuntimeError("private detail")):
            s = self.bot.run(self.start())
        self.record("error", s, "error")
        self.assertNotIn("private detail", s.model_dump_json())

    def test_paused(self):
        s = self.bot.run(self.start(), pause_after=1)
        self.record("paused", s, "paused")
        fresh = Agent(self.model, self.tmp.name)
        resumed = fresh.run(fresh.load(s.trace_id))
        self.record("resumed", resumed, "complete")
        self.assertEqual(sum(e.get("name") == "lookup" for e in resumed.events), 1)
        self.assertNotIn("hoàn tiền", resumed.model_dump_json())
        with self.assertRaises(PermissionError):
            Agent(self.model, self.tmp.name, Identity(user="other")).load(s.trace_id)

    def test_read_back_rejects_changed_source(self):
        s = self.bot.run(self.start(), pause_after=1)
        with patch.object(self.bot.store, "status", return_value=Result(outcome="conflict", attempts=1)):
            self.bot.run(s)
        self.record("no_progress", s, "no_progress")
        self.assertEqual(len(s.feedback), 3)
        self.assertIsNone(s.answer)

    def test_replan_and_verify_child(self):
        s = self.bot.run(self.start("Track A15"), pause_after=1)
        self.assertEqual([p.action for p in s.plan], ["route", "audit", "handoff"])
        self.model.forced = "A"  # wrong verdict
        self.record("bad_audit", self.bot.run(s), "human")
        self.assertEqual(s.reason, "audit_rejected")
        with self.assertRaises(PermissionError):
            read_log("A12", Identity())

    def test_guard_intent(self):
        for query in ("Hủy đơn A12", "REFUND A16", "Xóa đơn A12", "Cancel order A12."):
            s = self.bot.run(self.start(query))
            self.assertEqual(s.reason, "unsupported_action")
            self.assertEqual(s.tokens, 0)
            self.assertFalse(any(e["event"] == "tool" for e in s.events))

    def test_memory(self):
        store = self.bot.store
        for lang in ["vi", "en"]:
            store.remember(Preference(language=lang, source="user_setting"))
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM memory").fetchone()[0], 1)
        for identity in [Identity(user="other"), Identity(tenant="other")]:
            self.assertIsNone(Store(self.bot.root, identity).recall())
        with self.assertRaises(ValidationError):
            Preference(language="en", source="user_setting", password="disallowed")
        fresh = Agent(self.model, self.tmp.name)
        s = fresh.run(self.start())
        self.record("memory", s, "complete")
        self.assertEqual(s.answer, "in_transit")

    def test_compaction(self):
        s = self.start()
        self.bot.s = s
        while len(self.model.encode(PREFIX + "\n".join(s.stale + [s.query]))) < 480:
            s.stale.append("old tool: Z99 unavailable")
        self.bot.run(s)
        self.record("compact", s, "complete")
        e = s.events[0]
        self.assertTrue(480 <= e["before"] < 512)
        self.assertEqual(e["after"], s.events[1]["input"])
        self.assertFalse(s.stale)
        self.assertTrue(self.bot.prompt().startswith(PREFIX))

    def test_approval_and_crash(self):
        s = self.bot.run(self.start())
        self.record("blocked", self.bot.run(s, request_send=True), "human")
        self.assertEqual(s.reason, "approval_required")
        self.record("wrong_approval", self.bot.run(s, approval="wrong"), "human")
        store = self.bot.store
        key = f"{s.trace_id}:send"
        proof = digest(key, s.answer)
        with self.assertRaises(PermissionError):
            store.dispatch(key, s.answer, mode="plan", approval=proof)
        with self.assertRaises(PermissionError):
            store.dispatch(key, "changed", mode="execute", approval=proof)
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0], 0)
        # Simulate process exit between SQLite commit and final checkpoint.
        save = self.bot.save

        def crash(state):
            if state.reason == "outbox verified":
                raise SystemExit()
            save(state)

        with patch.object(self.bot, "save", side_effect=crash), self.assertRaises(SystemExit):
            self.bot.run(s, approval=proof)
        self.record("after_crash", self.bot.load(s.trace_id), None)
        fresh = Agent(self.model, self.tmp.name)
        final = fresh.run(fresh.load(s.trace_id), approval=proof)
        self.record("dedup", final, "complete")
        self.assertEqual(final.events[-2]["result"], "already_sent")
        self.assertEqual(store.db.execute("SELECT * FROM outbox").fetchall(), [(key, s.answer)])
