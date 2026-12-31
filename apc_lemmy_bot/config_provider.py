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
"""Load and publish immutable application configuration snapshots.

The provider reads external configuration only at explicit refresh or
resolution boundaries. Each provider instance owns its own snapshot and
synchronization locks. It does not depend on the command-line interface or
on global application configuration. Callers declare the required
services and individual posting settings explicitly. Only selected
settings are parsed and validated; posting fields that are not required retain
their built-in defaults.

The source precedence is configuration file, environment variables, then
built-in defaults. Invocation-specific values have the highest priority and
are applied by :meth:`ConfigurationProvider.resolve` without being stored in
the provider's active snapshot.

Notes
-----
.. versionadded:: 0.11.0
"""

from __future__ import annotations

import os
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from pythorhead.types import LanguageType

from apc_lemmy_bot.config import (
    ApplicationConfig,
    DatabaseConfig,
    LemmyConfig,
    PostingConfig,
    SupabaseConfig,
)
from apc_lemmy_bot.exceptions import (
    ConfigurationError,
    ConfigurationFileSourceNotImplementedError,
    ConfigurationNotLoadedError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = [
    "ApplicationConfigRequirements",
    "ConfigurationError",
    "ConfigurationFileSource",
    "ConfigurationFileSourceNotImplementedError",
    "ConfigurationNotLoadedError",
    "ConfigurationProvider",
    "UnimplementedConfigurationFileSource",
]

_CONFIGURATION_SETTING_NAMES = frozenset(
    {
        "APC_SUPABASE_URL",
        "APC_SUPABASE_KEY",
        "APC_BASE_EVENT_URL",
        "APC_BASE_EVENT_IMG_URL",
        "APC_LEMMY_INSTANCE",
        "APC_LEMMY_USER",
        "APC_LEMMY_PASSWORD",
        "APC_LEMMY_COMMUNITY",
        "APC_LOCAL_DATABASE",
        "APC_DELAY",
        "APC_LANGCODE",
    }
)


@dataclass(frozen=True, slots=True)
class ApplicationConfigRequirements:
    """Describe the configuration required by one logical operation.

    Parameters
    ----------
    post_interval : bool, optional
        Whether to resolve ``APC_DELAY`` into
        ``PostingConfig.post_interval_seconds``. When false, the built-in
        interval is retained. The default is ``False``.
    language : bool, optional
        Whether to resolve and validate ``APC_LANGCODE`` into
        ``PostingConfig.default_language_code``. When false, the built-in
        ``None`` value is retained. The default is ``False``.
    supabase : bool, optional
        Whether Supabase connection settings are required. The default is
        ``False``.
    lemmy : bool, optional
        Whether Lemmy connection settings are required. The default is
        ``False``.
    database : bool, optional
        Whether local database settings are required. The default is
        ``False``.

    Notes
    -----
    Only selected requirements are resolved and validated. Posting settings
    that are not required retain their built-in defaults. Configuration for
    unused services is neither required nor included in the resulting
    application configuration.

    .. versionadded:: 0.11.0
    """

    post_interval: bool = False
    language: bool = False
    supabase: bool = False
    lemmy: bool = False
    database: bool = False


class ConfigurationFileSource(ABC):  # pylint: disable=too-few-public-methods
    """Define the interface for a source of file-backed configuration values.

    Implementations return a mapping whose keys are existing setting names,
    such as ``APC_SUPABASE_URL``. File values have higher priority than
    environment variables.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    @abstractmethod
    def load(self) -> Mapping[str, str]:
        """Load file-backed configuration values.

        Returns
        -------
        Mapping[str, str]
            Configuration values keyed by their setting names.
        """
        raise NotImplementedError


@dataclass(frozen=True, slots=True)
class UnimplementedConfigurationFileSource(ConfigurationFileSource):
    """Placeholder for the planned, not-yet-implemented file source.

    Parameters
    ----------
    path : Path
        The path reserved for the future configuration file.

    Notes
    -----
    The file format and default path have not been selected. Calling
    :meth:`load` raises :class:`ConfigurationFileSourceNotImplementedError`.

    .. versionadded:: 0.11.0
    """

    path: Path

    def load(self) -> Mapping[str, str]:
        """Reject requests until file-based loading is implemented.

        Raises
        ------
        ConfigurationFileSourceNotImplementedError
            Always, until the file format and loader are implemented.
        """
        raise ConfigurationFileSourceNotImplementedError(self.path)


class ConfigurationProvider:
    """Manage immutable application configuration snapshots for one instance.

    Parameters
    ----------
    environment : Mapping[str, str] or None, optional
        Environment values to read during each refresh or resolution. When
        omitted, :data:`os.environ` is consulted at call time. The default
        is ``None``.
    file_source : ConfigurationFileSource or None, optional
        Optional external configuration-file source. Supplying
        :class:`UnimplementedConfigurationFileSource` makes refresh and
        resolution fail explicitly. The default is ``None``.

    Notes
    -----
    Each instance has an independent snapshot. Refreshes and resolutions are
    explicit and serialized. A successful source-only refresh publishes a
    complete new snapshot; a failed refresh leaves the previous snapshot
    unchanged. Existing consumers retain their original immutable snapshot.

    Source precedence is configuration file, environment variables, then
    built-in defaults. :meth:`resolve` adds invocation-specific values above
    those sources. Its returned configuration is never published with the
    invocation-specific values included.

    .. versionadded:: 0.11.0
    """

    def __init__(
        self,
        *,
        environment: Mapping[str, str] | None = None,
        file_source: ConfigurationFileSource | None = None,
    ) -> None:
        """Initialize an independent provider without reading configuration."""
        # pylint: disable=wrong-spelling-in-comment
        # numpydoc ignore=PR01
        # pylint: enable=wrong-spelling-in-comment
        self._environment = environment
        self._file_source = file_source
        self._snapshot: ApplicationConfig | None = None
        self._refresh_lock = threading.Lock()
        self._snapshot_lock = threading.Lock()

    @property
    def snapshot(self) -> ApplicationConfig:
        """Return the latest successfully published configuration snapshot.

        Raises
        ------
        ConfigurationNotLoadedError
            If :meth:`refresh` or :meth:`resolve` has not published a valid
            source-derived snapshot yet.

        Notes
        -----
        .. versionadded:: 0.11.0
        """
        with self._snapshot_lock:
            if self._snapshot is None:
                raise ConfigurationNotLoadedError()
            return self._snapshot

    def refresh(
        self,
        requirements: ApplicationConfigRequirements | None = None,
    ) -> ApplicationConfig:
        """Load external sources and publish a source-derived snapshot.

        Parameters
        ----------
        requirements : ApplicationConfigRequirements or None, optional
            The services and individual posting settings required by the
            logical operation. When omitted, no optional service or
            posting setting is resolved.

        Returns
        -------
        ApplicationConfig
            The newly published immutable snapshot.

        Raises
        ------
        ConfigurationError
            If a selected setting is missing or invalid.
        ConfigurationFileSourceNotImplementedError
            If the configured file source has no implemented loader.

        Notes
        -----
        File values take precedence over environment variables. A failed
        refresh never replaces the previously published snapshot.
        Environment values are read anew on every call.

        .. versionadded:: 0.11.0
        """
        selected = requirements or ApplicationConfigRequirements()

        with self._refresh_lock:
            values = self._load_source_values()
            candidate = self._build_config(values, selected)
            self._publish_snapshot(candidate)
            return candidate

    def resolve(
        self,
        requirements: ApplicationConfigRequirements,
        *,
        overrides: Mapping[str, str | int] | None = None,
    ) -> ApplicationConfig:
        """Build an invocation-specific configuration using all precedence levels.

        Parameters
        ----------
        requirements : ApplicationConfigRequirements
            The services and individual posting settings required by this
            invocation.
        overrides : Mapping[str, str or int] or None, optional
            Explicit values supplied for this invocation, keyed by the same
            setting names as the environment variables. Include only options
            explicitly supplied by the caller. The default is ``None``.

        Returns
        -------
        ApplicationConfig
            A new immutable configuration for the current invocation. Explicit
            values are included in this object but are not stored in the
            provider's active snapshot.

        Raises
        ------
        ConfigurationError
            If an override name is unknown or a selected setting is missing
            or invalid after applying precedence.
        ConfigurationFileSourceNotImplementedError
            If the configured file source has no implemented loader.

        Notes
        -----
        Values are resolved in this order: explicit overrides, configuration
        file, environment variables, and built-in defaults. The provider also
        publishes the source-derived configuration when it is independently
        valid. If source values are incomplete but explicit values make this
        invocation valid, the prior provider snapshot is preserved.

        .. versionadded:: 0.11.0
        """
        selected_overrides = _normalize_overrides(overrides)

        with self._refresh_lock:
            source_values = self._load_source_values()
            effective_values = dict(source_values)
            effective_values.update(selected_overrides)
            effective_config = self._build_config(
                effective_values, requirements
            )

            if selected_overrides:
                source_config: ApplicationConfig | None
                try:
                    source_config = self._build_config(
                        source_values, requirements
                    )
                except ConfigurationError:
                    # Invocation overrides can complete an otherwise partial
                    # configuration without changing the active source snapshot.
                    source_config = None
                if source_config is not None:
                    self._publish_snapshot(source_config)
            else:
                self._publish_snapshot(effective_config)

            return effective_config

    def _load_source_values(self) -> dict[str, str]:
        """Read environment and file values using the agreed source order."""
        values = dict(
            os.environ if self._environment is None else self._environment
        )
        if self._file_source is not None:
            values.update(self._file_source.load())
        return values

    def _publish_snapshot(self, candidate: ApplicationConfig) -> None:
        """Atomically publish a fully constructed source-derived snapshot."""
        with self._snapshot_lock:
            self._snapshot = candidate

    @staticmethod
    def _build_config(
        values: Mapping[str, str],
        requirements: ApplicationConfigRequirements,
    ) -> ApplicationConfig:
        """Build the requested service settings without resolving unused ones."""
        posting = _build_posting_config(
            values,
            post_interval=requirements.post_interval,
            language=requirements.language,
        )
        supabase = (
            _build_supabase_config(values) if requirements.supabase else None
        )
        lemmy = _build_lemmy_config(values) if requirements.lemmy else None
        database = (
            _build_database_config(values) if requirements.database else None
        )

        return ApplicationConfig(
            posting=posting,
            supabase=supabase,
            lemmy=lemmy,
            database=database,
        )


def _normalize_overrides(
    overrides: Mapping[str, str | int] | None,
) -> dict[str, str]:
    """Validate and normalize invocation-specific setting overrides."""
    if overrides is None:
        return {}

    unknown_names = sorted(
        set(overrides).difference(_CONFIGURATION_SETTING_NAMES)
    )
    if unknown_names:
        raise ConfigurationError.unknown_overrides(unknown_names)

    normalized: dict[str, str] = {}
    for name, value in overrides.items():
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ConfigurationError.invalid_setting(
                name,
                "must be supplied as a string or integer override",
            )
        normalized[name] = str(value)
    return normalized


def _optional_setting(values: Mapping[str, str], name: str) -> str | None:
    """Return a non-empty setting, normalized for surrounding whitespace."""
    value = values.get(name)
    if value is None or not value.strip():
        return None
    return value.strip()


def _required_setting(
    values: Mapping[str, str],
    name: str,
    *,
    preserve_whitespace: bool = False,
) -> str:
    """Return a required setting or raise an error without exposing its value."""
    value = values.get(name)
    if value is None or not value.strip():
        raise ConfigurationError.missing_setting(name)
    return value if preserve_whitespace else value.strip()


def _validate_http_url(value: str, name: str) -> str:
    """Validate and return an absolute HTTP(S) URL."""
    normalized = value.strip()
    try:
        parsed = urlsplit(normalized)
    except ValueError as error:
        raise ConfigurationError.invalid_setting(
            name,
            "must be an absolute HTTP(S) URL",
        ) from error

    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ConfigurationError.invalid_setting(
            name,
            "must be an absolute HTTP(S) URL",
        )
    return normalized


def _build_posting_config(
    values: Mapping[str, str],
    *,
    post_interval: bool,
    language: bool,
) -> PostingConfig:
    """Build posting settings, resolving only the selected setting groups.

    Parameters
    ----------
    values : Mapping[str, str]
        The merged external and invocation-specific configuration values.
    post_interval : bool
        Whether to resolve and validate ``APC_DELAY``.
    language : bool
        Whether to resolve and validate ``APC_LANGCODE``.

    Returns
    -------
    PostingConfig
        Posting settings with built-in defaults for fields not requested.
    """
    defaults = PostingConfig()

    return PostingConfig(
        post_interval_seconds=(
            _build_post_interval(values)
            if post_interval
            else defaults.post_interval_seconds
        ),
        default_language_code=(
            _build_language_code(values) if language else None
        ),
    )


def _build_post_interval(values: Mapping[str, str]) -> int:
    """Resolve and validate the publication interval.

    Parameters
    ----------
    values : Mapping[str, str]
        The configuration values to inspect.

    Returns
    -------
    int
        The configured interval in seconds, or the built-in default.

    Raises
    ------
    ConfigurationError
        If ``APC_DELAY`` is not a non-negative integer.
    """
    setting_name = "APC_DELAY"
    if (value := _optional_setting(values, setting_name)) is None:
        return PostingConfig().post_interval_seconds

    try:
        delay = int(value)
    except ValueError as error:
        raise ConfigurationError.invalid_setting(
            setting_name,
            "must be an integer",
        ) from error

    if delay < 0:
        raise ConfigurationError.invalid_setting(
            setting_name,
            "must not be negative",
        )

    return delay


def _build_language_code(values: Mapping[str, str]) -> str | None:
    """Resolve, normalize and validate the configured language code.

    Parameters
    ----------
    values : Mapping[str, str]
        The configuration values to inspect.

    Returns
    -------
    str or None
        The normalized ``Pythorhead`` language name, or ``None`` when unset.

    Raises
    ------
    ConfigurationError
        If ``APC_LANGCODE`` is not supported by ``Pythorhead``.
    """
    setting_name = "APC_LANGCODE"
    if (value := _optional_setting(values, setting_name)) is None:
        return None

    try:
        return str(LanguageType[value.upper()].name)
    except KeyError as error:
        raise ConfigurationError.invalid_setting(
            setting_name,
            "must be a language code supported by Pythorhead",
        ) from error


def _build_supabase_config(values: Mapping[str, str]) -> SupabaseConfig:
    """Build and validate required Supabase connection settings."""
    url = _validate_http_url(
        _required_setting(values, "APC_SUPABASE_URL"),
        "APC_SUPABASE_URL",
    )
    key = _required_setting(
        values,
        "APC_SUPABASE_KEY",
        preserve_whitespace=True,
    )
    base_event_url = _optional_setting(values, "APC_BASE_EVENT_URL")
    base_event_img_url = _optional_setting(values, "APC_BASE_EVENT_IMG_URL")

    if base_event_url is not None:
        base_event_url = _validate_http_url(
            base_event_url, "APC_BASE_EVENT_URL"
        )
    if base_event_img_url is not None:
        base_event_img_url = _validate_http_url(
            base_event_img_url,
            "APC_BASE_EVENT_IMG_URL",
        )

    return SupabaseConfig(
        url=url,
        key=key,
        base_event_url=base_event_url,
        base_event_img_url=base_event_img_url,
    )


def _build_lemmy_config(values: Mapping[str, str]) -> LemmyConfig:
    """Build and validate required Lemmy connection settings."""
    instance = (
        _optional_setting(values, "APC_LEMMY_INSTANCE") or "https://lemmy.ml"
    )
    instance = _validate_http_url(instance, "APC_LEMMY_INSTANCE")

    return LemmyConfig(
        instance=instance,
        user=_required_setting(values, "APC_LEMMY_USER"),
        password=_required_setting(
            values,
            "APC_LEMMY_PASSWORD",
            preserve_whitespace=True,
        ),
        community=_required_setting(values, "APC_LEMMY_COMMUNITY"),
    )


def _build_database_config(values: Mapping[str, str]) -> DatabaseConfig:
    """Build local database settings, retaining the built-in SQLite default."""
    url = _optional_setting(values, "APC_LOCAL_DATABASE")
    return DatabaseConfig(url=url or DatabaseConfig().url)
