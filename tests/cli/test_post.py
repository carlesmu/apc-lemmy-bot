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
"""Tests for the apc_lemmy_bot.cli.post module."""

import logging
from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import typer

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.cli.post import _create_event_post, post
from apc_lemmy_bot.config import SupabaseConfig
from apc_lemmy_bot.exceptions import LemmyError


@pytest.fixture(autouse=True)
def reset_conf() -> Iterator[None]:
    """Restore the apc_lb_conf fields mutated by the post command."""
    delay = apc_lb_conf.delay
    supabase = (
        apc_lb_conf.supabase.url,
        apc_lb_conf.supabase.key,
        apc_lb_conf.supabase.base_event_url,
        apc_lb_conf.supabase.base_event_img_url,
    )
    lemmy = (
        apc_lb_conf.lemmy.instance,
        apc_lb_conf.lemmy.user,
        apc_lb_conf.lemmy.password,
        apc_lb_conf.lemmy.community,
    )
    yield
    apc_lb_conf.delay = delay
    (
        apc_lb_conf.supabase.url,
        apc_lb_conf.supabase.key,
        apc_lb_conf.supabase.base_event_url,
        apc_lb_conf.supabase.base_event_img_url,
    ) = supabase
    (
        apc_lb_conf.lemmy.instance,
        apc_lb_conf.lemmy.user,
        apc_lb_conf.lemmy.password,
        apc_lb_conf.lemmy.community,
    ) = lemmy


def _post_kwargs(**overrides: str | int | bool) -> dict[str, Any]:
    """Return a full kwargs dict for the post command."""
    kwargs: dict[str, Any] = {
        "date": "2026-01-01",
        "supabase_url": "http://su",
        "supabase_key": "sk",
        "base_event_url": "http://be",
        "base_event_img_url": "http://bei",
        "lemmy_user": "lu",
        "lemmy_password": "lp",
        "lemmy_community": "lc",
        "lemmy_instance": "http://li",
        "delay": 0,
        "langcode": "",
        "silence": True,
        "version": "",
    }
    kwargs.update(overrides)
    return kwargs


def test_create_event_post_silent(caplog: pytest.LogCaptureFixture) -> None:
    """Silent mode does not log."""
    caplog.set_level(logging.INFO)
    sched = MagicMock()
    sched.empty.return_value = False
    with patch("apc_lemmy_bot.cli.post.post_event") as m:
        _create_event_post(MagicMock(), sched, True, "i", "u", "p", "c")
    m.assert_called_once()
    assert caplog.records == []


def test_create_event_post_empty_schedule(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Empty schedule does not log."""
    caplog.set_level(logging.INFO)
    sched = MagicMock()
    sched.empty.return_value = True
    with patch("apc_lemmy_bot.cli.post.post_event"):
        _create_event_post(MagicMock(), sched, False, "i", "u", "p", "c")
    assert caplog.records == []


@pytest.mark.parametrize(
    ("delay", "expected"),
    [(7200, "hours"), (300, "minutes"), (30, "seconds")],
)
def test_create_event_post_logs_delay(
    caplog: pytest.LogCaptureFixture,
    delay: int,
    expected: str,
) -> None:
    """Log format depends on the configured delay."""
    caplog.set_level(logging.INFO)
    apc_lb_conf.delay = delay
    sched = MagicMock()
    sched.empty.return_value = False
    with patch("apc_lemmy_bot.cli.post.post_event"):
        _create_event_post(MagicMock(), sched, False, "i", "u", "p", "c")
    assert any(expected in r.getMessage() for r in caplog.records)


def test_post_silent(caplog: pytest.LogCaptureFixture) -> None:
    """Silent mode logs nothing."""
    caplog.set_level(logging.INFO)
    with (
        patch("apc_lemmy_bot.cli.common.get_dated_events", return_value=[]),
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched = MagicMock()
        sched_cls.return_value = sched
        post(**_post_kwargs(silence=True))
    assert caplog.records == []
    sched.run.assert_called_once()


def test_post_not_silent_logs_fetch(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Non-silent mode logs the fetch count."""
    caplog.set_level(logging.INFO)
    with (
        patch("apc_lemmy_bot.cli.common.get_dated_events", return_value=[]),
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched_cls.return_value = MagicMock()
        post(**_post_kwargs(silence=False))
    messages = [r.getMessage() for r in caplog.records]
    assert any("Fetching events" in m for m in messages)
    assert any("fetched" in m for m in messages)


def test_post_schedules_events() -> None:
    """Each event is scheduled with the accumulated delay."""
    events = [MagicMock(), MagicMock(), MagicMock()]
    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events", return_value=events
        ),
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched = MagicMock()
        sched_cls.return_value = sched
        post(**_post_kwargs(delay=10))
    assert sched.enter.call_count == 3
    delays = [call.args[0] for call in sched.enter.call_args_list]
    assert delays == [0, 10, 20]
    sched.run.assert_called_once()


def test_post_langcode() -> None:
    """The langcode is passed as force_langcode."""
    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events", return_value=[]
        ) as get_events,
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched_cls.return_value = MagicMock()
        post(**_post_kwargs(langcode="ca"))
    assert get_events.call_args.kwargs["force_langcode"] == "ca"


def test_post_langcode_empty_is_none() -> None:
    """An empty langcode is passed as None."""
    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events", return_value=[]
        ) as get_events,
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched_cls.return_value = MagicMock()
        post(**_post_kwargs(langcode=""))
    assert get_events.call_args.kwargs["force_langcode"] is None


def test_post_updates_conf() -> None:
    """apc_lb_conf is updated from the CLI options."""
    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events", return_value=[]
        ) as get_events,
        patch("apc_lemmy_bot.cli.post.sched.scheduler") as sched_cls,
    ):
        sched_cls.return_value = MagicMock()
        post(**_post_kwargs(delay=42))

    config = get_events.call_args.args[0]
    assert isinstance(config, SupabaseConfig)
    assert config.url == "http://su"
    assert config.key == "sk"
    assert config.base_event_url == "http://be"
    assert config.base_event_img_url == "http://bei"
    assert apc_lb_conf.delay == 42
    assert apc_lb_conf.supabase.url == "http://su"
    assert apc_lb_conf.lemmy.instance == "http://li"


def test_create_event_post_converts_lemmy_error_to_exit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Convert LemmyError to typer.Exit at the CLI boundary."""

    def fail_post_event(*_args: object, **_kwargs: object) -> None:
        msg = "cannot post"
        raise LemmyError(msg)

    monkeypatch.setattr(
        "apc_lemmy_bot.cli.post.post_event",
        fail_post_event,
    )

    with pytest.raises(typer.Exit) as excinfo:
        _create_event_post(
            MagicMock(),
            MagicMock(),
            True,
            "instance",
            "user",
            "password",
            "community",
        )

    assert excinfo.value.exit_code == 1
