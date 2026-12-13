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

"""apc_lemmy_bot ``cli.callbacks`` module."""

import datetime
from urllib.parse import urlparse

import typer
from pythorhead.types import LanguageType

from apc_lemmy_bot import __app__, __version__

__all__ = [
    "date",
    "from_",
    "langcode",
    "output_format",
    "silence",
    "supabase_key",
    "to_",
    "url",
    "version",
]


def date(input_date: str) -> str:
    """
    Validate a date argument.

    Parameters
    ----------
    input_date : str
        The date to validate, in ``YYYY-MM-DD`` format.

    Returns
    -------
    str
        The date in ``YYYY-MM-DD`` format.

    Raises
    ------
    ``typer.BadParameter``
        If the date is not in the expected format.
    """
    if not input_date:
        return (
            datetime.datetime.now(tz=datetime.UTC)
            .astimezone(None)
            .strftime("%Y-%m-%d")
        )
    try:
        return (
            datetime.datetime.strptime(input_date, "%Y-%m-%d")
            .astimezone(None)
            .strftime(
                "%Y-%m-%d",
            )
        )
    except ValueError as err:
        msg = f"{err}"
        raise typer.BadParameter(msg) from err


def from_(value: str) -> str:
    """
    Validate the FROM argument.

    Parameters
    ----------
    value : str
        the source of the events. Right values are: **SUPABASE** and
        **DATABASE**.

    Returns
    -------
    str
        The FROM argument in upper case.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the input.
    """
    if (val := value.upper()) in {"SUPABASE", "DATABASE"}:
        return val
    msg = f"It should be 'SUPABASE' or 'DATABASE', not '{value}'"
    raise typer.BadParameter(msg)


def langcode(value: str | None) -> str | None:
    """
    Validate the ``--langcode`` option.

    It should have format ``XX`` or ``None``.

    Parameters
    ----------
    value : str | None
        The language code in ISO 639 format or None for no language code.

    Returns
    -------
    str | None
        The validated language code or None if that was the input.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the language code.
    """
    if value is None:
        return None
    try:
        return str(LanguageType[value.upper()].name)
    except KeyError as exc:
        msg = f"KeyError: Langcode '{value}' undefined in Pythorhead"
        raise typer.BadParameter(msg) from exc


def output_format(value: str) -> str:
    """
    Validate the --format option.

    It should be ``'json'``, ``'txt'`` or ``'none'``.

    Parameters
    ----------
    value : str
        the format option.

    Returns
    -------
    str
        the output format in lower case.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the option.
    """
    if value.lower() not in {"json", "txt", "none"}:
        msg = f"Not recognized '{value}'"
        raise typer.BadParameter(msg)
    return value.lower()


def supabase_key(context: typer.Context, value: str) -> str:
    """
    Validate the ``--sb-key`` option.

    Parameters
    ----------
    context : ``typer.Context``
        The context of the command.
    value : str
        The SUPABASE key.

    Returns
    -------
    str
        The SUPABASE key.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the option.
    """
    # In the db option not originated from SUPABASE the SUPABASE parameters are
    # optional:
    if (
        context.info_name == "db"  # pylint: disable=R2004  # magic-value-comparison
        # pylint: disable=R2004  # magic-value-comparison
        and context.params["from_"] != "SUPABASE"
        and not value
    ):
        return value

    if not value.strip():
        msg = f"Cannot process supabase empty key '{value}'"
        raise typer.BadParameter(msg)
    return value


def to_(value: str) -> str:
    """
    Validate the TO argument.

    Parameters
    ----------
    value : str
        the destination of the events. Right values are: **DATABASE**,
        **LEMMY** or **SHOW**

    Returns
    -------
    str
        The TO argument in upper case.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the option.
    """
    if (val := value.upper()) in {"DATABASE", "LEMMY", "SHOW"}:
        return val
    msg = f"It should be 'DATABASE', 'LEMMY' or 'SHOW', not '{value}'"
    raise typer.BadParameter(msg)


def version(value: bool) -> None:
    """
    Validate the --version option and shows the version and exit.

    Parameters
    ----------
    value : bool
        If the version should be shown.

    Raises
    ------
    ``typer.Exit``
        After the version is shown.
    """
    if value:
        print(f"{__app__}-v{__version__}")
        raise typer.Exit()


def url(context: typer.Context, input_url: str) -> str:
    """
    Validate a valid URL.

    It should have protocols 'file', 'http' or 'https'.

    Parameters
    ----------
    context : ``typer.Context``
        The option value.
    input_url: str
        The input url.

    Returns
    -------
    value : str
        The url.

    Raises
    ------
    ``typer.BadParameter``
        When we cannot validate the option.
    """
    # In the db option not originated from SUPABASE the SUPABASE parameters are
    # optional:
    if (
        context.info_name == "db"  # pylint: disable=R2004  # magic-value-comparison
        # pylint: disable=R2004  # magic-value-comparison
        and context.params["from_"] != "SUPABASE"
        and not input_url
    ):
        return input_url

    result = urlparse(input_url)
    is_valid = (result.scheme == "file" and result.path) or (
        result.scheme in {"http", "https"} and result.netloc
    )
    if is_valid:
        return input_url
    msg = f"Not recognized URL '{input_url}'"
    raise typer.BadParameter(msg)


def silence(value: bool) -> bool:
    """
    Validate the option --silence.

    Parameters
    ----------
    value : bool
        the option value.

    Returns
    -------
    value : bool
        The option value.
    """
    return value
