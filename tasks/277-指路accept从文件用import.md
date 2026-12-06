# 277 · 指路 accept --from-file 改走 import

| 项 | 内容 |
|---|---|
| 状态 | TODO |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 2；`chapter accept --from-file` |
| 预估 | 一个切片 |

## 目标

让 `chapter accept --from-file` 在不适用外部书稿时，把用户指到 `import`。三条 CLI 摩擦里本任务最后做。

潮信第 1 章 dogfood 记录：`chapter accept --from-file` 要求先有工作稿，外部稿唯一写径是 import；exit 2 提示未指路 import。来源只引用上述实验记录，不另造发现。

## 步骤

- [ ] 在该 exit 2 错误提示中明确指向 `import` 作为外部书稿路径。
- [ ] 补一条覆盖该提示的回归测试；不把 `accept --from-file` 改成第二条外部稿写径。

## 验收标准

- [ ] 在「需先有工作稿 / 外部稿应走 import」这类失败上，exit 2 文案指向 `import`。
- [ ] 不改变 settlement 权威（`untrusted_until_confirmed`），不把 accept 扩成外部稿导入通道。
- [ ] 不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [ ] 不把 275 / 276 或「一/二/三」分节标题限制并进本刀。

## 完成总结（DONE 时填写）

（待填写）
