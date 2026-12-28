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

"""apc_lemmy_bot.cli db module."""

import datetime
import logging
from typing import Annotated, Any

import typer

import apc_lemmy_bot.database
from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.cli.formatting import format_event
from apc_lemmy_bot.config import LemmyConfig, PostingConfig, SupabaseConfig
from apc_lemmy_bot.event import Event, get_dated_events
from apc_lemmy_bot.exceptions import LemmyError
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
    ``typer.Exit``
        If the event cannot be posted.
    """
    try:
        return post_event(
            event,
            LemmyConfig(
                instance=lemmy_instance,
                user=lemmy_user,
                password=lemmy_password,
                community=lemmy_community,
            ),
            PostingConfig(),
            database_obj=database_obj,
            silence=silence,
        )
    except LemmyError as err:
        logger.exception("LemmyError occurred")
        raise typer.Exit(1) from err


def _handle_from(
    database_obj: apc_lemmy_bot.database.Database,
    from_: str,
    date_dt: datetime.datetime,
    langcode: str,
    silence: bool,
) -> None:
    """
    Fetch the events for ``date_dt`` from the requested source.

    Reads the events from Supabase (and stores them in the local
    database) or from the local database, depending on ``from_``.

    Parameters
    ----------
    database_obj : Database
        The database object where the events are stored.
    from_ : str
        The source of the events: ``"SUPABASE"`` or ``"DATABASE"``.
    date_dt : datetime.datetime
        The date to look for events.
    langcode : str
        The ISO 639-2 language code forced for the events. An empty
        string means "use the value from the event".
    silence : bool
        Whether to suppress the log messages.

    Raises
    ------
    typer.BadParameter
        If ``from_`` is not one of the expected values.

    Notes
    -----
    The Supabase settings are read from ``apc_lb_conf`` and copied into
    an immutable ``SupabaseConfig`` for the fetch operation.
    """
    match from_:
        case "SUPABASE":
            if not silence:
                d_str = date_dt.strftime("%d %B")
                logger.info("Fetching events for date %s", d_str)
            supabase_config = SupabaseConfig(
                url=apc_lb_conf.supabase.url,
                key=apc_lb_conf.supabase.key,
                base_event_url=apc_lb_conf.supabase.base_event_url,
                base_event_img_url=apc_lb_conf.supabase.base_event_img_url,
            )
            events = get_dated_events(
                supabase_config,
                date=date_dt,
                force_langcode=langcode or None,
            )
            if not silence:
                logger.info("%d fetched.", len(events))
            for event in events:
                if not silence:
                    logger.info(
                        "- %s %s: %s...",
                        database_obj.database_url,
                        event.id,
                        event.slugTitle,
                    )
                database_obj.add_event(event, silence)

        case "DATABASE":
            pass

        case _:
            msg = f"Error: unexpected FROM '{from_}'"
            raise typer.BadParameter(msg)


def _get_random_event(
    database_obj: apc_lemmy_bot.database.Database,
    date_dt: datetime.datetime,
    silence: bool,
) -> Event | None:
    """
    Select a random event for the requested date.

    Parameters
    ----------
    database_obj : Database
        The database containing the events.
    date_dt : datetime.datetime
        The date used to select the events.
    silence : bool
        Whether to suppress informational log messages.

    Returns
    -------
    Event or None
        The selected event, or ``None`` if no event is available.
    """
    views = database_obj.get_views_by_month_day(date_dt.month, date_dt.day)
    if not silence:
        logger.info(
            "%d found in the database.",
            0 if not views else len(views),
        )
    if not views:
        logger.warning(
            "There are not events for today or all has been posted."
        )
        return None

    if not (
        random_event := database_obj.get_random_dated_event(views, date_dt)
    ):
        logger.warning(
            "There are not events for today or all has been posted."
        )
    return random_event


def _handle_to_lemmy(
    database_obj: apc_lemmy_bot.database.Database,
    date_dt: datetime.datetime,
    silence: bool,
) -> None:
    """
    Post a random event to Lemmy and mark it as posted.

    Parameters
    ----------
    database_obj : Database
        The database object where the events are stored.
    date_dt : datetime.datetime
        The date to look for events.
    silence : bool
        Whether to suppress the log messages.

    Notes
    -----
    The Lemmy settings are read from the global ``apc_lb_conf``
    object, which must be set before calling this function.
    """
    if not (random_event := _get_random_event(database_obj, date_dt, silence)):
        return
    post = _create_event_post(
        random_event,
        silence,
        apc_lb_conf.lemmy.instance,
        apc_lb_conf.lemmy.user,
        apc_lb_conf.lemmy.password,
        apc_lb_conf.lemmy.community,
        database_obj,
    )
    url_ = (
        f"{post['post_view']['post']['ap_id']}"
        if post
        else f"url:{random_event.id}"
    )
    database_obj.update_posted_event(UUID(random_event.id), url_)


def _handle_to_show(
    database_obj: apc_lemmy_bot.database.Database,
    date_dt: datetime.datetime,
    output_format: str,
    silence: bool,
) -> None:
    """
    Show a random event in the requested format.

    Parameters
    ----------
    database_obj : Database
        The database object where the events are stored.
    date_dt : datetime.datetime
        The date to look for events.
    output_format : str
        The output format: ``json``, ``txt`` or ``none``.
    silence : bool
        Whether to suppress the log messages.
    """
    if not (random_event := _get_random_event(database_obj, date_dt, silence)):
        return
    format_event(random_event, output_format)


def _handle_to(
    database_obj: apc_lemmy_bot.database.Database,
    to_: str,
    date_dt: datetime.datetime,
    output_format: str,
    silence: bool,
) -> None:
    """
    Post or show a random event for ``date_dt``.

    Depending on ``to_``, the function does nothing, posts a random
    event to Lemmy (and marks it as posted in the database), or shows
    it in the requested format.

    Parameters
    ----------
    database_obj : Database
        The database object where the events are stored.
    to_ : str
        The destination: ``"DATABASE"``, ``"LEMMY"`` or ``"SHOW"``.
    date_dt : datetime.datetime
        The date to look for events.
    output_format : str
        The output format used when ``to_`` is ``"SHOW"``: ``"json"``,
        ``"txt"`` or ``"none"``.
    silence : bool
        Whether to suppress the log messages.

    Raises
    ------
    ``typer.BadParameter``
        If ``to_`` is not one of the expected values.
    """
    match to_:
        case "DATABASE":
            pass
        case "LEMMY":
            _handle_to_lemmy(database_obj, date_dt, silence)
        case "SHOW":
            _handle_to_show(database_obj, date_dt, output_format, silence)
        case _:
            msg = f"Error: unexpected TO '{to_}'"
            raise typer.BadParameter(msg)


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
    date: common.ArgDate = common.val_date,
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
    supabase_url: common.OptSupabaseUrl = common.val_supabase_url,
    supabase_key: common.OptSupabaseKey = common.val_supabase_key,
    base_event_url: common.OptBaseEventUrl = common.val_base_event_url,
    base_event_img_url: common.OptBaseEventImgUrl = common.val_base_event_img_url,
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
    langcode: common.OptLangcode = common.val_langcode,
    silence: common.OptSilence = common.SILENCE,
    version: common.OptVersion = common.VERSION,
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

    with apc_lemmy_bot.database.Database(
        database_url=database,
        echo=False,
    ) as database_obj:
        date_dt = datetime.datetime.strptime(date, "%Y-%m-%d").astimezone(None)
        _handle_from(database_obj, from_, date_dt, langcode, silence)
        _handle_to(database_obj, to_, date_dt, output_format, silence)
