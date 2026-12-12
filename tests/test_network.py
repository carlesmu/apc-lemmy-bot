#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""Tests for the apc_lemmy_bot.network module."""

from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import Timeout as RequestsTimeout

from apc_lemmy_bot import network


def test_is_network_error_true_for_timeout() -> None:
    """A ``RequestsTimeout`` is a network error."""
    assert network.is_network_error(RequestsTimeout()) is True


def test_is_network_error_true_for_connection_error() -> None:
    """A ``RequestsConnectionError`` is a network error."""
    assert network.is_network_error(RequestsConnectionError()) is True


def test_is_network_error_false_for_other_errors() -> None:
    """A ``ValueError`` is not a network error."""
    assert network.is_network_error(ValueError("boom")) is False
