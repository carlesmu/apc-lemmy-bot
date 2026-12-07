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

from types import SimpleNamespace

import pytest
import typer

from apc_lemmy_bot.cli import callbacks


def _make_ctx(
    info_name: str = "post",
    from_value: str = "SUPABASE",
) -> SimpleNamespace:
    """Build a minimal Typer context for the url callback."""
    return SimpleNamespace(
        info_name=info_name,
        params={"from_": from_value},
    )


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


def test_url_accepts_valid_https() -> None:
    """A valid HTTPS URL must be accepted."""
    ctx = _make_ctx()
    assert callbacks.url(ctx, "https://example.com") == "https://example.com"  # type: ignore[arg-type]


def test_url_accepts_valid_file() -> None:
    """A valid ``file`` URL must be accepted."""
    ctx = _make_ctx()
    assert callbacks.url(ctx, "file:///tmp/foo") == "file:///tmp/foo"  # type: ignore[arg-type]


def test_url_rejects_unsupported_scheme() -> None:
    """An unsupported scheme must raise ``typer.BadParameter``."""
    ctx = _make_ctx()
    with pytest.raises(typer.BadParameter, match="Not recognized URL"):
        callbacks.url(ctx, "ftp://example.com")  # type: ignore[arg-type]


def test_url_rejects_empty_string() -> None:
    """An empty string must raise ``typer.BadParameter``."""
    ctx = _make_ctx()
    with pytest.raises(typer.BadParameter, match="Not recognized URL"):
        callbacks.url(ctx, "")  # type: ignore[arg-type]
