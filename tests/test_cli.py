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
