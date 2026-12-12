import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "skills" / "agent-engineering" / "scripts" / "budget.py"


class BudgetTests(unittest.TestCase):
    def plan(self, *args):
        self.assertTrue(PLAN.is_file(), "missing budget planner")
        return json.loads(subprocess.check_output([sys.executable, str(PLAN), *args]))

    def test_pressure_cuts_reading_not_checks(self):
        normal = self.plan("fix")
        low = self.plan("fix", "--remaining", "15")
        self.assertLess(low["read_lines"], normal["read_lines"])
        self.assertEqual(low["checks"], normal["checks"])
        self.assertIn("regression", low["checks"])

    def test_repeated_failure_changes_strategy(self):
        self.assertEqual(self.plan("fix", "--stalled", "2")["next"], "change-hypothesis")

    def test_safety_beats_budget(self):
        result = self.plan("review", "--mode", "eco", "--risk", "high")
        self.assertEqual(result["next"], "check-authorization")
        self.assertIn("rollback", result["checks"])
        self.assertIn("full-regression", result["checks"])

    def test_read_only(self):
        self.assertEqual(self.plan("diagnose", "--mode", "deep")["intent"], "read-only")

    def test_zero_remaining(self):
        self.assertEqual(self.plan("fix", "--remaining", "0")["next"], "handoff")

    def test_light_is_cheaper_than_review(self):
        self.assertLess(self.plan("small")["read_lines"], self.plan("review")["read_lines"])

    def test_invalid_percentage(self):
        self.assertTrue(PLAN.is_file())
        result = subprocess.run([sys.executable, str(PLAN), "fix", "--remaining", "101"],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_feedback_changes_window(self):
        light = self.plan("fix", "--limit", "4000", "--used", "2800", "--tokens-per-line", "4")
        dense = self.plan("fix", "--limit", "4000", "--used", "2800", "--tokens-per-line", "40")
        self.assertLess(dense["read_lines"], light["read_lines"])
        self.assertLessEqual(dense["read_lines"] * 40 + dense["reply_tokens"], 1200)
        self.assertEqual(dense["checks"], self.plan("fix")["checks"])

    def test_handoff_when_too_small(self):
        plan = self.plan("review", "--limit", "1000", "--used", "996", "--risk", "high")
        self.assertEqual((plan["next"], plan["read_lines"]), ("handoff", 0))
        self.assertLessEqual(plan["reply_tokens"], 4)
        self.assertIn("authorization", plan["checks"])

    def test_feedback_stalls_and_recovery(self):
        base = self.plan("fix", "--limit", "5000", "--used", "300")
        stalled = self.plan("fix", "--limit", "5000", "--used", "300", "--stalled", "2")
        self.assertLess(stalled["read_lines"], base["read_lines"])
        self.assertEqual(stalled["next"], "change-hypothesis")

    def test_fit_counts_bytes_and_never_returns_source(self):
        def fit(text):
            res = subprocess.run([sys.executable, str(PLAN), "fix", "--limit", "1000",
                                  "--used", "800", "--fit-stdin"], input=text.encode(),
                                 capture_output=True, check=True)
            self.assertNotIn(b"PRIVATE_MARKER", res.stdout)
            return json.loads(res.stdout)
        self.assertEqual(fit("a\n" * 100)["read_lines"], 37)
        self.assertEqual(fit("你\n" * 100)["read_lines"], 18)
        self.assertEqual(fit("PRIVATE_MARKER" * 100)["read_lines"], 0)
