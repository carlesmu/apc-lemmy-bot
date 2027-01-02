#    Copyright (C) 2023-2027 Carles Muñoz Gorriz <carlesmu@internautas.org>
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

"""Display events retrieved from a Supabase database.

This module implements the ``show`` command-line command. It resolves the Supabase
connection and default language for each invocation through the command-line
composition layer, retrieves events for the requested calendar date, and
formats them according to the selected output format.

When no date is supplied, the command uses the local calendar date derived
from its captured execution context. Informational logging can be disabled
with the silence option.

Notes
-----
.. versionchanged:: 0.11.0
   Resolve Supabase and language configuration through the command-line composition
   layer, use the execution context for the default date, and avoid reading
   or modifying global application configuration.
"""

import datetime
import logging
from typing import Annotated

import typer

from apc_lemmy_bot.cli.composition import compose_execution
from apc_lemmy_bot.cli.formatting import format_event
from apc_lemmy_bot.config_provider import ApplicationConfigRequirements
from apc_lemmy_bot.event import get_dated_events

from . import app, callbacks, common

__all__ = ["show"]

logger = logging.getLogger(__name__)


@app.command()
def show(
    date: common.ArgDate = None,
    supabase_url: common.OptSupabaseUrl = None,
    supabase_key: common.OptSupabaseKey = None,
    base_event_url: common.OptBaseEventUrl = None,
    base_event_img_url: common.OptBaseEventImgUrl = None,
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
    langcode: common.OptLangcode = None,
    silence: common.OptSilence = common.SILENCE,
    version: common.OptVersion = common.VERSION,
) -> None:
    """
    Show a day's events stored in a Supabase database.

    Parameters
    ----------
    date : str or None
        The requested event date in ``YYYY-MM-DD`` format. When omitted,
        the local date captured by the execution context is used.
    supabase_url : str or None
        Explicit Supabase project URL. When omitted, configured sources
        are consulted.
    supabase_key : str or None
        Explicit Supabase access key. When omitted, configured sources
        are consulted.
    base_event_url : str or None
        Optional base URL used to construct event links.
    base_event_img_url : str or None
        Optional base URL used to construct event image links.
    output_format : str, optional
        Event output format: ``json``, ``txt`` or ``none``.
        The default is ``txt``.
    langcode : str or None
        Explicit ISO 639 language code. When omitted, configured sources
        are consulted.
    silence : bool, optional
        Whether to suppress informational log messages.
        The default is ``False``.
    version : bool, optional
        Internal eager option used to display the application version.
        The default is ``False``.

    Raises
    ------
    typer.BadParameter
        If required Supabase or language configuration is missing or invalid.

    Notes
    -----
    The configuration provider resolves Supabase settings and the default
    language. Explicit command-line values take precedence over configured
    sources. The execution context is captured once for the invocation.

    .. versionchanged:: 0.11.0
       Resolve Supabase and language settings through the command-line composition
       boundary instead of reading or modifying global configuration.
       Use the execution context's local date when no date is supplied.
    """
    _ = version  # unused variable required for the command line

    execution = compose_execution(
        ApplicationConfigRequirements(supabase=True, language=True),
        overrides={
            "APC_SUPABASE_URL": supabase_url,
            "APC_SUPABASE_KEY": supabase_key,
            "APC_BASE_EVENT_URL": base_event_url,
            "APC_BASE_EVENT_IMG_URL": base_event_img_url,
            "APC_LANGCODE": langcode,
        },
    )

    supabase_config = execution.application_config.supabase
    assert supabase_config is not None

    event_date = (
        datetime.date.fromisoformat(date)
        if date is not None
        else execution.execution_context.local_date
    )

    if not silence:
        d_str = event_date.strftime("%d %B")
        logger.info("Fetching events for date %s:", d_str)

    events = get_dated_events(
        supabase_config,
        date=event_date,
        force_langcode=(
            execution.application_config.posting.default_language_code
        ),
    )

    for event in events:
        format_event(event, output_format)

    if not silence:
        logger.info("%d fetched.", len(events))
