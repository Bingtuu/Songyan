"""Enqueue settlement / import extracts as plan_* pending proposals (M2 step 5).

Writes ``approval_status=pending`` with attribute ``source=extract`` only.
Never writes ``approved`` into plan tables. Settlement tables remain the
runtime observation store and stay ``untrusted_until_confirmed``.
"""

from __future__ import annotations

import re
from hashlib import sha1
from typing import TYPE_CHECKING

import structlog

from songyan.db.plan_fact_repo import PlanFactRepository
from songyan.db.settlement_repo import UNTRUSTED_UNTIL_CONFIRMED
from songyan.models.plan_facts import (
    PlanAttribute,
    PlanClaim,
    PlanClue,
    PlanEntity,
    PlanEvent,
    PlanTimeAnchor,
)
from songyan.models.settlement import ExtractedClue, StateSettlement

from ._setting_quality import _normalize_setting_key

if TYPE_CHECKING:
    import aiosqlite

logger = structlog.get_logger(__name__)

_SLUG_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def _slug(raw: str, *, max_len: int = 48) -> str:
    cleaned = _SLUG_RE.sub("-", raw.strip()).strip("-")
    if not cleaned:
        cleaned = "x"
    return cleaned[:max_len]


def _has_non_ascii(raw: str) -> bool:
    return any(ord(c) > 127 for c in raw)


def _attribute_id(
    *,
    project_id: str,
    entity_id: str,
    key: str,
    chapter_number: int,
    value: str | None = None,
    hashed: bool = False,
) -> str:
    base = (
        f"ext-{_slug(project_id, max_len=24)}"
        f"-{_slug(entity_id)}-{_slug(key)}-c{chapter_number}"
    )
    if not hashed:
        return base
    digest = sha1(f"{entity_id}\x00{key}\x00{value or ''}".encode())
    return f"{base}-{digest.hexdigest()[:8]}"


def _setting_entity_id(project_id: str, setting_key: str) -> str:
    return f"ext-set-{_slug(project_id, max_len=24)}-{_slug(setting_key)}"


def _narrative_id(prefix: str, project_id: str, chapter_number: int, key: str) -> str:
    digest = sha1(f"{project_id}\x00{chapter_number}\x00{key}".encode()).hexdigest()[:10]
    return f"ext-{prefix}-{_slug(project_id, max_len=16)}-c{chapter_number}-{digest}"


def _mentioned_in_content(needle: str, content: str | None) -> bool:
    text = needle.strip()
    if not text:
        return False
    if content is None:
        return True
    return text in content


async def enqueue_extract_proposals(
    settlement: StateSettlement,
    *,
    project_id: str,
    chapter_number: int,
    conn: aiosqlite.Connection,
    character_names: dict[str, str] | None = None,
    plan_repo: PlanFactRepository | None = None,
    content: str | None = None,
) -> list[str]:
    """Map settlement observations into pending plan attributes (source=extract).

    Idempotent per (project, entity, key, chapter). Skips rows already
    ``approved`` so confirm is not silently demoted. Settlement DB writes
    elsewhere stay observational (``untrusted_until_confirmed``).
    """
    repo = plan_repo or PlanFactRepository()
    names = dict(character_names or {})
    name_cursor = await conn.execute(
        "SELECT character_id, name FROM characters WHERE project_id = ?",
        (project_id,),
    )
    for character_id, name in await name_cursor.fetchall():
        if name:
            names[str(character_id)] = str(name)
    written: list[str] = []
    seen: dict[str, str] = {}  # attribute_id -> value，本次调用内幂等/碰撞判定

    for update in settlement.character_updates:
        entity_id = update.character_id
        await _ensure_pending_entity(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            entity_type="character",
            aliases=[names[entity_id]] if entity_id in names else [],
        )
        attr_id = await _write_pending_extract_attribute(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            key=update.field,
            value=update.new_value,
            chapter_number=chapter_number,
            seen=seen,
        )
        if attr_id is not None:
            written.append(attr_id)

    for setting in settlement.new_settings:
        raw_key = (setting.setting_key or "").strip()
        key = _normalize_setting_key(raw_key, setting.setting_name or raw_key)
        if key is None:
            continue
        entity_id = _setting_entity_id(project_id, key)
        aliases = [setting.setting_name] if setting.setting_name else [key]
        await _ensure_pending_entity(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            entity_type="setting",
            aliases=aliases,
        )
        attr_id = await _write_pending_extract_attribute(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            key="description",
            value=setting.description,
            chapter_number=chapter_number,
            seen=seen,
        )
        if attr_id is not None:
            written.append(attr_id)

    for num in settlement.numerical_updates:
        entity_id = num.character_id
        await _ensure_pending_entity(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            entity_type="character",
            aliases=[names[entity_id]] if entity_id in names else [],
        )
        attr_id = await _write_pending_extract_attribute(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            key=num.attribute_name,
            value=str(num.closing_value),
            chapter_number=chapter_number,
            seen=seen,
        )
        if attr_id is not None:
            written.append(attr_id)

    name_to_id = {name: entity_id for entity_id, name in names.items() if name}
    for new_character in settlement.new_characters:
        name = (new_character.name or "").strip()
        if not name:
            continue
        mapped_id = name_to_id.get(name)
        if mapped_id is None:
            continue
        entity_id = mapped_id
        await _ensure_pending_entity(
            repo,
            conn=conn,
            project_id=project_id,
            entity_id=entity_id,
            entity_type="character",
            aliases=[name],
        )
        written.append(entity_id)

    written.extend(
        await _enqueue_narrative_proposals(
            settlement,
            repo=repo,
            conn=conn,
            project_id=project_id,
            chapter_number=chapter_number,
            content=content,
        )
    )

    if written:
        logger.info(
            "settlement.extract_proposals_enqueued",
            project_id=project_id,
            chapter_number=chapter_number,
            count=len(written),
            attribute_ids=written,
            trust=UNTRUSTED_UNTIL_CONFIRMED,
        )
    return written


