"""M4 步 2/3: chapter accept / continue CLI（tech-m4 §5 步 2/3 / B2/B11）。

accept exit 码表（B11）：0 = 已确认；1 = 缺库 / 缺项目 / 参数非法（含文件错误）；
2 = 无可确认稿 / 重复 accept（幂等提示）。

continue exit 码表（B11）：0 = 生成待确认 / 停闸 / 全部完成；1 = 缺库 / 缺项目 /
参数非法 / LLM 失败与 settlement 阶段 LLM 失败（写 pause_reason 后）；
2 = B1 两前置 / --require-plan 拒绝；3 = 预算耗尽（已写保留）。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import click

from songyan.db.connection import get_db_path
from songyan.db.repository import ProjectRepository
from songyan.services.chapter_accept import (
    AlreadyAcceptedError,
    ChapterFileError,
    NothingToAcceptError,
    accept_chapter,
)
from songyan.services.chapter_continue import (
    ContinueBudgetExceeded,
    ContinueGateError,
    ContinueLLMError,
    ContinueSettlementError,
    continue_chapters,
)


class ChapterBusinessReject(click.ClickException):
    """Business reject — process exit 2（tech-m4 B11）。"""

    exit_code = 2


class ChapterBudgetRejected(click.ClickException):
    """预算耗尽 — process exit 3（已写保留，沿用 variant 语义）。"""

    exit_code = 3


async def _accept_chapter(
    project_id: str,
    chapter: int,
    from_file: Path | None,
) -> dict[str, Any]:
    db_path = get_db_path()
    if not db_path.is_file():
        raise click.ClickException(f"找不到数据库文件: {db_path}")
    project = await ProjectRepository().get(project_id)
    if project is None:
        raise click.ClickException(f"项目不存在: {project_id}")
    try:
        outcome = await accept_chapter(project_id, chapter, from_file=from_file)
    except (NothingToAcceptError, AlreadyAcceptedError) as exc:
        raise ChapterBusinessReject(str(exc)) from exc
    except ChapterFileError as exc:
        raise click.ClickException(str(exc)) from exc
    return {
        "chapter": outcome.chapter_number,
        "accepted_version_id": outcome.accepted_version_id,
        "source_version_id": outcome.source_version_id,
        "edited_version_id": outcome.edited_version_id,
        "word_count": outcome.word_count,
        "edit_ratio": outcome.edit_ratio,
    }


@click.group(name="chapter")
def chapter_group() -> None:
    """章级人确认写径。子命令随 tech-m4 小步落地，无空桩。"""


@chapter_group.command(name="accept")
@click.option("--project-id", required=True, help="项目 ID")
@click.option("--chapter", required=True, type=int, help="章号")
@click.option(
    "--from-file",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="外置编辑稿路径；传入则以该稿为 accepted 副本来源（先物化 edited 行）",
)
@click.option(
    "--no-edit-warn",
    is_flag=True,
    help="关闭「几乎未改动」人改率提醒",
)
@click.option("--json", "as_json", is_flag=True, help="JSON 输出")
def chapter_accept_cmd(
    project_id: str,
    chapter: int,
    from_file: Path | None,
    no_edit_warn: bool,
    as_json: bool,
) -> None:
    """确认一章工作稿为 accepted（picked / 人改稿 → accepted）；不写结算库。"""
    if chapter < 1:
        raise click.ClickException("chapter 必须 >= 1")
    payload = asyncio.run(_accept_chapter(project_id, chapter, from_file))
    # task 253 / S5：人改率警告——task 260 收窄为仅纯复制（edit_ratio == 0.0）
    # 触发：非零改动（含一两行润色）视为真实参与不警告（dogfood Run B 实证
    # 0.83% 触发 → 警告疲劳）。edit_ratio 数值照常落列并进 signals。
    # task 256：--no-edit-warn 可关（PRD :473）。
    if not no_edit_warn and float(payload.get("edit_ratio") or 0.0) == 0.0:
        click.echo(
            f"人改率 {float(payload['edit_ratio']):.1%}：本章几乎未改动工作稿即确认"
            f"——所有权提醒（S5），不影响确认",
            err=True,
        )
    if as_json:
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    click.echo(
        f"已确认 chapter={payload['chapter']} "
        f"accepted_version_id={payload['accepted_version_id']} "
        f"word_count={payload['word_count']}"
    )


async def _continue_chapters(
    project_id: str,
    count: int,
    variants: int | None,
    require_plan: bool,
    chapter: int | None,
) -> dict[str, Any] | None:
    db_path = get_db_path()
    if not db_path.is_file():
        raise click.ClickException(f"找不到数据库文件: {db_path}")
    project = await ProjectRepository().get(project_id)
    if project is None:
        raise click.ClickException(f"项目不存在: {project_id}")
    try:
        outcome = await continue_chapters(
            project_id,
            count=count,
            variants=variants,
            require_plan=require_plan,
            chapter=chapter,
            notice=lambda m: click.echo(m, err=True),
        )
    except ContinueGateError as exc:
        raise ChapterBusinessReject(str(exc)) from exc
    except (ContinueSettlementError, ContinueLLMError) as exc:
        raise click.ClickException(str(exc)) from exc
    except ContinueBudgetExceeded as exc:
        raise ChapterBudgetRejected(str(exc)) from exc
    if outcome is None:
        return None
    return {
        "chapter": outcome.chapter_number,
        "version_id": outcome.version_id,
        "word_count": outcome.word_count,
        "cost_cny": outcome.cost_cny,
        "next_hint": outcome.next_hint,
        "orientation_notice": outcome.orientation_notice,
    }


@chapter_group.command(name="continue")
@click.option("--project-id", required=True, help="项目 ID")
@click.option("--count", default=1, type=int, help="批命令次数 1..3（逐章停下等确认，不跳过确认）")
@click.option("--variants", type=int, default=None, help="转调抽卡生成 N 个草稿槽（不自动选用）")
@click.option("--require-plan", is_flag=True, help="本章计划缺失时拒绝执行（默认仅警告）")
@click.option(
    "--chapter",
    type=int,
    default=None,
    help="显式目标章（开新章）：不在章节列表则直接开章；"
    "前面有未写的章或本章已确认则拒绝（exit 2）；省略 = 自动选下一章",
)
@click.option("--json", "as_json", is_flag=True, help="JSON 输出")
def chapter_continue_cmd(
    project_id: str,
    count: int,
    variants: int | None,
    require_plan: bool,
    chapter: int | None,
    as_json: bool,
) -> None:
    """推进下一章（或 --chapter 显式开新章）。

    准备 → 组装 → 生成草稿或抽卡；每章生成后停下等确认。
    """
    if count < 1 or count > 3:
        raise click.ClickException(f"--count 必须在 1..3 之间（收到 {count}）")
    if variants is not None and variants < 1:
        raise click.ClickException(f"--variants 必须 >= 1（收到 {variants}）")
    payload = asyncio.run(
        _continue_chapters(project_id, count, variants, require_plan, chapter)
    )
    if payload is None:
        # 区分「空项目（章宇宙为空）」与「全部 accepted」——前者并非已确认完成
        # （task 244 / 冒烟发现 2）。
        from songyan.services.chapter_progress import load_chapter_progress

        progress = asyncio.run(load_chapter_progress(project_id))
        if not progress.chapters:
            click.echo(
                "项目尚无章节工作稿；开书走 chapter continue --chapter 1"
            )
        else:
            click.echo("全部章已 accepted")
        return
    if as_json:
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    progress_note = f"（--count {count} 逐章停闸：1/{count}）" if count > 1 else ""
    if payload["version_id"] is not None:
        click.echo(
            f"已生成 章 {payload['chapter']} 草稿 version_id={payload['version_id']} "
            f"word_count={payload['word_count']} cost=¥{payload['cost_cny']:.4f}{progress_note}"
        )
    else:
        click.echo(f"已生成 章 {payload['chapter']} 抽卡槽（见 variant list）{progress_note}")
    click.echo(payload["next_hint"])
    if payload.get("orientation_notice"):
        click.echo(
            "提醒：本章缺少故事定向（故事线/角色/设定/事实圣经均空），"
            "生成内容可能偏离你的设想——用 storyline edit 或 canon edit 补方向。"
        )


async def _chapter_status_payload(
    project_id: str, chapter: int
) -> dict[str, Any] | None:
    """None = 章不在章宇宙（调用方按 exit 2 处理）。"""
    db_path = get_db_path()
    if not db_path.is_file():
        raise click.ClickException(f"找不到数据库文件: {db_path}")
    project = await ProjectRepository().get(project_id)
    if project is None:
        raise click.ClickException(f"项目不存在: {project_id}")
    from songyan.services.chapter_status import load_chapter_status

    report = await load_chapter_status(project_id, chapter)
    if report is None:
        return None
    return report.model_dump(mode="json")


@chapter_group.command(name="status")
@click.option("--project-id", required=True, help="项目 ID")
@click.option("--chapter", required=True, type=int, help="章号")
@click.option("--json", "as_json", is_flag=True, help="JSON 输出")
def chapter_status_cmd(project_id: str, chapter: int, as_json: bool) -> None:
    """只读章进度面：章态 / 工作稿 / 抽卡槽 / 费用 / 共审计数。

    不承载 ContextEmergency（项目级 status 才有）；零写库。
    """
    if chapter < 1:
        raise click.ClickException("chapter 必须 >= 1")
    payload = asyncio.run(_chapter_status_payload(project_id, chapter))
    if payload is None:
        raise ChapterBusinessReject(
            f"该章还没有章节工作记录：第 {chapter} 章"
            f"（开新章走 chapter continue --chapter {chapter}）"
        )
    if as_json:
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    counts = payload["review_findings"]
    click.echo(f"章 {payload['chapter']}  状态={payload['state']}")
    click.echo(
        f"工作稿 当前={payload['current_version_id'] or '-'} "
        f"已确认={payload['accepted_version_id'] or '-'} "
        f"相对事实已过期={'是' if payload['content_stale'] else '否'}"
    )
    variants = payload["variants"]
    if variants:
        click.echo("variants:")
        for row in variants:
            marks = ""
            if row["quality_flag"]:
                marks += f" [判失败={row['quality_flag']}]"
            if int(row["stale_vs_canon"] or 0) == 1:
                marks += " [相对事实已过期]"
            if int(row["stale_vs_storyline"] or 0) == 1:
                marks += " [相对故事线已演进]"
            click.echo(
                f"- 槽{row['slot_index']} 状态={row['status']}"
                f" 费用=¥{row['cost_cny_estimate']:.4f}{marks}"
            )
    else:
        click.echo("抽卡槽：（无）")
    click.echo(
        f"费用 抽卡槽合计=¥{payload['slot_cost_sum']:.4f} "
        f"模型调用=¥{payload['llm_cost_sum']:.4f}"
    )
    click.echo(
        f"共审 硬伤={counts.get('hard', 0)} "
        f"警告={counts.get('warning', 0)} 提示={counts.get('info', 0)}"
    )


def register_chapter_commands(cli: click.Group) -> None:
    """Mount the ``chapter`` group (only implemented subcommands)."""
    cli.add_command(chapter_group)
