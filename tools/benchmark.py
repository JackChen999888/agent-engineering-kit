"""Optional, local-only fixtures. Install tiktoken separately to run this report."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import tiktoken
import verify

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_verify import VerifyTest

encoding = tiktoken.get_encoding("o200k_base")
run = subprocess.run


def count(text):
    return len(encoding.encode_ordinary(text))


def sample(body):
    data = []
    fixture = VerifyTest()
    fixture.setUp()
    cwd = Path.cwd()

    def capture(*args, **kwargs):
        job = run(*args, **kwargs)
        data.append(count(job.stdout))
        return job

    try:
        fixture.fixture(body)
        os.chdir(fixture.root)
        output = StringIO()
        with patch.object(sys, "argv", ["verify.py", "python", "--compact"]), \
                patch.object(verify.subprocess, "run", capture), redirect_stdout(output):
            if verify.main() or len(data) != 1:
                raise RuntimeError("unexpected verification result")
        return data[0], count(output.getvalue())
    finally:
        os.chdir(cwd)
        fixture.doCleanups()


if __name__ == "__main__":
    print("encoding:", encoding.name, "tiktoken:", tiktoken.__version__)
    for name, body in (("short", "self.assertTrue(True)"),
                       ("verbose", "print(list(range(400)))")):
        pairs = [sample(body) for _ in range(5)]
        print(name, "raw / compact", json.dumps(pairs))
    for name in ("templates/AGENTS.md", "templates/AGENTS.en.md",
                 "skills/agent-engineering/SKILL.md"):
        print(name, count((ROOT / name).read_text(encoding="utf-8")))
