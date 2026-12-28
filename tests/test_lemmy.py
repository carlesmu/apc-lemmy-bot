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
import logging
from types import SimpleNamespace
from typing import Any

import pytest
from requests.exceptions import Timeout as RequestsTimeout

from apc_lemmy_bot import lemmy
from apc_lemmy_bot.config import LemmyConfig, PostingConfig
from apc_lemmy_bot.event import Event


def _make_lemmy_config(
    community: str = "test-community",
) -> LemmyConfig:
    """Build a Lemmy configuration for publishing tests."""
    return LemmyConfig(
        instance="https://lemmy.example",
        user="test-user",
        password="test-password",
        community=community,
    )


def _make_posting_config() -> PostingConfig:
    """Build zero-delay publication settings for retry tests."""
    return PostingConfig(
        post_lookup_retry_delay_seconds=0.0,
        network_error_recovery_delay_seconds=0.0,
        post_creation_retry_delay_seconds=0.0,
    )


@pytest.mark.parametrize(
    ("event_langcode", "default_language", "expected_langcode"),
    [
        ("ca", "es", "ca"),
        ("", "es", "es"),
        (None, "es", "es"),
        ("", None, None),
        (None, None, None),
        (None, "", None),
    ],
)
def test_create_event_post_resolves_language(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
    event_langcode: str | None,
    default_language: str | None,
    expected_langcode: str | None,
) -> None:
    """Prefer the event language, then the configured default."""
    captured: dict[str, Any] = {}

    def fake_create_post(
        _lemmy: object,
        *,
        title: str,
        url: str | None,
        body: str,
        nsfw: bool,
        community: str,
        honeypot: str | None = None,
        langcode: str | None = None,
    ) -> dict[str, Any]:
        del title, url, body, nsfw, community, honeypot
        captured["langcode"] = langcode
        return {"post": {"id": 1}}

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    lemmy.create_event_post(
        event,
        SimpleNamespace(),  # type: ignore[arg-type]
        _make_lemmy_config(),
        langcode=event_langcode,
        retries=1,
        check_retries=1,
        posting_config=PostingConfig(
            default_language_code=default_language,
        ),
    )

    assert captured["langcode"] == expected_langcode


