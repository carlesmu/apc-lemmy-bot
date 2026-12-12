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

"""apc_lemmy_bot.cli db module."""

import datetime
import logging
from typing import Annotated, Any

import typer

import apc_lemmy_bot.database
from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.cli.formatting import format_event
from apc_lemmy_bot.event import Event, get_dated_events
from apc_lemmy_bot.resilient_uuid import UUID
from apc_lemmy_bot.services.posting import post_event

from . import app, callbacks, common

__all__ = ["db"]

logger = logging.getLogger(__name__)


def _create_event_post(
    event: Event,
    silence: bool,
    lemmy_instance: str,
    lemmy_user: str,
    lemmy_password: str,
    lemmy_community: str,
    database_obj: apc_lemmy_bot.database.Database,
) -> dict[Any, Any] | None:
    """
    Create a post in a Lemmy instance.

    Parameters
    ----------
    event : Event
        The event to post.
    silence : bool
        Whether to suppress output.
    lemmy_instance : str
        The Lemmy instance URL.
    lemmy_user : str
        The Lemmy user.
    lemmy_password : str
        The Lemmy user's password.
    lemmy_community : str
        The community where the post will be created.
    database_obj : Database
        The database object where the events are stored.

    Returns
    -------
    dict or None
        The post data if successful, ``None`` otherwise.

    Raises
    ------
    typer.Exit
        If the event cannot be posted.
    """
    return post_event(
        event,
        lemmy_instance,
        lemmy_user,
        lemmy_password,
        lemmy_community,
        database_obj=database_obj,
        silence=silence,
    )


@app.command()
def db(
    from_: Annotated[
        str,
        typer.Argument(
            callback=callbacks.from_,
            metavar="FROM",
            help="Where we get the events ['SUPABASE'|'DATABASE']",
        ),
    ],
    to_: Annotated[
        str,
        typer.Argument(
            callback=callbacks.to_,
            metavar="TO",
            help="Where we store the events ['DATABASE'|'LEMMY'|'SHOW']",
        ),
    ] = "SHOW",
    date: common.arg_date = common.val_date,
    database: Annotated[
        str,
        typer.Option(
            help=(
                "Local database url (Note: use a extra '/' if you want "
                "to use an absolute path)"
            ),
            envvar="APC_LOCAL_DATABASE",
        ),
    ] = common.val_local_database,
    supabase_url: common.opt_supabase_url = common.val_supabase_url,
    supabase_key: common.opt_supabase_key = common.val_supabase_key,
    base_event_url: common.opt_base_event_url = common.val_base_event_url,
    base_event_img_url: common.opt_base_event_img_url = common.val_base_event_img_url,
    lemmy_user: Annotated[
        str,
        typer.Option(
            "--lm-user",
            rich_help_panel="Lemmy",
            help="User of the lemmy instance that will post the events",
            show_default=True,
            envvar="APC_LEMMY_USER",
        ),
    ] = common.val_lemmy_user,
    lemmy_password: Annotated[
        str,
        typer.Option(
            "--lm-password",
            rich_help_panel="Lemmy",
            help="Password of the user of the lemmy instance",
            envvar="APC_LEMMY_PASSWORD",
        ),
    ] = common.val_lemmy_password,
    lemmy_community: Annotated[
        str,
        typer.Option(
            "--lm-community",
            rich_help_panel="Lemmy",
            help="Lemmy community of the instance where the events will be posted",
            envvar="APC_LEMMY_COMMUNITY",
        ),
    ] = common.val_lemmy_community,
    lemmy_instance: Annotated[
        str,
        typer.Option(
            "--lm-instance",
            rich_help_panel="Lemmy",
            help=(
                "Base URL of the lemmy instance where the events will be posted"
            ),
            callback=callbacks.url,
            show_default=True,
            envvar="APC_LEMMY_INSTANCE",
        ),
    ] = common.val_lemmy_instance,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            "-f",
            help="Output format [json | txt | none].",
            show_default=True,
            callback=callbacks.output_format,
        ),
    ] = "txt",
    langcode: common.opt_langcode = common.val_langcode,
    silence: common.opt_silence = common.val_silence,
    version: common.opt_version = common.val_version,
) -> None:
    """Store events in the database or post or show them."""
    _ = version  # unused variable required for the command line

    # Some validations
    if from_ == to_:
        msg = f"Error: FROM '{from_}' and TO '{to_}' cannot be equals"
        raise typer.BadParameter(msg)

    # The configuration:
    apc_lb_conf.supabase.url = supabase_url
    apc_lb_conf.supabase.key = supabase_key
    apc_lb_conf.supabase.base_event_url = base_event_url
    apc_lb_conf.supabase.base_event_img_url = base_event_img_url
    apc_lb_conf.lemmy.instance = lemmy_instance
    apc_lb_conf.lemmy.user = lemmy_user
    apc_lb_conf.lemmy.password = lemmy_password
    apc_lb_conf.lemmy.community = lemmy_community
    apc_lb_conf.database = database

    database_obj = apc_lemmy_bot.database.Database(
        database_url=apc_lb_conf.database,
        echo=False,
    )

    date_dt = datetime.datetime.strptime(date, "%Y-%m-%d").astimezone(None)

    match from_:
        case "SUPABASE":
            # Get the data from supabase and we store it to the database:
            if not silence:
                d_str = date_dt.strftime("%d %B")
                logger.info("Fetching events for date %s", d_str)
            events = get_dated_events(
                date=date_dt,
                url=supabase_url,
                key=supabase_key,
                base_event_url=base_event_url,
                base_event_img_url=base_event_img_url,
                force_langcode=langcode if langcode else None,
            )
            if not silence:
                logger.info("%d fetched.", len(events))
            for event in events:
                if not silence:
                    logger.info(
                        "- %s %s: %s...",
                        apc_lb_conf.database,
                        event.id,
                        event.slugTitle,
                    )
                database_obj.add_event(event, silence)

        case "DATABASE":
            pass

        case _:
            msg = f"Error: unexpected FROM '{from_}'"
            raise typer.BadParameter(msg)

    match to_:
        case "DATABASE":
            pass

        case "LEMMY":
            views = database_obj.get_views_by_month_day(
                date_dt.month,
                date_dt.day,
            )
            if not silence:
                logger.info(
                    "%d found in the database.",
                    0 if not views else len(views),
                )
            random_event = None
            if views:
                random_event = database_obj.get_random_dated_event(
                    views,
                    date_dt,
                )
            if not random_event:
                logger.warning(
                    "There are not events for today or all has been posted."
                )
            else:
                post = _create_event_post(
                    random_event,
                    silence,
                    lemmy_instance,
                    lemmy_user,
                    lemmy_password,
                    lemmy_community,
                    database_obj,
                )
                url_ = (
                    f"{post['post_view']['post']['ap_id']}"
                    if post
                    else f"url:{random_event.id}"
                )
                database_obj.update_posted_event(UUID(random_event.id), url_)

        case "SHOW":
            views = database_obj.get_views_by_month_day(
                date_dt.month,
                date_dt.day,
            )
            if not silence:
                logger.info(
                    "%d found in the database.",
                    0 if not views else len(views),
                )
            random_event = None
            if views:
                random_event = database_obj.get_random_dated_event(
                    views,
                    date_dt,
                )
            if not random_event:
                logger.warning(
                    "There are not events for today or all has been posted."
                )
            else:
                format_event(random_event, output_format)

        case _:
            msg = f"Error: unexpected TO '{to_}'"
            raise typer.BadParameter(msg)