async def _ensure_pending_entity(
    repo: PlanFactRepository,
    *,
    conn: aiosqlite.Connection,
    project_id: str,
    entity_id: str,
    entity_type: str,
    aliases: list[str],
) -> None:
    existing = await repo.read_entity(entity_id)
    if existing is not None:
        return
    await repo.write_entity(
        PlanEntity(
            entity_id=entity_id,
            project_id=project_id,
            entity_type=entity_type,
            aliases=aliases,
            approval_status="pending",
        ),
        conn=conn,
    )


async def _write_pending_extract_attribute(
    repo: PlanFactRepository,
    *,
    conn: aiosqlite.Connection,
    project_id: str,
    entity_id: str,
    key: str,
    value: str,
    chapter_number: int,
    seen: dict[str, str] | None = None,
) -> str | None:
    """写一条 pending extract 提案，返回 attribute_id（被跳过返回 None）。

    碰撞语义（task 270）：attribute_id 确定性生成，三条向量会导致静默覆盖——
    同 (entity, key, chapter) 多次观测、跨族同 key、非 ASCII key slug 塌缩。
    非 ASCII 实体/key 恒走带内容哈希的 ID；ASCII 路径在检测到同调用内
    同 ID 不同 value 时升级为哈希 ID。哈希含 value，因此对同一观测重跑幂等。
    """
    force_hashed = _has_non_ascii(entity_id) or _has_non_ascii(key)
    attribute_id = _attribute_id(
        project_id=project_id,
        entity_id=entity_id,
        key=key,
        chapter_number=chapter_number,
        value=value,
        hashed=force_hashed,
    )
    if seen is not None:
        if attribute_id in seen:
            # 哈希含 value，同 ID 同值 → 幂等跳过；不同值只可能出现在 ASCII
            # base ID 先占的情形，落到下方升级分支。
            if force_hashed or seen[attribute_id] == value:
                return None
        if not force_hashed:
            base_id = _attribute_id(
                project_id=project_id,
                entity_id=entity_id,
                key=key,
                chapter_number=chapter_number,
            )
            if base_id in seen and seen[base_id] != value:
                # 同 (entity, key, chapter) 的不同观测：base ID 已占用，升级哈希。
                attribute_id = _attribute_id(
                    project_id=project_id,
                    entity_id=entity_id,
                    key=key,
                    chapter_number=chapter_number,
                    value=value,
                    hashed=True,
                )
                if attribute_id in seen:
                    return None
                logger.info(
                    "settlement.extract_proposal_disambiguated",
                    attribute_id=attribute_id,
                    base_id=base_id,
                    entity_id=entity_id,
                    key=key,
                    project_id=project_id,
                    chapter_number=chapter_number,
                )
    existing = await repo.read_attribute(attribute_id)
    if existing is not None and existing.approval_status in ("approved", "rejected"):
        # approved：confirm 不可被静默降级；rejected：人 dismissed 的提案不被
        # settlement 复活（task 226 切片 5，owner 拍板）。
        logger.info(
            "settlement.extract_proposal_skip_final",
            attribute_id=attribute_id,
            approval_status=existing.approval_status,
            project_id=project_id,
        )
        return None
    await repo.write_attribute(
        PlanAttribute(
            attribute_id=attribute_id,
            project_id=project_id,
            entity_id=entity_id,
            key=key,
            value=value,
            valid_from_ch=chapter_number,
            valid_to_ch=None,
            source="extract",
            approval_status="pending",
        ),
        conn=conn,
    )
    if seen is not None:
        seen[attribute_id] = value
    return attribute_id


