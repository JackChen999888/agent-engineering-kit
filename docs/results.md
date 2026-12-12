# 验收与 Token 基准 · Verification and token benchmarks

[中文](../README.md) · [English](../README.en.md) · 2026-12-12 · Windows / Python 3.11.9 / Node 24.13.0

## 真实修复案例 · Two verifier defects

在 4205fca 上发现，用临时项目复现。不是虚构用户故事，也不是生产故障。
Observed on 4205fca using disposable projects. These are defects in the kit itself, not incidents in production.

| 隔离输入 / Fixture | Before | After |
| --- | --- | --- |
| Empty test_example.mjs | 1 passed, exit 0 | empty-test-file, exit 1 |
| One valid test plus a comment-only Node file | File pass counted as a test | empty-test-file, exit 1 |
| Python: one green top-level test, one failing nested test without package marker | 1 passed, exit 0 | incomplete-discovery, exit 1 |
| Same nested test with package marker | Failing test becomes visible | test-failure, exit 1 |

**原因与处理。** Node TAP 会将没有注册测试的文件作为一个通过项。现在遇到文件名形式的顶层通过项时保守拒绝，包括恰巧与文件同名的真实测试；请换成描述行为的名称。Python unittest 可能忽略不成包的目录。现在先检查路径、模块名和 __init__.py，遇到缺失直接失败，不擅自改用户目录。只适用于约定的测试布局，不能证明测试包含有效断言，也不能识别所有自定义加载器的漏测行为。

**Cause and limits.** Node TAP can report the file itself as a passing test. A top-level pass matching a test filename now fails closed; rename any genuine test with that ambiguous name. Python discovery can skip non-package directories. The runner checks module names and package markers before running and never edits the project. This cannot prove assertion quality or detect every custom loader omission.

```sh
python -m unittest discover -s tests -p test_verify.py -v
python tools/verify.py python --compact
python tools/test_badge.py
```

本地徽章由最后一条命令根据本次测试生成，不是 GitHub Actions 实时状态。可在有工作流权限时审阅[CI 模板](tests.yml)，将它放到 .github/workflows/tests.yml 后启用。
The local badge is a snapshot from the last command, not a live Actions result. An authorized maintainer can review the [CI template](tests.yml) and install it at .github/workflows/tests.yml.

## 原始输出 vs 紧凑摘要 · Raw vs compact output

| 单项测试 / One test | Raw median | Compact median | Difference |
| --- | ---: | ---: | ---: |
| Passing assertion, no prints | 16 | 9 | −43.8% |
| Passing test printing integers 0…399 | 1,216 | 9 | −99.3% |

方法：每组运行五次，每次同时捕获同一个进程的原始 stdout/stderr 和 --compact 结果，按 o200k_base 计数。五轮中两组数值均无波动；其他环境的耗时字段、换行和版本可改变结果。输入为合成负载，数字只衡量工具输出。这里没有调用付费模型，无法得出完整任务的费用、缓存命中或返工变化。

Five runs per synthetic fixture. Each pair is the raw combined output and compact result of **the same run**, encoded with o200k_base. Results were identical within each group locally. Timing fields, line endings and versions can change the counts. No paid model was called. These numbers do not measure conversation cost, cache hits, rework or model quality.

可选复跑 / Optional reproduction in an isolated environment (the tokenizer may download encoding data on first use):

```sh
python -m pip install tiktoken==0.13.0
python tools/benchmark.py
```

另测文本体积 / Separate text estimates: Chinese short rules 89, English short rules 75, main Skill 660 tokens. Load one language, not both. These inputs are not included in the output savings.

## 预算反馈 · Budget feedback

With 4,000 tokens allowed and 2,800 spent, 240 are reserved for the answer and 480 for the next read. At 4 tokens per line the tool recommends 120 lines; at 40 it recommends 12. Remaining checks are identical. These are local policy outputs, not enforced billing limits.

同样剩余 1,200 Token 时，稀疏文本建议读 120 行，密集文本建议读 12 行；两者都保留根因、红灯、绿灯和回归要求。用量由宿主或使用者提供，不读取账户余额。
