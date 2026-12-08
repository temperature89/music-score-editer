from pathlib import Path

import pytest
from typer.testing import CliRunner

from music_score_editor import cli
from music_score_editor.cli import app


runner = CliRunner()


@pytest.mark.parametrize(
    "command",
    [
        ["pdf", "split"],
        ["pdf", "merge"],
        ["pdf", "convert-size"],
        ["pdf", "extract"],
        ["pdf", "remove"],
        ["pdf", "booklet", "impose"],
        ["pdf", "booklet", "split"],
        ["pdf", "fix-size"],
        ["pdf", "rotate"],
        ["pdf", "swap"],
        ["files", "distribute"],
        ["files", "collect"],
        ["files", "rename"],
        ["files", "label"],
        ["folders", "create"],
    ],
)
def test_new_command_names_are_available(command):
    result = runner.invoke(app, [*command, "--help"])

    assert result.exit_code == 0


def test_help_uses_japanese_labels_and_usage():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "使い方:" in result.output
    assert "オプション" in result.output
    assert "コマンド" in result.output
    assert "現在のシェル用の補完機能" in result.output
    assert "Show this message and exit." not in result.output
    assert "Install completion for the current shell." not in result.output


def test_leaf_command_usage_and_argument_help_are_japanese():
    result = runner.invoke(app, ["pdf", "extract", "--help"])

    assert result.exit_code == 0
    assert "使い方:" in result.output
    assert "[オプション]" in result.output
    assert "入力PDF" in result.output
    assert "開始ページ" in result.output
    assert "終了ページ" in result.output
    assert "Options" not in result.output
    assert "Arguments" not in result.output


@pytest.mark.parametrize(
    "command",
    [
        "split",
        "merge",
        "make",
        "distribute",
        "collect",
        "rename",
        "resize",
        "extract",
        "remove",
        "booklet",
        "unbooklet",
        "fixsize",
        "rotate",
        "swap",
        "label",
    ],
)
def test_legacy_command_names_remain_available(command):
    result = runner.invoke(app, [command, "--help"])

    assert result.exit_code == 0


@pytest.mark.parametrize(
    "command",
    [
        ["files", "collect"],
        ["files", "label"],
        ["pdf", "convert-size"],
        ["pdf", "extract"],
        ["pdf", "remove"],
        ["pdf", "booklet", "impose"],
        ["pdf", "booklet", "split"],
        ["pdf", "fix-size"],
        ["pdf", "rotate"],
        ["pdf", "swap"],
    ],
)
def test_output_options_have_short_alias(command):
    result = runner.invoke(app, [*command, "--help"])

    assert result.exit_code == 0
    assert "-o" in result.output


@pytest.mark.parametrize("output_option", ["-o", "--output", "--destination"])
def test_rotate_accepts_output_option(monkeypatch, output_option):
    calls = {}
    monkeypatch.setattr(
        cli,
        "rotate_pdf",
        lambda source, angle, destination: calls.update(destination=destination),
    )

    result = runner.invoke(
        app,
        ["pdf", "rotate", "input.pdf", "90", output_option, "output.pdf"],
    )

    assert result.exit_code == 0
    assert calls["destination"] == Path("output.pdf")


def test_label_can_select_openai_instrument_reader(monkeypatch):
    calls = {}
    monkeypatch.setattr(cli, "label_pdfs", lambda *args, **kwargs: calls.update(kwargs))

    result = runner.invoke(
        app,
        ["files", "label", "scores", "--ai-instrument", "--dry-run"],
    )

    assert result.exit_code == 0
    assert calls["instrument_reader"] is cli.read_instrument_with_openai
