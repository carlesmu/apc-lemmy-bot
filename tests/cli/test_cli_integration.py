#    Copyright (C) 2026-2027 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: ChatGPT [GPT-6] (2026-12)
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""End-to-end tests for the command-line interface."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from apc_lemmy_bot import __version__
from apc_lemmy_bot.cli.__main__ import app

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CLI_RUNNER = CliRunner()

HELP_COMMANDS = (
    pytest.param(("--help",), id="root"),
    pytest.param(("show", "--help"), id="show"),
    pytest.param(("post", "--help"), id="post"),
    pytest.param(("db", "--help"), id="db"),
    pytest.param(("db", "DATABASE", "SHOW", "--help"), id="db-database-show"),
)


def _run_cli(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run the actual package entry point in a fresh Python process."""
    environment = os.environ.copy()
    environment["PYTHONWARNINGS"] = "error::DeprecationWarning"

    return subprocess.run(
        [sys.executable, "-m", "apc_lemmy_bot", *arguments],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


@pytest.mark.parametrize("arguments", HELP_COMMANDS)
def test_cli_help_commands(arguments: tuple[str, ...]) -> None:
    """Every documented CLI help path must render successfully."""
    result = CLI_RUNNER.invoke(app, arguments)
    output = result.output

    assert result.exit_code == 0, output
    assert "Usage:" in output
    assert "Traceback" not in output
    assert "DeprecationWarning" not in output

    if arguments == ("show", "--help"):
        assert "show [OPTIONS] [date]" in output
        assert "[required]" not in output

        for option in (
            "--sb-url",
            "--sb-key",
            "--ev-url",
            "--ev-img-url",
            "--langcode",
        ):
            assert option in output


def test_cli_version() -> None:
    """The CLI must display the package version without errors."""
    result = _run_cli("--version")
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert output.strip() == f"apc_lemmy_bot-v{__version__}"


def test_cli_unknown_option_suggests_valid_option() -> None:
    """Unknown options must fail normally and suggest valid options."""
    result = CLI_RUNNER.invoke(app, ["--bersion"])
    output = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", result.output)

    assert result.exit_code == 2, output
    assert "No such option: --bersion" in output
    assert "--version" in output
    assert "Traceback" not in output
