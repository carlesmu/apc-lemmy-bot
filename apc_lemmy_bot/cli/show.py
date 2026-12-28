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
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""apc_lemmy_bot.cli show module."""

import datetime
import logging
from typing import Annotated

import typer

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.cli.formatting import format_event
from apc_lemmy_bot.config import SupabaseConfig
from apc_lemmy_bot.event import get_dated_events

from . import app, callbacks, common

__all__ = ["show"]

logger = logging.getLogger(__name__)


@app.command()
def show(
    date: common.ArgDate = common.val_date,
    supabase_url: common.OptSupabaseUrl = common.val_supabase_url,
    supabase_key: common.OptSupabaseKey = common.val_supabase_key,
    base_event_url: common.OptBaseEventUrl = common.val_base_event_url,
    base_event_img_url: common.OptBaseEventImgUrl = common.val_base_event_img_url,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format [json | txt | none]. Only useful with SHOW",
            show_default=True,
            callback=callbacks.output_format,
        ),
    ] = "txt",
    langcode: common.OptLangcode = common.val_langcode,
    silence: common.OptSilence = common.SILENCE,
    version: common.OptVersion = common.VERSION,
) -> None:
    """Show a day's events stored in a supabase database."""
    _ = version  # unused variable required for the command line

    apc_lb_conf.supabase.url = supabase_url
    apc_lb_conf.supabase.key = supabase_key
    apc_lb_conf.supabase.base_event_url = base_event_url
    apc_lb_conf.supabase.base_event_img_url = base_event_img_url

    if not silence:
        d_str = (
            datetime.datetime.strptime(date, "%Y-%m-%d")
            .astimezone(None)
            .strftime("%d %B")
        )
        logger.info("Fetching events for date %s:", d_str)

    supabase_config = SupabaseConfig(
        url=supabase_url,
        key=supabase_key,
        base_event_url=base_event_url,
        base_event_img_url=base_event_img_url,
    )
    events = get_dated_events(
        supabase_config,
        date=datetime.datetime.strptime(date, "%Y-%m-%d").astimezone(None),
        force_langcode=None if langcode == "" else langcode,
    )

    for event in events:
        format_event(event, output_format)

    if not silence:
        logger.info("%d fetched.", len(events))
