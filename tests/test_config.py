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

from apc_lemmy_bot.config import (
    ApplicationConfig,
    DatabaseConfig,
    LemmyConfig,
    PostingConfig,
    SupabaseConfig,
)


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


def test_lemmy_config_stores_explicit_values() -> None:
    """Store the supplied Lemmy connection settings."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="secret-password",
        community="events",
        request_timeout_seconds=3.5,
    )

    assert config.instance == "https://lemmy.example"
    assert config.user == "bot"
    assert config.password == "secret-password"
    assert config.community == "events"
    assert config.request_timeout_seconds == 3.5


def test_lemmy_config_defaults_request_timeout() -> None:
    """Use the established HTTP request timeout by default."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="secret-password",
        community="events",
    )

    assert config.request_timeout_seconds == 10.0


def test_lemmy_config_is_immutable() -> None:
    """Prevent changes to Lemmy connection settings."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="secret-password",
        community="events",
    )

    with pytest.raises(FrozenInstanceError):
        config.user = "another-user"  # type: ignore[misc]


def test_lemmy_config_uses_slots() -> None:
    """Prevent dynamic instance attributes."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="secret-password",
        community="events",
    )

    assert not hasattr(config, "__dict__")


def test_lemmy_config_repr_hides_password() -> None:
    """Do not expose the password in the object representation."""
    config = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="secret-password",
        community="events",
    )

    assert "secret-password" not in repr(config)


def test_posting_config_defaults_timing_and_language() -> None:
    """Preserve the established publication timing defaults."""
    config = PostingConfig()

    assert config.post_interval_seconds == 5400
    assert config.post_lookup_retry_delay_seconds == 1.0
    assert config.network_error_recovery_delay_seconds == 2.0
    assert config.post_creation_retry_delay_seconds == 5.0
    assert config.default_language_code is None


def test_posting_config_stores_explicit_values() -> None:
    """Allow publication timing and language to be configured."""
    config = PostingConfig(
        post_interval_seconds=120,
        post_lookup_retry_delay_seconds=0.5,
        network_error_recovery_delay_seconds=1.5,
        post_creation_retry_delay_seconds=4.0,
        default_language_code="ca",
    )

    assert config.post_interval_seconds == 120
    assert config.post_lookup_retry_delay_seconds == 0.5
    assert config.network_error_recovery_delay_seconds == 1.5
    assert config.post_creation_retry_delay_seconds == 4.0
    assert config.default_language_code == "ca"


def test_posting_config_is_immutable() -> None:
    """Prevent changes to publication settings."""
    config = PostingConfig()

    with pytest.raises(FrozenInstanceError):
        config.post_interval_seconds = 60  # type: ignore[misc]


def test_posting_config_uses_slots() -> None:
    """Prevent dynamic instance attributes."""
    config = PostingConfig()

    assert not hasattr(config, "__dict__")


def test_database_config_defaults_url() -> None:
    """Use the established local SQLite database URL by default."""
    config = DatabaseConfig()
    assert config.url == "sqlite:///apc_database.db"


def test_database_config_stores_explicit_url() -> None:
    """Store an explicitly supplied database URL."""
    config = DatabaseConfig(url="sqlite:///custom.db")
    assert config.url == "sqlite:///custom.db"


def test_database_config_is_immutable() -> None:
    """Prevent changes to database configuration after construction."""
    config = DatabaseConfig()

    with pytest.raises(FrozenInstanceError):
        config.url = "sqlite:///other.db"  # type: ignore[misc]


def test_database_config_uses_slots() -> None:
    """Prevent dynamic database configuration attributes."""
    config = DatabaseConfig()
    assert not hasattr(config, "__dict__")


def test_application_config_defaults_optional_services() -> None:
    """Allow application configurations without optional integrations."""
    config = ApplicationConfig()

    assert isinstance(config.posting, PostingConfig)
    assert config.supabase is None
    assert config.lemmy is None
    assert config.database is None


def test_application_config_creates_independent_posting_defaults() -> None:
    """Create independent posting settings for each application config."""
    first = ApplicationConfig()
    second = ApplicationConfig()

    assert first.posting is not second.posting


def test_application_config_stores_explicit_configurations() -> None:
    """Keep the supplied service configuration instances."""
    posting = PostingConfig(post_interval_seconds=120)
    supabase = SupabaseConfig(
        url="https://project.example",
        key="supabase-secret",
    )
    lemmy = LemmyConfig(
        instance="https://lemmy.example",
        user="bot",
        password="lemmy-secret",
        community="events",
    )
    database = DatabaseConfig(url="sqlite:///custom.db")

    config = ApplicationConfig(
        posting=posting,
        supabase=supabase,
        lemmy=lemmy,
        database=database,
    )

    assert config.posting is posting
    assert config.supabase is supabase
    assert config.lemmy is lemmy
    assert config.database is database


def test_application_config_is_immutable() -> None:
    """Prevent changes to application configuration after construction."""
    config = ApplicationConfig()

    with pytest.raises(FrozenInstanceError):
        config.posting = PostingConfig()  # type: ignore[misc]


def test_application_config_uses_slots() -> None:
    """Prevent dynamic application configuration attributes."""
    config = ApplicationConfig()
    assert not hasattr(config, "__dict__")


def test_application_config_repr_hides_service_secrets() -> None:
    """Do not expose nested service credentials in the representation."""
    config = ApplicationConfig(
        supabase=SupabaseConfig(
            url="https://project.example",
            key="supabase-secret",
        ),
        lemmy=LemmyConfig(
            instance="https://lemmy.example",
            user="bot",
            password="lemmy-secret",
            community="events",
        ),
    )

    representation = repr(config)

    assert "supabase-secret" not in representation
    assert "lemmy-secret" not in representation
