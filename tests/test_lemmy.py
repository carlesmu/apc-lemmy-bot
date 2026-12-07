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
from types import SimpleNamespace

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


def _make_event() -> Event:
    """Build a minimal Event for tests."""
    return Event(
        {
            "id": "00000000-0000-0000-0000-000000000000",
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
    )


def test_create_event_post_raises_last_error_after_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After ``retries`` failures, the original exception must propagate.

    The current implementation compares ``try_num == retries`` inside
    ``for try_num in range(retries)``, which is never true. As a result,
    the original exception is swallowed and a generic
    ``LemmyError("This code cannot be executed...")`` is raised instead.
    """
    retries = 3
    event = _make_event()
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
            event,
            fake_lemmy,  # type: ignore[arg-type]
            retries=retries,
        )

    assert len(calls) == retries


def test_create_post_warns_on_invalid_langcode() -> None:
    """An invalid ``langcode`` must emit a clear warning.

    The previous message had an unmatched quote: "Key 'Langcode 'xx'
    not defined...". It should be "Langcode 'xx' not defined in
    pythorhead.".
    """

    def fake_post_create(*_args: object, **_kwargs: object) -> dict[str, str]:
        return {"ok": "yes"}

    fake_lemmy = SimpleNamespace(
        discover_community=lambda _c: 1,
        post=SimpleNamespace(create=fake_post_create),
    )

    with pytest.warns(
        UserWarning, match=r"^Langcode 'xx' not defined in pythorhead\.$"
    ):
        lemmy._create_post(
            fake_lemmy,  # type: ignore[arg-type]
            title="Test",
            url="https://example.com/event",
            body="Body",
            nsfw=False,
            community="test@example.com",
            langcode="xx",
        )
