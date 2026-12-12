"""Run the local self-test; write a dated-by-version snapshot, never a CI claim."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    run = subprocess.run([sys.executable, "tools/verify.py", "python"], cwd=ROOT,
                         stdout=subprocess.PIPE, text=True)
    data = json.loads(run.stdout)
    status = data["status"]
    passed = data["suites"][0].get("passed", 0)
    value = f"{passed} passed" if status == "passed" else status
    color = {"passed": "#15765a", "partial": "#945e00", "failed": "#ad2441"}[status]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="184" height="24" role="img" aria-label="Local tests: {value}">
<title>Local test snapshot: {value}</title>
<rect width="184" height="24" rx="5" fill="#243348"/>
<path fill="{color}" d="M96 0H179Q184 0 184 5V19Q184 24 179 24H96Z"/>
<g fill="white" font-family="Verdana,sans-serif" font-size="12" text-anchor="middle">
<text x="48" y="16">local tests</text><text x="140" y="16">{value}</text>
</g></svg>
"""
    (ROOT / "docs/assets/tests.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(value)
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
