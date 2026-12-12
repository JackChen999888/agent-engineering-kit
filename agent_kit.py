"""Project-local Agent Engineering Kit installer. Does not change Git or user settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

KIT = Path(__file__).resolve().parent
STATE = ".agent-kit.json"
HOSTS = {"codex": (".agents",), "claude": (".claude",),
         "both": (".agents", ".claude"), "hermes": (".agents",)}
FILES = ("SKILL.md", "references/clarify.md", "references/clarify.en.md",
         "references/evidence.md", "references/evidence.en.md", "scripts/budget.py")
MARK = b"<!-- agent-engineering-kit:start -->"


class Conflict(Exception):
    pass


def inspect(path):
    if path.is_symlink():
        raise Conflict("linked path")
    if path.exists():
        info = path.lstat()
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Conflict("reparse point")
        if not (stat.S_ISDIR(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
            raise Conflict("special or hard-linked file")


def read(root, name):
    path = root
    for part in Path(name).parts:
        path = path / part
        inspect(path)
    return path.read_bytes() if path.exists() else None


def payload(host, lang):
    if host not in HOSTS or lang not in ("zh", "en"):
        raise Conflict("invalid installation settings")
    template = "templates/AGENTS" + (".en" if lang == "en" else "") + ".md"
    block = b"\n\n" + MARK + b"\n" + read(KIT, template) + b"\n<!-- agent-engineering-kit:end -->\n"
    files = {"tools/verify.py": read(KIT, "tools/verify.py")}
    rules = {}
    for base in HOSTS[host]:
        rules["CLAUDE.md" if base == ".claude" else "AGENTS.md"] = block
        for item in FILES:
            relative = "skills/agent-engineering/" + item
            files[base + "/" + relative] = read(KIT, relative)
    return files, rules


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def changes(root, args):
    raw = read(root, STATE)
    state = json.loads(raw) if raw is not None else {}
    if raw is not None and (not isinstance(state, dict) or state.get("schema") != 1):
        raise Conflict("invalid manifest")
    if not state and args.action != "install":
        raise Conflict("not installed")
    host = state.get("host", args.host or "codex")
    lang = state.get("lang", args.lang or "en")
    if (args.host and args.host != host) or (args.lang and args.lang != lang):
        raise Conflict("different installation; review before changing")
    files, rules = payload(host, lang)
    current = {k: read(root, k) for k in {**files, **rules}}
    if state:
        # Never take filesystem paths from a project-supplied manifest.
        if state["hashes"] != {k: digest(v) for k, v in current.items()}:
            raise Conflict("missing or edited managed files")
        if any(current[k] != value for k, value in files.items()):
            raise Conflict("different kit version; use original installer")
        restore = {k: None for k in files}
        for k, suffix in rules.items():
            if not current[k] or not current[k].endswith(suffix):
                raise Conflict("rule mismatch")
            original = current[k][:-len(suffix)]
            restore[k] = None if not original and state["original"][k] is None else original
            if digest(restore[k]) != state["original"][k]:
                raise Conflict("original rule mismatch")
        return ({**restore, STATE: None} if args.action == "uninstall" else {}), host

    for k in files:
        if current[k] is not None:
            raise Conflict("existing destination: " + k)
    for base in HOSTS[host]:
        skill = root / base / "skills" / "agent-engineering"
        if skill.exists() and any(skill.iterdir()):
            raise Conflict("nonempty skill directory")
    output = dict(files)
    for k, block in rules.items():
        prior = current[k] or b""
        prior.decode("utf-8")
        if MARK in prior or b"\0" in prior:
            raise Conflict("existing marker or binary rules")
        output[k] = prior + block
    manifest = dict(schema=1, host=host, lang=lang,
                    original={k: digest(current[k]) for k in rules},
                    hashes={k: digest(v) for k, v in output.items()})
    output[STATE] = (json.dumps(manifest, indent=2) + "\n").encode()
    return output, host


def replace(path, data):
    if data is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(data)
        except OSError:
            tmp.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if path.exists():
            temp.chmod(stat.S_IMODE(path.stat().st_mode))
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "doctor", "uninstall"))
    parser.add_argument("--project", type=Path, required=True, help="existing trusted repository")
    parser.add_argument("--host", choices=HOSTS)
    parser.add_argument("--lang", choices=("en", "zh"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.project.resolve(strict=True)
    if not root.is_dir() or root in (KIT, Path.home().resolve(), root.parent):
        raise Conflict("select a separate project directory")
    output, host = changes(root, args)
    if args.dry_run:
        print("Preview:", *output, sep="\n")
        return
    undo = {}
    try:
        for name, data in output.items():
            previous = read(root, name)
            replace(root / name, data)
            undo[name] = previous
    except (OSError, Conflict):
        for name, data in reversed(list(undo.items())):
            replace(root / name, data)
        raise
    print(f"{args.action} OK | {host} | {len(output)} files changed")
    if args.action == "doctor":
        print("Managed files match. Host discovery and Git hooks are not checked.")


if __name__ == "__main__":
    try:
        main()
    except Conflict as error:
        sys.exit(f"Stopped: {error}")
    except (OSError, ValueError, TypeError, KeyError):
        sys.exit("Stopped: check paths, permissions, encoding and manifest.")
