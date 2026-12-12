"""Summarize trusted unittest and Node TAP runs in the current project."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def counts(kind, log):
    if kind == "python":
        runs = re.findall(r"^Ran (\d+) tests? in ", log, re.M)
        results = re.findall(r"^OK(?: \(([^)]*)\))?\s*$", log, re.M)
        if len(runs) != 1 or len(results) != 1:
            return None
        skipped = sum(map(int, re.findall(r"(?:skipped|expected failures)=(\d+)", results[0])))
        return int(runs[0]) - skipped, skipped

    pairs = re.findall(r"^# (tests|pass|fail|skipped|cancelled|todo) (\d+)\s*$", log, re.M)
    stats = {key: int(value) for key, value in pairs}
    if len(pairs) != 6 or len(stats) != 6 or stats["fail"] or stats["cancelled"]:
        return None
    skipped = stats["skipped"] + stats["todo"]
    if stats["tests"] != stats["pass"] + skipped:
        return None
    return stats["pass"], skipped


def suite(kind, timeout, measure=False):
    row = {"suite": kind, "status": "failed"}
    folder = Path("tests")
    if kind == "python":
        candidates = list(folder.rglob("test_*.py"))
        if not candidates:
            return dict(row, reason="missing-tests")
        # unittest discovery skips non-packages and invalid module names.
        for path in candidates:
            if not path.stem.isidentifier():
                return dict(row, reason="incomplete-discovery")
            parent = path.parent
            while parent != folder:
                if not parent.name.isidentifier() or not (parent / "__init__.py").is_file():
                    return dict(row, reason="incomplete-discovery")
                parent = parent.parent
        cmd = [sys.executable, "-X", "utf8", "-m", "unittest",
               "discover", "-s", "tests", "-p", "test_*.py"]
    else:
        files = sorted(str(p) for p in folder.rglob("test_*.mjs") if p.is_file())
        if not files:
            return dict(row, reason="missing-tests")
        node = shutil.which("node")
        if not node:
            return dict(row, reason="missing-runtime")
        cmd = [node, "--test", "--test-reporter=tap", *files]

    try:
        process = subprocess.run(
            cmd, timeout=timeout, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace"
        )
    except subprocess.TimeoutExpired:
        return dict(row, reason="timeout")
    except OSError:
        return dict(row, reason="runtime-error")
    if measure:
        row["log_chars"] = len(process.stdout)
    if process.returncode:
        return dict(row, reason="test-failure")
    if kind == "node":
        # TAP wraps a file with no registered tests as a passing file path.
        # Reject ambiguous path-named passes rather than crediting phantom tests.
        names = {Path(f).name for f in files}
        for label in re.findall(r"^ok \d+ - (.+)$", process.stdout, re.M):
            if label.replace("\\", "/").split("/")[-1] in names:
                return dict(row, reason="empty-test-file")
    result = counts(kind, process.stdout)
    if not result or result[0] < 0:
        return dict(row, reason="unknown-summary")
    passed, skipped = result
    if not passed and not skipped:
        return dict(row, reason="zero-tests")
    return dict(row, passed=passed, skipped=skipped,
                status="partial" if skipped else "passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=("python", "node", "all"))
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--measure", action="store_true", help="report log character counts, not tokens")
    output.add_argument("--compact", action="store_true", help="terse text instead of JSON")
    parser.add_argument("--timeout", type=int, default=120, help="seconds per suite")
    args = parser.parse_args()
    if not 1 <= args.timeout <= 86400:
        parser.error("timeout must be between 1 and 86400 seconds")
    kinds = ("python", "node") if args.scope == "all" else (args.scope,)
    rows = [suite(kind, args.timeout, args.measure) for kind in kinds]
    states = {row["status"] for row in rows}
    status = "failed" if "failed" in states else "partial" if "partial" in states else "passed"
    if args.compact:
        for row in rows:
            detail = row.get("reason") or f"{row['passed']} passed {row['skipped']} skipped"
            print(row["suite"], row["status"], detail)
    else:
        print(json.dumps({"status": status, "suites": rows}, separators=(",", ":")))
    return {"failed": 1, "partial": 2, "passed": 0}[status]


if __name__ == "__main__":
    sys.exit(main())
