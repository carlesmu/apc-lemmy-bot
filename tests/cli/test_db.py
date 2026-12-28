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
"""Tests for the apc_lemmy_bot.cli.db module."""

import datetime
import logging
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock
from uuid import UUID

import pytest
import typer
from requests.exceptions import Timeout as RequestsTimeout

from apc_lemmy_bot import apc_lb_conf, lemmy
from apc_lemmy_bot.cli.db import _handle_from, _handle_to
from apc_lemmy_bot.cli.db import db as db_command
from apc_lemmy_bot.config import SupabaseConfig
from apc_lemmy_bot.database import Database
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.exceptions import LemmyError
from apc_lemmy_bot.services import posting


def _fake_event(
    event_id: str = "00000000-0000-0000-0000-000000000001",
) -> SimpleNamespace:
    """Build a fake event with the attributes the helpers use."""
    return SimpleNamespace(
        id=event_id,
        slugTitle="test-event",
    )


def _fake_post(
    ap_id: str = "https://lemmy.ml/post/1",
) -> dict[str, Any]:
    """Build a fake post_view dict."""
    return {"post_view": {"post": {"ap_id": ap_id}}}


def _fake_date() -> datetime.datetime:
    """Return a fixed datetime for the tests."""
    return datetime.datetime(2026, 12, 7, tzinfo=datetime.UTC)


def _configure_supabase(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set fake Supabase values in the global config."""
    monkeypatch.setattr(
        apc_lb_conf.supabase, "url", "https://test.supabase.co"
    )
    monkeypatch.setattr(apc_lb_conf.supabase, "key", "test-key")
    monkeypatch.setattr(
        apc_lb_conf.supabase,
        "base_event_url",
        "https://example.com/",
    )
    monkeypatch.setattr(
        apc_lb_conf.supabase,
        "base_event_img_url",
        "https://example.com/img/",
    )
    monkeypatch.setattr(apc_lb_conf, "database", "sqlite:///test.db")


def _configure_lemmy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set fake Lemmy values in the global config."""
    monkeypatch.setattr(apc_lb_conf.lemmy, "instance", "https://lemmy.ml")
    monkeypatch.setattr(apc_lb_conf.lemmy, "user", "user")
    monkeypatch.setattr(apc_lb_conf.lemmy, "password", "password")
    monkeypatch.setattr(apc_lb_conf.lemmy, "community", "community@lemmy.ml")


def test_handle_from_supabase_fetches_and_adds_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_from`` with ``SUPABASE`` fetches and adds events."""
    _configure_supabase(monkeypatch)
    events = [
        _fake_event(),
        _fake_event("00000000-0000-0000-0000-000000000002"),
    ]

    captured: dict[str, Any] = {}

    def fake_get_dated_events(
        config: SupabaseConfig, **kwargs: object
    ) -> list[SimpleNamespace]:
        captured["config"] = config
        captured.update(kwargs)
        return events

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.get_dated_events",
        fake_get_dated_events,
    )

    database_obj = MagicMock()
    date_dt = _fake_date()

    _handle_from(database_obj, "SUPABASE", date_dt, "", silence=True)

    assert captured["date"] == date_dt
    config = captured["config"]
    assert isinstance(config, SupabaseConfig)
    assert config.url == "https://test.supabase.co"
    assert config.key == "test-key"
    assert config.base_event_url == "https://example.com/"
    assert config.base_event_img_url == "https://example.com/img/"
    assert captured["force_langcode"] is None
    assert database_obj.add_event.call_count == 2


def test_handle_from_supabase_uses_langcode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_from`` with ``SUPABASE`` forwards ``langcode``."""
    _configure_supabase(monkeypatch)

    captured: dict[str, Any] = {}

    def fake_get_dated_events(
        config: SupabaseConfig, **kwargs: object
    ) -> list[SimpleNamespace]:
        captured["config"] = config
        captured.update(kwargs)
        return []

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.get_dated_events",
        fake_get_dated_events,
    )

    database_obj = MagicMock()
    date_dt = _fake_date()

    _handle_from(database_obj, "SUPABASE", date_dt, "en", silence=True)

    assert captured["force_langcode"] == "en"


