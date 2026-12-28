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

import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest
from requests.exceptions import Timeout as RequestsTimeout

from apc_lemmy_bot import lemmy
from apc_lemmy_bot.config import LemmyConfig, PostingConfig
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


def _make_lemmy_config(
    instance: str = "https://lemmy.ml",
    user: str = "user",
    password: str = "password",
    community: str = "community@lemmy.ml",
) -> LemmyConfig:
    """Build a Lemmy configuration for posting tests."""
    return LemmyConfig(
        instance=instance,
        user=user,
        password=password,
        community=community,
    )


def test_post_event_uploads_image_when_database_has_one(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """If ``database_obj`` has an image, it is uploaded to Lemmy."""
    # The event must have an imgSrc so the upload logic kicks in.
    event.imgSrc = "/images/foo.jpg"

    fake_lemmy = MagicMock()
    db = _make_database_with_image()
    uploaded_files: list[Path] = []

    def fake_upload_img(_lemmy: object, file_name: str) -> str:
        uploaded_files.append(Path(file_name))
        assert uploaded_files[-1].is_file()
        upload_calls["n"] += 1
        return "https://lemmy.ml/pictrs/image/abc.jpg"

    def fake_create_event_post(
        *_args: object, **_kwargs: object
    ) -> dict[str, Any]:
        return {"post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}}

    monkeypatch.setattr(posting.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    for silence in [True, False]:
        upload_calls = {"n": 0}
        result = posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=db,
            silence=silence,
            posting_config=PostingConfig(),
        )

        assert upload_calls["n"] == 1
        assert not uploaded_files[-1].exists()
        assert not any(tmp_path.iterdir())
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

    for silence in [True, False]:
        upload_calls = {"n": 0}
        result = posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=None,
            silence=silence,
            posting_config=PostingConfig(),
        )

        assert upload_calls["n"] == 0
        assert event.imgSrc == "/images/foo.jpg"
        assert result == {
            "post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}
        }


def test_post_event_happy_path_without_image(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without an image, ``post_event`` creates the post directly."""
    fake_lemmy = MagicMock()

    def fake_create_event_post(
        *_args: object, **_kwargs: object
    ) -> dict[str, Any]:
        create_calls["n"] += 1
        return {"post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}}

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    for silence in [True, False]:
        create_calls = {"n": 0}
        result = posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=None,
            silence=silence,
            posting_config=PostingConfig(),
        )

        assert create_calls["n"] == 1
        assert result == {
            "post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}
        }


def test_post_event_passes_lemmy_config_to_login(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Pass the injected configurations to login and post creation."""
    lemmy_config = _make_lemmy_config(
        instance="https://lemmy.example",
        user="test-user",
        password="test-password",
        community="test-community",
    )
    received: list[LemmyConfig] = []
    published_configs: list[LemmyConfig] = []
    published_posting_configs: list[PostingConfig] = []
    posting_config = PostingConfig(
        post_lookup_retry_delay_seconds=0.25,
        network_error_recovery_delay_seconds=0.5,
        post_creation_retry_delay_seconds=0.75,
    )

    def fake_login(config: LemmyConfig) -> object:
        received.append(config)
        return object()

    monkeypatch.setattr(posting, "login", fake_login)

    def fake_create_event_post(
        _event: Event,
        _lemmy: object,
        lemmy_config: LemmyConfig,
        posting_config: PostingConfig,
        **_kwargs: object,
    ) -> dict[str, Any]:
        published_configs.append(lemmy_config)
        published_posting_configs.append(posting_config)
        return {}

    monkeypatch.setattr(
        posting,
        "create_event_post",
        fake_create_event_post,
    )

    posting.post_event(
        event,
        lemmy_config,
        posting_config,
        silence=True,
    )

    assert received == [lemmy_config]
    assert received[0] is lemmy_config

    assert len(published_configs) == 1
    assert published_configs[0] is lemmy_config
    assert published_posting_configs == [posting_config]
    assert published_posting_configs[0] is posting_config


def test_post_event_returns_existing_post_after_network_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A post recovered after a timeout is returned without raising KeyError."""
    existing_post = {
        "post": {
            "name": "Test title",
            "published": datetime.datetime.now(tz=datetime.UTC).isoformat(),
            "ap_id": "https://lemmy.ml/post/1",
        }
    }

    def fake_create_post(*_args: object, **_kwargs: object) -> None:
        msg = "timeout"
        raise RequestsTimeout(msg)

    def fake_find_post(*_args: object, **_kwargs: object) -> dict[str, Any]:
        return existing_post

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: object())
    monkeypatch.setattr(lemmy, "_create_post", fake_create_post)
    monkeypatch.setattr(lemmy, "_find_post_with_retries", fake_find_post)
    monkeypatch.setattr(lemmy, "sleep_before_retry", lambda *_a, **_kw: None)

    result = posting.post_event(
        event,
        _make_lemmy_config(),
        posting_config=PostingConfig(),
    )

    assert result == {"post_view": existing_post}


def test_post_event_propagates_lemmy_error_on_login_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If login fails, ``post_event`` propagates LemmyError."""

    def fake_login(*_args: object, **_kwargs: object) -> None:
        msg = "cannot connect"
        raise posting.LemmyError(msg)

    monkeypatch.setattr(posting, "login", fake_login)

    with pytest.raises(posting.LemmyError, match="cannot connect"):
        posting.post_event(
            event,
            _make_lemmy_config(),
            silence=False,
            posting_config=PostingConfig(),
        )


def test_post_event_propagates_lemmy_error_on_create_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If post creation fails, ``post_event`` propagates LemmyError."""
    fake_lemmy = MagicMock()

    def fake_create_event_post(*_args: object, **_kwargs: object) -> None:
        msg = "cannot create"
        raise posting.LemmyError(msg)

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    with pytest.raises(posting.LemmyError, match="cannot create"):
        posting.post_event(
            event,
            _make_lemmy_config(),
            silence=False,
            posting_config=PostingConfig(),
        )


def test_post_event_propagates_lemmy_error_on_upload_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """If image upload fails, ``post_event`` propagates LemmyError."""
    event.imgSrc = "/images/foo.jpg"
    fake_lemmy = MagicMock()
    db = _make_database_with_image()
    uploaded_files: list[Path] = []

    def fake_upload_img(_lemmy: object, file_name: str) -> str:
        uploaded_files.append(Path(file_name))
        assert uploaded_files[-1].is_file()
        msg = "cannot upload"
        raise posting.LemmyError(msg)

    monkeypatch.setattr(posting.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)

    with pytest.raises(posting.LemmyError, match="cannot upload"):
        posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=db,
            silence=False,
            posting_config=PostingConfig(),
        )

    assert not uploaded_files[0].exists()
    assert not any(tmp_path.iterdir())


def test_post_event_cleans_up_temporary_image_on_unexpected_upload_error(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """An unexpected upload error must not leave a temporary image behind."""
    event.imgSrc = "/images/foo.jpg"
    fake_lemmy = MagicMock()
    db = _make_database_with_image()
    uploaded_file: dict[str, Path] = {}

    def fake_upload_img(_lemmy: object, file_name: str) -> str:
        uploaded_file["path"] = Path(file_name)
        assert uploaded_file["path"].is_file()
        msg = "unexpected upload failure"
        raise RuntimeError(msg)

    monkeypatch.setattr(posting.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)

    with pytest.raises(RuntimeError, match="unexpected upload failure"):
        posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=db,
            silence=True,
            posting_config=PostingConfig(),
        )

    assert not uploaded_file["path"].exists()
    assert not any(tmp_path.iterdir())


def test_post_event_does_not_upload_if_img_url_already_set(
    event: Event,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If the view already has an ``img_url``, the image is not uploaded."""
    event.imgSrc = "/images/foo.jpg"
    fake_lemmy = MagicMock()

    # The view already has an img_url.
    view = SimpleNamespace(
        __dict__={"extended": True, "images": True},
        extended=SimpleNamespace(
            img_url="https://lemmy.ml/pictrs/image/old.jpg"
        ),
        images=[SimpleNamespace(img=b"fake-image-bytes")],
    )
    db = MagicMock()
    db.get_view_by_id.return_value = view

    def fake_upload_img(_lemmy: object, _file_name: str) -> str:
        upload_calls["n"] += 1
        return "https://lemmy.ml/pictrs/image/new.jpg"

    def fake_create_event_post(
        *_args: object, **_kwargs: object
    ) -> dict[str, Any]:
        return {"post_view": {"post": {"ap_id": "https://lemmy.ml/post/1"}}}

    monkeypatch.setattr(posting, "login", lambda *_a, **_kw: fake_lemmy)
    monkeypatch.setattr(posting, "upload_img", fake_upload_img)
    monkeypatch.setattr(posting, "create_event_post", fake_create_event_post)

    for silence in [True, False]:
        upload_calls = {"n": 0}
        posting.post_event(
            event,
            _make_lemmy_config(),
            database_obj=db,
            silence=silence,
            posting_config=PostingConfig(),
        )

        assert upload_calls["n"] == 0
