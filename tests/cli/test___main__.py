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
"""Tests for the apc_lemmy_bot.cli.__main__ module."""

import logging

import pytest

from apc_lemmy_bot.cli import __main__ as cli_main


def test_run_configures_logging(monkeypatch: pytest.MonkeyPatch) -> None:
    """``run()`` must call ``logging.basicConfig`` with ``force=True``."""
    calls: list[dict[str, object]] = []

    def fake_basic_config(**kwargs: object) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(logging, "basicConfig", fake_basic_config)
    monkeypatch.setattr(cli_main, "app", lambda: None)

    cli_main.run()

    assert len(calls) == 1
    assert calls[0]["level"] == logging.INFO
    assert calls[0]["force"] is True
    assert "format" in calls[0]
