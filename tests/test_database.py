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

import io
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from uuid import UUID

import pytest
import sqlalchemy as sa
import sqlalchemy.orm as saorm

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.database import (
    Database,
    Events,
    Info,
    large_binary_to_bytes,
)
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.resilient_uuid import UUID as R_UUID


def test_get_event_from_view_preserves_persisted_absolute_urls(
    event_factory: Callable[..., Event],
) -> None:
    """Preserve absolute URLs stored in the database view."""
    original = event_factory(imgSrc=None, imgAltText=None)
    view = Database._create_view_from_event(original)

    view.extended.base_event_url = "https://current.example/events/"
    view.extended.event_url = "https://historical.example/old-event"
    view.extended.base_event_img_url = "https://current.example/images/"
    view.extended.img_url = "https://historical.example/old-image.jpg"

    restored = Database._get_event_from_view(view)

    assert restored.get_event_url() == "https://historical.example/old-event"
    assert (
        restored.get_image_url() == "https://historical.example/old-image.jpg"
    )


def test_get_event_from_view_derives_event_url_from_base_url(
    event_factory: Callable[..., Event],
) -> None:
    """Derive the event URL when only its base URL is persisted."""
    original = event_factory(imgSrc=None, imgAltText=None)
    view = Database._create_view_from_event(original)

    view.extended.base_event_url = "https://current.example/events/"
    view.extended.event_url = None  # type: ignore[assignment]

    restored = Database._get_event_from_view(view)

    assert (
        restored.get_event_url() == "https://current.example/events/test-title"
    )


def test_get_event_from_view_returns_none_without_event_urls(
    event_factory: Callable[..., Event],
) -> None:
    """Return no event URL when neither absolute nor base URL exists."""
    original = event_factory(imgSrc=None, imgAltText=None)
    view = Database._create_view_from_event(original)

    view.extended.base_event_url = None  # type: ignore[assignment]
    view.extended.event_url = None  # type: ignore[assignment]

    restored = Database._get_event_from_view(view)

    assert restored.get_event_url() is None


def test_get_event_from_view_does_not_create_url_for_missing_image(
    event_factory: Callable[..., Event],
) -> None:
    """Do not create an image URL when the event has no image."""
    original = event_factory(imgSrc=None, imgAltText=None)
    view = Database._create_view_from_event(original)

    view.extended.base_event_img_url = "https://current.example/images/"
    view.extended.img_url = None  # type: ignore[assignment]

    restored = Database._get_event_from_view(view)

    assert restored.get_image_url() is None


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


