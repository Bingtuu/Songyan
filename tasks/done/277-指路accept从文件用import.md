# 277 · 指路 accept --from-file 改走 import

| 项 | 内容 |
|---|---|
| 状态 | DONE |
| 关联 | [docs/experiments/2026-11-28-chaoxin-ch1-import.md](../../docs/experiments/2026-11-28-chaoxin-ch1-import.md) 过程摩擦 2；`chapter accept --from-file` |
| 预估 | 一个切片 |

## 目标

让 `chapter accept --from-file` 在不适用外部书稿时，把用户指到 `import`。三条 CLI 摩擦里本任务最后做。

潮信第 1 章 dogfood 记录：`chapter accept --from-file` 要求先有工作稿，外部稿唯一写径是 import；exit 2 提示未指路 import。来源只引用上述实验记录，不另造发现。

## 步骤

- [x] 在该 exit 2 错误提示中明确指向 `import` 作为外部书稿路径。
- [x] 补一条覆盖该提示的回归测试；不把 `accept --from-file` 改成第二条外部稿写径。

## 验收标准

- [x] 在「需先有工作稿 / 外部稿应走 import」这类失败上，exit 2 文案指向 `import`。
- [x] 不改变 settlement 权威（`untrusted_until_confirmed`），不把 accept 扩成外部稿导入通道。
- [x] 不升包版本，保持 `0.5.0`；不声明 V1.0 完成。
- [x] 不把 275 / 276 或「一/二/三」分节标题限制并进本刀。

## 完成总结（DONE 时填写）

2026-12-19 本切片完成，待 PR 合入。`chapter accept --from-file` 在无工作稿（无章节工作记录，或当前工作稿指针为空）时仍 exit 2，文案补上「`--from-file` 只确认已有工作稿的外置编辑稿；外部书稿请走 import」。accept 仍不接收外部书稿为新章；`--from-file` 仍只物化已有工作稿上的 edited 行。

测试：`tests/cli/test_chapter_accept.py::test_from_file_without_working_draft_points_to_import`（exit 2、文案含 `import` 与「工作稿」、零写入）。未改结算权威、确认入典路径；未做 275 / 276；未改 `import segment` 对「一/二/三」分节标题的限制；未动 task 258；无付费 LLM 调用；包版本仍 `0.5.0`。

验证：`mypy src/` 零错误；`ruff check src/ tests/` 绿；默认收集 3703 passed / 2 skipped / 1 xpassed；`tests/cli` 390 全绿（基线 389 + 本刀 1）。
