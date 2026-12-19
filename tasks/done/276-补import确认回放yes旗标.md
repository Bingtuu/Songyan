# 276 · 补 import 确认回放 --yes 旗标

| 项 | 内容 |
|---|---|
| 状态 | DONE |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 4；task 269「非 TTY 无 --yes exit 2」口径 |
| 预估 | 一个切片 |

## 目标

给 `import confirm` / `import replay` 补上 `--yes`，与 task 269 的非 TTY `--yes` exit 2 约定对齐。本任务排在 275 之后、277 之前。

潮信第 1 章 dogfood 记录：`import confirm` / `replay` 无 `--yes`，与 269「非 TTY 无 --yes exit 2」同族口径不一致（现靠 `< /dev/null` 过）。来源只引用上述实验记录，不另造发现。

推迟、本任务不立项：`import segment` 只认「第N章」标题，「一/二/三」分节直接失败；实验记录写明报错文案清楚、可接受，本轮不单开编码任务。

## 步骤

- [x] 为 `import confirm` 与 `import replay` 增加 `--yes`。
- [x] 非 TTY 且未传 `--yes` 时 exit 2，与 task 269 同族口径一致；补回归测试。

## 验收标准

- [x] 非 TTY 无 `--yes`：`import confirm` / `import replay` exit 2，不再依赖 `< /dev/null` 过关。
- [x] 传入 `--yes` 时可在非 TTY 下完成确认 / 回放（其余失败原因仍按原口径报错）。
- [x] 不改结算权威（`untrusted_until_confirmed`）；不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [x] 不把「一/二/三」分节标题限制或 275 / 277 并进本刀。

## 完成总结（DONE 时填写）

2026-12-19 本切片完成，待 PR 合入。`import confirm` 与 `import replay` 增加 `--yes`。口径对齐 269：`--yes` 跳过确认；TTY 无 `--yes` 走 y/N；非 TTY 无 `--yes` 立即 exit 2，不挂起等输入，也不依赖 `< /dev/null`。confirm 拒绝时清单保持未确认；replay 拒绝时不进入回放服务。传入 `--yes` 后，未确认清单、非法 `--chapters`、失败章等仍按原口径报错。

测试：`tests/cli/test_import_confirm_replay_yes.py`。既有 `tests/cli/test_import_commands.py` 的 confirm/replay 成功与失败路径改为显式 `--yes`。未改结算权威、确认入典路径；未做 277；未改 `import segment` 对「一/二/三」分节标题的限制；未动 task 258；无付费 LLM 调用；包版本仍 `0.5.0`。

验证：`mypy src/` 零错误；`ruff check src/ tests/` 绿；默认收集 3703 passed / 2 skipped / 1 xpassed；`tests/cli` 389 全绿（基线 377 + 本刀 12）。
