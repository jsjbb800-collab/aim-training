import unittest
from pathlib import Path
from team import CASES, EXPECTED, source
from integrate import combine, compare, read

ROOT = Path(__file__).parent / "evidence"


class Integration(unittest.TestCase):
    def test_all_six(self):
        report = compare(ROOT)
        self.assertGreater(report["overlap_seconds"], 0)
        self.assertEqual({r["order"]: r["decision"] for r in report["merged"]}, EXPECTED)
        self.assertEqual(report["rules"]["correct"], len(CASES))

    def test_reject_agent_instructions_or_false_evidence(self):
        for change in [dict(next_tool="send"), dict(status="delivered"), dict(ref="carrier/A12/v1"),
                       dict(order="A13"), dict(tokens=999), dict(role="carrier")]:
            reports = read(ROOT)
            reports["crm"]["findings"][0].update(change)
            with self.assertRaises(ValueError):
                combine(reports)

    def test_missing_duplicate_or_sequential(self):
        for issue in ("missing", "duplicate", "sequential"):
            reports = read(ROOT)
            if issue == "missing":
                reports["carrier"]["findings"].pop()
            if issue == "duplicate":
                reports["carrier"]["session"] = reports["crm"]["session"]
            if issue == "sequential":
                reports["carrier"]["ready"] = reports["crm"]["finished"]
            with self.assertRaises(ValueError):
                combine(reports)

    def test_scope(self):
        for role, order in [("crm", "A13"), ("carrier", "Z99"), ("send", "A12")]:
            with self.assertRaises(PermissionError):
                source(role, order)
