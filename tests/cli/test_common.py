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

from apc_lemmy_bot.cli import common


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


def test_val_silence_default() -> None:
    """The default silence is False."""
    assert common.val_silence is False


def test_val_version_default() -> None:
    """The default version is False."""
    assert common.val_version is False
