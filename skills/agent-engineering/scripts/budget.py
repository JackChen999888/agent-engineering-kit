"""Plan the next evidence window. No API access or persistent state."""
import argparse
import json

CHECKS = {
    "small": ["local-check"],
    "diagnose": ["reproduce", "evidence"],
    "fix": ["root-cause", "red", "green", "regression"],
    "review": ["full-regression", "evidence-gaps"],
}
WINDOWS = {"eco": (60, 120), "balanced": (160, 240), "deep": (320, 450)}


def plan(task, mode="auto", remaining=None, stalled=0, risk="normal"):
    checks = list(CHECKS[task])
    if mode == "auto":
        mode = {"small": "eco", "review": "deep"}.get(task, "balanced")
    if remaining is not None and remaining <= 20:
        mode = "eco"
    lines, reply = WINDOWS[mode]
    step = "change-hypothesis" if stalled >= 2 else "collect-evidence"
    if risk == "high":
        checks = ["authorization", "rollback", *checks]
        step = "check-authorization"
    if remaining == 0:
        step, lines = "handoff", 0
    return {
        "intent": "read-only" if task in ("diagnose", "review") else "requested-change",
        "mode": mode, "read_lines": lines, "reply_tokens": reply,
        "next": step, "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=CHECKS)
    parser.add_argument("--mode", choices=("auto", *WINDOWS), default="auto")
    parser.add_argument("--remaining", type=int, help="known remaining percentage (0-100)")
    parser.add_argument("--risk", choices=("normal", "high"), default="normal")
    parser.add_argument("--stalled", type=int, default=0, help="attempts with no new evidence")
    args = parser.parse_args()
    if args.stalled < 0 or (args.remaining is not None and not 0 <= args.remaining <= 100):
        parser.error("expected non-negative stalls and a percentage from 0 to 100")
    print(json.dumps(plan(**vars(args)), separators=(",", ":")))


if __name__ == "__main__":
    main()
