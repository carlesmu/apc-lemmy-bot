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
"""Tests for the apc_lemmy_bot.database module."""

import pytest

from apc_lemmy_bot.database import large_binary_to_bytes


def test_large_binary_to_bytes_returns_bytes() -> None:
    """A ``bytes`` value must be returned unchanged."""
    assert large_binary_to_bytes(b"abc") == b"abc"


def test_large_binary_to_bytes_rejects_non_bytes() -> None:
    """A non-``bytes`` value must raise ``TypeError``.

    The previous implementation used ``assert isinstance(val, bytes)``,
    which is disabled when Python runs with ``-O``. Raise an explicit
    exception instead.
    """
    with pytest.raises(TypeError, match="Expected bytes"):
        large_binary_to_bytes("not bytes")  # type: ignore[arg-type]
