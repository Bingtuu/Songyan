# 275 · 修复 create-project 非 TTY 交互

| 项 | 内容 |
|---|---|
| 状态 | DONE |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 1；task 268 `--no-seed`；task 269 非 TTY 口径 |
| 预估 | 一个切片 |

## 目标

修复 `create-project --no-seed` 在非 TTY 里仍强制交互的摩擦。三条 CLI 摩擦按优先级本任务最先做，完成后才到 276、277。

潮信第 1 章 dogfood 记录：`create-project --no-seed` 无模板时非 TTY 也强制逐字段交互 10 问；`--title` 已传仍问标题；无跳过旗标。来源只引用上述实验记录，不另造发现。

## 步骤

- [x] 非 TTY 下，`--no-seed` 不再逼问那 10 个字段；已传的 `--title` 不再被再问一遍。
- [x] 补齐非 TTY / 可脚本化的跳过或默认路径，并加回归测试。

## 验收标准

- [x] 非 TTY 调用 `create-project --no-seed --title …` 不再进入 10 字段交互，也不再追问已传入的标题。
- [x] 口径与既有非 TTY 约定一致（需要确认处应能以旗标跳过，而不是挂起等待输入）。
- [x] 不改结算权威（`untrusted_until_confirmed`）；不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [x] 不把 276 / 277 或「一/二/三」分节标题限制并进本刀。

## 完成总结（DONE 时填写）

2026-12-19 本切片完成，待 PR 合入。无模板时，非 TTY 的 `create-project --no-seed` 改为默认设定建项（`webnovel` / `scifi` / 主角「主角」，其余与交互缺省一致），不再进入 10 字段问卷。已传 `--title` 在交互路径也不再追问。新增 `--yes`，脚本/非交互可显式跳过问卷，对齐 269「旗标跳过、不挂起等输入」。TTY 下无 `--yes` 的 `--no-seed` 仍可走原问卷。`--template --no-seed` 行为不变。

测试：`tests/cli/test_create_project_nontty.py`。未改结算权威、确认入典路径；未做 276 / 277；未改 `import segment` 对「一/二/三」分节标题的限制；未动 task 258；无付费 LLM 调用；包版本仍 `0.5.0`。

验证：`mypy src/` 零错误；`ruff check src/ tests/` 绿；默认收集 3703 passed / 2 skipped / 1 xpassed；`tests/cli` 377 全绿（基线 371 + 本刀 6）。
