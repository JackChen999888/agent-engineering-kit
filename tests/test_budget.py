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
