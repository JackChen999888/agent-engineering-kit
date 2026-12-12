# 从空项目到可验证的工作流

[中文首页](../README.md) · [English](setup.en.md)

## 推荐入口 · 项目级安装

把 ../demo 替换为已经存在的可信项目，路径有空格请加引号。在工具包目录依次按需执行，最后一行是卸载，不是必跑步骤：

```sh
python agent_kit.py install --project ../demo --host both --lang zh --dry-run
python agent_kit.py install --project ../demo --host both --lang zh
python agent_kit.py doctor --project ../demo
python agent_kit.py uninstall --project ../demo
```

选 `--host codex`（默认）、`claude`、`both` 或 `hermes`。Hermes 复用 .agents/skills 和 AGENTS.md，需支持并信任项目目录；不会自动授信。语言仅决定追加的短规则。安装范围是规则片段、Skill、tools/verify.py 和 .agent-kit.json，不包括全局配置、自动启用 Git 钩子或访问 Vault。安装后从下面第 2 步继续，不要重复手动安装。

请先保存项目状态。清单记录受管文件哈希及旧规则指纹，不保存原文。用同一版本工具包执行 doctor 和卸载。冲突、链接、内容被改动时会停止；手工合并后需自行维护。卸载恢复原规则内容，可能保留空目录。doctor 只核对文件，不检查账户、宿主发现或 Git 钩子。不要同时运行多个安装器。

## 1 · 合并全局规则，安装主 Skill

只在信任的项目中操作。先保存现有文件，不要覆盖已安装的同名 Skill。路径中的 ~ 指当前用户的主目录。

| 宿主 | L1 用户规则 | L2 复制完整目录到项目 | L3 项目入口 |
| --- | --- | --- | --- |
| Codex | `~/.codex/AGENTS.md` | `.agents/skills/agent-engineering/` | `AGENTS.md` |
| Claude Code | `~/.claude/CLAUDE.md` | `.claude/skills/agent-engineering/` | `CLAUDE.md` |

使用自定义配置根目录时以宿主设置为准。把[全局片段](../templates/AGENTS.md)合并到用户规则，复制 [Skill](../skills/agent-engineering/SKILL.md) 所在的整个目录（含 scripts 和 references）。已有共享入口就不要再装重复副本。不希望全局生效时，把片段只放进试点项目。Claude 已通过 `@AGENTS.md` 引用项目规则时不重复添加。其他 Agent 需要自行按宿主文档登记；无法加载 Skill 时可手动采用其中的流程。

新开会话问「只说明你发现的工程规则和验证命令，不改任何文件」。应能指出实际规则位置；若未发现，检查目录层级、宿主开关和是否需要重载。能发现不等于每次都会触发。

## 2 · 每个项目写自己的验收合同

改写[项目示例](../templates/project.md)，放入上表的项目入口。至少回答「保护什么、怎么复现、跑哪条命令、不能碰什么」。搜索项目保护请求顺序；导出项目可能保护列顺序与编码，两者不共享业务阈值。试一次「只分析，不修改」，再在隔离副本试「修复并回归」。检查前者没有文件变化，后者有同一用例失败和通过的证据。

### 节能策略怎么选

安装后在对话里说「节省额度，修复这个 Bug」，由 Agent 根据上下文归类。可在本仓库根目录手动复核，安装后将脚本路径改为实际 Skill 目录下的 scripts/budget.py：

```sh
python skills/agent-engineering/scripts/budget.py small
python skills/agent-engineering/scripts/budget.py diagnose --mode deep
python skills/agent-engineering/scripts/budget.py fix --stalled 2
python skills/agent-engineering/scripts/budget.py review --mode eco --risk high
```

- `--mode auto|eco|balanced|deep`：默认 auto。诊断和验收保持只读。高风险需显式传入 `--risk high`，输出先核实授权和回退，不负责授予权限。
- `--remaining 0..100`：只传已知剩余百分比。1–20 切到 eco；0 返回 handoff，保留所有待办，不再开新读取。脚本不跟踪账户或聊天。
- `--stalled 2`：表示同一路径两次没有新证据，建议换假设。由调用者维护计数；遇到高风险先核实授权。
- `read_lines` 和 `reply_tokens` 是建议值。必要的安全提醒、测试和证据不能删。预算器不会启动测试、扫描文件或强制截断。

