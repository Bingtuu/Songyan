# Dogfood 记录：《潮信》第 1 章导入 + 只读审计（2026-11-28）

- 状态：记录（无编码改动）；owner 供稿第 1 章正文，助手在 scratch 库执行先稿后典全链路
- 工件：`.tmp/dogfood-271-ch1/`（不入库）：项目 `c4ab11ec79c642c4b5f5573293da762d`，scratch 库 + 正文 + 各步输出
- 费用：replay 结算回放 ¥0.0332（1 章）；review/check 零 LLM

## 路径与结果

`import ingest → segment → confirm → replay` 全通：第 1 章（3675 字，scifi/literary）自动 accepted；结算产出 5 实体 + 8 属性 pending（ID 干净、描述准确，270 碰撞修复在真实文本上表现正常）。`review` 0 硬伤 / 0 警告、零写库；`check` 通过、无 content_stale。

## 发现（候选任务，未立项）

1. **专名启发式噪音淹没信号**：review 报 116 个「未登记专名」，多为「一下/一个/不是/六小时十」类碎片；真专名（乔迟/望舒站/司辰/渊穹/汇昌/老白/蜃港市）埋在噪音里。info 级不阻塞，但信噪比接近不可用。候选修向：最短长度/词频/停用词过滤。
2. **结算抽取漏关键角色与伏笔**：乔迟（两节视角男主）、老白（整节对手戏）、司辰（整节对话 AI）均未抽为实体；events/clues/time_anchors 提案全 0——「四句旋律」（全书核心钩子）、温热尸体、梦游人群、潮汐节律异常、种子舱升温均无提案。人主导流程下不算错，但续写圣经会缺项，需人 `canon edit` 补。候选修向：抽取提示词对非主角 POV 角色与 recurring 意象的召回。

## 过程摩擦（4 处，CLI 体验）

1. `create-project --no-seed` 无模板时非 TTY 也强制逐字段交互 10 问；`--title` 已传仍问标题；无跳过旗标。
2. `chapter accept --from-file` 要求先有工作稿，外部稿唯一写径是 import；exit 2 提示未指路 import。
3. `import segment` 只认「第N章」标题；「一/二/三」分节直接失败（报错文案清楚，可接受）。
4. `import confirm`/`replay` 无 `--yes`，与 269「非 TTY 无 --yes exit 2」同族口径不一致（现靠 `< /dev/null` 过）。
