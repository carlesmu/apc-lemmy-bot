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
"""Application exceptions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class LemmyError(Exception):
    """Exception raised when an operation with a Lemmy instance fails."""


class ConfigurationError(ValueError):
    """Raised when required configuration is missing or invalid.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    @classmethod
    def missing_setting(cls, name: str) -> ConfigurationError:
        """Create an error for a missing required setting.

        Parameters
        ----------
        name : str
            Name of the required configuration setting.
        """
        return cls(f"Required configuration setting {name} is missing.")

    @classmethod
    def invalid_setting(cls, name: str, reason: str) -> ConfigurationError:
        """Create an error for a setting that has an invalid value.

        Parameters
        ----------
        name : str
            Name of the invalid configuration setting.
        reason : str
            Brief explanation of the validation failure. Must not contain
            the setting's potentially sensitive value.
        """
        return cls(f"Configuration setting {name} {reason}.")

    @classmethod
    def unknown_overrides(cls, names: list[str]) -> ConfigurationError:
        """Create an error for unsupported explicit setting names.

        Parameters
        ----------
        names : list[str]
            Unsupported configuration setting names.
        """
        joined_names = ", ".join(names)
        return cls(
            f"Unsupported configuration override names: {joined_names}."
        )


class ConfigurationNotLoadedError(ConfigurationError):
    """Raised when a provider snapshot is requested before its first refresh.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    def __init__(self) -> None:
        """Initialize the missing-snapshot error."""
        super().__init__("Application configuration has not been loaded.")


class ConfigurationFileSourceNotImplementedError(NotImplementedError):
    """Raised when file-based configuration is requested before implementation.

    Parameters
    ----------
    path : Path or None, optional
        Reserved configuration-file path, when one is available. The default
        is ``None``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    def __init__(self, path: Path | None = None) -> None:
        """Initialize the unsupported-file-source error."""
        # pylint: disable=wrong-spelling-in-comment
        # numpydoc ignore=PR01
        # pylint: enable=wrong-spelling-in-comment
        path_description = f": {path}" if path is not None else ""
        super().__init__(
            f"File-based configuration is not implemented{path_description}."
        )
