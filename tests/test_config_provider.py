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
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""Tests for application configuration loading and snapshot publication."""

from collections.abc import Mapping
from pathlib import Path

import pytest

from apc_lemmy_bot.config import (
    ApplicationConfig,
    DatabaseConfig,
    LemmyConfig,
    PostingConfig,
    SupabaseConfig,
)
from apc_lemmy_bot.config_provider import (
    ApplicationConfigRequirements,
    ConfigurationError,
    ConfigurationFileSource,
    ConfigurationFileSourceNotImplementedError,
    ConfigurationNotLoadedError,
    ConfigurationProvider,
    UnimplementedConfigurationFileSource,
)


class _StaticFileSource(ConfigurationFileSource):
    """Return fixed file values to test source precedence."""

    def __init__(self, values: Mapping[str, str]) -> None:
        self.values = values

    def load(self) -> Mapping[str, str]:
        return self.values


class _SwitchableFileSource(ConfigurationFileSource):
    """Allow a file-source failure to be triggered after a successful load."""

    def __init__(self) -> None:
        self.failed = False

    def load(self) -> Mapping[str, str]:
        if self.failed:
            raise ConfigurationFileSourceNotImplementedError()
        return {}


def test_provider_requires_a_successful_initial_refresh() -> None:
    """Do not expose a snapshot before configuration has been loaded."""
    provider = ConfigurationProvider(environment={})

    with pytest.raises(ConfigurationNotLoadedError):
        _ = provider.snapshot


def test_refresh_uses_defaults_when_no_requirements_are_selected() -> None:
    """Build an application snapshot without requiring optional services."""
    provider = ConfigurationProvider(environment={})

    config = provider.refresh()

    assert config == ApplicationConfig()
    assert config.posting == PostingConfig()
    assert config.supabase is None
    assert config.lemmy is None
    assert config.database is None


def test_refresh_builds_requested_supabase_configuration() -> None:
    """Resolve Supabase only when the operation requires it."""
    provider = ConfigurationProvider(
        environment={
            "APC_SUPABASE_URL": "https://project.example",
            "APC_SUPABASE_KEY": "secret-key",
            "APC_BASE_EVENT_URL": "https://events.example/",
            "APC_BASE_EVENT_IMG_URL": "https://images.example/",
        }
    )

    config = provider.refresh(ApplicationConfigRequirements(supabase=True))

    assert config.supabase == SupabaseConfig(
        url="https://project.example",
        key="secret-key",
        base_event_url="https://events.example/",
        base_event_img_url="https://images.example/",
    )


def test_unrequested_incomplete_supabase_configuration_is_ignored() -> None:
    """Do not resolve or validate an unused, partially configured service."""
    provider = ConfigurationProvider(
        environment={"APC_SUPABASE_URL": "not-a-url"}
    )

    config = provider.refresh()

    assert config.supabase is None


def test_requested_supabase_requires_url_and_key() -> None:
    """Report missing required credentials without exposing secret values."""
    provider = ConfigurationProvider(
        environment={"APC_SUPABASE_URL": "https://project.example"}
    )

    with pytest.raises(ConfigurationError, match="APC_SUPABASE_KEY"):
        provider.refresh(ApplicationConfigRequirements(supabase=True))


def test_requested_supabase_rejects_invalid_url() -> None:
    """Validate Supabase URLs only when Supabase is selected."""
    provider = ConfigurationProvider(
        environment={
            "APC_SUPABASE_URL": "project.example",
            "APC_SUPABASE_KEY": "secret-key",
        }
    )

    with pytest.raises(ConfigurationError, match="APC_SUPABASE_URL"):
        provider.refresh(ApplicationConfigRequirements(supabase=True))


def test_requested_lemmy_uses_default_instance_and_requires_credentials() -> (
    None
):
    """Retain the established instance default and require personal settings."""
    provider = ConfigurationProvider(
        environment={
            "APC_LEMMY_USER": "bot",
            "APC_LEMMY_PASSWORD": "secret-password",
            "APC_LEMMY_COMMUNITY": "events@lemmy.example",
        }
    )

    config = provider.refresh(ApplicationConfigRequirements(lemmy=True))

    assert config.lemmy == LemmyConfig(
        instance="https://lemmy.ml",
        user="bot",
        password="secret-password",
        community="events@lemmy.example",
    )


def test_requested_lemmy_rejects_missing_credentials() -> None:
    """Require Lemmy credentials only on operations that use Lemmy."""
    provider = ConfigurationProvider(environment={})

    with pytest.raises(ConfigurationError, match="APC_LEMMY_USER"):
        provider.refresh(ApplicationConfigRequirements(lemmy=True))


def test_requested_lemmy_rejects_invalid_instance_url() -> None:
    """Validate the Lemmy instance URL only when Lemmy is selected."""
    provider = ConfigurationProvider(
        environment={
            "APC_LEMMY_INSTANCE": "lemmy.example",
            "APC_LEMMY_USER": "bot",
            "APC_LEMMY_PASSWORD": "secret-password",
            "APC_LEMMY_COMMUNITY": "events@lemmy.example",
        }
    )

    with pytest.raises(ConfigurationError, match="APC_LEMMY_INSTANCE"):
        provider.refresh(ApplicationConfigRequirements(lemmy=True))


def test_requested_database_uses_builtin_default() -> None:
    """Apply the stable SQLite URL when no database URL is supplied."""
    provider = ConfigurationProvider(environment={})

    config = provider.refresh(ApplicationConfigRequirements(database=True))

    assert config.database == DatabaseConfig()


def test_requested_database_uses_environment_url() -> None:
    """Use APC_LOCAL_DATABASE when the selected operation needs Database."""
    provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///custom.db"}
    )

    config = provider.refresh(ApplicationConfigRequirements(database=True))

    assert config.database == DatabaseConfig(url="sqlite:///custom.db")


def test_requested_posting_settings_resolve_independently() -> None:
    """Resolve the requested interval and language into PostingConfig."""
    provider = ConfigurationProvider(
        environment={"APC_DELAY": "120", "APC_LANGCODE": "en"}
    )

    config = provider.refresh(
        ApplicationConfigRequirements(post_interval=True, language=True)
    )

    assert config.posting == PostingConfig(
        post_interval_seconds=120,
        default_language_code="EN",
    )


def test_unrequested_invalid_posting_settings_are_ignored() -> None:
    """Do not parse publication settings for operations that do not use them."""
    provider = ConfigurationProvider(environment={"APC_DELAY": "invalid"})

    config = provider.refresh()

    assert config.posting == PostingConfig()


def test_requested_post_interval_rejects_non_integer_value() -> None:
    """Reject malformed delay values when the posting interval is required."""
    provider = ConfigurationProvider(environment={"APC_DELAY": "1.5"})

    with pytest.raises(ConfigurationError, match="APC_DELAY"):
        provider.refresh(ApplicationConfigRequirements(post_interval=True))


def test_requested_post_interval_rejects_negative_value() -> None:
    """Reject negative intervals when the posting interval is required."""
    provider = ConfigurationProvider(environment={"APC_DELAY": "-1"})

    with pytest.raises(ConfigurationError, match="APC_DELAY"):
        provider.refresh(ApplicationConfigRequirements(post_interval=True))


def test_file_values_take_precedence_over_environment_values() -> None:
    """Merge file values over environment values before applying defaults."""
    provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///environment.db"},
        file_source=_StaticFileSource(
            {"APC_LOCAL_DATABASE": "sqlite:///file.db"}
        ),
    )

    config = provider.refresh(ApplicationConfigRequirements(database=True))

    assert config.database == DatabaseConfig(url="sqlite:///file.db")


def test_environment_values_are_used_when_file_has_no_value() -> None:
    """Fall back to the environment when the file source omits a setting."""
    provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///environment.db"},
        file_source=_StaticFileSource({}),
    )

    config = provider.refresh(ApplicationConfigRequirements(database=True))

    assert config.database == DatabaseConfig(url="sqlite:///environment.db")


def test_file_source_placeholder_raises_explicit_error() -> None:
    """Make the unsupported file source fail rather than silently skip it."""
    source = UnimplementedConfigurationFileSource(Path("settings"))

    with pytest.raises(ConfigurationFileSourceNotImplementedError):
        source.load()


def test_requested_unimplemented_file_source_prevents_refresh() -> None:
    """Do not publish a snapshot when an explicitly selected source fails."""
    provider = ConfigurationProvider(
        environment={},
        file_source=UnimplementedConfigurationFileSource(Path("settings")),
    )

    with pytest.raises(ConfigurationFileSourceNotImplementedError):
        provider.refresh()

    with pytest.raises(ConfigurationNotLoadedError):
        _ = provider.snapshot


def test_failed_file_refresh_preserves_last_valid_snapshot() -> None:
    """Preserve the current snapshot when the configured file source fails."""
    file_source = _SwitchableFileSource()
    provider = ConfigurationProvider(environment={}, file_source=file_source)
    first = provider.refresh()

    file_source.failed = True
    with pytest.raises(ConfigurationFileSourceNotImplementedError):
        provider.refresh()

    assert provider.snapshot is first


def test_environment_is_reread_and_old_snapshots_remain_unchanged() -> None:
    """Refresh from current environment values without mutating old snapshots."""
    environ = {"APC_LOCAL_DATABASE": "sqlite:///first.db"}
    provider = ConfigurationProvider(environment=environ)
    requirements = ApplicationConfigRequirements(database=True)

    first = provider.refresh(requirements)
    environ["APC_LOCAL_DATABASE"] = "sqlite:///second.db"
    second = provider.refresh(requirements)

    assert first.database == DatabaseConfig(url="sqlite:///first.db")
    assert second.database == DatabaseConfig(url="sqlite:///second.db")
    assert provider.snapshot is second
    assert first is not second


def test_providers_own_independent_snapshots() -> None:
    """Keep independent provider instances isolated from each other."""
    first_provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///first.db"}
    )
    second_provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///second.db"}
    )
    requirements = ApplicationConfigRequirements(database=True)

    first = first_provider.refresh(requirements)
    second = second_provider.refresh(requirements)

    assert first.database == DatabaseConfig(url="sqlite:///first.db")
    assert second.database == DatabaseConfig(url="sqlite:///second.db")
    assert first_provider.snapshot is first
    assert second_provider.snapshot is second


def test_failed_refresh_preserves_last_valid_snapshot() -> None:
    """Keep the last valid snapshot when a later refresh cannot be built."""
    environ = {"APC_LOCAL_DATABASE": "sqlite:///valid.db"}
    provider = ConfigurationProvider(environment=environ)
    first = provider.refresh(ApplicationConfigRequirements(database=True))

    environ["APC_DELAY"] = "invalid"
    with pytest.raises(ConfigurationError, match="APC_DELAY"):
        provider.refresh(
            ApplicationConfigRequirements(database=True, post_interval=True)
        )

    assert provider.snapshot is first


def test_successful_refresh_replaces_the_published_snapshot() -> None:
    """Publish a new immutable snapshot only after successful validation."""
    environ = {"APC_LOCAL_DATABASE": "sqlite:///first.db"}
    provider = ConfigurationProvider(environment=environ)
    requirements = ApplicationConfigRequirements(database=True)
    first = provider.refresh(requirements)

    environ["APC_LOCAL_DATABASE"] = "sqlite:///second.db"
    second = provider.refresh(requirements)

    assert provider.snapshot is second
    assert first is not second


def test_requested_supabase_allows_missing_optional_base_urls() -> None:
    """Allow Supabase configuration without optional public event URLs."""
    provider = ConfigurationProvider(
        environment={
            "APC_SUPABASE_URL": "https://project.example",
            "APC_SUPABASE_KEY": "secret-key",
        }
    )

    config = provider.refresh(ApplicationConfigRequirements(supabase=True))

    assert config.supabase == SupabaseConfig(
        url="https://project.example",
        key="secret-key",
    )


def test_requested_supabase_rejects_malformed_ipv6_url() -> None:
    """Convert URL parser errors into configuration errors."""
    provider = ConfigurationProvider(
        environment={
            "APC_SUPABASE_URL": "https://[::1",
            "APC_SUPABASE_KEY": "secret-key",
        }
    )

    with pytest.raises(ConfigurationError, match="APC_SUPABASE_URL"):
        provider.refresh(ApplicationConfigRequirements(supabase=True))


def test_requested_language_keeps_default_post_interval() -> None:
    """Keep the built-in interval when only the language setting is required."""
    provider = ConfigurationProvider(environment={"APC_LANGCODE": "ca"})

    config = provider.refresh(ApplicationConfigRequirements(language=True))

    assert config.posting == PostingConfig(default_language_code="CA")


def test_provider_reads_process_environment_during_each_refresh(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Read the process environment at refresh time rather than construction."""
    provider = ConfigurationProvider()
    requirements = ApplicationConfigRequirements(database=True)

    monkeypatch.setenv("APC_LOCAL_DATABASE", "sqlite:///first.db")
    first = provider.refresh(requirements)

    monkeypatch.setenv("APC_LOCAL_DATABASE", "sqlite:///second.db")
    second = provider.refresh(requirements)

    assert first.database == DatabaseConfig(url="sqlite:///first.db")
    assert second.database == DatabaseConfig(url="sqlite:///second.db")


