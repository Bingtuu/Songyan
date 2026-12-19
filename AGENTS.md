# AGENTS.md

给在本仓库里改代码或改文档的人或代理。先读本文件，再读当前任务。不要把 `docs/archive/` 收进默认上下文。

## 现在是什么

Songyan（松烟）是 **人主导的连载写作助手**，接在现有的事实 / 故事线工作台上。人决定事实、数据、人物、时间、道具、伏笔、故事线和终稿。系统记录、检索、发现冲突、审计变更、报告一致性。

两条日常路径：

1. **先稿后典：** 草稿 → 结算事实 / 数据 → 人改编 → 审读 / 检查。
2. **工作台先行：** 人编辑事实与故事线，系统提供一致性支持。

当前可运行的包是 **v0.5**（`pyproject.toml` 的 `0.5.0`）。「V1.0」是产品代际名，不是版本号。不要打 `v1.0` 标签，不要为了文档改版本号。

都市灵异是 Phase C 的试点和 M0 夹具（《末班铜牌》），不是以后唯一题材。不要为此加题材检查器。

## 现在不是什么

- 不是无人值守写完一本小说，也不是自动改写终稿。`songyan run --chapters 1-N --auto-confirm` 是引擎 / 冒烟 / 长窗实验。
- 不是纯设定台账。写作辅助留在产品里。
- 不会静默改 Canon。抽取、结算摘要、审读建议默认是提案。确认入典才是作者写入路径。
- 章内 Variant 不是 Git 分支。默认 N=2。Git 式整树 `branch` 不在这一代。
- 不拥有文学质量。Ch1–10（`47954cb`，`run-33841231`）只证明管线能跑完。见 [docs/STATUS.md](docs/STATUS.md)。
- README 里没有的命令，就还没有。PRD 里标了 **`[proposed]`** 的命令不要写成已经支持。

## 文档权威

1. [docs/prd-v1.md](docs/prd-v1.md) — 产品。工作流 W0–W6、路径 P-draft / P-bench、里程碑 M0–M4 只在这里展开。Owner 已接受。
2. [docs/tech-m0.md](docs/tech-m0.md) — 只规划 M0。步 1–4 已进 `main`；§6–7 代码验收 **PASS**（`80f4107`）。
3. [docs/tech-m1.md](docs/tech-m1.md) — 只规划 M1（人确认入典 + 规则 `check`）。**已接受（Mew 拍板，2026-11-03 Asia/Shanghai）。** 步 1–5 已进 `main`；§6–7 代码验收 **PASS**（`69d7ece`）。不得越出 PRD 的 M1。
4. [docs/tech-m2.md](docs/tech-m2.md) — 只规划 M2（硬事实标脏、承诺债务、抽取提案）。**已接受**（2026-11-04 Asia/Shanghai；owner widget t93s804；B1–B6 原样）。步 1–6 已进 `main`；§6–7 代码验收 **PASS**（证据 tip `f1c3093`）。不得越出 PRD 的 M2。
5. [docs/tech-m3.md](docs/tech-m3.md) — 只规划 M3（章内 Variant / 抽卡）。**已接受**（2026-11-06 Asia/Shanghai；owner widget t104s937；B1–B7 原样）。步 1–6 已进 `main`；§6–7 代码验收 **PASS**（`594144b`）。不得越出 PRD 的 M3。
6. [docs/tech-m4.md](docs/tech-m4.md) — 只规划 M4（`chapter continue` / `chapter accept` / `review` / `status`）。**已接受**（2026-11-08 Asia/Shanghai；owner 拍板「接受 tech-m4，按 B1–B12 开 M4 编码」；B1–B12 原样）。步 1–5 已进 `main`（task 238–242）；§6–7 代码验收 **PASS**（`e5a33bd`，task 243）。不得越出 PRD 的 M4。
7. [docs/tech-m4-followup.md](docs/tech-m4-followup.md) — tech-m4 §9 后续三项（`chapter status` / 导入后再续写验收 / `review --deep`）。**已接受**（2026-11-12「开工」；B1–B8 原样）；task 248–250 全量闭环。
8. [docs/tech-m4-followup-s5.md](docs/tech-m4-followup-s5.md) — S5 产品向（`stale_vs_storyline` / 人改率警告）。**已接受**（2026-11-13「按照目前方案开工」；B1–B8 原样）；task 252/253 闭环（M3/F1 小修订随 255 迭代）。
9. [docs/tech-roadmap-post-m4.md](docs/tech-roadmap-post-m4.md) + [docs/tech-post-m4.md](docs/tech-post-m4.md) — M4/§9 清零后的路线与技术方案。**已接受**（2026-11-13）；方向 A（storyline CLI，task 255）/ C（质量小项，256）/ B（S 信号，257）已闭环；D dogfood（258）已执行，洞察批次（259–262）闭环。
10. [docs/adr/0001-plan-first-facts.md](docs/adr/0001-plan-first-facts.md) — 事实写入方向。
11. [docs/STATUS.md](docs/STATUS.md) — 工程事实（版本、闸门、已知限制）。
12. [docs/HANDOFF-mew.md](docs/HANDOFF-mew.md) — 当天的下一步。
13. [tasks/](tasks/README.md) — 队列从 `tasks/200-` 起。没有任务文件就不要口头开工。

