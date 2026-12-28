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
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""Immutable application configuration models."""

from dataclasses import dataclass, field

__all__ = ["SupabaseConfig"]


@dataclass(frozen=True, slots=True)
class SupabaseConfig:
    """Immutable configuration for accessing Supabase event data.

    Parameters
    ----------
    url : str
        The Supabase project URL.
    key : str
        The Supabase access key. Excluded from the object representation.
    base_event_url : str or None, optional
        The base URL used to construct event URLs. The default is ``None``.
    base_event_img_url : str or None, optional
        The base URL used to construct event image URLs. The default is
        ``None``.
    """

    url: str
    key: str = field(repr=False)
    base_event_url: str | None = None
    base_event_img_url: str | None = None
