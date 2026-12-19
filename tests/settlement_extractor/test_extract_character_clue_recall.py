"""Extract recall for named characters and recorded clues.

Locks the chaoxin chapter-1 dogfood gap: non-profile POV / dialogue
characters must become pending entity proposals, and events / clues /
time_anchors must not stay empty when the recorded imagery is present.
Proposals stay pending; canon lists stay empty until a human confirms.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from songyan.agents.settlement_extractor import apply_settlement, extract_settlement
from songyan.config import settings
from songyan.db.connection import get_db
from songyan.db.migrations import init_schema
from songyan.db.plan_fact_repo import PlanFactRepository
from songyan.db.repository import (
    ChapterVersionRepository,
    CharacterRepository,
    ProjectRepository,
)
from songyan.db.settlement_repo import UNTRUSTED_UNTIL_CONFIRMED
from songyan.models import (
    ChapterVersion,
    Character,
    NewCharacter,
    ProjectSetting,
    StateSettlement,
)
from songyan.prompts import get_prompt_loader, reset_prompt_loader

_PROJECT_ID = "p-extract-recall"
_PROTAGONIST_ID = "char-linzhou"
_CHAPTER = 1

# Equivalent fixture: recorded names and imagery from the chaoxin ch1
# dogfood note, not the private manuscript.
_FIXTURE_CONTENT = (
    "凌晨两点，乔迟在观测舱听见四句旋律。"
    "老白把温热尸体拖进走廊，梦游人群跟着潮汐节律异常的节拍移动。"
    "司辰在通讯里说种子舱升温。"
)

_RECORDED_CHARACTERS = ("乔迟", "老白", "司辰")
_RECORDED_IMAGERY = ("四句旋律", "温热尸体", "梦游人群", "潮汐节律异常", "种子舱升温")


def _settlement_prompt() -> str:
    reset_prompt_loader()
    loader = get_prompt_loader()
    card = loader.load_card("settlement_extractor")
    rendered = loader.render_card(
        card,
        {
            "content": _FIXTURE_CONTENT,
            "version_id": "v-recall-1",
            "character_profiles": "- char-linzhou（林舟，protagonist）",
            "current_character_states": "（无）",
            "current_settings": "（无）",
            "current_foreshadowings": "（无）",
            "genre_rules": "（无）",
        },
    )
    return rendered.full_prompt


def _mocked_llm_payload() -> str:
    return json.dumps(
        {
            "character_updates": [],
            "new_characters": [
                {
                    "name": "乔迟",
                    "role_type": "supporting",
                    "source_quote": "乔迟在观测舱听见四句旋律",
                    "background": "本章视角人物",
                },
                {
                    "name": "老白",
                    "role_type": "supporting",
                    "source_quote": "老白把温热尸体拖进走廊",
                    "background": "对手戏角色",
                },
                {
                    "name": "司辰",
                    "role_type": "supporting",
                    "source_quote": "司辰在通讯里说种子舱升温",
                    "background": "具名对话对象",
                },
            ],
            "new_settings": [],
            "recycled_settings": [],
            "foreshadowing_updates": [
                {
                    "operation": "plant",
                    "description": "四句旋律作为全书核心钩子再次出现",
                    "expected_resolve_chapter": 8,
                    "source_version_id": "v-recall-1",
                }
            ],
            "numerical_updates": [],
            "planted_hooks": ["四句旋律"],
            "resolved_hooks": [],
            "events": [
                {
                    "summary": "发现温热尸体",
                    "source_quote": "老白把温热尸体拖进走廊",
                    "participants": ["老白"],
                },
                {
                    "summary": "梦游人群随潮汐节律异常移动",
                    "source_quote": "梦游人群跟着潮汐节律异常的节拍移动",
                    "participants": ["乔迟"],
                },
                {
                    "summary": "种子舱升温",
                    "source_quote": "司辰在通讯里说种子舱升温",
                    "participants": ["司辰"],
                },
            ],
            "clues": [
                {
                    "label": "四句旋律",
                    "mention_terms": ["四句旋律"],
                    "source_quote": "乔迟在观测舱听见四句旋律",
                },
                {
                    "label": "潮汐节律异常",
                    "mention_terms": ["潮汐节律异常"],
                    "source_quote": "梦游人群跟着潮汐节律异常的节拍移动",
                },
            ],
            "time_anchors": [
                {
                    "date": "凌晨两点",
                    "kind": "story",
                    "source_quote": "凌晨两点，乔迟在观测舱听见四句旋律",
                }
            ],
        },
        ensure_ascii=False,
    )


@pytest.fixture
async def recall_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_path = tmp_path / "extract-recall.db"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{db_path}")
    await init_schema(db_path)
    await ProjectRepository().create(
        ProjectSetting(
            genre_id="scifi",
            mode_id="webnovel",
            protagonist_name="林舟",
            title="extract recall fixture",
        ),
        _PROJECT_ID,
    )
    await CharacterRepository().create(
        Character(
            character_id=_PROTAGONIST_ID,
            project_id=_PROJECT_ID,
            name="林舟",
            role_type="protagonist",
        )
    )
    await ChapterVersionRepository().create(
        ChapterVersion(
            version_id="v-recall-1",
            project_id=_PROJECT_ID,
            chapter_number=_CHAPTER,
            version_number=1,
            version_type="accepted",
            content=_FIXTURE_CONTENT,
            word_count=40,
        )
    )
    return db_path


def test_extract_prompt_recalls_non_profile_pov_and_named_dialogue_characters() -> None:
    prompt = _settlement_prompt()
    assert "视角" in prompt
    assert "具名" in prompt
    assert "new_characters" in prompt
    # Non-profile POV leads and named dialogue partners (including AI) must
    # be registered even when they are absent from character_profiles.
    assert "character_profiles" in prompt or "角色基线档案" in prompt
    lowered = prompt
    assert "对话" in lowered
    assert "未" in prompt and ("档案" in prompt or "建档" in prompt)


def test_extract_prompt_requests_events_clues_and_time_anchors() -> None:
    prompt = _settlement_prompt()
    assert '"events"' in prompt
    assert '"clues"' in prompt
    assert '"time_anchors"' in prompt
    assert "意象" in prompt or "伏笔" in prompt or "线索" in prompt


@pytest.mark.asyncio
async def test_mocked_chaoxin_fixture_extracts_recorded_characters_as_pending_entities(
    recall_db: Path,
) -> None:
    with patch(
        "songyan.agents.settlement_extractor.call_llm",
        return_value=_mocked_llm_payload(),
    ):
        settlement = await extract_settlement(
            content=_FIXTURE_CONTENT,
            project_id=_PROJECT_ID,
            chapter_number=_CHAPTER,
            version_id="v-recall-1",
        )

    extracted_names = {nc.name for nc in settlement.new_characters}
    assert set(_RECORDED_CHARACTERS) <= extracted_names

    async with get_db() as conn:
        await apply_settlement(
            settlement,
            _PROJECT_ID,
            chapter_number=_CHAPTER,
            version_id="v-recall-1",
            conn=conn,
            content=_FIXTURE_CONTENT,
        )
        await conn.commit()

    repo = PlanFactRepository()
    pending_entities = await repo.list_pending_entities(_PROJECT_ID)
    pending_aliases = {alias for entity in pending_entities for alias in entity.aliases}
    for name in _RECORDED_CHARACTERS:
        assert name in pending_aliases, f"{name} missing from pending entity proposals"

    assert await repo.list_canon_entities(_PROJECT_ID) == []
    assert all(entity.approval_status == "pending" for entity in pending_entities)


@pytest.mark.asyncio
async def test_mocked_chaoxin_fixture_events_clues_time_anchors_are_not_all_empty(
    recall_db: Path,
) -> None:
    with patch(
        "songyan.agents.settlement_extractor.call_llm",
        return_value=_mocked_llm_payload(),
    ):
        settlement = await extract_settlement(
            content=_FIXTURE_CONTENT,
            project_id=_PROJECT_ID,
            chapter_number=_CHAPTER,
            version_id="v-recall-1",
        )

    async with get_db() as conn:
        await apply_settlement(
            settlement,
            _PROJECT_ID,
            chapter_number=_CHAPTER,
            version_id="v-recall-1",
            conn=conn,
            content=_FIXTURE_CONTENT,
        )
        await conn.commit()

    repo = PlanFactRepository()
    pending_events = await repo.list_pending_events(_PROJECT_ID)
    pending_clues = await repo.list_pending_clues(_PROJECT_ID)
    pending_anchors = await repo.list_pending_time_anchors(_PROJECT_ID)

    assert pending_events, "events proposals must not stay empty"
    assert pending_clues, "clues proposals must not stay empty"
    assert pending_anchors, "time_anchors proposals must not stay empty"

    pending_blob = " ".join(
        [
            *(claim.text for event in pending_events for claim in event.claims),
            *(clue.label for clue in pending_clues),
            *(" ".join(clue.mention_terms) for clue in pending_clues),
            *(anchor.date for anchor in pending_anchors),
        ]
    )
    for item in _RECORDED_IMAGERY:
        assert item in pending_blob, f"{item} missing from pending narrative proposals"

    assert await repo.list_canon_events(_PROJECT_ID) == []
    assert await repo.list_canon_clues(_PROJECT_ID) == []
    assert await repo.list_canon_time_anchors(_PROJECT_ID) == []
    assert all(row.approval_status == "pending" for row in pending_events)
    assert all(row.approval_status == "pending" for row in pending_clues)
    assert all(row.approval_status == "pending" for row in pending_anchors)


@pytest.mark.asyncio
async def test_new_characters_enqueue_pending_entities_without_approving(
    recall_db: Path,
) -> None:
    settlement = StateSettlement(
        new_characters=[
            NewCharacter(
                name="乔迟",
                role_type="supporting",
                source_quote="乔迟在观测舱听见四句旋律",
            ),
            NewCharacter(
                name="老白",
                role_type="supporting",
                source_quote="老白把温热尸体拖进走廊",
            ),
            NewCharacter(
                name="司辰",
                role_type="supporting",
                source_quote="司辰在通讯里说种子舱升温",
            ),
        ]
    )
    async with get_db() as conn:
        await apply_settlement(
            settlement,
            _PROJECT_ID,
            chapter_number=_CHAPTER,
            version_id="v-recall-1",
            conn=conn,
            content=_FIXTURE_CONTENT,
        )
        await conn.commit()

    repo = PlanFactRepository()
    pending_aliases = {
        alias
        for entity in await repo.list_pending_entities(_PROJECT_ID)
        for alias in entity.aliases
    }
    assert set(_RECORDED_CHARACTERS) <= pending_aliases
    assert await repo.list_canon_entities(_PROJECT_ID) == []
    assert UNTRUSTED_UNTIL_CONFIRMED == "untrusted_until_confirmed"