def test_resolve_applies_cli_override_before_required_setting_validation() -> (
    None
):
    """Allow invocation values to complete missing required source settings."""
    provider = ConfigurationProvider(
        environment={"APC_SUPABASE_KEY": "env-key"}
    )

    config = provider.resolve(
        ApplicationConfigRequirements(supabase=True),
        overrides={"APC_SUPABASE_URL": "https://cli.example"},
    )

    assert config.supabase == SupabaseConfig(
        url="https://cli.example",
        key="env-key",
    )
    with pytest.raises(ConfigurationNotLoadedError):
        _ = provider.snapshot


def test_resolve_applies_cli_over_file_and_environment_without_persisting_it() -> (
    None
):
    """Keep the source snapshot separate from the invocation configuration."""
    provider = ConfigurationProvider(
        environment={
            "APC_SUPABASE_URL": "https://environment.example",
            "APC_SUPABASE_KEY": "environment-key",
        },
        file_source=_StaticFileSource(
            {
                "APC_SUPABASE_URL": "https://file.example",
                "APC_SUPABASE_KEY": "file-key",
            }
        ),
    )

    invocation_config = provider.resolve(
        ApplicationConfigRequirements(supabase=True),
        overrides={"APC_SUPABASE_URL": "https://cli.example"},
    )

    assert invocation_config.supabase == SupabaseConfig(
        url="https://cli.example",
        key="file-key",
    )
    assert provider.snapshot.supabase == SupabaseConfig(
        url="https://file.example",
        key="file-key",
    )
    assert provider.snapshot is not invocation_config


