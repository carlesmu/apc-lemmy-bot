#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: DeepSeek (2026-12) (https://deepseek.com)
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
"""Formatting helpers for the apc_lemmy_bot ``CLI``."""

import typer

from apc_lemmy_bot.event import Event

__all__ = ["format_event"]


def format_event(event: Event, fmt: str) -> None:
    """
    Print an event in the given format.

    Parameters
    ----------
    event : Event
        The event to print.
    ``fmt`` : str
        The output format: ``json``, ``txt`` or ``none``.

    Raises
    ------
    ``typer.BadParameter``
        If the format is not recognized.
    """
    match fmt:
        case "json":
            print(event.json())
        case "txt":
            print(event.get_content())
        case "none":
            pass
        case _:
            msg = f"Unrecognized format {fmt!r}"
            raise typer.BadParameter(msg)
