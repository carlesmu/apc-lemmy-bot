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
"""Execution context tests."""

import datetime
from dataclasses import FrozenInstanceError

import pytest

from apc_lemmy_bot.context import ExecutionContext


def test_execution_context_normalizes_aware_datetime_to_utc() -> None:
    """Normalize an aware execution instant to UTC."""
    local_timezone = datetime.timezone(datetime.timedelta(hours=2))
    local_instant = datetime.datetime(
        2026,
        12,
        29,
        15,
        30,
        tzinfo=local_timezone,
    )

    context = ExecutionContext(started_at_utc=local_instant)

    assert context.started_at_utc == datetime.datetime(
        2026,
        12,
        29,
        13,
        30,
        tzinfo=datetime.UTC,
    )
    assert context.started_at_utc.tzinfo is datetime.UTC


def test_execution_context_interprets_naive_datetime_as_system_local() -> None:
    """Interpret a naive execution instant in the system local time zone."""
    # Intentionally naive: this tests interpretation in the system local time zone.
    naive_instant = datetime.datetime(2026, 12, 29, 15, 30)  # noqa: DTZ001
    expected_utc = naive_instant.astimezone(datetime.UTC)

    context = ExecutionContext(started_at_utc=naive_instant)

    assert context.started_at_utc == expected_utc
    assert context.started_at_utc.tzinfo is datetime.UTC


def test_execution_context_derives_utc_and_local_dates() -> None:
    """Derive both calendar dates from the same captured instant."""
    instant = datetime.datetime(
        2026,
        12,
        31,
        23,
        30,
        tzinfo=datetime.UTC,
    )
    context = ExecutionContext(started_at_utc=instant)

    assert context.utc_date == datetime.date(2026, 12, 31)
    assert context.local_date == instant.astimezone().date()


def test_execution_context_capture_reads_clock_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Capture the current instant with a single clock read."""
    captured_instant = datetime.datetime(
        2026,
        12,
        29,
        15,
        30,
        tzinfo=datetime.timezone(datetime.timedelta(hours=2)),
    )
    clock_calls: list[datetime.tzinfo | None] = []

    class FakeDateTime:
        """Provide a controllable clock for the capture test."""

        @staticmethod
        def now(tz: datetime.tzinfo | None = None) -> datetime.datetime:
            clock_calls.append(tz)
            return captured_instant

    monkeypatch.setattr(
        "apc_lemmy_bot.context.datetime.datetime",
        FakeDateTime,
    )

    context = ExecutionContext.capture()

    assert clock_calls == [datetime.UTC]
    assert context.started_at_utc == captured_instant.astimezone(datetime.UTC)


def test_execution_context_is_immutable() -> None:
    """Prevent changes to the captured execution instant."""
    context = ExecutionContext(
        started_at_utc=datetime.datetime(2026, 12, 29, tzinfo=datetime.UTC),
    )

    with pytest.raises(FrozenInstanceError):
        context.__setattr__(
            "started_at_utc",
            datetime.datetime(
                2026,
                12,
                30,
                tzinfo=datetime.UTC,
            ),
        )