def test_resolve_rejects_unknown_override_names() -> None:
    """Reject misspelled setting names instead of silently ignoring them."""
    provider = ConfigurationProvider(environment={})

    with pytest.raises(ConfigurationError, match="APC_UNKNOWN"):
        provider.resolve(
            ApplicationConfigRequirements(database=True),
            overrides={"APC_UNKNOWN": "value"},
        )


def test_resolve_rejects_unsupported_override_values() -> None:
    """Accept only string and integer values in the explicit override map."""
    provider = ConfigurationProvider(environment={})

    with pytest.raises(ConfigurationError, match="APC_LOCAL_DATABASE"):
        provider.resolve(
            ApplicationConfigRequirements(database=True),
            overrides={"APC_LOCAL_DATABASE": False},
        )


def test_failed_resolve_preserves_last_valid_source_snapshot() -> None:
    """Keep the source snapshot unchanged when invocation resolution fails."""
    provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///valid.db"}
    )
    first = provider.refresh(ApplicationConfigRequirements(database=True))

    with pytest.raises(ConfigurationError, match="APC_DELAY"):
        provider.resolve(
            ApplicationConfigRequirements(database=True, post_interval=True),
            overrides={"APC_DELAY": "invalid"},
        )

    assert provider.snapshot is first


def test_resolve_without_overrides_publishes_the_source_snapshot() -> None:
    """Publish the resolved source configuration when no invocation values exist."""
    provider = ConfigurationProvider(
        environment={"APC_LOCAL_DATABASE": "sqlite:///resolved.db"}
    )

    config = provider.resolve(ApplicationConfigRequirements(database=True))

    assert provider.snapshot is config
    assert config.database == DatabaseConfig(url="sqlite:///resolved.db")