def test_create_event_post_uses_independent_retry_delays(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep retry delays independent between publication configurations."""
    configurations = (
        PostingConfig(
            post_lookup_retry_delay_seconds=0.25,
            network_error_recovery_delay_seconds=0.5,
            post_creation_retry_delay_seconds=0.75,
        ),
        PostingConfig(
            post_lookup_retry_delay_seconds=1.25,
            network_error_recovery_delay_seconds=1.5,
            post_creation_retry_delay_seconds=1.75,
        ),
    )
    create_calls = 0
    lookup_delays: list[object] = []
    sleep_delays: list[float] = []
    created = {"post": {"id": 123}}

    def fake_create_post(
        *_args: object,
        **_kwargs: object,
    ) -> dict[str, Any]:
        nonlocal create_calls
        create_calls += 1
        if create_calls % 2:
            msg = "timeout"
            raise RequestsTimeout(msg)
        return created

    def fake_find_post(
        *_args: object,
        **kwargs: object,
    ) -> None:
        lookup_delays.append(kwargs["delay"])

    def fake_sleep_before_retry(
        delay: float,
        *_args: object,
        **_kwargs: object,
    ) -> None:
        sleep_delays.append(delay)

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(
        lemmy,
        "_find_post_with_retries",
        fake_find_post,
    )
    monkeypatch.setattr(
        lemmy,
        "sleep_before_retry",
        fake_sleep_before_retry,
    )

    for posting_config in configurations:
        result = lemmy.create_event_post(
            event,
            object(),  # type: ignore[arg-type]
            _make_lemmy_config(),
            posting_config=posting_config,
            retries=2,
            check_before_create=True,
        )
        assert result == created

    assert create_calls == 4
    assert lookup_delays == [0.25, 0.25, 1.25, 1.25]
    assert sleep_delays == [0.5, 0.75, 1.5, 1.75]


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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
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
    posts = [
        {"post": {"name": "Another title"}},
        {"post": {"name": "Different title"}},
    ]
    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=lambda **_kw: posts),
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


def test_find_post_propagates_lemmy_error_unchanged() -> None:
    """Propagate an existing LemmyError without wrapping it."""
    expected_error = lemmy.LemmyError("lookup failure")

    def fake_list(**_kwargs: object) -> list[dict[str, Any]]:
        raise expected_error

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(list=fake_list),
    )

    with pytest.raises(lemmy.LemmyError) as exc_info:
        lemmy._find_post(fake_lemmy, "test", "Test title")

    assert exc_info.value is expected_error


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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
            retries=3,
            check_retries=retries,
        )

    assert calls["create"] == 1
    assert calls["find"] == retries
    assert isinstance(exc_info.value.__cause__, RuntimeError)


def test_create_event_post_returns_wrapped_existing_post_before_creation(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An existing post found before creation uses the standard response."""
    existing_post = {
        "post": {
            "name": "Test title",
            "published": datetime.datetime.now(tz=datetime.UTC).isoformat(),
        }
    }
    calls = {"create": 0, "find": 0}

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        calls["create"] += 1
        msg = "Post creation should be skipped"
        raise AssertionError(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        calls["find"] += 1
        return existing_post

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)

    result = lemmy.create_event_post(
        event,
        object(),  # type: ignore[arg-type]
        _make_lemmy_config(),
        posting_config=_make_posting_config(),
        retries=3,
        check_before_create=True,
    )

    assert result == {"post_view": existing_post}
    assert calls == {"create": 0, "find": 1}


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
        _make_lemmy_config(),
        posting_config=_make_posting_config(),
        retries=3,
    )

    assert result == {"post_view": existing_post}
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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
            retries=3,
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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
            retries=3,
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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
            retries=3,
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
        _make_lemmy_config(),
        posting_config=_make_posting_config(),
        check_before_create=True,
    )

    assert result == {"post_view": existing_post}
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
        _make_lemmy_config(),
        posting_config=_make_posting_config(),
        check_before_create=True,
        check_retries=3,
    )

    assert result == {"post_view": existing_post}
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
            _make_lemmy_config(),
            posting_config=_make_posting_config(),
            check_before_create=True,
            check_retries=retries,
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
        _make_lemmy_config(),
        posting_config=_make_posting_config(),
    )

    assert calls["create"] == 1
    assert calls["find"] == 0


@pytest.mark.parametrize("request_timeout_seconds", [10.0, 3.5])
def test_login_returns_authenticated_client(
    monkeypatch: pytest.MonkeyPatch,
    request_timeout_seconds: float,
) -> None:
    """Build and authenticate the client with the supplied configuration."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="test-user",
        password="test-password",
        community="test-community",
        request_timeout_seconds=request_timeout_seconds,
    )
    calls: dict[str, Any] = {}

    def fake_login(user: str, password: str) -> bool:
        calls["credentials"] = (user, password)
        return True

    fake_client = SimpleNamespace(
        nodeinfo={"version": "test"},
        log_in=fake_login,
    )

    def fake_factory(instance: str, **kwargs: object) -> SimpleNamespace:
        calls["instance"] = instance
        calls["constructor_kwargs"] = kwargs
        return fake_client

    monkeypatch.setattr(lemmy, "Lemmy", fake_factory)

    result = lemmy.login(config)

    assert result is fake_client
    assert calls["instance"] == config.instance
    assert calls["credentials"] == (config.user, config.password)
    assert calls["constructor_kwargs"] == {
        "raise_exceptions": True,
        "request_timeout": request_timeout_seconds,
    }


@pytest.mark.parametrize(
    ("nodeinfo", "login_result", "message"),
    [
        (None, True, "cannot connect"),
        ({"version": "test"}, False, "cannot login"),
    ],
)
def test_login_raises_for_connection_or_authentication_failure(
    monkeypatch: pytest.MonkeyPatch,
    nodeinfo: object,
    login_result: bool,
    message: str,
) -> None:
    """Raise LemmyError when the instance or credentials are invalid."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="test-user",
        password="test-password",
        community="test-community",
    )
    fake_client = SimpleNamespace(
        nodeinfo=nodeinfo,
        log_in=lambda _user, _password: login_result,
    )
    monkeypatch.setattr(
        lemmy,
        "Lemmy",
        lambda *_args, **_kwargs: fake_client,
    )

    with pytest.raises(lemmy.LemmyError, match=message):
        lemmy.login(config)


