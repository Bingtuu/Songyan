"""create-project 非 TTY：--no-seed 不再逼问 10 字段；已传 --title 不再追问。

口径对齐 task 269：非交互须能以旗标跳过，不得挂起等输入。
CliRunner 默认非 TTY。
"""

from __future__ import annotations

import asyncio
import re
import sqlite3
from pathlib import Path

import pytest
from click.testing import CliRunner

from songyan.cli.main import cli
from songyan.config import settings
from songyan.db.migrations import init_schema
from songyan.services.profile_edit import list_characters

_PROMPT_MARKERS = (
    "选择创作模式",
    "选择题材",
    "项目标题",
    "主角姓名",
    "主角背景",
    "核心钩子",
    "目标读者预期",
    "请输入序号",
)

# 交互向导在跳过标题后的剩余输入：模式 webnovel、题材 xuanhuan、主角林凡、其余默认
_INPUT_SKIP_TITLE = "3\n7\n林凡\n\n\n\n\n\n\n\n4\n"


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def _mk_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> Path:
    db_path = tmp_path / name
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{db_path}")
    asyncio.run(init_schema(db_path))
    return db_path


def _pid(output: str) -> str:
    match = re.search(r"[0-9a-f]{32}", output)
    assert match is not None, output
    return match.group(0)


def _project_row(db_path: Path, pid: str) -> sqlite3.Row:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (pid,)).fetchone()
    conn.close()
    assert row is not None
    return row


def _assert_no_questionnaire(output: str) -> None:
    for marker in _PROMPT_MARKERS:
        assert marker not in output, f"非 TTY 仍进入交互: {marker!r}\n{output}"


def test_nontty_no_seed_with_title_skips_questionnaire(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _mk_db(tmp_path, monkeypatch, "nontty-noseed.db")
    result = runner.invoke(
        cli, ["create-project", "--no-seed", "--title", "潮信"]
    )
    assert result.exit_code == 0, result.output
    _assert_no_questionnaire(result.output)
    assert "Aborted" not in result.output
    pid = _pid(result.output)
    row = _project_row(db_path, pid)
    assert row["title"] == "潮信"
    assert "标题: 潮信" in result.output
    chars = asyncio.run(list_characters(pid))
    assert len(chars) == 1
    assert chars[0].role_type == "protagonist"
    assert chars[0].name


def test_nontty_no_seed_without_title_uses_defaults(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _mk_db(tmp_path, monkeypatch, "nontty-noseed-notitle.db")
    result = runner.invoke(cli, ["create-project", "--no-seed"])
    assert result.exit_code == 0, result.output
    _assert_no_questionnaire(result.output)
    pid = _pid(result.output)
    row = _project_row(db_path, pid)
    assert row["mode_id"] == "webnovel"
    assert row["protagonist_name"]
    chars = asyncio.run(list_characters(pid))
    assert len(chars) == 1


def test_nontty_yes_skips_questionnaire(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """269 同族：非 TTY 可用 --yes 跳过，而不是挂起等输入。"""
    db_path = _mk_db(tmp_path, monkeypatch, "nontty-yes.db")
    result = runner.invoke(
        cli, ["create-project", "--yes", "--title", "潮信"]
    )
    assert result.exit_code == 0, result.output
    _assert_no_questionnaire(result.output)
    pid = _pid(result.output)
    assert _project_row(db_path, pid)["title"] == "潮信"


def test_passed_title_is_not_asked_again_on_interactive_path(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _mk_db(tmp_path, monkeypatch, "title-once.db")
    import songyan.cli.main as main_mod

    monkeypatch.setattr(main_mod, "_stdin_isatty", lambda: True)
    result = runner.invoke(
        cli,
        ["create-project", "--title", "潮信"],
        input=_INPUT_SKIP_TITLE,
    )
    assert result.exit_code == 0, result.output
    assert "项目标题" not in result.output
    pid = _pid(result.output)
    row = _project_row(db_path, pid)
    assert row["title"] == "潮信"
    assert row["protagonist_name"] == "林凡"


def test_tty_no_seed_still_allows_questionnaire(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """TTY 下无 --yes 的 --no-seed 仍可走交互；已传标题不再问。"""
    db_path = _mk_db(tmp_path, monkeypatch, "tty-noseed.db")
    import songyan.cli.main as main_mod

    monkeypatch.setattr(main_mod, "_stdin_isatty", lambda: True)
    result = runner.invoke(
        cli,
        ["create-project", "--no-seed", "--title", "潮信"],
        input=_INPUT_SKIP_TITLE,
    )
    assert result.exit_code == 0, result.output
    assert "选择创作模式" in result.output
    assert "项目标题" not in result.output
    pid = _pid(result.output)
    row = _project_row(db_path, pid)
    assert row["title"] == "潮信"
    assert row["protagonist_name"] == "林凡"


def test_template_no_seed_nontty_unchanged(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = _mk_db(tmp_path, monkeypatch, "template-noseed.db")
    result = runner.invoke(
        cli,
        ["create-project", "--template", "urban", "--no-seed", "--title", "雨幕钟表店"],
    )
    assert result.exit_code == 0, result.output
    _assert_no_questionnaire(result.output)
    pid = _pid(result.output)
    assert _project_row(db_path, pid)["title"] == "雨幕钟表店"
