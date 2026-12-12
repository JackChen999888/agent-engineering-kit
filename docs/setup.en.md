# From a clean project to a verifiable workflow

[English home](../README.en.md) · [中文](setup.md)

## Recommended: project-local installer

Replace ../demo with an existing trusted project. Quote paths with spaces. Run only the commands you need from the kit directory. The last command removes the installation.

```sh
python agent_kit.py install --project ../demo --host both --dry-run
python agent_kit.py install --project ../demo --host both
python agent_kit.py doctor --project ../demo
python agent_kit.py uninstall --project ../demo
```

Choose `--host codex` (default), `claude`, `both` or `hermes`. Hermes uses .agents/skills and AGENTS.md and needs project support and trust. The installer never grants trust. Use --lang zh for Chinese rules. This installs short instructions, the skill, tools/verify.py and .agent-kit.json only. No global settings, active Git hook or vault access. Continue at step 2 instead of repeating manual installation.

Save your project state first. The manifest stores hashes, not copies of the original rules. Use the same kit version for doctor and uninstall. Conflicts, links or changed managed content stop the operation. Maintain manual merges separately. Uninstall restores original rule content and may leave empty directories. Doctor checks file integrity, not accounts, host discovery or Git hooks. Never run concurrent installers.

## 1 · Merge defaults and install the main skill

Start in a trusted project. Back up existing files; do not overwrite a skill with the same name. A tilde denotes your home directory.

| Host | L1 user rules | L2 copy the whole folder into the project | L3 project file |
| --- | --- | --- | --- |
| Codex | `~/.codex/AGENTS.md` | `.agents/skills/agent-engineering/` | `AGENTS.md` |
| Claude Code | `~/.claude/CLAUDE.md` | `.claude/skills/agent-engineering/` | `CLAUDE.md` |

Respect custom configuration roots. Merge the [English defaults](../templates/AGENTS.en.md) into user rules and copy the entire [skill directory](../skills/agent-engineering/SKILL.md), including scripts and references. If already using a shared skill directory, avoid duplicates. For a project-only trial, merge defaults into that project instead. Claude projects importing `@AGENTS.md` need no duplicate rules. For other hosts, register the folder according to their documentation or use the workflow manually.

Open a new session: “Identify the engineering rules and test commands available here. Do not edit files.” Check that the paths are real. If discovery fails, check folder nesting, host settings and reload requirements. Discovery doesn't guarantee invocation.

## 2 · Define a project contract

Adapt the [example](../templates/project.en.md) in the project file. Define protected behavior, reproduction steps, commands and off-limits operations. A search panel protects response ordering; an export service might protect column order and encoding. Do not turn project constraints into global defaults.

Try a read-only investigation, then a fix in isolation. Verify that the first leaves files unchanged and the second demonstrates failure and success for the same test.

### Choose a budget

Say “Fix this bug and save tokens.” The agent classifies intent. To check its recommendation manually, run these commands from the kit root. After installation use scripts/budget.py under the installed skill instead:

```sh
python skills/agent-engineering/scripts/budget.py small
python skills/agent-engineering/scripts/budget.py diagnose --mode deep
python skills/agent-engineering/scripts/budget.py fix --stalled 2
python skills/agent-engineering/scripts/budget.py review --mode eco --risk high
```

- `--mode auto|eco|balanced|deep` defaults to auto. Diagnosis and review stay read-only. Explicitly flag high-risk tasks with `--risk high` to retain authorization and rollback checks. The planner cannot grant permission.
- `--remaining 0..100` takes a known remaining percentage. At 1–20 it selects eco; at zero it recommends handoff with pending checks and no new reads. It does not monitor accounts or chat history.
- `--stalled 2` means two attempts produced no new evidence. Change hypotheses unless an authorization check takes priority. The caller tracks the count.
- `read_lines` and `reply_tokens` are suggestions. Do not omit safety warnings, checks or evidence. The planner does not run tests, scan files or truncate output.

