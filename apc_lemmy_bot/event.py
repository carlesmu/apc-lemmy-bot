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
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""
apc_lemmy_bot event module.

@author: Carles Muñoz Gorriz <carlesmu@internautas.org>
"""

import datetime
import json
import logging
import re
import warnings
from typing import Any
from urllib.parse import quote, urlsplit

# https://github.com/supabase-community/supabase-py
from supabase import Client, create_client

from apc_lemmy_bot.config import SupabaseConfig

__all__ = ["Event", "get_dated_events"]

logger = logging.getLogger(__name__)

TODAY: datetime.date = datetime.datetime.now(tz=datetime.UTC).date()


class Event:
    """A class to store events."""

    def __init__(
        self,
        event: dict[Any, Any],
        base_event_url: str | None = None,
        base_event_img_url: str | None = None,
        force_langcode: str | None = None,
        *,
        event_url: str | None = None,
        img_url: str | None = None,
    ) -> None:
        """
        Initialize an Event object.

        Parameters
        ----------
        event : dict
            A dictionary with the event data.
        base_event_url : str or None, optional
            The base URL shared by all events. The default is ``None``.
        base_event_img_url : str or None, optional
            The base URL shared by all event images. The default is
            ``None``.
        force_langcode : str or None, optional
            The ISO 639-2 language code of the event. The default is
            ``None``.
        event_url : str or None, optional
            The persisted absolute URL of the event.
        img_url : str or None, optional
            The persisted absolute URL of the event image.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Accept persisted absolute event and image URLs and stop using
           global configuration as an implicit source for base URLs.
        """
        self.id: str | None = None
        self.title: str | None = None
        self.slugTitle: str | None = None
        self.otd: str | None = None
        self.description: str | None = None
        self.imgAltText: str | None = None
        self.NSFW: bool | None = None
        self.imgSrc: str | None = None
        self.date: datetime.date | None = None
        self.links: list[str | None] = []
        self.tags: list[str | None] = []
        self.day: int | None = None
        self.month: int | None = None

        if force_langcode:
            self.langcode = force_langcode
        else:
            self.langcode = ""

        self.base_event_url: str | None = base_event_url or None
        self.base_event_img_url: str | None = base_event_img_url or None
        self.event_url: str | None = event_url or None
        self.img_url: str | None = img_url or None

        if event.keys() != self.__dict__.keys():
            for missed_dict in [x for x in self.__dict__ if x not in event]:
                if missed_dict not in [
                    "base_event_url",
                    "base_event_img_url",
                    "event_url",
                    "img_url",
                    "langcode",
                ]:
                    warnings.warn(
                        (
                            f"Key '{missed_dict}' missed in event "
                            f"'{event['slugTitle']}'."
                        ),
                        stacklevel=2,
                    )

            for missed_key in [x for x in event if x not in self.__dict__]:
                warnings.warn(
                    (
                        f"Unexpected key '{missed_key}' in event "
                        f"'{event['slugTitle']}'."
                    ),
                    stacklevel=2,
                )

        for e_key, e_value in event.items():
            match e_key:
                case "date":
                    if isinstance(e_value, datetime.date):
                        setattr(self, e_key, e_value)
                    else:
                        dstr = e_value.split("-")
                        setattr(
                            self,
                            e_key,
                            datetime.date(
                                int(dstr[0]),
                                int(dstr[1]),
                                int(dstr[2]),
                            ),
                        )
                case "month" | "day":
                    setattr(self, e_key, int(e_value))
                case _:
                    setattr(self, e_key, e_value)

    def json(self) -> str:
        """
        Get a serialization of the event.

        Returns
        -------
        str
            The serialized str of the event.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Include persisted absolute event and image URLs in the serialized
           representation.
        """
        return json.dumps(self.__dict__, indent=4, default=str)

    def get_event_url(self) -> str | None:
        """
        Return the original URL of the event when available.

        Returns
        -------
        str or None
            The absolute event URL, or ``None`` when it is unavailable.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Return ``None`` when neither a persisted URL nor a base URL is
           available.
        """
        if self.event_url is not None:
            return self.event_url
        if self.base_event_url is not None:
            return f"{self.base_event_url}{self.slugTitle}"
        return None

    def get_image_url(self) -> str | None:
        """
        Return the absolute URL of the image when available.

        A persisted ``img_url`` takes precedence. An absolute URL in
        ``imgSrc`` is returned unchanged, while a relative ``imgSrc`` is
        resolved against ``base_event_img_url``. This method does not consult
        global configuration.

        Returns
        -------
        str or None
            The absolute image URL, or ``None`` when it cannot be resolved.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Return absolute ``imgSrc`` values unchanged and resolve relative
           values only when an explicit base URL is available.
        """
        if self.img_url is not None:
            return self.img_url
        if self.imgSrc:
            image_source = urlsplit(self.imgSrc)
            # Absolute image URLs are complete and do not require a base URL.
            if image_source.scheme and image_source.netloc:
                return self.imgSrc
            if self.base_event_img_url is not None:
                return f"{self.base_event_img_url}{self.imgSrc}"
        return None

    # Sentence boundary: . ! ? followed by white space or end of string.
    _SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)")

    # A "word" at the end of a string (used to inspect the last token).
    _LAST_WORD_RE = re.compile(r"(\S+)$")

    # Single uppercase letter followed by a dot: "V.", "J.", "K."
    _INITIAL_RE = re.compile(r"[A-Z]\.")

    # Common abbreviations that should NOT be treated as sentence ends.
    _ABBREVIATIONS = frozenset(
        {
            "dr",
            "mr",
            "mrs",
            "ms",
            "sr",
            "jr",
            "st",
            "mt",
            "vs",
            "etc",
            "u.s",
            "u.s.a",
            "u.k",
        }
    )

    @staticmethod
    def _truncate_at_word(
        text: str, max_length: int, placeholder: str = "..."
    ) -> str:
        """Truncate `text` to at most `max_length` chars, at a word boundary."""
        if len(text) <= max_length:
            return text
        if (cut := text.rfind(" ", 0, max_length + 1)) == -1:
            return text[:max_length] + placeholder
        return text[:cut].rstrip() + placeholder

    @classmethod
    def _ends_with_abbreviation(cls, text: str) -> bool:
        """Return True if `text` ends with a known abbreviation or initial."""
        if not text:
            return False
        if not (m := cls._LAST_WORD_RE.search(text)):
            return False
        word = m.group(1)
        if cls._INITIAL_RE.fullmatch(word):
            return True
        return word.lower().rstrip(".") in cls._ABBREVIATIONS

    @classmethod
    def _last_sentence_end_that_is_not_abbreviation(
        cls, text: str
    ) -> int | None:
        """Return the index of the last real sentence end in `text`."""
        result = None
        for m in cls._SENTENCE_END_RE.finditer(text):
            before = text[: m.start()]
            token = text[before.rfind(" ") + 1 : m.end()]
            if cls._ends_with_abbreviation(token):
                continue
            result = m.end()
        return result

    @staticmethod
    def _clean_ellipsis(text: str) -> str:
        """Ensure `text` ends with at most three dots."""
        if text.endswith("..."):
            base = text[:-3].rstrip(".!?")
            return base + "..."
        return text

    def nice_title(self, max_length: int | None = None) -> str:
        """
        Return a title built from the event's title and short description.

        Parameters
        ----------
        max_length : int or None, optional
            The maximum length of the returned string, including the
            ``"..."`` placeholder. When ``None``, the full title and
            description are returned without truncation. The default
            is ``None``.

        Returns
        -------
        str
            A title with at most ``max_length`` characters, or the full
            title and description when ``max_length`` is ``None``.

        Notes
        -----

        .. versionchanged:: 0.8.0
           Truncate at a word boundary, then at a sentence boundary.
           The ``max_length`` now includes the placeholder (``"..."``).
           Common abbreviations are not treated as sentence ends.

        .. versionchanged:: 0.7.0
           It returns the text before the latest dot+space.
        """
        title = self.title or ""
        otd = self.otd or ""
        full = f"{title} {otd}".strip()
        full = re.sub(r"\s+", " ", full)

        if not max_length or len(full) <= max_length:
            return full

        placeholder = "..."
        if (truncate_at := max_length - len(placeholder)) <= 0:
            return placeholder[:max_length]

        truncated = self._truncate_at_word(full, truncate_at, placeholder)
        truncated = self._clean_ellipsis(truncated)
        if not truncated.endswith(placeholder):
            return truncated

        body = truncated[: -len(placeholder)].rstrip()
        if (
            end := self._last_sentence_end_that_is_not_abbreviation(body)
        ) is None:
            return truncated

        candidate = body[:end].rstrip()
        # Remove trailing punctuation so we don't end up with "....".
        candidate_clean = candidate.rstrip(".!?")
        candidate_with_ellipsis = candidate_clean + placeholder

        if len(candidate) < max_length // 3:
            return truncated

        return candidate_with_ellipsis

    def nice_description(self) -> str:
        """
        Improved description to be added in a Lemmy post.

        Returns
        -------
        str
            The description to be posted.
        """
        if not self.description:
            return ""
        # Normalize line endings so the rest of the function can assume \n.
        nice_desc = self.description.replace("\r\n", "\n").replace("\r", "\n")
        # Replace asterisks * with heavy asterisk ✱
        nice_desc = nice_desc.replace("*", "✱")
        # Replace underscore _ with full-with low line: U+FF3F
        nice_desc = nice_desc.replace("_", chr(0xFF3F))
        # Replace grave accent ` with apostrophe '
        nice_desc = nice_desc.replace("`", "'")

        # Improve quotation text at end of the description:
        text = nice_desc.split("\n\n")
        if (
            len(text) > 1
            and text[-1].startswith("- ")
            and text[-2].startswith('"')
            and text[-2].endswith('"')
        ):
            text[-2] = f"> *{text[-2]}*"
            text[-1] = f"> `{text[-1]}`"
            nice_desc = "\n\n".join(text[:-1])
            nice_desc = f"{nice_desc}\n> \n{text[-1]}"
        return nice_desc

    def get_content(self) -> str:
        """
        Return a formatted message content of the event.

        It contains markdown formatted text.

        Returns
        -------
        str
            The event content.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Omit the source link when no absolute event URL is available.

        .. versionchanged:: 0.10.0
           When ``NSFW`` is true, place the image description inside the
           spoiler block together with the image. Omit the description when
           ``imgAltText`` is empty or consists only of whitespace.

        .. versionchanged:: 0.5.6
           Remove spaces from tags and their search link.
        """
        ret = f"## {self.title}\n\n"

        if self.date:
            ret += f"### {self.date.strftime('%a %b %d, %Y')}\n"

        if self.get_image_url() is not None:
            alt = self.imgAltText.strip() if self.imgAltText else ""
            if self.NSFW:
                ret += "::: spoiler Image (NSFW):\n"
            ret += f"![Image]({self.get_image_url()})\n"
            if alt:
                ret += f"\nImage: *{alt}*\n"
            if self.NSFW:
                ret += ":::\n"
            ret += "\n---\n"

        ret += self.nice_description() + "\n\n---\n"

        if self.date is not None:
            ret += f"- Date: {self.date}\n"

        if len(self.links) > 0:
            ret += "- Learn More: "
            for i, link in enumerate(self.links):
                if link is None:
                    logger.warning("Link '%s' missed, it's None.", i)
                    continue
                encoded_link = quote(link, safe=":/?&=#%")
                ret += f"[{urlsplit(link).netloc!s}]({encoded_link})"
                if i < len(self.links) - 1:
                    ret += ", "
                else:
                    ret += "."
            ret += "\n"

        if len(self.tags) > 0:
            ret += "- Tags: "
            for i, tag in enumerate(self.tags):
                if not isinstance(tag, str):
                    continue
                ret += (
                    f"[#{tag.replace(' ', '')}](/search?q=%23"
                    f"{tag.replace(' ', '')}&type=Posts&listingType=All&page=1"
                    "&sort=New)"
                )
                if i < len(self.tags) - 1:
                    ret += ", "
                else:
                    ret += "."
            ret += "\n"

        event_url = self.get_event_url()
        if event_url is not None:
            ret += f"- Source: [{urlsplit(event_url).netloc}]({event_url})"

        return ret

    def __eq__(self, other: object) -> bool:
        """
        Compare two Event objects.

        Parameters
        ----------
        other : object
            The other object to compare with.

        Returns
        -------
        bool
            ``True`` if both events share the same content, ``False``
            otherwise. Returns ``NotImplemented`` if ``other`` is not
            an ``Event``.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Ignore persisted absolute URL snapshots when comparing events.
        """
        if not isinstance(other, Event):
            return NotImplemented
        return self._comparison_dict() == other._comparison_dict()

    def _comparison_dict(self) -> dict[str, Any]:
        """Return event data without persisted absolute URL snapshots."""
        return {
            key: value
            for key, value in self.__dict__.items()
            if key not in {"event_url", "img_url"}
        }

    def __hash__(self) -> int:
        """
        Return a hash consistent with event equality.

        Returns
        -------
        int
            The hash of the event's comparison data.

        Notes
        -----

        .. versionchanged:: 0.11.0
           Exclude persisted absolute URL snapshots from the hash.
        """
        return hash(repr(self._comparison_dict()))


def get_dated_events(
    supabase_config: SupabaseConfig,
    date: datetime.date = TODAY,
    force_langcode: str | None = None,
) -> list[Event]:
    """
    Get the dated events of a day from a Supabase database.

    Parameters
    ----------
    supabase_config : SupabaseConfig
        The Supabase connection and event URL configuration.
    date : datetime.date, optional
        The date to look for events. The default is the current UTC
        date.
    force_langcode : str or None, optional
        The ISO 639-2 language code of the event. The default is
        ``None``.

    Returns
    -------
    list of Event
        A list of events.

    Notes
    -----

    .. versionchanged:: 0.11.0
       Require an explicit immutable ``SupabaseConfig`` instead of reading
       and modifying the global application configuration.
    """
    supabase: Client = create_client(supabase_config.url, supabase_config.key)
    response = (
        supabase.table("events")
        .select("*")
        .eq("month", str(date.month))
        .eq("day", str(date.day))
        .execute()
    )
    # An empty response is valid; validate the type of every returned row.

    events: list[Event] = []
    for ev in response.data:
        if not isinstance(ev, dict):
            msg = "Expected each Supabase event to be a dictionary"
            raise TypeError(msg)
        events.append(
            Event(
                ev,
                supabase_config.base_event_url,
                supabase_config.base_event_img_url,
                force_langcode,
            )
        )

    return events
