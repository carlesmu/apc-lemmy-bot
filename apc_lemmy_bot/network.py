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
"""Network helpers for apc_lemmy_bot."""

import logging
import time

from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import Timeout as RequestsTimeout

logger = logging.getLogger(__name__)


def is_network_error(err: Exception) -> bool:
    """
    Check if an exception is a network error.

    Parameters
    ----------
    err : Exception
        The exception to check.

    Returns
    -------
    bool
        ``True`` if the exception is a network error, ``False``
        otherwise.
    """
    return isinstance(err, RequestsTimeout | RequestsConnectionError)


def sleep_before_retry(delay: float, reason: str, log: logging.Logger) -> None:
    """
    Sleep for ``delay`` seconds, logging the reason.

    Parameters
    ----------
    delay : float
        Seconds to sleep.
    reason : str
        Human-readable reason for the delay.
    log : logging.Logger
        The logger to use.
    """
    log.warning("Waiting %s seconds: %s", delay, reason)
    time.sleep(delay)