### 按实际用量重新计算

```sh
python skills/agent-engineering/scripts/budget.py fix --limit 4000 --used 2800 --tokens-per-line 40
python tools/verify.py python --compact
```

上限 4,000、已用 2,800 时，预留 240 给回复；其余一半用于本次读取。按 40 Token/行可读 12 行，4 Token/行可读 120 行。每次检查点传入最新累计用量，不与 --remaining 同用；没有用量就用普通建议。--compact 与 --measure 二选一，退出码不变。

可将已授权的 UTF-8 代码片段从标准输入送入同一条预算命令并加 `--fit-stdin`，此时按字节保守计算整行前缀，取代密度估算，不回显源码。最多考虑 1 MiB，0 行表示应缩小选区或移交。它不代表模型端硬限制，也不计算消息包装、推理或外部工具费。

## 3 · 让失败拦住推送

将 [verify.py](../tools/verify.py) 放入目标的 tools 目录。仅在受信环境中执行：测试继承环境，可自行读写、联网，超时不保证清理后代进程。验收器不是沙箱。

| 命令 | 范围 |
| --- | --- |
| `python tools/verify.py python --measure` | unittest discover，从 tests 发现 test_*.py；额外报告各组捕获的日志字符数 |
| `python tools/verify.py node` | Node 内建测试器，tests 下递归匹配的 test_*.mjs |
| `python tools/verify.py all --timeout 180` | 两组均必需，每组最多 180 秒；默认 120 秒 |

本工具包自身用 python 范围，完整明细用 `python -m unittest discover -s tests -v`。没有 Node 或 Git 可能导致部分自测跳过。其他框架请换成本项目命令。

- 0：所选测试全部通过。1：失败、超时、缺失、零用例或摘要不识别。2：部分跳过或参数错误。非零都不能当作通过。
- 日志只在内存中汇总。短日志不一定节省空间；只凭字符数不能推算实际账单。失败时在安全环境单独复跑，切勿公开完整输出。

**可选本地钩子**：先审阅 [pre-push](../hooks/pre-push)，复制到项目 hooks 目录，保留 LF 与可执行权限，确认 hooks 里没有其他未审查脚本。默认跑 Python，按项目改成 node 或 all。先检查：

```sh
git config --show-origin --get core.hooksPath
git rev-parse --git-path hooks
```

若已有自定义路径或有效钩子，先与维护者合并，不能覆盖。否则在测试副本中提交已审查的文件，确保工作区干净后执行：

```sh
git config --local core.hooksPath hooks
```

钩子只接受当前 HEAD 推到分支，拒绝脏工作区、旧提交、删除和标签。可在工具包根目录运行 `python -m unittest discover -s tests -p test_hook.py -v`，它仅向临时本地仓库推送，验证失败、跳过、未提交、旧版本被拦截，修复后通过。确认不是 skipped。

本地钩子可被绕过，不能保护服务器，忽略文件也可能影响结果。团队可在干净的 CI 检出中运行同一验收命令，把成功状态设为合并必需项。这里不会更改远端策略。

## 4 · 用 Obsidian 让复盘可复用

在获准的私有 Vault 新建项目目录，复制[索引](../templates/memory-index.md)和[复盘模板](../templates/retrospective.md)，将模板复制为 Search-stale-result.md，确保索引能点回该卡片。只保留使用语言的模板链接。示例：

> 现象：后发请求的结果被覆盖。范围：搜索 v1。证据：让旧响应最后返回，修复前失败、修复后通过。防复发：固定顺序测试。失效条件：切换请求管理器后重验。

以后可说：「在授权的项目索引里只查旧响应覆盖这一条，先确认版本再排查。」确认后再说：「把这次根因和回归方式脱敏写回复盘卡。」未连接 Vault 时手工复制即可，不需要插件；不自动保存聊天、真实资料或密钥。

## 5 · 评估和回退

试点一周，选同项目、同模型、难度相近的任务，逐项记下输入、缓存、输出、重试、漏测和返工。未知填未知；不要重复扣除已包含在输入中的缓存量。若省了阅读却增加返工，优先放宽阅读窗口。

停用时仅在本次新设且此前无配置的仓库执行 `git config --local --unset core.hooksPath`，否则恢复原配置。移除自己加入的规则与脚本，保留原文件和私有笔记，重启会话核对。
