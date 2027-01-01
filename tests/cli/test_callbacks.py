#    Copyright (C) 2026-2027 Carles Muñoz Gorriz <carlesmu@internautas.org>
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


def test_date_accepts_valid_date() -> None:
    """A valid date must be returned in YYYY-MM-DD format."""
    assert callbacks.date("2026-12-04") == "2026-12-04"


def test_date_returns_none_when_omitted() -> None:
    """An omitted date must remain absent for the execution context."""
    assert callbacks.date(None) is None
    assert callbacks.date("") is None


def test_date_rejects_invalid_date() -> None:
    """An invalid date must raise ``typer.BadParameter``."""
    with pytest.raises(typer.BadParameter):
        callbacks.date("2026-13-04")


def test_langcode_accepts_valid_code() -> None:
    """A valid ISO 639-2 code must be accepted."""
    assert callbacks.langcode("en") == "EN"


def test_langcode_rejects_invalid_code() -> None:
    """An invalid code must raise ``typer.BadParameter``."""
    with pytest.raises(typer.BadParameter, match="KeyError"):
        callbacks.langcode("xxx")


def test_langcode_returns_none_when_absent() -> None:
    """None and empty strings must represent an absent language code."""
    assert callbacks.langcode(None) is None
    assert callbacks.langcode("") is None


def test_supabase_key_accepts_nonempty_value() -> None:
    """A nonempty Supabase key must be returned unchanged."""
    assert callbacks.supabase_key("test-key") == "test-key"


def test_supabase_key_returns_none_when_absent() -> None:
    """Missing or blank Supabase keys must remain absent."""
    assert callbacks.supabase_key(None) is None
    assert callbacks.supabase_key("") is None
    assert callbacks.supabase_key("   ") is None


def test_url_accepts_valid_https() -> None:
    """A valid HTTPS URL must be accepted."""
    assert callbacks.url("https://example.com") == "https://example.com"


def test_url_accepts_valid_file() -> None:
    """A valid ``file`` URL must be accepted."""
    assert callbacks.url("file:///tmp/foo") == "file:///tmp/foo"


def test_url_returns_none_when_absent() -> None:
    """Missing or blank URLs must remain absent."""
    assert callbacks.url(None) is None
    assert callbacks.url("") is None
    assert callbacks.url("   ") is None


def test_url_rejects_unsupported_scheme() -> None:
    """An unsupported scheme must raise ``typer.BadParameter``."""
    with pytest.raises(typer.BadParameter, match="Not recognized URL"):
        callbacks.url("ftp://example.com")
