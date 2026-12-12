"""Run the public CLI against disposable projects, never a user's checkout."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "tools" / "verify.py"


class VerifyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tests = self.root / "tests"
        self.tests.mkdir()
        self.py = self.tests / "test_example.py"
        self.js = self.tests / "test_example.mjs"

    def fixture(self, body="self.assertEqual(2 + 2, 4)"):
        self.py.write_text(
            "import unittest\nclass Example(unittest.TestCase):\n"
            "    def test_value(self):\n        " + body + "\n", encoding="utf-8"
        )

    def invoke(self, *args, code=0):
        self.assertTrue(CLI.is_file(), "missing public verifier")
        result = subprocess.run(
            [sys.executable, str(CLI), *args], cwd=self.root,
            capture_output=True, text=True, timeout=15
        )
        self.assertEqual(result.returncode, code)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("PRIVATE_MARKER", result.stdout)
        self.assertNotIn(str(self.root), result.stdout)
        return json.loads(result.stdout)["suites"]

    def test_python_sibling_import(self):
        (self.tests / "helper.py").write_text("answer = 42\n", encoding="utf-8")
        self.fixture("from helper import answer; self.assertEqual(answer, 42)")
        self.assertEqual(self.invoke("python")[0]["passed"], 1)

    def test_failure_is_private(self):
        self.fixture("self.fail('PRIVATE_MARKER')")
        self.assertEqual(self.invoke("python", code=1)[0]["reason"], "test-failure")

    def test_measure_does_not_disclose_logs(self):
        self.fixture("print('PRIVATE_MARKER' * 300)")
        result = self.invoke("python", "--measure")[0]
        self.assertGreater(result["log_chars"], 3000)
        self.assertEqual(result["passed"], 1)

    def test_skip_is_partial(self):
        self.fixture("self.skipTest('PRIVATE_MARKER')")
        self.assertEqual(self.invoke("python", code=2)[0]["skipped"], 1)

    def test_empty_is_not_green(self):
        self.py.touch()
        self.assertEqual(self.invoke("python", code=1)[0]["reason"], "zero-tests")

    def test_nested_python_not_silently_omitted(self):
        self.fixture()
        child = self.tests / "nested"
        child.mkdir()
        self.py = child / "test_failure.py"
        self.fixture("self.fail()")
        self.assertEqual(self.invoke("python", code=1)[0]["reason"], "incomplete-discovery")
        (child / "__init__.py").touch()
        self.assertEqual(self.invoke("python", code=1)[0]["reason"], "test-failure")

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_empty_node_file(self):
        self.js.touch()
        self.assertEqual(self.invoke("node", code=1)[0]["reason"], "empty-test-file")

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_empty_node_among_real_tests(self):
        self.js.write_text("import {test} from 'node:test'; test('ok', () => {});")
        (self.tests / "test_other.mjs").write_text("// no registered tests")
        self.assertEqual(self.invoke("node", code=1)[0]["reason"], "empty-test-file")

    def test_compact_preserves_partial(self):
        self.fixture("self.skipTest('PRIVATE_MARKER')")
        job = subprocess.run([sys.executable, str(CLI), "python", "--compact"],
                             cwd=self.root, capture_output=True, text=True)
        self.assertEqual((job.returncode, job.stdout.strip()), (2, "python partial 0 passed 1 skipped"))

    def test_all_requires_both_suites(self):
        self.fixture()
        self.assertEqual(self.invoke("all", code=1)[1]["reason"], "missing-tests")

    def test_timeout(self):
        self.fixture("import time; time.sleep(4)")
        rows = self.invoke("python", "--timeout", "1", code=1)
        self.assertEqual(rows[0]["reason"], "timeout")

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_both(self):
        self.fixture()
        self.js.write_text("import {test} from 'node:test'; test('ok', () => {});")
        self.assertEqual([r["passed"] for r in self.invoke("all")], [1, 1])

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_node_skip(self):
        self.js.write_text("import {test} from 'node:test'; test.skip('PRIVATE_MARKER', () => {});")
        self.assertEqual(self.invoke("node", code=2)[0]["status"], "partial")

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_node_failure_is_private(self):
        self.js.write_text("import {test} from 'node:test'; test('x', () => {throw Error('PRIVATE_MARKER')});")
        self.assertEqual(self.invoke("node", code=1)[0]["reason"], "test-failure")


if __name__ == "__main__":
    unittest.main()