def test_upload_img_returns_image_url() -> None:
    """Return the image URL from a valid upload response."""
    uploaded = [
        {
            "image_url": "https://images.example/image.png",
            "delete_url": "https://images.example/delete",
        }
    ]
    fake_client = SimpleNamespace(
        image=SimpleNamespace(upload=lambda _file_name: uploaded)
    )

    result = lemmy.upload_img(fake_client, "image.png")

    assert result == "https://images.example/image.png"


def test_upload_img_logs_image_url_at_debug_without_stdout(
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Log the uploaded image URL at DEBUG without exposing its delete URL."""
    uploaded = [
        {
            "image_url": "https://images.example/image.png",
            "delete_url": "https://images.example/delete",
        }
    ]
    fake_client = SimpleNamespace(
        image=SimpleNamespace(upload=lambda _file_name: uploaded)
    )

    with caplog.at_level(logging.DEBUG, logger="apc_lemmy_bot.lemmy"):
        result = lemmy.upload_img(fake_client, "image.png")

    assert result == "https://images.example/image.png"
    assert capsys.readouterr().out == ""

    records = [
        record
        for record in caplog.records
        if record.name == "apc_lemmy_bot.lemmy"
    ]
    assert len(records) == 1
    assert records[0].levelno == logging.DEBUG
    assert records[0].getMessage() == (
        "Uploaded image URL: https://images.example/image.png"
    )
    assert "https://images.example/delete" not in caplog.text


def test_upload_img_raises_when_upload_is_empty() -> None:
    """Reject an empty image upload response."""
    fake_client = SimpleNamespace(
        image=SimpleNamespace(upload=lambda _file_name: [])
    )

    with pytest.raises(lemmy.LemmyError, match="cannot upload"):
        lemmy.upload_img(fake_client, "image.png")


@pytest.mark.parametrize(
    "uploaded",
    [
        [{}, {}],
        [{}],
        [{"image_url": "https://images.example/image.png"}],
    ],
    ids=[
        "multiple-images",
        "missing-image-url",
        "missing-delete-url",
    ],
)
def test_upload_img_raises_for_malformed_response(
    uploaded: list[dict[str, str]],
) -> None:
    """Reject responses without exactly one complete image record."""
    fake_client = SimpleNamespace(
        image=SimpleNamespace(upload=lambda _file_name: uploaded)
    )

    with pytest.raises(lemmy.LemmyError, match="cannot upload"):
        lemmy.upload_img(fake_client, "image.png")


@pytest.mark.parametrize("use_language", [False, True])
@pytest.mark.parametrize("post_url", ["https://example.com/event", None])
def test_create_post_forwards_language_options_and_optional_url(
    use_language: bool,
    post_url: str | None,
) -> None:
    """Pass language and post options, including an optional URL, to the API."""
    language = next(iter(lemmy.LanguageType))
    langcode = language.name if use_language else None
    expected_language_id = language.value if use_language else 0

    created = {"post": {"id": 123}}
    calls: dict[str, Any] = {}

    def fake_create(community_id: int, **kwargs: object) -> dict[str, Any]:
        calls["community_id"] = community_id
        calls["kwargs"] = kwargs
        return created

    fake_client = SimpleNamespace(
        discover_community=lambda _community: 42,
        post=SimpleNamespace(create=fake_create),
    )

    result = lemmy._create_post(
        fake_client,
        title="Test title",
        url=post_url,
        body="Event body",
        nsfw=True,
        community="test",
        honeypot="test-honeypot",
        langcode=langcode,
    )

    assert result == created
    assert calls["community_id"] == 42
    assert calls["kwargs"]["language_id"] == expected_language_id
    assert calls["kwargs"]["name"] == "Test title"
    assert calls["kwargs"]["url"] == post_url
    assert calls["kwargs"]["body"] == "Event body"
    assert calls["kwargs"]["nsfw"] is True
    assert calls["kwargs"]["honeypot"] == "test-honeypot"


def test_create_post_raises_when_community_is_missing() -> None:
    """Raise LemmyError when the target community cannot be found."""
    fake_client = SimpleNamespace(
        discover_community=lambda _community: None,
    )

    with pytest.raises(lemmy.LemmyError, match="cannot find community"):
        lemmy._create_post(
            fake_client,
            title="Test title",
            url="https://example.com/event",
            body="Event body",
            nsfw=False,
            community="missing",
        )


def test_create_post_raises_when_creation_returns_no_post() -> None:
    """Raise LemmyError when the API does not return a created post."""
    fake_client = SimpleNamespace(
        discover_community=lambda _community: 42,
        post=SimpleNamespace(
            create=lambda *_args, **_kwargs: None,
        ),
    )

    with pytest.raises(lemmy.LemmyError, match="cannot create post"):
        lemmy._create_post(
            fake_client,
            title="Test title",
            url="https://example.com/event",
            body="Event body",
            nsfw=False,
            community="test",
        )


@pytest.mark.parametrize(
    "published",
    [
        "not-a-timestamp",
        123,
    ],
    ids=["invalid-string", "invalid-type"],
)
def test_is_recent_post_returns_false_for_malformed_published(
    published: object,
) -> None:
    """Return False when the published timestamp cannot be parsed."""
    post_view = {"post": {"published": published}}

    assert lemmy._is_recent_post(post_view) is False


def test_find_post_with_retries_rejects_zero_retries() -> None:
    """Require at least one lookup attempt."""
    with pytest.raises(ValueError, match="retries must be at least 1"):
        lemmy._find_post_with_retries(
            object(),  # type: ignore[arg-type]
            "test",
            "Test title",
            retries=0,
        )


def test_create_event_post_uses_community_from_config(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use the destination community supplied by LemmyConfig."""
    configured_community = "configured-community"
    calls: list[str] = []
    created = {"post": {"id": 123}}

    def fake_create_post(
        _lemmy: object,
        *,
        community: str,
        **_kwargs: object,
    ) -> dict[str, Any]:
        calls.append(community)
        return created

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    result = lemmy.create_event_post(
        event,
        SimpleNamespace(),  # type: ignore[arg-type]
        _make_lemmy_config(community=configured_community),
        posting_config=_make_posting_config(),
    )

    assert result == created
    assert calls == [configured_community]


def test_create_event_post_uses_independent_communities(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use each configuration's own destination community."""
    calls: list[str] = []

    def fake_create_post(
        _lemmy: object,
        *,
        community: str,
        **_kwargs: object,
    ) -> dict[str, Any]:
        calls.append(community)
        return {"post": {"community": community}}

    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)

    first = lemmy.create_event_post(
        event,
        SimpleNamespace(),  # type: ignore[arg-type]
        _make_lemmy_config(community="first-community"),
        posting_config=_make_posting_config(),
    )
    second = lemmy.create_event_post(
        event,
        SimpleNamespace(),  # type: ignore[arg-type]
        _make_lemmy_config(community="second-community"),
        posting_config=_make_posting_config(),
    )

    assert calls == ["first-community", "second-community"]
    assert first == {"post": {"community": "first-community"}}
    assert second == {"post": {"community": "second-community"}}
