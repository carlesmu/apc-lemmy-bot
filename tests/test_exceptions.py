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
"""Tests for application exceptions."""

from pathlib import Path

from apc_lemmy_bot import config_provider, lemmy
from apc_lemmy_bot.exceptions import (
    ConfigurationError,
    ConfigurationFileSourceNotImplementedError,
    ConfigurationNotLoadedError,
    LemmyError,
)
from apc_lemmy_bot.services import posting


def test_lemmy_error_is_reexported_from_legacy_modules() -> None:
    """Legacy modules expose the canonical LemmyError class."""
    assert lemmy.LemmyError is LemmyError
    assert posting.LemmyError is LemmyError
    assert "LemmyError" in lemmy.__all__
    assert "LemmyError" in posting.__all__


def test_configuration_error_factories_preserve_context() -> None:
    """Configuration error factories retain names without exposing values."""
    assert str(ConfigurationError.missing_setting("APC_DELAY")) == (
        "Required configuration setting APC_DELAY is missing."
    )
    assert (
        str(
            ConfigurationError.invalid_setting(
                "APC_DELAY", "must be an integer"
            )
        )
        == "Configuration setting APC_DELAY must be an integer."
    )
    assert (
        str(
            ConfigurationError.unknown_overrides(["APC_DELAY", "APC_LANGCODE"])
        )
        == "Unsupported configuration override names: APC_DELAY, APC_LANGCODE."
    )


def test_configuration_not_loaded_error_is_a_configuration_error() -> None:
    """A missing provider snapshot belongs to the configuration hierarchy."""
    error = ConfigurationNotLoadedError()

    assert isinstance(error, ConfigurationError)
    assert str(error) == "Application configuration has not been loaded."


def test_unimplemented_file_source_error_includes_optional_path() -> None:
    """The unsupported file-source error preserves its optional path context."""
    error = ConfigurationFileSourceNotImplementedError(Path("settings"))

    assert isinstance(error, NotImplementedError)
    assert str(error) == (
        "File-based configuration is not implemented: settings."
    )


def test_provider_reexports_canonical_configuration_exceptions() -> None:
    """The provider keeps its existing exception import surface intact."""
    assert config_provider.ConfigurationError is ConfigurationError
    assert (
        config_provider.ConfigurationNotLoadedError
        is ConfigurationNotLoadedError
    )
    assert (
        config_provider.ConfigurationFileSourceNotImplementedError
        is ConfigurationFileSourceNotImplementedError
    )
    assert "ConfigurationError" in config_provider.__all__
    assert "ConfigurationNotLoadedError" in config_provider.__all__
    assert (
        "ConfigurationFileSourceNotImplementedError" in config_provider.__all__
    )
