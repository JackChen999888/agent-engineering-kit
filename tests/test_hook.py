"""Exercise real Git pushes to a disposable local bare repository only."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("git") and shutil.which("python"), "needs Git and python")
class GateTest(unittest.TestCase):
    def test_local_push(self):
        hook = ROOT / "hooks" / "pre-push"
        self.assertTrue(hook.is_file(), "missing opt-in hook")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source, target = base / "src", base / "destination.git"
            source.mkdir()
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

            def git(*args, check=True):
                return subprocess.run(["git", "-c", "user.name=Fixture", "-c",
                                       "user.email=fixture.invalid", *args],
                                      cwd=source, env=env, capture_output=True,
                                      check=check, timeout=20)

            git("init", "-b", "main")
            git("init", "--bare", str(target))
            for sub in ("tests", "tools", "hooks"):
                (source / sub).mkdir()
            shutil.copy2(hook, source / "hooks")
            shutil.copy2(ROOT / "tools" / "verify.py", source / "tools")
            git("config", "--local", "core.hooksPath", "hooks")
            case = source / "tests" / "test_case.py"
            case.write_text("import unittest\nclass T(unittest.TestCase):\n def test_x(self): self.fail()\n")
            (source / ".gitignore").write_text("__pycache__/\n")
            git("add", "tests/test_case.py", "hooks/pre-push", "tools/verify.py", ".gitignore")
            git("commit", "-m", "red")
            push = ("push", str(target), "HEAD:refs/heads/main")
            self.assertNotEqual(git(*push, check=False).returncode, 0)
            self.assertFalse(git("ls-remote", str(target)).stdout)
            case.write_text(case.read_text().replace("self.fail()", "self.skipTest('pending')"))
            git("commit", "-am", "partial")
            self.assertNotEqual(git(*push, check=False).returncode, 0)
            case.write_text(case.read_text().replace("self.skipTest('pending')", "self.assertTrue(True)"))
            self.assertNotEqual(git(*push, check=False).returncode, 0)
            git("commit", "-am", "green")
            self.assertNotEqual(git("push", str(target), "HEAD~1:refs/heads/main", check=False).returncode, 0)
            git(*push)
            self.assertIn(git("rev-parse", "HEAD").stdout.strip(), git("ls-remote", str(target)).stdout)