def test_configuration_file_source_requires_load_implementation() -> None:
    """Prevent instantiation of file sources without a load implementation."""
    with pytest.raises(TypeError, match="abstract"):
        ConfigurationFileSource()  # type: ignore[abstract]


def test_requested_language_rejects_unsupported_code() -> None:
    """Reject language codes not supported by Pythorhead."""
    provider = ConfigurationProvider(environment={"APC_LANGCODE": "xxx"})

    with pytest.raises(ConfigurationError, match="APC_LANGCODE"):
        provider.refresh(ApplicationConfigRequirements(language=True))


def test_unrequested_invalid_language_is_ignored() -> None:
    """Ignore an invalid language when the operation does not require it."""
    provider = ConfigurationProvider(environment={"APC_LANGCODE": "xxx"})

    config = provider.refresh()

    assert config.posting == PostingConfig()


def test_language_requirement_ignores_invalid_post_interval() -> None:
    """Do not validate the interval when only the language is required."""
    provider = ConfigurationProvider(
        environment={"APC_DELAY": "invalid", "APC_LANGCODE": "en"}
    )

    config = provider.refresh(ApplicationConfigRequirements(language=True))

    assert config.posting == PostingConfig(default_language_code="EN")


def test_post_interval_requirement_ignores_invalid_language() -> None:
    """Do not validate the language when only the interval is required."""
    provider = ConfigurationProvider(
        environment={"APC_DELAY": "120", "APC_LANGCODE": "xxx"}
    )

    config = provider.refresh(
        ApplicationConfigRequirements(post_interval=True)
    )

    assert config.posting == PostingConfig(post_interval_seconds=120)
