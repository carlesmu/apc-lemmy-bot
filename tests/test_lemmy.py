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

import datetime
import inspect
import logging
from types import SimpleNamespace
from typing import Any

import pytest
from requests.exceptions import Timeout as RequestsTimeout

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
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _community: 1,
        post=SimpleNamespace(list=lambda **_kwargs: []),
    )

    with pytest.raises(RuntimeError, match="boom"):
        lemmy.create_event_post(
            event,  # <-- la fixture
            fake_lemmy,  # type: ignore[arg-type]
            retries=retries,
            check_delay=0.0,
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


def test_find_post_raises_lemmy_error_on_exception() -> None:
    """An API lookup error must not be interpreted as a missing post."""
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(
            list=lambda **_kw: (_ for _ in ()).throw(RuntimeError("boom"))
        ),
    )

    with pytest.raises(
        lemmy.LemmyError,
        match="Could not check if post",
    ) as exc_info:
        lemmy._find_post(fake_lemmy, "test", "Test title")

    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_find_post_raises_lemmy_error_when_community_is_missing() -> None:
    """A missing community must not be interpreted as an empty result."""
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: None,
        post=SimpleNamespace(list=lambda **_kw: []),
    )

    with pytest.raises(lemmy.LemmyError, match="Cannot find community"):
        lemmy._find_post(fake_lemmy, "test", "Test title")


def test_find_post_with_retries_finds_post_after_failure() -> None:
    """``_find_post_with_retries`` retries and finds the post."""
    expected_calls = 2
    calls = {"n": 0}
    expected = {"post": {"name": "Test title"}}

    def fake_list(**_kw: object) -> list[dict[str, Any]]:
        calls["n"] += 1
        if calls["n"] < expected_calls:
            msg = "Temporary lookup failure"
            raise RuntimeError(msg)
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


def test_find_post_with_retries_retries_after_lookup_error() -> None:
    """A transient lookup error must be followed by another attempt."""
    expected = {"post": {"name": "Test title"}}
    calls = {"n": 0}

    def fake_list(**_kwargs: object) -> list[dict[str, Any]]:
        calls["n"] += 1
        if calls["n"] == 1:
            msg = "temporary lookup failure"
            raise RuntimeError(msg)
        return [expected]

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=fake_list),
    )

    result = lemmy._find_post_with_retries(
        fake_lemmy,
        "test",
        "Test title",
        retries=3,
        delay=0.0,
    )

    assert result == expected
    assert calls["n"] == 2


def test_find_post_with_retries_confirms_absence_after_transient_error() -> (
    None
):
    """A final successful lookup confirms absence after a transient error."""
    calls = {"n": 0}

    def fake_list(**_kwargs: object) -> list[dict[str, Any]]:
        calls["n"] += 1
        if calls["n"] == 1:
            msg = "temporary lookup failure"
            raise RuntimeError(msg)
        return []

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _community: 1,
        post=SimpleNamespace(list=fake_list),
    )

    result = lemmy._find_post_with_retries(
        fake_lemmy,
        "test",
        "Test title",
        retries=3,
        delay=0.0,
    )

    assert result is None
    assert calls["n"] == 2


def test_find_post_with_retries_raises_after_all_lookup_errors() -> None:
    """Exhausted lookup attempts must report an inconclusive result."""
    retries = 3
    calls = {"n": 0}

    def fake_list(**_kwargs: object) -> list[dict[str, Any]]:
        calls["n"] += 1
        msg = f"lookup failure {calls['n']}"
        raise RuntimeError(msg)

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=fake_list),
    )

    with pytest.raises(
        lemmy.LemmyError,
        match="Could not check if post",
    ) as exc_info:
        lemmy._find_post_with_retries(
            fake_lemmy,
            "test",
            "Test title",
            retries=retries,
            delay=0.0,
        )

    assert calls["n"] == retries
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_is_recent_post_returns_true_for_recent_post() -> None:
    """A post published now is recent."""
    now = datetime.datetime.now(tz=datetime.UTC).isoformat()
    post_view = {"post": {"published": now}}
    assert lemmy._is_recent_post(post_view) is True


def test_is_recent_post_returns_false_for_old_post() -> None:
    """A post published an hour ago is not recent."""
    old = (
        datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(hours=1)
    ).isoformat()
    post_view = {"post": {"published": old}}
    assert lemmy._is_recent_post(post_view) is False


def test_is_recent_post_returns_false_for_missing_published() -> None:
    """A post without ``published`` is not recent."""
    assert lemmy._is_recent_post({"post": {}}) is False