冲突时，上面的条目压过下面的。产品边界以 PRD 为准；M0 的实现细节以 `tech-m0.md` 为准；M1 的实现细节以**已接受的** `tech-m1.md` 为准；M2 的实现细节以**已接受的** `tech-m2.md` 为准；M3 的实现细节以**已接受的** `tech-m3.md` 为准；M4 的实现细节以**已接受的** `tech-m4.md` 为准（B1–B12 有约束力）；各里程碑不得越出 PRD 对应边界；post-M4 三项按各自已接受方案执行，不越其 B 决策。不要用归档路线图或 [docs/prd-v1-writing-assist.md](docs/prd-v1-writing-assist.md) 的指针页推翻 PRD。

**里程碑闸门（M0–M4 全量 PASS，2026-11-09；§9 清零，2026-11-13）：** tech-m4 已接受（2026-11-08；B1–B12 原样）；M4 步 1–5 已落地（task 238–242），§6–7 代码验收 **PASS** @ `e5a33bd`（task 243）。**PRD 内里程碑已全部闭环，不再扩 M0–M4 编码范围。** tech-m4 §9 四项全部交付：真实模型冒烟与导入后再续写验收（task 249，¥0.4995）、`chapter status`（248）、`review --deep`（250）、S5 产品向（252/253）。post-M4 方向 A/C/B 已闭环（255–257），D dogfood（258）洞察批次闭环（259–262）；263 开章语义转正、264 术语治理（docs/glossary.md）、265 context 断链修复（writer 卡 1.1.2 定向注入 + 空定向提醒 + storyline 同步 project + 抽卡字数门 + `--title` 回显）均 DONE；**266–269 批次 DONE（2026-11-15，都市灵异清模板与 pending/伏笔过目）**：266 角色/设定编辑 CLI（character|setting list/edit/remove，软删+审计，主角禁 remove）、267 未出场无 states 模板反派只给符号档案不占硬顶、268 `create-project --no-seed` + `urban_horror` 薄模板、269 pending 分组过滤 + urban 伏笔 horizon=8 + 承诺归档/人确认到期日口径。没有任务文件不要口头开工。开 PR 后 Mew COMMENT 再合并。

## 默认不要读

- `docs/archive/` 全部。说明在 [docs/archive/README.md](docs/archive/README.md)。其中有 2026-10-26 的 AGENTS、STATUS、PRD 副本。
- `docs/archive/architecture/` 里的 Task 001–019。那不是活队列。
- `docs/archive/roadmap/` 下的 V13 / V14 / V15。
- `docs/archive/ROADMAP-plan-first.md` 全文。短指针写明 **CLOSED**。
- `docs/archive/experiments/**` 里的章节正文。

地图：[docs/INDEX.md](docs/INDEX.md)。安装与短窗口仍走 [docs/quickstart.md](docs/quickstart.md)。

## 不要沿这些方向加功能

- 不要把 extract-then-patch，或 SettlementExtractor 的自动写入，做成助手主路径。
- 不要为了追召回去加题材专用检查器。窄检查保持薄封装。
- 不要把质量门通过写成「可发表」或「书写得好」。
- tech-m2 **已接受且 §6–7 PASS**：不再扩 M2 编码范围。tech-m3 **已接受且 §6–7 PASS @ `594144b`**：步 1–6 已落地，不再扩 M3 编码范围。tech-m4 **已接受且 §6–7 PASS @ `e5a33bd`（task 243）**：步 1–5 已落地，不再扩 M4 编码范围，不越 B 决策；`chapter status` 与 review 深审已由 followup 交付，自动选优仍不做。M1 约束仍有效（五表 `rejected`；无持久第四态 `accepted`）。
- 不要提交 `.env`、密钥、书稿、本地数据库、未脱敏日志。

## 运行时不变量

- **SQLite 是唯一长期事实源。**
- **章节版本只追加。**
- **提示词**在 `src/songyan/prompts/cards/`。
- 已批准的计划卡才进入当前章的事实圣经。`pending` 行不能被下一章当成已成立事实。
- 故事线（大纲 / 弧 / 线索）不是 Canon 的别名。

## 怎么干活

1. 读本文件。要改产品行为时，先确认 owner 已经书面接受第「文档权威」节里的开工门。
2. 切片要小。一次只做下一刀里的一件事。M0 的步序在技术方案里。
3. 行为变了就同步 [docs/STATUS.md](docs/STATUS.md) 和 [docs/HANDOFF-mew.md](docs/HANDOFF-mew.md)。进度不要写进 README。
4. 测试怎么放、哪些必须绿，见 [tests/README.md](tests/README.md)。新测试禁止 `test_task###_*.py`、`test_<数字>_*.py`、`test_v<数字>_*.py`。
5. 提交前跑 `ruff check src/ tests/`，以及与改动对应的 pytest。命令见 [CONTRIBUTING.md](CONTRIBUTING.md)。`tests/cli` 不在默认收集里，改了 CLI 就要单独跑。

