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
"""Tests for immutable configuration models."""

from dataclasses import FrozenInstanceError

import pytest

from apc_lemmy_bot.config import SupabaseConfig


def test_supabase_config_stores_explicit_values() -> None:
    """Store the supplied Supabase configuration values."""
    config = SupabaseConfig(
        url="https://project.example",
        key="secret-key",
        base_event_url="https://events.example/",
        base_event_img_url="https://images.example/",
    )

    assert config.url == "https://project.example"
    assert config.key == "secret-key"
    assert config.base_event_url == "https://events.example/"
    assert config.base_event_img_url == "https://images.example/"


def test_supabase_config_defaults_base_urls_to_none() -> None:
    """Allow Supabase configuration without base URLs."""
    config = SupabaseConfig(
        url="https://project.example",
        key="secret-key",
    )

    assert config.base_event_url is None
    assert config.base_event_img_url is None


def test_supabase_config_is_immutable() -> None:
    """Prevent changes to configuration after construction."""
    config = SupabaseConfig(
        url="https://project.example",
        key="secret-key",
    )

    with pytest.raises(FrozenInstanceError):
        config.url = "https://other.example"  # type: ignore[misc]


def test_supabase_config_uses_slots() -> None:
    """Prevent dynamic instance attributes."""
    config = SupabaseConfig(
        url="https://project.example",
        key="secret-key",
    )

    assert not hasattr(config, "__dict__")


def test_supabase_config_repr_hides_access_key() -> None:
    """Do not expose the access key in the object representation."""
    config = SupabaseConfig(
        url="https://project.example",
        key="secret-key",
    )

    assert "secret-key" not in repr(config)
