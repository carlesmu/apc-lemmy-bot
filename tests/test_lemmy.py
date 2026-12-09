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
"""Tests for the apc_lemmy_bot.lemmy module."""

import inspect
import logging
from types import SimpleNamespace
from typing import Any

import pytest

from apc_lemmy_bot import lemmy
from apc_lemmy_bot.event import Event


def test_login_default_instance_is_not_user() -> None:
    """The default value of ``instance`` must not be the Lemmy user.

    The signature used to have ``instance: str = apc_lb_conf.lemmy.user``
    instead of ``apc_lb_conf.lemmy.instance``. This test guards against
    that regression.
    """
    sig = inspect.signature(lemmy.login)
    default_instance = sig.parameters["instance"].default
    default_user = sig.parameters["user"].default

    assert default_instance != default_user, (
        "The default value of `instance` is the same as the default value "
        "of `user`. It should be `apc_lb_conf.lemmy.instance`."
    )


def test_create_event_post_raises_last_error_after_retries(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """After ``retries`` failures, the original exception must propagate.

    The current implementation compares ``try_num == retries`` inside
    ``for try_num in range(retries)``, which is never true. As a result,
    the original exception is swallowed and a generic
    ``LemmyError("This code cannot be executed...")`` is raised instead.
    """
    retries = 3
    calls: list[int] = []

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls.append(1)
        msg = "boom"
        raise RuntimeError(msg)

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    # We do not need a real Lemmy object: _create_post is mocked.
    fake_lemmy = object()

    with pytest.raises(RuntimeError, match="boom"):
        lemmy.create_event_post(
            event,  # <-- la fixture
            fake_lemmy,  # type: ignore[arg-type]
            retries=retries,
        )

    assert len(calls) == retries
    assert caplog.text.count("Error creating post") == retries


def test_create_post_logs_on_invalid_langcode(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An invalid ``langcode`` must log a warning."""

    def fake_post_create(*_args: object, **_kwargs: object) -> dict[str, str]:
        return {"ok": "yes"}

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(create=fake_post_create),
    )

    with caplog.at_level(logging.WARNING):
        lemmy._create_post(
            fake_lemmy,  # type: ignore[arg-type]
            title="Test",
            url="https://example.com/event",
            body="Body",
            nsfw=False,
            community="test@example.com",
            langcode="xx",
        )

    assert "Langcode 'xx' not defined in pythorhead" in caplog.text


def test_find_post_returns_post_when_title_matches() -> None:
    """``_find_post`` returns the post when the title matches."""
    expected = {"post": {"name": "Test title"}}
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=lambda **_kw: [expected]),
    )
    assert lemmy._find_post(fake_lemmy, "test", "Test title") == expected


def test_find_post_returns_none_when_no_match() -> None:
    """``_find_post`` returns None when no post matches."""
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=lambda **_kw: []),
    )
    assert lemmy._find_post(fake_lemmy, "test", "Test title") is None


def test_find_post_returns_none_on_exception() -> None:
    """``_find_post`` returns None if the API call fails."""
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(
            list=lambda **_kw: (_ for _ in ()).throw(RuntimeError("boom"))
        ),
    )
    assert lemmy._find_post(fake_lemmy, "test", "Test title") is None


def test_find_post_with_retries_finds_post_after_failure() -> None:
    """``_find_post_with_retries`` retries and finds the post."""
    expected_calls = 2
    calls = {"n": 0}
    expected = {"post": {"name": "Test title"}}

    def fake_list(**_kw: object) -> list[dict[str, Any]]:
        calls["n"] += 1
        if calls["n"] < expected_calls:
            return []
        return [expected]

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=fake_list),
    )
    result = lemmy._find_post_with_retries(
        fake_lemmy, "test", "Test title", retries=3, delay=0.0
    )
    assert result == expected
    assert calls["n"] == expected_calls
