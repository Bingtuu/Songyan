"""import confirm / replay 的 --yes 与非 TTY 口径（对齐 task 269）。

CliRunner 默认非 TTY。非 TTY 无 --yes 必须 exit 2，不得挂起等输入，
也不得依赖调用方传入 ``< /dev/null``。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from songyan.cli.main import cli
from songyan.models.import_replay import ChapterReplayOutcome, ReplayReport

SAMPLE = (
    "第一章 风起\n\n松烟初入城。\n\n"
    "第二章\n\n雨下了一夜。\n"
)


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def _segment(tmp_path: Path, runner: CliRunner) -> Path:
    src = tmp_path / "book.txt"
    src.write_text(SAMPLE, encoding="utf-8")
    out = tmp_path / "import-out"
    result = runner.invoke(
        cli, ["import", "segment", "--source", str(src), "--output", str(out)]
    )
    assert result.exit_code == 0, result.output
    return out / "manifest.json"


def _manifest_status(manifest: Path) -> str:
    return str(json.loads(manifest.read_text(encoding="utf-8"))["status"])


def _placeholder_manifest(tmp_path: Path) -> Path:
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    return manifest


def _patch_replay(monkeypatch: pytest.MonkeyPatch, fake: Any) -> None:
    monkeypatch.setattr("songyan.services.import_replay_service.replay_import", fake)


def _applied_report(project_id: str) -> ReplayReport:
    return ReplayReport(
        run_id="run-yes",
        project_id=project_id,
        outcomes=[
            ChapterReplayOutcome(chapter_number=1, title="风起", status="applied"),
        ],
    )


def test_confirm_help_lists_yes(runner: CliRunner) -> None:
    result = runner.invoke(cli, ["import", "confirm", "--help"])
    assert result.exit_code == 0, result.output
    assert "--yes" in result.output


def test_replay_help_lists_yes(runner: CliRunner) -> None:
    result = runner.invoke(cli, ["import", "replay", "--help"])
    assert result.exit_code == 0, result.output
    assert "--yes" in result.output


def test_confirm_nontty_without_yes_exit_2_zero_write(
    runner: CliRunner, tmp_path: Path
) -> None:
    manifest = _segment(tmp_path, runner)
    result = runner.invoke(cli, ["import", "confirm", "--manifest", str(manifest)])
    assert result.exit_code == 2
    assert "--yes" in (result.stderr or result.output)
    assert "Aborted" not in result.output
    assert _manifest_status(manifest) != "confirmed"


def test_replay_nontty_without_yes_exit_2_does_not_call_service(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _placeholder_manifest(tmp_path)
    called = {"n": 0}

    async def fake_replay_import(*args: Any, **kwargs: Any) -> ReplayReport:
        called["n"] += 1
        raise AssertionError("非 TTY 无 --yes 不应到达回放服务")

    _patch_replay(monkeypatch, fake_replay_import)
    result = runner.invoke(
        cli, ["import", "replay", "--project", "proj-1", "--manifest", str(manifest)]
    )
    assert result.exit_code == 2
    assert "--yes" in (result.stderr or result.output)
    assert "Aborted" not in result.output
    assert called["n"] == 0


def test_confirm_nontty_with_yes_confirms(runner: CliRunner, tmp_path: Path) -> None:
    manifest = _segment(tmp_path, runner)
    result = runner.invoke(
        cli, ["import", "confirm", "--manifest", str(manifest), "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert "已确认" in result.output
    assert _manifest_status(manifest) == "confirmed"


def test_replay_nontty_with_yes_runs(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = _placeholder_manifest(tmp_path)
    captured: dict[str, Any] = {}

    async def fake_replay_import(
        project_id: str,
        manifest_path: Path,
        *,
        chapters: set[int] | None = None,
        run_id: str | None = None,
    ) -> ReplayReport:
        captured.update(project_id=project_id, manifest_path=manifest_path)
        return _applied_report(project_id)

    _patch_replay(monkeypatch, fake_replay_import)
    result = runner.invoke(
        cli,
        [
            "import",
            "replay",
            "--project",
            "proj-1",
            "--manifest",
            str(manifest),
            "--yes",
        ],
    )
    assert result.exit_code == 0, result.output
    assert captured["project_id"] == "proj-1"
    assert "导入回放报告" in result.output


def test_replay_yes_keeps_unconfirmed_manifest_error(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from songyan.exceptions import ImportReplayError

    manifest = _placeholder_manifest(tmp_path)

    async def fake_replay_import(*args: Any, **kwargs: Any) -> ReplayReport:
        raise ImportReplayError("回放被拒绝：清单未确认")

    _patch_replay(monkeypatch, fake_replay_import)
    result = runner.invoke(
        cli,
        [
            "import",
            "replay",
            "--project",
            "proj-1",
            "--manifest",
            str(manifest),
            "--yes",
        ],
    )
    assert result.exit_code != 0
    assert "回放被拒绝：清单未确认" in result.output


def test_confirm_tty_decline_zero_write(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import songyan.cli.commands.import_pipeline as import_mod

    manifest = _segment(tmp_path, runner)
    monkeypatch.setattr(import_mod, "_stdin_isatty", lambda: True)
    result = runner.invoke(
        cli, ["import", "confirm", "--manifest", str(manifest)], input="n\n"
    )
    assert result.exit_code == 2
    assert _manifest_status(manifest) != "confirmed"


def test_confirm_tty_accept_confirms(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import songyan.cli.commands.import_pipeline as import_mod

    manifest = _segment(tmp_path, runner)
    monkeypatch.setattr(import_mod, "_stdin_isatty", lambda: True)
    result = runner.invoke(
        cli, ["import", "confirm", "--manifest", str(manifest)], input="y\n"
    )
    assert result.exit_code == 0, result.output
    assert _manifest_status(manifest) == "confirmed"


def test_replay_tty_decline_does_not_call_service(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import songyan.cli.commands.import_pipeline as import_mod

    manifest = _placeholder_manifest(tmp_path)
    called = {"n": 0}

    async def fake_replay_import(*args: Any, **kwargs: Any) -> ReplayReport:
        called["n"] += 1
        raise AssertionError("人取消后不应到达回放服务")

    _patch_replay(monkeypatch, fake_replay_import)
    monkeypatch.setattr(import_mod, "_stdin_isatty", lambda: True)
    result = runner.invoke(
        cli,
        ["import", "replay", "--project", "proj-1", "--manifest", str(manifest)],
        input="n\n",
    )
    assert result.exit_code == 2
    assert called["n"] == 0


def _run_cli_with_open_stdin(
    args: list[str], timeout: float = 8.0
) -> subprocess.CompletedProcess[str]:
    """stdin 保持打开且不喂数据：若命令等输入就会超时，而不是靠 /dev/null 过关。"""
    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys; from songyan.cli.main import cli; "
            "cli(args=sys.argv[1:], standalone_mode=True)",
            *args,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise AssertionError(
            f"命令挂起等待输入: args={args!r} stdout={stdout!r} stderr={stderr!r}"
        ) from None
    return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)


def test_confirm_nontty_without_yes_does_not_hang(tmp_path: Path, runner: CliRunner) -> None:
    manifest = _segment(tmp_path, runner)
    result = _run_cli_with_open_stdin(
        ["import", "confirm", "--manifest", str(manifest)]
    )
    assert result.returncode == 2
    assert "--yes" in (result.stderr + result.stdout)
    assert _manifest_status(manifest) != "confirmed"


def test_replay_nontty_without_yes_does_not_hang(tmp_path: Path) -> None:
    manifest = _placeholder_manifest(tmp_path)
    result = _run_cli_with_open_stdin(
        ["import", "replay", "--project", "proj-1", "--manifest", str(manifest)]
    )
    assert result.returncode == 2
    assert "--yes" in (result.stderr + result.stdout)
