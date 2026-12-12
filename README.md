# Agent Engineering Kit

**让「修复这个 Bug」有可复查的结果。** 给编程 Agent 一份短规则、一个按需展开的 Skill 和一个可选的本地测试摘要工具。

受 [xAI 工程师 Lauren Tan（@poteto，土豆姐）](https://github.com/poteto) 公开分享的 AI 编程工作流启发，尤其是她的 [pstack](https://github.com/poteto/plugins/tree/main/pstack) 与[项目验收示例](https://github.com/poteto/verification-skill-example)。本仓库是独立实现，不是 Lauren Tan、xAI 或 Grok 的官方项目，也没有打包上游插件。

> **English:** A lightweight workflow for coding agents. Route by intent and risk, reproduce defects before editing, and report evidence instead of raw logs. No model API or always-on service is required by the verifier.

## 从一句话到一次验收

| 你说 | Agent 应该做什么 |
| --- | --- |
| 「为什么搜索结果偶尔倒退？先别改」 | 调查请求顺序，报告证据与未确认的假设，不写业务代码 |
| 「修复这个 Bug」 | 复现、定位根因、确认失败用例、最小修复、回归 |
| 「快速改一下按钮文案」 | 只检查相关页面，不加载整套验收说明 |
| 「全面验收，别上线」 | 分开报告自动测试、实际交互、未测环境；不部署 |

**例如：** 搜索框输入 A 后立即输入 B，A 的响应最后到达。先用可控响应顺序写出失败用例，再修复旧响应覆盖新结果的问题。交付应说明同一用例修复前后表现、相邻场景、有没有真的在浏览器操作。这个例子是合成场景，不是实测报告。

## 接入一个项目

1. 先审阅 [Skill](skills/agent-engineering/SKILL.md) 和 [短规则](templates/AGENTS.md)。保留已有规则，**不要整文件覆盖**。
2. 复制完整的 `skills/agent-engineering/` 目录（包括 references）到目标项目中宿主可发现的位置：
   - Codex：`.agents/skills/agent-engineering/`，把短规则合并到项目 `AGENTS.md`。
   - Claude Code：`.claude/skills/agent-engineering/`，把短规则合并到 `CLAUDE.md`；如果已经通过 `@AGENTS.md` 引用规则，不用重复加入。
   - 其他宿主：按其文档登记 Skill 目录。不能加载 Skill 时，可把核心流程作为项目说明手动使用。
3. 在新会话先问「只解释你会怎样排查，不修改文件」，核对它能否找到规则。再在隔离项目中试一次有已知失败测试的修复。

这是模型指令，不是强制执行的钩子。具体触发、权限和工具能力取决于宿主。不必另装排错或 TDD 插件。停用时移除本次加入的规则和目录即可。

## 试跑验收工具

在本仓库根目录，使用 Python 3.10+，完整自测另需 Node.js 22+。无需 pip 或 npm 安装。

```sh
python -m unittest discover -s tests -v
python tools/verify.py python
```

有 Node 时，预期第二条输出：

```json
{"status": "passed", "suites": [{"suite": "python", "status": "passed", "passed": 9, "skipped": 0}]}
```

要接入自己的项目，把 [verify.py](tools/verify.py) 放进目标项目的 tools 目录，在目标根目录执行。**只运行已经审阅、可信的测试**，推荐使用隔离环境。

| 命令 | 测试范围 |
| --- | --- |
| `python tools/verify.py python` | 当前 Python 环境的 unittest discover，入口 tests，模式 test_*.py |
| `python tools/verify.py node` | Node 内建测试器，tests 直属的 test_*.mjs |
| `python tools/verify.py all --timeout 180` | 两者均必需，每组分别超时；本仓库仅有 Python 自测入口，不要在此用 all |

退出码 **0**：所选测试通过；**1**：失败、无用例、运行时缺失或无法识别摘要；**2**：部分跳过或命令行参数错误。没有 Node 时，本仓库的三项 Node 相关自测会跳过，验收器返回 partial。其他框架请使用项目原有测试命令。

工具只返回计数或失败类别，不回显子进程日志。失败时在安全环境中单独重跑相关测试。它不是沙箱：测试会执行代码、继承环境，也可能自己写文件或联网。超时不保证清理所有后代进程。测试摘要不能证明生产环境可用，缩短日志也不等于按同一比例节省模型费用。

## 设计和维护

- **短规则常驻** → [按风险选流程](skills/agent-engineering/SKILL.md) → 按需读[需求澄清](skills/agent-engineering/references/clarify.md)或[验收证据](skills/agent-engineering/references/evidence.md)。
- **重复故障** → 加回归测试 → 获准后用[复盘模板](templates/retrospective.md)记录到本地 Markdown 或 Obsidian。无需上传笔记。
- **贡献前** → 只提交必要文件，检查暂存差异及提交姓名和邮箱；用合成输入复现，不要在 Issue 中贴原始日志、密钥、个人路径或聊天记录。

## License

[MIT](LICENSE) · 允许商用和修改，分发副本或实质性部分时保留版权与许可声明。
