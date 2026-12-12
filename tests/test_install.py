"""Check project-local setup without using any installed agent."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "agent_kit.py"


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rules = self.root / "AGENTS.md"
        self.runner = self.root / "tools" / "verify.py"

    def call(self, action, *options, code=0):
        self.assertTrue(CLI.is_file(), "missing installer")
        result = subprocess.run([sys.executable, str(CLI), action, "--project", str(self.root), *options],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn(str(self.root), result.stdout)
        return result.stdout

    def test_preview(self):
        self.call("install", "--dry-run")
        self.assertFalse(list(self.root.iterdir()))

    def test_both_idempotent_and_undo(self):
        original = b"# Existing\r\nkeep this"
        self.rules.write_bytes(original)
        self.call("install", "--host", "both", "--lang", "zh")
        self.call("doctor")
        before = self.rules.read_bytes()
        self.call("install", "--host", "both", "--lang", "zh")
        self.assertEqual(before, self.rules.read_bytes())
        for base in (".agents", ".claude"):
            self.assertTrue((self.root / base / "skills/agent-engineering/scripts/budget.py").is_file())
        self.assertTrue(self.runner.is_file())
        self.call("uninstall")
        self.assertEqual(self.rules.read_bytes(), original)
        self.assertFalse((self.root / "CLAUDE.md").exists())
        self.assertFalse(self.runner.exists())

    def test_conflict_no_partial_writes(self):
        self.runner.parent.mkdir()
        self.runner.write_text("existing")
        self.call("install", code=1)
        self.assertFalse(self.rules.exists())
        self.assertEqual(self.runner.read_text(), "existing")

    def test_modified_files_retained(self):
        self.call("install", "--host", "hermes")
        self.runner.write_text("custom")
        self.call("doctor", code=1)
        self.call("uninstall", code=1)
        self.assertEqual(self.runner.read_text(), "custom")
        self.assertTrue(self.rules.is_file())

    def test_missing_install(self):
        self.call("doctor", code=1)

    def test_link_escape(self):
        with tempfile.TemporaryDirectory() as other:
            try:
                (self.root / "tools").symlink_to(other, target_is_directory=True)
            except OSError:
                if os.name != "nt":
                    raise
                # Junctions exercise reparse-point protection without admin rights.
                subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                                "$ErrorActionPreference='Stop'\n"
                                "New-Item -ItemType Junction -Path tools -Target $env:AEK_DEST | Out-Null"],
                               cwd=self.root, env=dict(os.environ, AEK_DEST=other), check=True)
            self.call("install", code=1)
            self.assertFalse(list(Path(other).iterdir()))
