#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: ChatGPT [GPT-6] (2026-12)
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""Tests for the show CLI command."""

import datetime
import logging
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.cli.show import show
from apc_lemmy_bot.config import SupabaseConfig


@pytest.fixture(autouse=True)
def restore_supabase_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Restore the shared Supabase configuration after each test."""
    for attribute in ("url", "key", "base_event_url", "base_event_img_url"):
        monkeypatch.setattr(
            apc_lb_conf.supabase,
            attribute,
            getattr(apc_lb_conf.supabase, attribute),
        )


def _show_kwargs(**overrides: str | bool) -> dict[str, Any]:
    """Return a complete set of arguments for the show command."""
    kwargs: dict[str, Any] = {
        "date": "2026-12-04",
        "supabase_url": "https://project.example",
        "supabase_key": "test-key",
        "base_event_url": "https://events.example/",
        "base_event_img_url": "https://images.example/",
        "output_format": "json",
        "langcode": "",
        "silence": True,
    }
    kwargs.update(overrides)
    return kwargs


def test_show_fetches_and_formats_events(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Pass explicit Supabase configuration and format fetched events."""
    event = MagicMock()

    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events",
            return_value=[event],
        ) as get_events,
        patch("apc_lemmy_bot.cli.show.format_event") as format_event,
        caplog.at_level(logging.INFO, logger="apc_lemmy_bot.cli.show"),
    ):
        show(**_show_kwargs(silence=False, langcode="ca"))

    config = get_events.call_args.args[0]
    assert isinstance(config, SupabaseConfig)
    assert config.url == "https://project.example"
    assert config.key == "test-key"
    assert config.base_event_url == "https://events.example/"
    assert config.base_event_img_url == "https://images.example/"
    assert get_events.call_args.kwargs["date"] == (
        datetime.datetime.strptime("2026-12-04", "%Y-%m-%d").astimezone(None)
    )
    assert get_events.call_args.kwargs["force_langcode"] == "ca"
    format_event.assert_called_once_with(event, "json")
    assert "Fetching events for date" in caplog.text
    assert "1 fetched." in caplog.text


def test_show_empty_langcode_is_none() -> None:
    """Pass None when the CLI language code is empty."""
    with (
        patch(
            "apc_lemmy_bot.cli.common.get_dated_events",
            return_value=[],
        ) as get_events,
        patch("apc_lemmy_bot.cli.show.format_event") as format_event,
    ):
        show(**_show_kwargs(langcode="", silence=True))

    assert get_events.call_args.kwargs["force_langcode"] is None
    format_event.assert_not_called()
