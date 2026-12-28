#    Copyright (C) 2023-2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""apc_lemmy_bot __init__ module."""

from dataclasses import dataclass

__all__ = [
    "ApcLemmyBotConf",
    "ApcLemmyBotLemmyConf",
    "ApcLemmyBotSupabaseConf",
    "apc_lb_conf",
]

__app__: str = "apc_lemmy_bot"
__version__: str = "0.10.2"

LEMMY_MAX_TITLE_LENGTH: int = 199


@dataclass
class ApcLemmyBotSupabaseConf:
    """A data class for Supabase data configuration."""

    url: str = ""  # Not initialized
    key: str = ""  # Not initialized
    base_event_url: str = ""  # Not initialized
    base_event_img_url: str = ""  # Not initialized


@dataclass
class ApcLemmyBotLemmyConf:
    """A data class for Lemmy instances configuration."""

    instance: str = "https://lemmy.ml"
    user: str = ""  # Not initialized
    password: str = ""  # Not initialized
    community: str = ""  # Not initialized


@dataclass
class ApcLemmyBotConf:
    """A data class for apc_lemmy_conf."""

    supabase: ApcLemmyBotSupabaseConf
    lemmy: ApcLemmyBotLemmyConf
    database: str = "sqlite:///apc_database.db"
    delay: int = 5400  # seconds


# The configuration and shared data structure:
apc_lb_conf: ApcLemmyBotConf = ApcLemmyBotConf(
    ApcLemmyBotSupabaseConf(),
    ApcLemmyBotLemmyConf(),
)
