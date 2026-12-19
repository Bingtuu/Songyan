# 276 · 补 import 确认回放 --yes 旗标

| 项 | 内容 |
|---|---|
| 状态 | TODO |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 4；task 269「非 TTY 无 --yes exit 2」口径 |
| 预估 | 一个切片 |

## 目标

给 `import confirm` / `import replay` 补上 `--yes`，与 task 269 的非 TTY `--yes` exit 2 约定对齐。本任务排在 275 之后、277 之前。

潮信第 1 章 dogfood 记录：`import confirm` / `replay` 无 `--yes`，与 269「非 TTY 无 --yes exit 2」同族口径不一致（现靠 `< /dev/null` 过）。来源只引用上述实验记录，不另造发现。

推迟、本任务不立项：`import segment` 只认「第N章」标题，「一/二/三」分节直接失败；实验记录写明报错文案清楚、可接受，本轮不单开编码任务。

## 步骤

- [ ] 为 `import confirm` 与 `import replay` 增加 `--yes`。
- [ ] 非 TTY 且未传 `--yes` 时 exit 2，与 task 269 同族口径一致；补回归测试。

## 验收标准

- [ ] 非 TTY 无 `--yes`：`import confirm` / `import replay` exit 2，不再依赖 `< /dev/null` 过关。
- [ ] 传入 `--yes` 时可在非 TTY 下完成确认 / 回放（其余失败原因仍按原口径报错）。
- [ ] 不改结算权威（`untrusted_until_confirmed`）；不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [ ] 不把「一/二/三」分节标题限制或 275 / 277 并进本刀。

## 完成总结（DONE 时填写）

（待填写）
