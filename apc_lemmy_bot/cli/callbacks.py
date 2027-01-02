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

"""Validation callbacks for command-line arguments and options.

This module defines the Typer callbacks used to validate and normalize
command-line values, including dates, URLs, language codes, and command
selection arguments. URL validation also accepts local file URLs in
addition to HTTP(S) URLs.

Callbacks validate values when supplied, but do not determine whether a
configuration setting is required. That responsibility belongs to the
configuration requirements resolved for each command. Missing optional
values are preserved so the command composition layer can apply the
appropriate defaults.

Notes
-----
.. versionchanged:: 0.11.0
   Preserve omitted date and service-option values. Delegate default
   selection and configuration requirements to the command composition
   layer. Remove command-context dependencies from URL and Supabase-key
   validation.
"""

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

_FILE_URL_SCHEME = "file"


def date(input_date: str | None) -> str | None:
    """
    Validate a date argument when one is provided.

    Parameters
    ----------
    input_date : str | None
        The date to validate, in ``YYYY-MM-DD`` format, or None when omitted.

    Returns
    -------
    str | None
        The validated date, or None when no date was provided.

    Raises
    ------
    typer.BadParameter
        If the date is not in the expected format.

    Notes
    -----
    .. versionchanged:: 0.11.0
       Return ``None`` when the date is omitted. The command execution
       context now supplies the default date.
    """
    if input_date is None or not input_date:
        return None
    try:
        return (
            datetime.datetime.strptime(input_date, "%Y-%m-%d")
            .astimezone(None)
            .strftime("%Y-%m-%d")
        )
    except ValueError as err:
        raise typer.BadParameter(str(err)) from err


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

    It should have format ``XX`` or be absent.

    Parameters
    ----------
    value : str | None
        The language code in ISO 639 format, or None for no language code.

    Returns
    -------
    str | None
        The validated language code, or None if no code was provided.

    Raises
    ------
    typer.BadParameter
        When the language code cannot be validated.

    Notes
    -----
    .. versionchanged:: 0.11.0
       Treat an empty language code as absent and return ``None``.
    """
    if value is None or not value.strip():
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


def supabase_key(value: str | None) -> str | None:
    """
    Accept an optional Supabase key.

    The configuration provider checks whether a key is required according to
    the requirements of the selected command-line operation.

    Parameters
    ----------
    value : str | None
        The Supabase key, or None when omitted.

    Returns
    -------
    str | None
        The key, or None when no key was provided.

    Notes
    -----
    .. versionchanged:: 0.11.0
       Accept an optional value without a Typer context. The configuration
       provider determines whether the value is required.
    """
    if value is None or not value.strip():
        return None
    return value


def to_(value: str) -> str:
    """
    Validate the TO argument.

    Parameters
    ----------
    value : str
        the destination of the events. Right values are: **DATABASE**,
        **LEMMY** or **SHOW**.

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


def url(input_url: str | None) -> str | None:
    """
    Validate a URL when one is provided.

    Supported protocols are ``file``, ``http`` and ``https``. Whether a URL
    is required depends on the selected command-line operation and is handled
    by the configuration provider.

    Parameters
    ----------
    input_url : str | None
        The URL to validate, or None when omitted.

    Returns
    -------
    str | None
        The validated URL, or None when no URL was provided.

    Raises
    ------
    typer.BadParameter
        When a provided URL is invalid.

    Notes
    -----
    .. versionchanged:: 0.11.0
       Accept an optional value without a Typer context. The configuration
       provider determines whether the value is required.
    """
    if input_url is None or not input_url.strip():
        return None

    result = urlparse(input_url)
    is_valid = (result.scheme == _FILE_URL_SCHEME and result.path) or (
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
