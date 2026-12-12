# 兼容性与选型 · Compatibility and alternatives

[中文](../README.md) · [English](../README.en.md) · 2026-12-12

## 宿主矩阵 · Host matrix

| Host / docs | --host | Project files | 实测边界 / Evidence |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | codex | .agents/skills + AGENTS.md | 已验证项目文件安装和撤回机制；未测本版自动调用 / Files, not model routing |
| [Claude Code](https://code.claude.com/docs/en/skills) | claude | .claude/skills + CLAUDE.md | 与 Codex 同装、撤回已测 / Combined install and rollback tested |
| [Hermes](https://github.com/NousResearch/hermes-agent/blob/main/agent/skill_utils.py) | hermes | .agents/skills + AGENTS.md | 项目文件已测，取决于版本和项目授权 / File layout tested; trust and version dependent |
| Other hosts | manual | Markdown | 未验证 / No runtime claim |

`both` means Codex + Claude Code. Hermes uses the same project Skill location as Codex on supported versions. A successful doctor checks local file integrity only. Reopen the host in the target project, check discovery and try a read-only prompt before requesting edits.

`both` 只指 Codex 和 Claude Code。支持项目技能的 Hermes 可复用 Codex 的路径，但要由用户自行确认信任。doctor 不证明模型会自动调用，建议新会话先核对目录、再试一次只读诊断。

## 同类工具 · Which tool fits?

| 项目 / Project | 公开工作方式 / Documented approach | 适合场景 / Choose when |
| --- | --- | --- |
| Agent Engineering Kit | 项目级规则、预算反馈、测试摘要、可选推送检查 / Project rules, budget feedback, summaries and an opt-in push gate | 想先规范现有仓库的验收，控制上下文 / Add lightweight checks and limit reading |
| [Superpowers](https://github.com/obra/superpowers) | 组合式技能、设计讨论、计划、TDD、子任务评审 / Composable skills, design, planning, TDD and subagent review | 希望采用完整的开发方法 / Adopt a development methodology |
| [pstack](https://github.com/cursor/plugins/tree/main/pstack) | poteto-mode 按任务选择流程，可配多模型 / Playbook routing and configurable multi-model workflows | 需要针对工程场景组合多种工作流 / Coordinate specialized workflows |

这是依据上游说明的定位对比，不是速度排名，也没有把未提到的功能判为不支持。可同时使用其他工具，但建议只保留一个默认任务入口，避免重复规划和重复测试。

This compares documented emphasis, not speed or exhaustive feature coverage. If combining tools, keep one default router to avoid duplicated plans and checks.
