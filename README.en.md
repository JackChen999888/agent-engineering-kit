# Agent Engineering Kit

[![Local test snapshot](docs/assets/tests.svg)](docs/results.md) · [Results & fixes](docs/results.md) · [Compatibility & alternatives](docs/compare.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

[中文](README.md) · **English** · [Setup and rollback](docs/setup.en.md) · [MIT](LICENSE)

**Give “fix this bug” a testable definition of done.** Five layers separate reusable agent behavior from project-specific constraints. Eight token-saving practices reduce repeated reads, unproductive retries and noisy logs.

For developers switching between repositories and teams that want several coding agents to use the same acceptance criteria. Start with plain Markdown, then add the optional local tools. No new model, background service or model API is required by the tools.

Inspired by [Lauren Tan (@poteto), an engineer at xAI](https://github.com/poteto), her [pstack workflow](https://github.com/poteto/plugins/tree/main/pstack) and [project verification example](https://github.com/poteto/verification-skill-example). An independent implementation, not an official project of Lauren Tan, xAI or Grok. No upstream plugins are bundled.

## One command for an existing project

From the unpacked kit, replace **../demo with an existing trusted project**. Use Python 3.10+. Append `--dry-run` to preview.

```sh
python agent_kit.py install --project ../demo --host both
```

Use `both` for Codex and Claude Code, or choose `codex`, `claude` or `hermes` (host trust required). Installs project instructions, skills, verifier and a checksum manifest. No global, Git or vault settings are changed. Start a fresh session to check discovery. [Doctor and uninstall](docs/setup.en.md)

![Replay of real preview, install, verification and rollback in a disposable project](docs/assets/install.gif)

### What changed?

| Same input | Before | Now |
| --- | --- | --- |
| Empty Node test file | False pass: 1 test | Rejected as ambiguous |
| Python subdirectory outside discovery | Missed a failing test | Incomplete discovery, then real failure once corrected |
| Short / verbose output from the same runs | 16 / 1,216 tokens | Compact summaries: 9 / 9 tokens |

Local fixtures and tool output only, **not total conversation savings**. [Reproduce the results and review limits](docs/results.md)

## What happens when I use it?

> Fix this bug. If I search A and immediately search B, the results sometimes switch back to A. Preserve my drafts. Save tokens.

This is a synthetic walkthrough, not an incident report. With the first three layers loaded, you can use normal language instead of naming the skill:

1. **Intent.** A fix is requested. “Explain why, no edits” would stop at diagnosis.
2. **Evidence.** Locate the search handler, result update and related test. Finish B first and A last to identify whether stale responses overwrite current results.
3. **Project contract.** Confirm a failing test, make the smallest change, repeat it, then check A → B → A, draft preservation and timeout recovery.
4. **Verification.** Report the actual checks and remaining gaps. With the local gate enabled, failing or partially skipped suites block the push.
5. **Recurrence.** With permission, find one matching private note. Verify its version and assumptions before relying on it.

An example handoff: “Late responses could replace the latest list. The original failing test and repeated searches now pass. Mobile interaction remains untested; nothing deployed.” If reproduction fails, explain what evidence is missing instead.

| Request | Expected response |
| --- | --- |
| “Why does this happen? Don't edit.” | Distinguish confirmed causes from guesses. |
| “Quickly rename the button.” | Check the affected surface only. |
| “It happened again. Investigate deeply.” | Trace dependencies and change hypotheses. |
| “Full review. Don't deploy.” | Separate automated checks, real interactions and untested environments. |

## Five layers

![Five-layer workflow with failure feedback and optional memory](docs/assets/workflow.svg)

Rose returns failed checks to diagnosis. Violet shows permission-based recall and archival. Download the [offline architecture page](docs/architecture.html) to view locally.

| Layer | Component | When it applies | Enforcement |
| --- | --- | --- | --- |
| L1 Global behavior | [Short instructions](templates/AGENTS.en.md) | Host loads user rules: intent, evidence, permission | Advisory |
| L2 Main skill | [agent-engineering](skills/agent-engineering/SKILL.md) | Route small, standard, deep and high-risk work | Host discovery and model choice |
| L3 Project contract | [Project example](templates/project.en.md) | On entering the project: invariants, commands, boundaries | Project instructions |
| L4 Verification | [Runner](tools/verify.py) and [pre-push hook](hooks/pre-push) | Nonzero test status stops an opted-in local branch push | Local enforcement only |
| L5 Long-term memory | [Obsidian index](templates/memory-index.md) and [note](templates/retrospective.en.md) | Retrieve a matching lesson on recurrence; archive with permission | Private, on demand |

Start with L1–L3. Downloading the repo does not configure an agent, Git or a vault. Prompt instructions cannot guarantee automatic invocation. For team-wide merge enforcement, require server-side checks.

## Eight token-saving practices

| # | Practice | What changes |
| --- | --- | --- |
| 1 | Keep defaults short | Load the entry rule, not guides, examples and notes, on every task. |
| 2 | Adaptive budget | The [planner](skills/agent-engineering/scripts/budget.py) suggests read and response sizes based on task and known pressure. |
| 3 | Progressive disclosure | Load one language and only the relevant clarification or evidence file. |
| 4 | Targeted reads | Search symbols first, inspect nearby lines, then expand if necessary. |
| 5 | Reuse valid evidence | Reuse unchanged inputs, versions and environments. Invalidate results after relevant changes. |
| 6 | Stage verification | Run the failing case early; retain required regressions and full review scope. |
| 7 | Compact output | Return counts or failure categories; inspect sanitized details only when needed. |
| 8 | Stop unproductive retries | After two stalls, change hypothesis. At zero budget, hand off evidence and gaps. |

The planner and verifier produce machine-readable results. The agent applies the reading and retry policy. There is no account monitoring or automatic model switching.

## Try it locally

Download the repository and run from its root. Use Python 3.10+; the complete self-test also needs Git, a working `python` command and Node.js 22+. No third-party packages.

```sh
python skills/agent-engineering/scripts/budget.py fix --remaining 15
python tools/verify.py python --measure
```

The first command proposes a budget; the second runs this kit's tests. The first returns:

```json
{"intent":"requested-change","mode":"eco","read_lines":60,"reply_tokens":120,"next":"collect-evidence","checks":["root-cause","red","green","regression"]}
```

| Mode | Automatic selection | Lines per read | Suggested reply tokens |
| --- | --- | ---: | ---: |
| eco | Small edits or 1–20% remaining | 60 | 120 |
| balanced | Diagnosis and fixes | 160 | 240 |
| deep | Acceptance review | 320 | 450 |

Supply a known remaining percentage or omit it. These are soft starting points, not enforced truncation. Budget pressure never removes required checks or grants authority. Short logs can be smaller than JSON. The measurement reports characters, not a model bill.

## Rollout

1. **Today:** follow the [setup guide](docs/setup.en.md). Merge short rules, copy the skill and define one low-risk project contract. Try both read-only and fix prompts in fresh sessions.
2. **First real fix:** verify red → green. Run the verifier manually, then exercise the push gate in a disposable repository.
3. **After a week:** compare input, cache, output, rework and missed checks on similar tasks. Keep effective practices and save sanitized recurrence notes privately.

[MIT](LICENSE). Retain the copyright and license notices in copies or substantial portions. Contribute synthetic examples only, never private notes, credentials, raw logs or chats.
