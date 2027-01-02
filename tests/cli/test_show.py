#    Copyright (C) 2026-2027 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: ChatGPT [GPT-6] (2026-12)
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
"""Tests for the show CLI command."""

import datetime
import logging
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from apc_lemmy_bot.cli.composition import CliExecution
from apc_lemmy_bot.cli.show import show
from apc_lemmy_bot.config import (
    ApplicationConfig,
    PostingConfig,
    SupabaseConfig,
)
from apc_lemmy_bot.config_provider import ApplicationConfigRequirements
from apc_lemmy_bot.context import ExecutionContext


def _show_kwargs(**overrides: str | bool | None) -> dict[str, Any]:
    """Return a complete set of arguments for the show command."""
    kwargs: dict[str, Any] = {
        "date": "2026-12-04",
        "supabase_url": "https://project.example",
        "supabase_key": "test-key",
        "base_event_url": "https://events.example/",
        "base_event_img_url": "https://images.example/",
        "output_format": "json",
        "langcode": "CA",
        "silence": True,
    }
    kwargs.update(overrides)
    return kwargs


def _make_execution(
    language_code: str | None,
) -> tuple[CliExecution, SupabaseConfig]:
    """Create a resolved CLI execution with predictable configuration."""
    supabase_config = SupabaseConfig(
        url="https://project.example",
        key="test-key",
        base_event_url="https://events.example/",
        base_event_img_url="https://images.example/",
    )
    execution_context = ExecutionContext(
        started_at_utc=datetime.datetime(
            2026, 12, 4, 12, 0, tzinfo=datetime.UTC
        )
    )
    execution = CliExecution(
        application_config=ApplicationConfig(
            posting=PostingConfig(default_language_code=language_code),
            supabase=supabase_config,
        ),
        execution_context=execution_context,
    )
    return execution, supabase_config


def test_show_fetches_and_formats_events(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Resolve configuration, fetch events and format the results."""
    event = MagicMock()
    execution, supabase_config = _make_execution("CA")

    with (
        patch(
            "apc_lemmy_bot.cli.show.compose_execution",
            return_value=execution,
        ) as compose,
        patch(
            "apc_lemmy_bot.cli.show.get_dated_events",
            return_value=[event],
        ) as get_events,
        patch("apc_lemmy_bot.cli.show.format_event") as format_event,
        caplog.at_level(logging.INFO, logger="apc_lemmy_bot.cli.show"),
    ):
        show(**_show_kwargs(silence=False))

    compose.assert_called_once_with(
        ApplicationConfigRequirements(supabase=True, language=True),
        overrides={
            "APC_SUPABASE_URL": "https://project.example",
            "APC_SUPABASE_KEY": "test-key",
            "APC_BASE_EVENT_URL": "https://events.example/",
            "APC_BASE_EVENT_IMG_URL": "https://images.example/",
            "APC_LANGCODE": "CA",
        },
    )
    get_events.assert_called_once_with(
        supabase_config,
        date=datetime.date(2026, 12, 4),
        force_langcode="CA",
    )
    format_event.assert_called_once_with(event, "json")
    assert "Fetching events for date" in caplog.text
    assert "1 fetched." in caplog.text


def test_show_uses_local_execution_date_when_date_is_omitted() -> None:
    """Use the captured local date when no CLI date is supplied."""
    execution, supabase_config = _make_execution(None)

    with (
        patch(
            "apc_lemmy_bot.cli.show.compose_execution",
            return_value=execution,
        ) as compose,
        patch(
            "apc_lemmy_bot.cli.show.get_dated_events",
            return_value=[],
        ) as get_events,
        patch("apc_lemmy_bot.cli.show.format_event") as format_event,
    ):
        show(
            **_show_kwargs(
                date=None,
                supabase_url=None,
                supabase_key=None,
                base_event_url=None,
                base_event_img_url=None,
                langcode=None,
            )
        )

    compose.assert_called_once_with(
        ApplicationConfigRequirements(supabase=True, language=True),
        overrides={
            "APC_SUPABASE_URL": None,
            "APC_SUPABASE_KEY": None,
            "APC_BASE_EVENT_URL": None,
            "APC_BASE_EVENT_IMG_URL": None,
            "APC_LANGCODE": None,
        },
    )
    get_events.assert_called_once_with(
        supabase_config,
        date=execution.execution_context.local_date,
        force_langcode=None,
    )
    format_event.assert_not_called()


def test_show_uses_resolved_language_when_no_cli_override() -> None:
    """Pass the language resolved from configured sources to event retrieval."""
    execution, supabase_config = _make_execution("EN")

    with (
        patch(
            "apc_lemmy_bot.cli.show.compose_execution",
            return_value=execution,
        ),
        patch(
            "apc_lemmy_bot.cli.show.get_dated_events",
            return_value=[],
        ) as get_events,
        patch("apc_lemmy_bot.cli.show.format_event"),
    ):
        show(
            **_show_kwargs(
                date=None,
                supabase_url=None,
                supabase_key=None,
                base_event_url=None,
                base_event_img_url=None,
                langcode=None,
            )
        )

    get_events.assert_called_once_with(
        supabase_config,
        date=execution.execution_context.local_date,
        force_langcode="EN",
    )