def test_create_event_post_does_not_retry_creation_when_lookup_fails(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Do not retry post creation when lookup attempts remain inconclusive."""
    retries = 3
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "creation timed out"
        raise RequestsTimeout(msg)

    def fake_list(**_kwargs: object) -> list[dict[str, Any]]:
        calls["find"] += 1
        msg = "lookup unavailable"
        raise RuntimeError(msg)

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _community: 1,
        post=SimpleNamespace(list=fake_list),
    )
    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    with pytest.raises(
        lemmy.LemmyError,
        match="Could not check if post",
    ) as exc_info:
        lemmy.create_event_post(
            event,
            fake_lemmy,  # type: ignore[arg-type]
            retries=3,
            check_retries=retries,
            check_delay=0.0,
            network_error_delay=0.0,
            retry_delay=0.0,
        )

    assert calls["create"] == 1
    assert calls["find"] == retries
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_create_event_post_returns_existing_post_after_network_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If a network error occurs and the post exists, return it."""
    existing_post = {
        "post": {
            "name": "Test title",
            "published": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        }
    }
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "timeout"
        raise RequestsTimeout(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return existing_post

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)

    fake_lemmy = object()

    result = lemmy.create_event_post(
        event,
        fake_lemmy,  # type: ignore[arg-type]
        retries=3,
        check_delay=0.0,
        network_error_delay=0.0,
        retry_delay=0.0,
    )

    assert result == existing_post
    assert calls["create"] == 1
    assert calls["find"] == 1


def test_create_event_post_retries_after_network_error_without_post(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If a network error occurs and the post does not exist, retry."""
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "timeout"
        raise RequestsTimeout(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> None:
        calls["find"] += 1

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)

    fake_lemmy = object()

    with pytest.raises(RequestsTimeout, match="timeout"):
        lemmy.create_event_post(
            event,
            fake_lemmy,  # type: ignore[arg-type]
            retries=3,
            check_delay=0.0,
            network_error_delay=0.0,
            retry_delay=0.0,
        )

    assert calls["create"] == 3
    assert calls["find"] == 3


def test_create_event_post_retries_after_validation_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If a validation error occurs, retry."""
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "invalid community"
        raise lemmy.LemmyError(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> None:
        calls["find"] += 1

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)

    fake_lemmy = object()

    with pytest.raises(lemmy.LemmyError, match="invalid community"):
        lemmy.create_event_post(
            event,
            fake_lemmy,  # type: ignore[arg-type]
            retries=3,
            check_delay=0.0,
            network_error_delay=0.0,
            retry_delay=0.0,
        )

    assert calls["create"] == 3
    assert calls["find"] == 3


def test_create_event_post_ignores_old_post_from_find(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If the found post is old, ignore it and retry."""
    old_post = {
        "post": {
            "name": "Test title",
            "published": (
                datetime.datetime.now(tz=datetime.UTC)
                - datetime.timedelta(hours=1)
            ).isoformat(),
        }
    }
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "timeout"
        raise RequestsTimeout(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return old_post

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)

    fake_lemmy = object()

    with pytest.raises(RequestsTimeout, match="timeout"):
        lemmy.create_event_post(
            event,
            fake_lemmy,  # type: ignore[arg-type]
            retries=3,
            check_delay=0.0,
            network_error_delay=0.0,
            retry_delay=0.0,
        )

    assert calls["create"] == 3
    assert calls["find"] == 3


def test_create_event_post_checks_before_create(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If ``check_before_create`` is True, skip creation if the post exists."""
    existing_post = {
        "post": {
            "name": "Test title",
            "published": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        }
    }
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return existing_post

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post", fake_find_post)

    fake_lemmy = object()

    result = lemmy.create_event_post(
        event,
        fake_lemmy,  # type: ignore[arg-type]
        check_before_create=True,
        check_delay=0.0,
        network_error_delay=0.0,
        retry_delay=0.0,
    )

    assert result == existing_post
    assert calls["create"] == 0
    assert calls["find"] == 1


def test_create_event_post_retries_preflight_lookup(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Retry a transient preflight lookup error before creating a post."""
    existing_post = {
        "post": {
            "name": "Test title",
            "published": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        }
    }
    calls = {"create": 0, "find": 0}

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        if calls["find"] == 1:
            msg = "temporary lookup failure"
            raise lemmy.LemmyError(msg)
        return existing_post

    def fake_create_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["create"] += 1
        return {"post": {"name": "Unexpected creation"}}

    monkeypatch.setattr(lemmy, "_find_post", fake_find_post)
    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    result = lemmy.create_event_post(
        event,
        object(),  # type: ignore[arg-type]
        check_before_create=True,
        check_retries=3,
        check_delay=0.0,
    )

    assert result == existing_post
    assert calls["find"] == 2
    assert calls["create"] == 0


def test_create_event_post_aborts_preflight_when_lookup_fails(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Do not create a post if all preflight lookup attempts fail."""
    retries = 3
    calls = {"create": 0, "find": 0}

    def fake_find_post(*_args: object, **_kwargs: object) -> None:
        calls["find"] += 1
        msg = "lookup unavailable"
        raise lemmy.LemmyError(msg)

    def fake_create_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["create"] += 1
        return {"post": {"name": "Unexpected creation"}}

    monkeypatch.setattr(lemmy, "_find_post", fake_find_post)
    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    with pytest.raises(lemmy.LemmyError, match="lookup unavailable"):
        lemmy.create_event_post(
            event,
            object(),  # type: ignore[arg-type]
            check_before_create=True,
            check_retries=retries,
            check_delay=0.0,
        )

    assert calls["find"] == retries
    assert calls["create"] == 0


def test_create_event_post_does_not_check_before_create_by_default(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """By default, ``check_before_create`` is False."""
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["create"] += 1
        return {"post": {"name": "Test title"}}

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return {"post": {"name": "Test title"}}

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post", fake_find_post)

    fake_lemmy = object()

    lemmy.create_event_post(
        event,
        fake_lemmy,  # type: ignore[arg-type]
        check_delay=0.0,
        network_error_delay=0.0,
        retry_delay=0.0,
    )

    assert calls["create"] == 1
    assert calls["find"] == 0
