#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""Execution context for stable temporal references.

This module provides :class:`ExecutionContext`, an immutable value object
that captures the reference instant for one logical execution. Sharing
one context across related operations ensures that they use the same
temporal reference, including when execution spans midnight.

The context stores a single timezone-aware instant normalized to UTC.
:meth:`ExecutionContext.capture` captures the current UTC instant once.
Alternatively, callers may construct a context from a specific
:class:`datetime.datetime` value. A timezone-aware value is converted
to UTC, while a naive value is interpreted in the system's local time
zone before conversion.

The :attr:`ExecutionContext.utc_date` and
:attr:`ExecutionContext.local_date` properties derive their calendar
dates from the same stored instant. The former uses UTC, while the
latter uses the system's local time zone.

An execution context contains no application configuration and has no
dependency on the command-line interface or service implementations.
It can therefore be created and shared by library consumers independently
of the application's configuration life cycle.

Notes
-----
.. versionadded:: 0.11.0

Naive datetime values are interpreted according to the host's local
time-zone configuration, following :meth:`datetime.datetime.astimezone`.
For predictable results across environments, callers that already know
the intended time zone should supply a timezone-aware datetime.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ExecutionContext:
    """Represent a stable temporal reference for one logical execution.

    The stored instant is always timezone-aware and normalized to UTC.
    Instances can be shared by related operations so they use the same
    temporal reference, even if those operations span a UTC date boundary.

    Parameters
    ----------
    started_at_utc : datetime.datetime
        The execution start instant. Aware values are converted to UTC.
        Naive values are interpreted in the system's local time zone.

    Attributes
    ----------
    started_at_utc : datetime.datetime
        The normalized, timezone-aware execution start instant in UTC.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    started_at_utc: datetime.datetime

    def __post_init__(self) -> None:
        """Normalize the execution start instant to UTC.

        Aware datetime instances are converted directly to UTC. Naive datetime
        instances are interpreted in the system's local time zone
        before conversion.
        """
        object.__setattr__(
            self,
            "started_at_utc",
            self.started_at_utc.astimezone(datetime.UTC),
        )

    @classmethod
    def capture(cls) -> ExecutionContext:
        """Capture the current instant for a logical execution.

        Returns
        -------
        ExecutionContext
            A context containing the captured UTC instant.
        """
        return cls(started_at_utc=datetime.datetime.now(tz=datetime.UTC))

    @property
    def utc_date(self) -> datetime.date:
        """Return the UTC calendar date for this execution.

        Returns
        -------
        datetime.date
            The UTC date derived from the captured instant.
        """
        return self.started_at_utc.date()

    @property
    def local_date(self) -> datetime.date:
        """Return the local calendar date for this execution.

        Returns
        -------
        datetime.date
            The local date derived from the captured instant.
        """
        return self.started_at_utc.astimezone().date()