def test_handle_from_supabase_logs_when_not_silent(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """``_handle_from`` with ``SUPABASE`` logs when not silent."""
    _configure_supabase(monkeypatch)
    event = _fake_event()

    def fake_get_dated_events(
        _config: SupabaseConfig, **_kwargs: object
    ) -> list[SimpleNamespace]:
        return [event]

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.get_dated_events",
        fake_get_dated_events,
    )

    database_obj = MagicMock()
    database_obj.database_url = "sqlite:///instance.db"
    date_dt = _fake_date()

    with caplog.at_level(logging.INFO, logger="apc_lemmy_bot.cli.db"):
        _handle_from(database_obj, "SUPABASE", date_dt, "", silence=False)

    assert "Fetching events for date" in caplog.text
    assert "1 fetched." in caplog.text
    assert "sqlite:///instance.db" in caplog.text
    assert "sqlite:///test.db" not in caplog.text


def test_db_passes_explicit_database_url_without_mutating_global_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Pass the CLI database URL without changing the global configuration."""
    configured_url = "sqlite:///configured.db"
    explicit_url = "sqlite:///cli.db"
    monkeypatch.setattr(apc_lb_conf, "database", configured_url)

    database_factory = MagicMock()
    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.apc_lemmy_bot.database.Database",
        database_factory,
    )
    monkeypatch.setattr("apc_lemmy_bot.cli.db._handle_from", MagicMock())
    monkeypatch.setattr("apc_lemmy_bot.cli.db._handle_to", MagicMock())

    db_command(
        from_="DATABASE",
        to_="SHOW",
        date="2026-12-28",
        database=explicit_url,
    )

    database_factory.assert_called_once_with(
        database_url=explicit_url,
        echo=False,
    )
    assert apc_lb_conf.database == configured_url


def test_handle_from_database_is_noop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_from`` with ``DATABASE`` does nothing."""

    def fail_if_called(**_: object) -> list[SimpleNamespace]:
        msg = "get_dated_events should not be called"
        raise AssertionError(msg)

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.get_dated_events",
        fail_if_called,
    )

    database_obj = MagicMock()
    date_dt = _fake_date()
    _handle_from(database_obj, "DATABASE", date_dt, "", silence=True)
    database_obj.add_event.assert_not_called()


def test_handle_from_invalid_raises() -> None:
    """``_handle_from`` raises on an invalid source."""
    database_obj = MagicMock()
    date_dt = _fake_date()
    with pytest.raises(typer.BadParameter, match="unexpected FROM"):
        _handle_from(database_obj, "INVALID", date_dt, "", silence=True)


def test_handle_to_lemmy_posts_a_random_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``LEMMY`` posts a random event."""
    _configure_lemmy(monkeypatch)
    event = _fake_event()
    post = _fake_post()

    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1", "view2"]
    database_obj.get_random_dated_event.return_value = event

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db._create_event_post",
        lambda *_a, **_kw: post,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "LEMMY", date_dt, "txt", silence=True)

    database_obj.get_views_by_month_day.assert_called_once_with(12, 7)
    database_obj.get_random_dated_event.assert_called_once_with(
        ["view1", "view2"], date_dt
    )
    database_obj.update_posted_event.assert_called_once_with(
        UUID(event.id), "https://lemmy.ml/post/1"
    )


def test_handle_to_lemmy_persists_recovered_post_and_skips_second_run(
    database: Database,
    event_factory: Callable[..., Event],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A recovered post is persisted and not published again."""
    _configure_lemmy(monkeypatch)

    now = datetime.datetime.now(tz=datetime.UTC)
    event = event_factory(
        date=now.date().isoformat(),
        month=str(now.month),
        day=str(now.day),
    )
    database.add_event(event, silence=True)

    existing_post = {
        "post": {
            "name": "Test title",
            "published": now.isoformat(),
            "ap_id": "https://lemmy.ml/post/1",
        },
    }
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "timeout"
        raise RequestsTimeout(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return existing_post

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: object())
    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)
    monkeypatch.setattr(lemmy, "sleep_before_retry", lambda *_a, **_kw: None)

    _handle_to(database, "LEMMY", now, "txt", silence=True)

    stored_view = database.get_view_by_id(UUID(event.id))
    assert stored_view is not None
    assert len(stored_view.posted) == 1
    assert stored_view.posted[0].url == "https://lemmy.ml/post/1"

    # A second execution must not select or publish the same event.
    _handle_to(database, "LEMMY", now, "txt", silence=True)

    assert calls == {"create": 1, "find": 1}
    stored_view = database.get_view_by_id(UUID(event.id))
    assert stored_view is not None
    assert len(stored_view.posted) == 1