def _clue_candidates(settlement: StateSettlement, content: str | None) -> list[ExtractedClue]:
    clues: list[ExtractedClue] = []
    seen_labels: set[str] = set()

    def _add(label: str, terms: list[str], source_quote: str = "") -> None:
        cleaned = label.strip()
        if not cleaned or cleaned in seen_labels:
            return
        mention_terms = [term.strip() for term in terms if term.strip()]
        if not mention_terms:
            mention_terms = [cleaned]
        evidence = source_quote.strip() or mention_terms[0]
        if content is not None and not (
            _mentioned_in_content(cleaned, content)
            or any(_mentioned_in_content(term, content) for term in mention_terms)
            or _mentioned_in_content(evidence, content)
        ):
            return
        seen_labels.add(cleaned)
        clues.append(
            ExtractedClue(label=cleaned, mention_terms=mention_terms, source_quote=source_quote)
        )

    for clue in settlement.clues:
        _add(clue.label, clue.mention_terms, clue.source_quote)
    for update in settlement.foreshadowing_updates:
        if update.operation == "plant" and update.description.strip():
            _add(update.description, [update.description])
    for hook in settlement.planted_hooks:
        _add(hook, [hook])
    return clues


async def _enqueue_narrative_proposals(
    settlement: StateSettlement,
    *,
    repo: PlanFactRepository,
    conn: aiosqlite.Connection,
    project_id: str,
    chapter_number: int,
    content: str | None,
) -> list[str]:
    written: list[str] = []

    for anchor in settlement.time_anchors:
        date = anchor.date.strip()
        if not date or not _mentioned_in_content(date, content):
            continue
        anchor_id = _narrative_id("ta", project_id, chapter_number, date)
        existing_anchor = await repo.read_time_anchor(anchor_id)
        if existing_anchor is not None and existing_anchor.approval_status in (
            "approved",
            "rejected",
        ):
            continue
        if existing_anchor is None:
            await repo.write_time_anchor(
                PlanTimeAnchor(
                    anchor_id=anchor_id,
                    project_id=project_id,
                    date=date,
                    kind=anchor.kind,
                    approval_status="pending",
                ),
                conn=conn,
            )
        written.append(anchor_id)

    for event in settlement.events:
        summary = event.summary.strip()
        evidence = event.source_quote.strip() or summary
        if not summary:
            continue
        if content is not None and not (
            _mentioned_in_content(summary, content) or _mentioned_in_content(evidence, content)
        ):
            continue
        event_id = _narrative_id("evt", project_id, chapter_number, summary)
        existing_event = await repo.read_event(event_id)
        if existing_event is not None and existing_event.approval_status in (
            "approved",
            "rejected",
        ):
            continue
        if existing_event is None:
            claim_id = _narrative_id("clm", project_id, chapter_number, summary)
            await repo.write_event(
                PlanEvent(
                    event_id=event_id,
                    project_id=project_id,
                    ch=chapter_number,
                    participants=list(event.participants),
                    claims=[PlanClaim(claim_id=claim_id, text=summary)],
                    approval_status="pending",
                ),
                conn=conn,
            )
        written.append(event_id)

    for clue in _clue_candidates(settlement, content):
        clue_id = _narrative_id("clue", project_id, chapter_number, clue.label)
        existing_clue = await repo.read_clue(clue_id)
        if existing_clue is not None and existing_clue.approval_status in (
            "approved",
            "rejected",
        ):
            continue
        if existing_clue is None:
            await repo.write_clue(
                PlanClue(
                    clue_id=clue_id,
                    project_id=project_id,
                    planted_ch=chapter_number,
                    label=clue.label,
                    mention_terms=clue.mention_terms,
                    approval_status="pending",
                ),
                conn=conn,
            )
        written.append(clue_id)

    return written
