#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""Tests for the apc_lemmy_bot.cli.callbacks module."""

import pytest
import typer

from apc_lemmy_bot.cli import callbacks


def test_langcode_accepts_valid_code() -> None:
    """A valid ISO 639-2 code must be accepted."""
    assert callbacks.langcode("en") == "EN"  # English


def test_langcode_rejects_invalid_code() -> None:
    """An invalid code must raise ``typer.BadParameter``."""
    with pytest.raises(typer.BadParameter, match="KeyError"):
        callbacks.langcode("xxx")


def test_langcode_returns_none_for_none() -> None:
    """``None`` must be returned as ``None``."""
    assert callbacks.langcode(None) is None