def test_handle_to_lemmy_handles_no_views(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``LEMMY`` does nothing when there are no views."""
    _configure_lemmy(monkeypatch)
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = None

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db._create_event_post",
        lambda *_a, **_kw: None,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "LEMMY", date_dt, "txt", silence=True)

    database_obj.update_posted_event.assert_not_called()


def test_handle_to_lemmy_handles_no_random_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``LEMMY`` does nothing when no event is chosen."""
    _configure_lemmy(monkeypatch)
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1"]
    database_obj.get_random_dated_event.return_value = None

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db._create_event_post",
        lambda *_a, **_kw: None,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "LEMMY", date_dt, "txt", silence=True)

    database_obj.update_posted_event.assert_not_called()


def test_handle_to_lemmy_uses_url_on_post_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``LEMMY`` uses a fallback URL on post failure."""
    _configure_lemmy(monkeypatch)
    event = _fake_event()
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1"]
    database_obj.get_random_dated_event.return_value = event

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db._create_event_post",
        lambda *_a, **_kw: None,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "LEMMY", date_dt, "txt", silence=True)

    database_obj.update_posted_event.assert_called_once_with(
        UUID(event.id), f"url:{event.id}"
    )


def test_handle_to_show_formats_a_random_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``SHOW`` formats a random event."""
    event = _fake_event()
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1"]
    database_obj.get_random_dated_event.return_value = event

    calls: list[tuple[Any, str]] = []

    def fake_format_event(ev: object, fmt: str) -> None:
        calls.append((ev, fmt))

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.format_event",
        fake_format_event,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "SHOW", date_dt, "json", silence=True)

    assert calls == [(event, "json")]


def test_handle_to_show_handles_no_views(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_handle_to`` with ``SHOW`` does nothing when there are no views."""
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = None

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.format_event",
        lambda *_a, **_kw: None,
    )

    date_dt = _fake_date()
    _handle_to(database_obj, "SHOW", date_dt, "json", silence=True)

    database_obj.get_random_dated_event.assert_not_called()


def test_handle_to_logs_when_not_silent(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """``_handle_to`` logs when not silent."""
    event = _fake_event()
    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1"]
    database_obj.get_random_dated_event.return_value = event

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.format_event",
        lambda *_a, **_kw: None,
    )

    date_dt = _fake_date()

    with caplog.at_level(logging.INFO, logger="apc_lemmy_bot.cli.db"):
        _handle_to(database_obj, "SHOW", date_dt, "json", silence=False)

    assert "1 found in the database." in caplog.text


def test_handle_to_database_is_noop() -> None:
    """``_handle_to`` with ``DATABASE`` does nothing."""
    database_obj = MagicMock()
    date_dt = _fake_date()
    _handle_to(database_obj, "DATABASE", date_dt, "txt", silence=True)
    database_obj.get_views_by_month_day.assert_not_called()
    database_obj.update_posted_event.assert_not_called()


def test_handle_to_invalid_raises() -> None:
    """``_handle_to`` raises on an invalid destination."""
    database_obj = MagicMock()
    date_dt = _fake_date()
    with pytest.raises(typer.BadParameter, match="unexpected TO"):
        _handle_to(database_obj, "INVALID", date_dt, "txt", silence=True)


def test_handle_to_lemmy_converts_lemmy_error_to_exit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Convert LemmyError to typer.Exit at the database CLI boundary."""
    _configure_lemmy(monkeypatch)
    event = _fake_event()

    database_obj = MagicMock()
    database_obj.get_views_by_month_day.return_value = ["view1"]
    database_obj.get_random_dated_event.return_value = event

    def fail_post_event(*_args: object, **_kwargs: object) -> None:
        msg = "cannot post"
        raise LemmyError(msg)

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.db.post_event",
        fail_post_event,
    )

    with pytest.raises(typer.Exit) as excinfo:
        _handle_to(
            database_obj,
            "LEMMY",
            _fake_date(),
            "txt",
            silence=True,
        )

    assert excinfo.value.exit_code == 1
    database_obj.update_posted_event.assert_not_called()
