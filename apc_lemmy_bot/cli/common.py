#    Copyright (C) 2023-2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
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
"""apc_lemmy_bot.cli common module."""

import datetime
import os
from typing import Annotated

import typer

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.config import SupabaseConfig
from apc_lemmy_bot.event import Event, get_dated_events

from . import callbacks


def _env_or_conf(env_var: str, conf_value: str | None) -> str:
    """
    Read a value from an environment variable or a ``config`` value.

    Parameters
    ----------
    env_var : str
        The name of the environment variable.
    conf_value : str or None
        The ``config`` value to use as a fallback.

    Returns
    -------
    str
        The value, or an empty string if neither is set.
    """
    return os.environ.get(env_var) or conf_value or ""


def parse_cli_date(date: str) -> datetime.datetime:
    """
    Parse a ``CLI`` date into a local-time-aware datetime.

    Parameters
    ----------
    date : str
        The requested date in ``YYYY-MM-DD`` format.

    Returns
    -------
    datetime.datetime
        The parsed date with the local timezone.

    Notes
    -----

    .. versionadded:: 0.11.0
    """
    return datetime.datetime.strptime(date, "%Y-%m-%d").astimezone(None)


def fetch_dated_events(
    supabase_config: SupabaseConfig,
    date: str,
    langcode: str,
) -> list[Event]:
    """
    Fetch dated events using the command-line date and language options.

    Convert the date string to a local-time-aware datetime and normalize
    an empty language code to ``None`` before retrieving the events.

    Parameters
    ----------
    supabase_config : SupabaseConfig
        The explicit Supabase connection and URL configuration.
    date : str
        The requested date in ``YYYY-MM-DD`` format.
    langcode : str
        The requested language code, or an empty string for no override.

    Returns
    -------
    list[Event]
        The events returned by Supabase for the requested date.

    Notes
    -----

    .. versionadded:: 0.11.0
    """
    event_date = parse_cli_date(date)
    return get_dated_events(
        supabase_config,
        date=event_date,
        force_langcode=None if langcode == "" else langcode,
    )


val_date: str = (
    datetime.datetime.now(tz=datetime.UTC)
    .astimezone(None)
    .strftime("%Y-%m-%d")
)
ArgDate = Annotated[
    str,
    typer.Argument(
        help="The date to look for ephemerides [Format: YYYY-MM-DD].",
        callback=callbacks.date,
        show_default=True,
    ),
]

val_supabase_url: str = _env_or_conf(
    "APC_SUPABASE_URL", apc_lb_conf.supabase.url
)
OptSupabaseUrl = Annotated[
    str,
    typer.Option(
        "--sb-url",
        "-u",
        rich_help_panel="Supabase options",
        help="Url of the supabase database.",
        callback=callbacks.url,
        show_default=True,
        envvar="APC_SUPABASE_URL",
    ),
]

val_supabase_key: str = _env_or_conf(
    "APC_SUPABASE_KEY", apc_lb_conf.supabase.key
)
OptSupabaseKey = Annotated[
    str,
    typer.Option(
        "--sb-key",
        "-k",
        rich_help_panel="Supabase options",
        help="Key used to access to the database.",
        callback=callbacks.supabase_key,
        show_default=False,
        envvar="APC_SUPABASE_KEY",
    ),
]

val_base_event_url: str = _env_or_conf(
    "APC_BASE_EVENT_URL", apc_lb_conf.supabase.base_event_url
)
OptBaseEventUrl = Annotated[
    str,
    typer.Option(
        "--ev-url",
        rich_help_panel="Supabase options",
        help="Base URL where where the events are shown.",
        callback=callbacks.url,
        show_default=True,
        envvar="APC_BASE_EVENT_URL",
    ),
]

val_base_event_img_url: str = _env_or_conf(
    "APC_BASE_EVENT_IMG_URL", apc_lb_conf.supabase.base_event_img_url
)
OptBaseEventImgUrl = Annotated[
    str,
    typer.Option(
        "--ev-img-url",
        rich_help_panel="Supabase options",
        help="Base URL where the images of the events are shown.",
        callback=callbacks.url,
        show_default=True,
        envvar="APC_BASE_EVENT_IMG_URL",
    ),
]

val_local_database: str = _env_or_conf(
    "APC_LOCAL_DATABASE", apc_lb_conf.database
)

val_lemmy_user: str = _env_or_conf("APC_LEMMY_USER", apc_lb_conf.lemmy.user)

val_lemmy_password: str = _env_or_conf(
    "APC_LEMMY_PASSWORD", apc_lb_conf.lemmy.password
)

val_lemmy_community: str = _env_or_conf(
    "APC_LEMMY_COMMUNITY", apc_lb_conf.lemmy.community
)

val_lemmy_instance: str = _env_or_conf(
    "APC_LEMMY_INSTANCE", apc_lb_conf.lemmy.instance
)

val_langcode: str = _env_or_conf("APC_LANGCODE", None)
OptLangcode = Annotated[
    str,
    typer.Option(
        "--langcode",
        help="The language code of the event in ISO 639 format",
        callback=callbacks.langcode,
        show_default=True,
        envvar="APC_LANGCODE",
    ),
]

SILENCE: bool = False
OptSilence = Annotated[
    bool,
    typer.Option(
        "--silence",
        "-s",
        help="Don't print extra information.",
        callback=callbacks.silence,
        is_eager=True,
    ),
]

VERSION: bool = False
OptVersion = Annotated[
    bool,
    typer.Option(
        "--version",
        help="Show program version and exit.",
        callback=callbacks.version,
        is_eager=True,
    ),
]
