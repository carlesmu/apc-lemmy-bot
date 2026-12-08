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

from . import callbacks


def _env_or_conf(env_var: str, conf_value: str | None) -> str:
    """
    Read a value from an environment variable or a config value.

    Parameters
    ----------
    env_var : str
        The name of the environment variable.
    conf_value : str or None
        The config value to use as a fallback.

    Returns
    -------
    str
        The value, or an empty string if neither is set.
    """
    return os.environ.get(env_var) or conf_value or ""


val_date: str = (
    datetime.datetime.now(tz=datetime.UTC)
    .astimezone(None)
    .strftime("%Y-%m-%d")
)
arg_date = Annotated[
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
opt_supabase_url = Annotated[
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
opt_supabase_key = Annotated[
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
opt_base_event_url = Annotated[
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
opt_base_event_img_url = Annotated[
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
opt_langcode = Annotated[
    str,
    typer.Option(
        "--langcode",
        help="The language code of the event in ISO 639 format",
        callback=callbacks.langcode,
        show_default=True,
        envvar="APC_LANGCODE",
    ),
]

val_silence: bool = False
opt_silence = Annotated[
    bool,
    typer.Option(
        "--silence",
        "-s",
        help="Don't print extra information.",
        callback=callbacks.silence,
        is_eager=True,
    ),
]

val_version: bool = False
opt_version = Annotated[
    bool,
    typer.Option(
        "--version",
        help="Show program version and exit.",
        callback=callbacks.version,
        is_eager=True,
    ),
]
