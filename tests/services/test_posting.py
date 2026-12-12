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
"""Tests for the apc_lemmy_bot.services.posting module."""

from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest

from apc_lemmy_bot.event import Event
from apc_lemmy_bot.services import posting


def _make_database_with_image() -> MagicMock:
    """Build a mock database with an image for the given event."""
    view = SimpleNamespace(
        __dict__={"extended": True, "images": True},
        extended=SimpleNamespace(img_url=None),
        images=[SimpleNamespace(img=b"fake-image-bytes")],
    )
    db = MagicMock()
    db.get_view_by_id.return_value = view
    return db


def test_post_event_uploads_image_when_database_has_one(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If ``database_obj`` has an image, it is uploaded to Lemmy."""
    # The event must have an imgSrc so the upload logic kicks in.
    event.imgSrc = "/images/foo.jpg"

    fake_lemmy = MagicMock()
    db = _make_database_with_image()

    upload_calls = {"n": 0}

    def fake_upload_img(_lemmy: object, _file_name: str) -> str:
        upload_calls["n"] += 1
        return "https://lemmy.ml/pictrs/image/abc.jpg"

    def fake_create_event_post(
        *_args: object, **_kwargs: object
    ) -> dict[str, Any]:
        return {"post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}}

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    result = posting.post_event(
        event,
        "https://lemmy.ml",
        "user",
        "password",
        "community@lemmy.ml",
        database_obj=db,
        silence=True,
    )

    assert upload_calls["n"] == 1
    assert event.imgSrc == "https://lemmy.ml/pictrs/image/abc.jpg"
    assert result == {
        "post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}
    }


def test_post_event_does_not_upload_image_without_database(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If ``database_obj`` is None, no image is uploaded."""
    event.imgSrc = "/images/foo.jpg"

    fake_lemmy = MagicMock()
    upload_calls = {"n": 0}

    def fake_upload_img(_lemmy: object, _file_name: str) -> str:
        upload_calls["n"] += 1
        return "https://lemmy.ml/pictrs/image/abc.jpg"

    def fake_create_event_post(
        *_args: object, **_kwargs: object
    ) -> dict[str, Any]:
        return {"post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}}

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    result = posting.post_event(
        event,
        "https://lemmy.ml",
        "user",
        "password",
        "community@lemmy.ml",
        database_obj=None,
        silence=True,
    )

    assert upload_calls["n"] == 0
    assert event.imgSrc == "/images/foo.jpg"
    assert result == {
        "post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}
    }
