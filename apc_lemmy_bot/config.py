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
"""Immutable application and service configuration models.

This module defines frozen, slotted data classes for representing application
and service settings. The models are passive value objects: they do not read
environment variables, load configuration files, or initialize service
clients. Callers provide configuration explicitly.

Notes
-----
.. versionadded:: 0.11.0
"""

from dataclasses import dataclass, field

__all__ = [
    "ApplicationConfig",
    "DatabaseConfig",
    "LemmyConfig",
    "PostingConfig",
    "SupabaseConfig",
]


@dataclass(frozen=True, slots=True)
class LemmyConfig:
    """Immutable configuration for connecting to a Lemmy instance.

    Parameters
    ----------
    instance : str
        The Lemmy instance URL.
    user : str
        The username used to authenticate.
    password : str
        The password used to authenticate. Excluded from the object
        representation.
    community : str
        The target community.
    request_timeout_seconds : float, optional
        The HTTP request timeout in seconds. The default is ``10.0``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    instance: str
    user: str
    password: str = field(repr=False)
    community: str
    request_timeout_seconds: float = 10.0


@dataclass(frozen=True, slots=True)
class PostingConfig:
    """Immutable configuration for publication behavior and timing.

    Parameters
    ----------
    post_interval_seconds : int, optional
        The interval between scheduled posts. The default is ``5400``.
    post_lookup_retry_delay_seconds : float, optional
        The delay between attempts to look up an existing post. The default
        is ``1.0``.
    network_error_recovery_delay_seconds : float, optional
        The delay before checking whether a post was created after a network
        error. The default is ``2.0``.
    post_creation_retry_delay_seconds : float, optional
        The delay before retrying post creation after a network error and a
        successful lookup confirms that no recent matching post exists.
        The default is ``5.0``.
    default_language_code : str or None, optional
        Language code used when a post does not specify one. If both this
        setting and the post language are absent or empty, Lemmy receives
        language ID ``0``, which means that no language restriction is
        specified. The default is ``None``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    post_interval_seconds: int = 5400
    post_lookup_retry_delay_seconds: float = 1.0
    network_error_recovery_delay_seconds: float = 2.0
    post_creation_retry_delay_seconds: float = 5.0
    default_language_code: str | None = None


@dataclass(frozen=True, slots=True)
class SupabaseConfig:
    """Immutable configuration for accessing Supabase event data.

    Parameters
    ----------
    url : str
        The Supabase project URL.
    key : str
        The Supabase access key. Excluded from the object representation.
    base_event_url : str or None, optional
        The base URL used to construct event URLs. The default is ``None``.
    base_event_img_url : str or None, optional
        The base URL used to construct event image URLs. The default is
        ``None``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    url: str
    key: str = field(repr=False)
    base_event_url: str | None = None
    base_event_img_url: str | None = None


@dataclass(frozen=True, slots=True)
class DatabaseConfig:
    """Immutable configuration for the local application database.

    Parameters
    ----------
    url : str, optional
        The database connection URL. The default is
        ``sqlite:///apc_database.db``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    url: str = "sqlite:///apc_database.db"


@dataclass(frozen=True, slots=True)
class ApplicationConfig:
    """Immutable collection of application and service configurations.

    Service configurations are optional because an operation only needs
    the settings of the services it actually uses. Posting settings are
    always available with their built-in defaults.

    Parameters
    ----------
    posting : PostingConfig, optional
        Publication behavior and timing settings. A new default instance
        is created for each application configuration.
    supabase : SupabaseConfig or None, optional
        Supabase connection and event URL settings. The default is
        ``None``.
    lemmy : LemmyConfig or None, optional
        Lemmy connection and authentication settings. The default is
        ``None``.
    database : DatabaseConfig or None, optional
        Local database connection settings. The default is ``None``.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    posting: PostingConfig = field(default_factory=PostingConfig)
    supabase: SupabaseConfig | None = None
    lemmy: LemmyConfig | None = None
    database: DatabaseConfig | None = None
