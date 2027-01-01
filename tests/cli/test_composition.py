#    Copyright (C) 2027 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: ChatGPT [GPT-6] (2027-01)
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
"""Tests for CLI execution composition."""

import datetime
from unittest.mock import patch

import pytest
import typer

from apc_lemmy_bot.cli.composition import compose_execution
from apc_lemmy_bot.config import (
    ApplicationConfig,
    DatabaseConfig,
    SupabaseConfig,
)
from apc_lemmy_bot.config_provider import ApplicationConfigRequirements
from apc_lemmy_bot.context import ExecutionContext


def test_compose_execution_resolves_overrides_and_captures_context_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Apply CLI overrides and capture one execution context."""
    for name in (
        "APC_SUPABASE_URL",
        "APC_SUPABASE_KEY",
        "APC_BASE_EVENT_URL",
        "APC_BASE_EVENT_IMG_URL",
    ):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.setenv("APC_SUPABASE_URL", "https://environment.example")
    monkeypatch.setenv("APC_SUPABASE_KEY", "environment-key")

    expected_context = ExecutionContext(
        started_at_utc=datetime.datetime(
            2026,
            12,
            31,
            23,
            30,
            tzinfo=datetime.UTC,
        )
    )

    with patch(
        "apc_lemmy_bot.cli.composition.ExecutionContext.capture",
        return_value=expected_context,
    ) as capture:
        execution = compose_execution(
            ApplicationConfigRequirements(supabase=True),
            overrides={
                "APC_SUPABASE_URL": "https://cli.example",
                "APC_SUPABASE_KEY": None,
            },
        )

    assert execution.execution_context is expected_context
    assert execution.application_config == ApplicationConfig(
        supabase=SupabaseConfig(
            url="https://cli.example",
            key="environment-key",
        )
    )
    capture.assert_called_once_with()


def test_compose_execution_ignores_none_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Use the built-in setting when the corresponding CLI value is absent."""
    monkeypatch.delenv("APC_LOCAL_DATABASE", raising=False)

    execution = compose_execution(
        ApplicationConfigRequirements(database=True),
        overrides={"APC_LOCAL_DATABASE": None},
    )

    assert execution.application_config.database == DatabaseConfig()


def test_compose_execution_translates_configuration_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Translate missing required configuration into a Typer parameter error."""
    monkeypatch.delenv("APC_SUPABASE_URL", raising=False)
    monkeypatch.delenv("APC_SUPABASE_KEY", raising=False)

    with pytest.raises(typer.BadParameter, match="APC_SUPABASE_URL"):
        compose_execution(
            ApplicationConfigRequirements(supabase=True),
        )