## 简报

给 owner 审这代产品的简报只用简体中文，写在 PR 说明、`docs/STATUS.md`、`docs/HANDOFF-mew.md`。命令、路径、表名、测试名保持仓库里的英文标识。不要另造评审流程、频道或第二套任务队列。

## 命令表面

现网能用的包括 `doctor`、`create-project`、`run`、`report`、`export`、`import`、`backup`、`bundle-run`，以及 M0 的 `canon show` 与 `today`，以及 M1 的 `canon edit` / `confirm` / `dismiss`（及非持久 `accept`；entity/attribute）与规则 `check`，以及 M2 的 `today` 承诺计数、`canon show --kind promise`、`canon confirm promise`、`canon confirm` `--hard` / `--mark-stale`、`chapter_heads.content_stale`、`check` 报告 stale 范围、抽取 / import → `plan_*` pending（`source=extract`；confirm 前不进 canon）。M3 步 1 起注册 `variant list`；步 2 起注册 `variant generate`；步 3 起注册 `variant diff` 并增强 `list`；步 4 起注册 `variant pick` / `abandon`；步 5 起 list/diff/pick/generate 前懒标 `stale_vs_canon`，list 暴露 per-slot `cost_cny_estimate`；步 6 起 `today` 的 `next` 文案提示抽卡。M4 步 1 起注册 `status`（章进度六态 + ContextEmergency 露出）；步 2 起注册 `chapter accept`；步 3 起注册 `chapter continue`（W2 短环）；步 4 起注册 `review`（只读共审）；步 5 起 `today` 的 `next` 文案提示 continue 短环。post-M4：`chapter status`（248，只读章进度面，不承载 ContextEmergency）；`review --deep [--yes] [--budget-cny]`（250，显式 LLM 深审，成本前置交互门，非 TTY 须 --yes）；`storyline show | edit outline|arc|thread | remove arc|thread`（255，故事线人编辑写径，直写+审计+软删，edit = upsert/复活，省略 --arc-index 自动分配）；`chapter accept --no-edit-warn`（256，S5 提醒可关，PRD :473；260 收窄为仅纯复制触发）；`project list`（256）；`signals`（257，S1/S3/S4/S5/S7 聚合，S2 gap 明示）；`canon pending` 与 `canon confirm batch [--yes]`（259，pending 列出 + 批量人确认，交互 y/N / 非 TTY 须 --yes）；`create-project --title`（261）；`chapter continue --chapter N`（263 开章语义：不在章宇宙内联铺 empty head，跳跃/已 accepted 拒绝 exit 2；空项目 --chapter 1 = 最原生开书路径）；262 起 `signals` 增 S2 周期口径与 S7 预算线（默认 ¥0.5/章，S1–S7 全可算）；264 全面统一用户面术语（docs/glossary.md，无新命令）；265 起 writer 默认卡 1.1.2 定向注入（story_brief / 角色名册 / 世界观设定三版面），`chapter continue` 四路定向全空时输出 `orientation_notice` 提醒（--json 同名字段），`storyline edit outline --core-hook/--protagonist-background` 同步 projects，`variant generate` 低于字数门打 `quality_flag=short`（list 露出、pick 拒选）；266 起注册 `character list|edit|remove` 与 `setting list|edit|remove`（软删 archived / lifecycle=archived + 审计 `profile_edit_history` 同事务；软删行从默认 list 与组装/名册/初始化出口消失，`--include-archived` 可见；主角禁 remove；edit 命中软删行=复活，与 storyline 同口径）；268 起 `create-project --no-seed`（跳过模板种子，只建主角档案）+ 薄模板 `urban_horror`（都市灵异，无 seed.json）；275 起非 TTY 的 `create-project --no-seed` 不再逼问 10 字段，已传 `--title` 不再追问，`--yes` 可跳过问卷走默认设定；276 起 `import confirm` / `import replay` 支持 `--yes`（非 TTY 无 `--yes` exit 2，TTY 无 `--yes` 走 y/N）；269 起 `canon pending` 支持 `--chapter/--source/--kind` 过滤（未过滤文本按章分节），`canon confirm batch` 同族过滤，新 `canon dismiss batch`（非 TTY 无 --yes exit 2，空集 exit 0 明示），新 `canon confirm promise-due`（人显式确认到期日）与 `canon dismiss promise`（归档放弃的承诺，幂等）；urban `foreshadowing_horizon_floor=8`；未确认到期日的 expected_resolve_chapter 只是建议：不翻 due/overdue、不加「2 章内 +2 紧迫」。Git 式整树 `branch` 不做。完整列表以 PRD 第 9 节为准。
