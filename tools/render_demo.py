"""Render an original terminal replay of actual commands. Optional: Pillow + mono font."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STAGES = [
    ("Preview", ["install", "--project", "demo", "--host", "both", "--dry-run"]),
    ("Install", ["install", "--project", "demo", "--host", "both"]),
    ("Verify", ["doctor", "--project", "demo"]),
    ("Undo", ["uninstall", "--project", "demo"]),
]


def record():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "demo"
        project.mkdir()
        for title, args in STAGES:
            job = subprocess.run([sys.executable, str(ROOT / "agent_kit.py"), *args],
                                 cwd=tmp, capture_output=True, text=True,
                                 check=True, timeout=20)
            lines = job.stdout.strip().splitlines()
            if title == "Preview":
                lines = [lines[0], *lines[1:3], "...", *lines[-3:]]
            if title == "Install":
                for base in (".agents", ".claude"):
                    if not (project / base / "skills/agent-engineering/SKILL.md").is_file():
                        raise RuntimeError("incomplete demo")
            if title == "Undo" and any(p.is_file() for p in project.rglob("*")):
                raise RuntimeError("incomplete rollback")
            yield title, "python agent_kit.py " + " ".join(args), lines


def render(font):
    def face(size):
        return ImageFont.truetype(font, size)

    frames, delays = [], []
    navy, pale, mint, dim = "#060e20", "#eff6ff", "#54e7bb", "#96abc8"
    for idx, (title, command, result) in enumerate(record()):
        for pos in list(range(0, len(command), 5)) + [len(command)]:
            last = pos == len(command)
            frame = Image.new("RGB", (1080, 536), navy)
            draw = ImageDraw.Draw(frame)
            draw.text((44, 27), "AGENT ENGINEERING KIT", font=face(24), fill=pale)
            draw.text((1036, 27), "LOCAL DEMO   /   0" + str(idx + 1) + " OF 04",
                      anchor="ra", font=face(20), fill=dim)
            for j, (label, _) in enumerate(STAGES):
                x = 44 + 253 * j
                draw.rounded_rectangle((x, 88, x+230, 93), 2, mint if j <= idx else "#233655")
                draw.text((x, 104), label, font=face(23), fill=mint if idx == j else dim)
            draw.rounded_rectangle((36, 150, 1044, 472), 18, "#101e35", "#263b59", 2)
            draw.text((61, 179), "$", font=face(23), fill=mint)
            draw.text((91, 179), command[:pos] + ("" if last else "_"), font=face(23), fill=pale)
            if last:
                for n, line in enumerate(result):
                    draw.text((62, 229+32*n), line, font=face(21), fill=mint if " OK " in line else dim)
            draw.text((44, 492), "Codex + Claude Code    /    isolated project    /    no account changes",
                      font=face(19), fill=dim)
            frames.append(frame)
            delays.append(3300 if last else 80)
    frames[0].save(ROOT / "docs/assets/install.gif", save_all=True, append_images=frames[1:],
                   loop=0, duration=delays, disposal=2, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", help="path to a monospace TrueType font")
    render(parser.parse_args().font)
