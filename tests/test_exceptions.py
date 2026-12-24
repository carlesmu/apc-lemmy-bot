#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""Tests for application exceptions."""

from apc_lemmy_bot import lemmy
from apc_lemmy_bot.exceptions import LemmyError
from apc_lemmy_bot.services import posting


def test_lemmy_error_is_reexported_from_legacy_modules() -> None:
    """Legacy modules expose the canonical LemmyError class."""
    assert lemmy.LemmyError is LemmyError
    assert posting.LemmyError is LemmyError
    assert "LemmyError" in lemmy.__all__
    assert "LemmyError" in posting.__all__
