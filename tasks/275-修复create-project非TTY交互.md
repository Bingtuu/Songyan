# 275 · 修复 create-project 非 TTY 交互

| 项 | 内容 |
|---|---|
| 状态 | TODO |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 1；task 268 `--no-seed`；task 269 非 TTY 口径 |
| 预估 | 一个切片 |

## 目标

修复 `create-project --no-seed` 在非 TTY 里仍强制交互的摩擦。三条 CLI 摩擦按优先级本任务最先做，完成后才到 276、277。

潮信第 1 章 dogfood 记录：`create-project --no-seed` 无模板时非 TTY 也强制逐字段交互 10 问；`--title` 已传仍问标题；无跳过旗标。来源只引用上述实验记录，不另造发现。

## 步骤

- [ ] 非 TTY 下，`--no-seed` 不再逼问那 10 个字段；已传的 `--title` 不再被再问一遍。
- [ ] 补齐非 TTY / 可脚本化的跳过或默认路径，并加回归测试。

## 验收标准

- [ ] 非 TTY 调用 `create-project --no-seed --title …` 不再进入 10 字段交互，也不再追问已传入的标题。
- [ ] 口径与既有非 TTY 约定一致（需要确认处应能以旗标跳过，而不是挂起等待输入）。
- [ ] 不改结算权威（`untrusted_until_confirmed`）；不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [ ] 不把 276 / 277 或「一/二/三」分节标题限制并进本刀。

## 完成总结（DONE 时填写）

（待填写）
