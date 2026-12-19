# 272 修复 main CI mypy

| 项 | 内容 |
|---|---|
| 状态 | DONE |
| 关联 | main CI mypy（[run 46265130712](https://github.com/Bingtuu/Songyan/actions/runs/46265130712) 失败 → [PR #63](https://github.com/Bingtuu/Songyan/pull/63)） |
| 预估 | 一个切片（纯类型层） |

目标：让 `mypy src/` 在 CI 里重新变绿。当前 tip `647ebab` 的 [CI run 46265130712](https://github.com/Bingtuu/Songyan/actions/runs/46265130712) 在 Mypy 步失败（54 errors / 11 files），导致 pytest 与 wheel 被跳过。Ruff 已绿。

这是类型修复刀，不是产品功能刀。

## 范围

只修 `mypy src/` 报出的类型错误，涉及：

- `src/songyan/agents/context_manager/__init__.py`
- `src/songyan/services/signals_report.py`
- `src/songyan/services/storyline_edit.py`
- `src/songyan/services/chapter_continue.py`
- `src/songyan/cli/commands/project.py`
- `src/songyan/cli/commands/workbench.py`
- `src/songyan/cli/commands/storyline.py`
- `src/songyan/cli/commands/profile.py`
- `src/songyan/cli/commands/canon_write.py`
- `src/songyan/cli/commands/variant.py`
- `src/songyan/cli/commands/chapter.py`

以该次 CI 日志为准（Found 54 errors in 11 files）。

## 约束

- 不改运行时行为、CLI 文案、结算权威（`untrusted_until_confirmed`）、确认入典路径。
- 不升包版本，保持 `0.5.0`。
- 不声明 V1.0 完成。
- 不把 潮信 产品发现、CLI 摩擦或 task 258 塞进本刀。
- 不提交 `.env`、密钥、书稿、本地数据库。
- 先开分支，不要直接推 `main`，不要自行合并。

## 完成标准

- `mypy src/` 零错误。
- `ruff check src/ tests/` 绿。
- 若改动触及行为风险，停下来说明，而不是用 `# type: ignore` 或改逻辑蒙混。
- 有任务文档与本刀提交；STATUS/HANDOFF 是否更新由评审决定。

## 完成总结（DONE 时填写）

2026-12-06 归档。已 squash 合入 `main` 为 `f54b133`（[PR #63](https://github.com/Bingtuu/Songyan/pull/63)）。纯类型层修复 `mypy src/` 的 54 个错误（11 个文件），不改运行时行为、结算权威（`untrusted_until_confirmed`）、CLI 文案或包版本 `0.5.0`。合入后 CI 在 [run 47595370088](https://github.com/Bingtuu/Songyan/actions/runs/47595370088) 全绿。潮信产品发现与 CLI 摩擦未塞进本刀，改由 273–277 立项。
