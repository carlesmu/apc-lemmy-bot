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
"""Shared fixtures for the test suite."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from apc_lemmy_bot.database import Database
from apc_lemmy_bot.event import Event


def make_event(**overrides: object) -> Event:
    """
    Build an Event with sensible defaults.

    Parameters
    ----------
    **overrides : Any
        Fields to override. Keys must match the keys of the event dict
        passed to ``Event.__init__``.

    Returns
    -------
    Event
        The event.
    """
    data: dict[str, Any] = {
        "id": "00000000-0000-0000-0000-000000000001",
        "title": "Test title",
        "slugTitle": "test-title",
        "otd": "Test description.",
        "description": "Test body.",
        "imgAltText": None,
        "NSFW": False,
        "imgSrc": None,
        "date": "2026-12-07",
        "links": [],
        "tags": [],
        "day": "7",
        "month": "12",
        "langcode": "en",
        "base_event_url": "https://example.com/events/",
        "base_event_img_url": "https://example.com/images/",
    }
    data.update(overrides)
    return Event(data)


@pytest.fixture
def event_factory() -> type[Event]:
    """Return the ``make_event`` helper for tests that need many events."""
    return make_event  # type: ignore[return-value]


@pytest.fixture
def event() -> Event:
    """Return a default Event."""
    return make_event()


@pytest.fixture
def database(tmp_path: Path) -> Iterator[Database]:
    """Return a fresh Database backed by a temporary file."""
    db_path = tmp_path / "test.db"
    db = Database(database_url=f"sqlite:///{db_path}", echo=False)
    try:
        yield db
    finally:
        db.engine.dispose()
