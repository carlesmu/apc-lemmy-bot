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
"""Compose immutable configuration and execution context for ``CLI`` operations.

This module is the command-line composition boundary. It resolves the
configuration required by one operation and captures the temporal reference
for that invocation. Service configuration and execution context remain
independent immutable objects.

Notes
-----
Configuration errors are translated into Typer parameter errors at this
boundary. The underlying configuration provider remains independent of Typer.

.. versionadded:: 0.11.0
"""

from collections.abc import Mapping
from dataclasses import dataclass

import typer

from apc_lemmy_bot.config import ApplicationConfig
from apc_lemmy_bot.config_provider import (
    ApplicationConfigRequirements,
    ConfigurationError,
    ConfigurationProvider,
)
from apc_lemmy_bot.context import ExecutionContext

__all__ = ["CliExecution", "compose_execution"]


@dataclass(frozen=True, slots=True)
class CliExecution:
    """Pair resolved application configuration with its execution context.

    Parameters
    ----------
    application_config : ApplicationConfig
        The immutable configuration resolved for this ``CLI`` operation.
    execution_context : ExecutionContext
        The immutable temporal reference captured for this invocation.

    Notes
    -----
    .. versionadded:: 0.11.0
    """

    application_config: ApplicationConfig
    execution_context: ExecutionContext


def compose_execution(
    requirements: ApplicationConfigRequirements,
    *,
    overrides: Mapping[str, str | int | None] | None = None,
) -> CliExecution:
    """Resolve configuration and capture context for one ``CLI`` invocation.

    Configuration is resolved by :class:`ConfigurationProvider`, with
    explicit invocation overrides taking precedence over configured source
    values and built-in defaults. Values set to ``None`` are treated as
    absent overrides.

    The execution context is captured once, after the ``CLI`` has resolved
    its parameters. A separate provider instance is created for each
    invocation.

    Parameters
    ----------
    requirements : ApplicationConfigRequirements
        The services and posting settings required by the operation.
    overrides : Mapping[str, str or int or None] or None, optional
        Explicit ``CLI`` values keyed by their configuration setting names.
        Entries with ``None`` values are ignored. The default is ``None``.

    Returns
    -------
    CliExecution
        The resolved application configuration and captured context.

    Raises
    ------
    typer.BadParameter
        If a required configuration setting is missing, invalid, or an
        unsupported override name or value is supplied.

    Notes
    -----
    .. versionadded:: 0.11.0
    """
    execution_context = ExecutionContext.capture()

    selected_overrides = (
        {name: value for name, value in overrides.items() if value is not None}
        if overrides is not None
        else None
    )

    try:
        application_config = ConfigurationProvider().resolve(
            requirements,
            overrides=selected_overrides,
        )
    except ConfigurationError as error:
        raise typer.BadParameter(str(error)) from error

    return CliExecution(
        application_config=application_config,
        execution_context=execution_context,
    )
