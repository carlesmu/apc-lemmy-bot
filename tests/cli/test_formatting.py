#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: DeepSeek (2026-12) (https://deepseek.com)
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
"""Tests for the apc_lemmy_bot.cli.formatting module."""

import pytest
import typer

from apc_lemmy_bot.cli.formatting import format_event
from apc_lemmy_bot.event import Event


def test_format_event_json(
    event: Event, capsys: pytest.CaptureFixture[str]
) -> None:
    """``format_event`` with ``json`` prints the JSON representation."""
    format_event(event, "json")
    captured = capsys.readouterr()
    assert '"title"' in captured.out


def test_format_event_txt(
    event: Event, capsys: pytest.CaptureFixture[str]
) -> None:
    """``format_event`` with ``txt`` prints the text representation."""
    format_event(event, "txt")
    captured = capsys.readouterr()
    assert event.title is not None
    assert event.title in captured.out


def test_format_event_none(
    event: Event, capsys: pytest.CaptureFixture[str]
) -> None:
    """``format_event`` with ``none`` prints nothing."""
    format_event(event, "none")
    captured = capsys.readouterr()
    assert captured.out == ""


def test_format_event_invalid_format(event: Event) -> None:
    """``format_event`` with an invalid format raises ``typer.BadParameter``."""
    with pytest.raises(typer.BadParameter, match="Unrecognized format"):
        format_event(event, "xml")
