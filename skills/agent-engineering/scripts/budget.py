"""Plan the next evidence window. No API access or persistent state."""
import argparse
import json
import sys

CHECKS = {
    "small": ["local-check"],
    "diagnose": ["reproduce", "evidence"],
    "fix": ["root-cause", "red", "green", "regression"],
    "review": ["full-regression", "evidence-gaps"],
}
WINDOWS = {"eco": (60, 120), "balanced": (160, 240), "deep": (320, 450)}


def plan(task, mode="auto", remaining=None, stalled=0, risk="normal",
         limit=None, used=None, tokens_per_line=12):
    checks = list(CHECKS[task])
    left = None
    if limit is not None:
        left = max(0, limit - used)
        remaining = 100 * left / limit
    if mode == "auto":
        mode = {"small": "eco", "review": "deep"}.get(task, "balanced")
    if remaining is not None and remaining <= 20:
        mode = "eco"
    lines, reply = WINDOWS[mode]
    if stalled >= 2:
        lines //= 2
    if left is not None:
        # Reserve room for the answer, then use at most half of the rest
        # for a single evidence read. Keep headroom for reasoning and tools.
        reply = min(reply, max(48, left // 4), left)
        lines = min(lines, (left - reply) // (2 * tokens_per_line))
    step = "change-hypothesis" if stalled >= 2 else "collect-evidence"
    if risk == "high":
        checks = ["authorization", "rollback", *checks]
        step = "check-authorization"
    if remaining == 0 or not lines:
        step, lines = "handoff", 0
        if remaining == 0:
            reply = 0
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
    parser.add_argument("--limit", type=int, help="task token allowance")
    parser.add_argument("--used", type=int, help="latest cumulative token usage")
    parser.add_argument("--tokens-per-line", type=int, default=12, help="estimated density of next read")
    parser.add_argument("--fit-stdin", action="store_true",
                        help="bound the next UTF-8 slice by bytes, without echoing it")
    parser.add_argument("--risk", choices=("normal", "high"), default="normal")
    parser.add_argument("--stalled", type=int, default=0, help="attempts with no new evidence")
    args = parser.parse_args()
    if (args.limit is None) != (args.used is None) or args.tokens_per_line < 1:
        parser.error("pair --limit and --used; use positive density")
    if args.limit is not None and (args.limit < 1 or args.used < 0 or args.remaining is not None):
        parser.error("use positive limit and non-negative usage instead of --remaining")
    if args.stalled < 0 or (args.remaining is not None and not 0 <= args.remaining <= 100):
        parser.error("expected non-negative stalls and a percentage from 0 to 100")
    fit = vars(args).pop("fit_stdin")
    if fit:
        if args.limit is None:
            parser.error("--fit-stdin requires --limit and --used")
        args.tokens_per_line = 1
    result = plan(**vars(args))
    if fit:
        # For byte-level BPE, a byte per token is a conservative upper bound
        # on ordinary source text, excluding message wrappers and tool overhead.
        capacity = min(1048576, max(0, (args.limit - args.used - result["reply_tokens"]) // 2))
        taken = size = 0
        while taken < result["read_lines"]:
            line = sys.stdin.buffer.readline(capacity - size + 1)
            if not line or size + len(line) > capacity:
                break
            taken += 1
            size += len(line)
        result.update(read_lines=taken, source_bytes=size)
        if not taken and result["next"] == "collect-evidence":
            result["next"] = "narrow-selection"
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
