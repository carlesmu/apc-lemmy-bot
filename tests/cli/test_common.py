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
"""Tests for the apc_lemmy_bot.cli.common module."""

import datetime
from unittest.mock import patch

from apc_lemmy_bot.cli import common
from apc_lemmy_bot.cli.common import fetch_dated_events
from apc_lemmy_bot.config import SupabaseConfig


def test_val_supabase_url_default() -> None:
    """The default supabase URL is empty."""
    assert common.val_supabase_url == ""


def test_val_supabase_key_default() -> None:
    """The default supabase key is empty."""
    assert common.val_supabase_key == ""


def test_val_base_event_url_default() -> None:
    """The default base event URL is empty."""
    assert common.val_base_event_url == ""


def test_val_base_event_img_url_default() -> None:
    """The default base event image URL is empty."""
    assert common.val_base_event_img_url == ""


def test_val_local_database_default() -> None:
    """The default local database URL is the one from the config."""
    assert common.val_local_database == "sqlite:///apc_database.db"


def test_val_lemmy_user_default() -> None:
    """The default Lemmy user is empty (no personal defaults)."""
    assert common.val_lemmy_user == ""


def test_val_lemmy_password_default() -> None:
    """The default Lemmy password is empty."""
    assert common.val_lemmy_password == ""


def test_val_lemmy_community_default() -> None:
    """The default Lemmy community is empty (no personal defaults)."""
    assert common.val_lemmy_community == ""


def test_val_lemmy_instance_default() -> None:
    """The default Lemmy instance is the one from the config."""
    assert common.val_lemmy_instance == "https://lemmy.ml"


def test_val_langcode_default() -> None:
    """The default langcode is empty."""
    assert common.val_langcode == ""


def test_silence_default() -> None:
    """The default silence is False."""
    assert common.SILENCE is False


def test_version_default() -> None:
    """The default version is False."""
    assert common.VERSION is False


def test_parse_cli_date_returns_local_time_aware_datetime() -> None:
    """Parse the CLI date using the local timezone."""
    expected = datetime.datetime(2026, 12, 4).astimezone(None)

    assert common.parse_cli_date("2026-12-04") == expected


def test_fetch_dated_events_converts_cli_options() -> None:
    """Convert the CLI date and language before fetching events."""
    config = SupabaseConfig(
        url="https://project.example",
        key="test-key",
    )
    expected_date = datetime.datetime(2026, 12, 4).astimezone(None)

    with patch(
        "apc_lemmy_bot.cli.common.get_dated_events",
        return_value=[],
    ) as get_events:
        result = fetch_dated_events(config, "2026-12-04", "ca")

    assert result == []
    get_events.assert_called_once_with(
        config,
        date=expected_date,
        force_langcode="ca",
    )


def test_fetch_dated_events_converts_empty_language() -> None:
    """Pass None when the CLI language option is empty."""
    config = SupabaseConfig(
        url="https://project.example",
        key="test-key",
    )

    with patch(
        "apc_lemmy_bot.cli.common.get_dated_events",
        return_value=[],
    ) as get_events:
        fetch_dated_events(config, "2026-12-04", "")

    get_events.assert_called_once()
    assert get_events.call_args.kwargs["force_langcode"] is None