### Recalculate from measured use

```sh
python skills/agent-engineering/scripts/budget.py fix --limit 4000 --used 2800 --tokens-per-line 40
python tools/verify.py python --compact
```

At 2,800 used out of 4,000, reserve 240 for the reply and half the rest for this read. At 40 tokens/line the window is 12 lines; at 4 it is 120. Supply updated cumulative usage at checkpoints instead of --remaining. Without usage, rely on normal guidance. Choose either --compact or --measure, with unchanged exit semantics.

For an authorized UTF-8 excerpt, pipe it to the same budget command with `--fit-stdin`. This replaces the density estimate with a conservative whole-line byte bound, up to 1 MiB, without echoing input. Zero lines means narrow the excerpt or hand off. This is not a provider limit and excludes message wrappers, reasoning and separate tool fees.

## 3 · Block failed pushes

Copy [verify.py](../tools/verify.py) to tools in the target. Run only trusted tests: they inherit the environment and can write files or access networks. Timeouts may leave descendants running. This is not a sandbox.

| Command | Coverage |
| --- | --- |
| `python tools/verify.py python --measure` | unittest discovery from tests, pattern test_*.py; also report captured log character counts |
| `python tools/verify.py node` | Node built-in runner, test_*.mjs recursively under tests |
| `python tools/verify.py all --timeout 180` | Both required, 180 seconds per suite instead of the default 120 |

Use the python scope for this kit, or `python -m unittest discover -s tests -v` for details. Missing Node or Git can cause skipped checks. For other frameworks substitute the project's own commands.

- Exit 0: selected checks passed. Exit 1: failure, timeout, missing tests/runtime, zero tests or unknown summary. Exit 2: skips or argument error. Only zero passes.
- Logs are summarized in memory. A short log may already be smaller than JSON. Characters are not billed tokens. Rerun failing cases in a safe environment rather than sharing raw output.

**Optional local hook:** review [pre-push](../hooks/pre-push), copy it to hooks in the project with LF endings and executable permissions, and review any other scripts there. The default runs Python; change to node or all as needed. Check first:

```sh
git config --show-origin --get core.hooksPath
git rev-parse --git-path hooks
```

If any hook or custom path is active, coordinate integration instead of replacing it. Otherwise, commit the reviewed files in a disposable checkout, make sure the tree is clean and run:

```sh
git config --local core.hooksPath hooks
```

Only the current HEAD may be pushed to branches. Dirty trees, older commits, deletions and tags are rejected. From the kit root run `python -m unittest discover -s tests -p test_hook.py -v` to exercise a local bare repository. Confirm failures, skips, dirty files and old commits block pushes while the corrected commit succeeds. Check that this test was not skipped.

Local hooks are bypassable and ignored files can affect results. For a team, run the same verification in clean CI and require its status for merges. This kit does not change remote policies.

## 4 · Keep useful lessons in Obsidian

Copy the [index](../templates/memory-index.md) and [note template](../templates/retrospective.en.md) into an approved private project folder. Duplicate the template as Search-stale-result.md and check that the index opens it. Remove the unused language link. Example:

> Symptom: a stale response replaces current results. Scope: Search v1. Evidence: deliver the old response last; red before the fix, green afterward. Prevention: deterministic ordering test. Recheck after replacing the request manager.

Next time: “Check only the stale-result entry in the approved index. Verify the version first.” After confirmation: “Save the sanitized cause and regression steps to this note.” Without vault access, copy manually. No plugin is required. Do not archive chat logs, credentials or real customer data.

## 5 · Evaluate and roll back

For one week compare similar tasks on the same project and model. Track input, cache, output, retries, missed checks and rework. Mark unknowns and do not subtract cached input twice. Widen reading windows if rework rises.

Use `git config --local --unset core.hooksPath` only if this trial introduced that setting and no previous value existed. Otherwise restore the previous configuration. Remove only added rules and scripts, keep personal notes and pre-existing files, and verify in a new session.