def test_add_event_preserves_first_stored_timestamp(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Updating an event must not change ``first_stored_timestamp``."""
    original = event_factory(title="Original title")
    database.add_event(original, silence=True)

    first_view = database.get_view_by_id(R_UUID(original.id))
    assert first_view is not None
    first_stored = first_view.extended.first_stored_timestamp

    updated = event_factory(title="Updated title")
    database.add_event(updated, silence=True)

    updated_view = database.get_view_by_id(R_UUID(original.id))
    assert updated_view is not None
    assert updated_view.extended.first_stored_timestamp == first_stored


def test_add_event_updates_stored_timestamp(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Updating an event must refresh ``stored_timestamp``."""
    original = event_factory(title="Original title")
    database.add_event(original, silence=True)

    first_view = database.get_view_by_id(R_UUID(original.id))
    assert first_view is not None
    first_stored = first_view.extended.stored_timestamp

    # Make sure the two timestamps differ even on fast machines.
    time.sleep(0.01)

    updated = event_factory(title="Updated title")
    database.add_event(updated, silence=True)

    updated_view = database.get_view_by_id(R_UUID(original.id))
    assert updated_view is not None
    assert updated_view.extended.stored_timestamp > first_stored


def test_add_event_ignores_identical_event(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Adding an identical event must not change the stored timestamp."""
    original = event_factory(title="Same title")
    database.add_event(original, silence=True)

    first_view = database.get_view_by_id(R_UUID(original.id))
    assert first_view is not None
    first_stored = first_view.extended.stored_timestamp

    time.sleep(0.01)

    database.add_event(event_factory(title="Same title"), silence=True)

    updated_view = database.get_view_by_id(R_UUID(original.id))
    assert updated_view is not None
    assert updated_view.extended.stored_timestamp == first_stored


def test_add_event_retries_image_download_after_url_error(
    database: Database,
    event_factory: Callable[..., Event],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Retry an image download and log a warning after a URL error."""
    event = event_factory(imgSrc="image.png")
    calls = {"read_image": 0, "urlopen": 0}

    def fail_initial_download(
        _request: urllib.request.Request,
    ) -> bytes:
        calls["read_image"] += 1
        msg = "certificate verification failed"
        raise urllib.error.URLError(msg)

    def retry_image_download(
        _request: urllib.request.Request,
    ) -> io.BytesIO:
        calls["urlopen"] += 1
        return io.BytesIO(b"image content")

    monkeypatch.setattr(
        Database,
        "_read_image",
        fail_initial_download,
    )
    monkeypatch.setattr(
        "apc_lemmy_bot.database.urllib.request.urlopen",
        retry_image_download,
    )

    with caplog.at_level(
        logging.WARNING,
        logger="apc_lemmy_bot.database",
    ):
        database.add_event(event)

    view = database.get_view_by_id(R_UUID(event.id))

    assert view is not None
    assert len(view.images) == 1
    assert view.images[0].img == b"image content"
    assert calls == {"read_image": 1, "urlopen": 1}
    assert capsys.readouterr().out == ""

    records = [
        record
        for record in caplog.records
        if record.name == "apc_lemmy_bot.database"
    ]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert "retry" in records[0].getMessage().casefold()
    assert "certificate verification failed" in records[0].getMessage()


def test_add_event_propagates_error_when_image_retry_fails(
    database: Database,
    event_factory: Callable[..., Event],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Propagate the retry error without inserting an incomplete event."""
    event = event_factory(imgSrc="image.png")
    calls = {"read_image": 0, "urlopen": 0}

    def fail_initial_download(
        _request: urllib.request.Request,
    ) -> bytes:
        calls["read_image"] += 1
        msg = "initial failure"
        raise urllib.error.URLError(msg)

    def fail_retry(
        _request: urllib.request.Request,
    ) -> io.BytesIO:
        calls["urlopen"] += 1
        msg = "retry failure"
        raise urllib.error.URLError(msg)

    monkeypatch.setattr(
        Database,
        "_read_image",
        fail_initial_download,
    )
    monkeypatch.setattr(
        "apc_lemmy_bot.database.urllib.request.urlopen",
        fail_retry,
    )

    with (
        caplog.at_level(
            logging.WARNING,
            logger="apc_lemmy_bot.database",
        ),
        pytest.raises(
            urllib.error.URLError,
            match="retry failure",
        ),
    ):
        database.add_event(event)

    assert calls == {"read_image": 1, "urlopen": 1}
    assert database.get_view_by_id(R_UUID(event.id)) is None
    assert capsys.readouterr().out == ""

    records = [
        record
        for record in caplog.records
        if record.name == "apc_lemmy_bot.database"
    ]
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING


def test_add_event_logs_inserted_result(
    database: Database,
    event_factory: Callable[..., Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Inserting an event must log its local database outcome."""
    event = event_factory()

    with caplog.at_level(
        logging.INFO,
        logger="apc_lemmy_bot.database",
    ):
        database.add_event(event, silence=False)

    assert caplog.messages == [
        f"Event {event.id}: Inserted into local database"
    ]


def test_add_event_logs_updated_result(
    database: Database,
    event_factory: Callable[..., Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Updating an event must log its local database outcome."""
    original = event_factory(title="Original title")
    database.add_event(original)

    updated = event_factory(title="Updated title")

    with caplog.at_level(
        logging.INFO,
        logger="apc_lemmy_bot.database",
    ):
        database.add_event(updated, silence=False)

    assert caplog.messages == [
        f"Event {updated.id}: Updated in local database"
    ]


def test_add_event_logs_unchanged_result(
    database: Database,
    event_factory: Callable[..., Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unchanged event must log its local database outcome."""
    event = event_factory()
    database.add_event(event)

    with caplog.at_level(
        logging.INFO,
        logger="apc_lemmy_bot.database",
    ):
        database.add_event(event_factory(), silence=False)

    assert caplog.messages == [
        f"Event {event.id}: Unchanged in local database"
    ]


def test_add_event_suppresses_outcome_log_when_silent(
    database: Database,
    event_factory: Callable[..., Event],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Silent mode must suppress the outcome log."""
    event = event_factory()

    with caplog.at_level(
        logging.INFO,
        logger="apc_lemmy_bot.database",
    ):
        database.add_event(event, silence=True)

    assert caplog.records == []


def test_update_event_view_updates_last_change(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Updating an event must refresh the ``last_change`` info row."""
    original = event_factory(title="Original title")
    database.add_event(original, silence=True)

    with saorm.sessionmaker(database.engine)() as session:
        last_change_before = (
            session.execute(
                sa.select(Info).filter_by(key="last_change"),
            )
            .scalar_one()
            .value
        )

    time.sleep(0.01)

    updated = event_factory(title="Updated title")
    database.add_event(updated, silence=True)

    with saorm.sessionmaker(database.engine)() as session:
        last_change_after = (
            session.execute(
                sa.select(Info).filter_by(key="last_change"),
            )
            .scalar_one()
            .value
        )

    assert last_change_after > last_change_before


def test_get_view_by_id_loads_all_relations(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """``get_view_by_id`` must return a view with all relations accessible."""
    event = event_factory(title="Test")
    database.add_event(event, silence=True)

    view = database.get_view_by_id(UUID(event.id))
    assert view is not None
    # Access every relation to verify they are loaded without
    # DetachedInstanceError.
    assert view.images is not None
    assert view.links is not None
    assert view.tags is not None
    assert view.extended is not None
    assert view.posted is not None


def test_selectin_loads_relations_in_one_query(
    database: Database,
    event_factory: Callable[..., Event],
) -> None:
    """Loading multiple events must not cause N+1 relation queries."""
    # Create 3 events with the same date.
    for i in range(3):
        event = event_factory(
            id=f"00000000-0000-0000-0000-00000000000{i}",
            title=f"Test {i}",
        )
        database.add_event(event, silence=True)

    # Count queries.
    query_count = {"n": 0}

    def count_query(*_args: object, **_kwargs: object) -> None:
        query_count["n"] += 1

    sa.event.listen(database.engine, "before_cursor_execute", count_query)
    try:
        with saorm.sessionmaker(database.engine)() as session:
            event_views = session.scalars(sa.select(Events)).all()
            for event_view in event_views:
                _ = event_view.images
                _ = event_view.links
                _ = event_view.tags
                _ = event_view.extended
                _ = event_view.posted
    finally:
        sa.event.remove(database.engine, "before_cursor_execute", count_query)

    # With selectin: 1 (events) + 5 (one per relation) = 6 queries.
    # Without selectin (lazy): 1 (events) + 5 * 3 (per object) = 16.
    assert query_count["n"] < 15, f"Too many queries: {query_count['n']}"


def test_database_keeps_explicit_url_instance_scoped(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """An explicit database URL must not modify the global configuration."""
    configured_url = "sqlite:///configured.db"
    explicit_url = f"sqlite:///{tmp_path / 'explicit.db'}"
    monkeypatch.setattr(apc_lb_conf, "database", configured_url)

    with Database(database_url=explicit_url, echo=False) as database:
        assert database.database_url == explicit_url
        assert apc_lb_conf.database == configured_url


def test_database_uses_current_global_url_when_omitted(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Use the current global database URL when no URL is provided."""
    configured_url = f"sqlite:///{tmp_path / 'configured.db'}"
    monkeypatch.setattr(apc_lb_conf, "database", configured_url)
    monkeypatch.chdir(tmp_path)

    with Database(echo=False) as database:
        assert database.database_url == configured_url
        assert apc_lb_conf.database == configured_url


def test_database_instances_use_independent_databases(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Different Database instances must not share database state."""
    configured_url = f"sqlite:///{tmp_path / 'configured.db'}"
    first_path = tmp_path / "first.db"
    second_path = tmp_path / "second.db"
    first_url = f"sqlite:///{first_path}"
    second_url = f"sqlite:///{second_path}"
    monkeypatch.setattr(apc_lb_conf, "database", configured_url)

    with (
        Database(database_url=first_url, echo=False) as first,
        Database(database_url=second_url, echo=False) as second,
    ):
        assert first.database_url == first_url
        assert second.database_url == second_url
        assert first.engine.url.database == str(first_path)
        assert second.engine.url.database == str(second_path)

        with saorm.Session(first.engine) as session:
            session.add(Info(key="instance-isolation", value="first"))
            session.commit()

        with saorm.Session(second.engine) as session:
            result = session.scalar(
                sa.select(Info).where(Info.key == "instance-isolation")
            )

        assert result is None
        assert apc_lb_conf.database == configured_url


def test_database_context_manager(tmp_path: Path) -> None:
    """``Database`` can be used as a context manager."""
    db_path = tmp_path / "test.db"
    with Database(database_url=f"sqlite:///{db_path}", echo=False) as db:
        assert db is not None
        assert db.engine is not None
