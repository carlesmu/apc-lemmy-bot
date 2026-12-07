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

from collections.abc import Callable

import pytest

from apc_lemmy_bot.database import Database, large_binary_to_bytes
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.resilient_uuid import UUID as R_UUID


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


def test_add_event_updates_changed_event(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Updating an existing event must persist the new content.

    The current implementation of ``_update_event_view`` never calls
    ``session.merge(view)`` or ``session.add(view)``, so the new row is
    never attached to the session and the commit is a no-op. As a
    result, the new title is silently lost.
    """
    original = event_factory(title="Original title")
    database.add_event(original, silence=True)

    updated = event_factory(title="Updated title")
    database.add_event(updated, silence=True)

    view = database.get_view_by_id(R_UUID(original.id))
    assert view is not None
    assert view.title == "Updated title"
