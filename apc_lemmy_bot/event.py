#    Copyright (C) 2023-2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    AI-Assisted-by: DeepSeek (2026-12) (https://deepseek.com)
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
import re
import warnings
from typing import Any
from urllib.parse import quote, urlsplit

# https://github.com/supabase-community/supabase-py
from supabase import Client, create_client

from apc_lemmy_bot import apc_lb_conf

TODAY: datetime.date = datetime.datetime.now(tz=datetime.UTC).date()


class Event:
    """A class to store events."""

    def __init__(
        self,
        event: dict[Any, Any],
        base_event_url: str | None = None,
        base_event_img_url: str | None = None,
        force_langcode: str | None = None,
    ) -> None:
        """
        Initialize a Event object.

        Parameters
        ----------
        event : dict
            A dictionary with event data.
        base_event_url : Optional[str], optional
            The base/common URL shared for the events. The default is None.
        base_event_img_url : Optional[str], optional
            The base/common URLs shared for the images. The default is None.
        force_langcode : Optional[str], optional
            The ISO 639-2 language code in which the event has been written.
            The default is None.

        Returns
        -------
        None.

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

        self.base_event_url: str = (
            base_event_url
            if base_event_url is not None
            else apc_lb_conf.supabase.base_event_url
        )

        self.base_event_img_url: str = (
            base_event_img_url
            if base_event_img_url is not None
            else apc_lb_conf.supabase.base_event_img_url
        )

        if event.keys() != self.__dict__.keys():
            for missed_dict in [x for x in self.__dict__ if x not in event]:
                if missed_dict not in [
                    "base_event_url",
                    "base_event_img_url",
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

        """
        return json.dumps(self.__dict__, indent=4, default=str)

    def get_event_url(self) -> str:
        """
        Return the original URL of the event.

        Returns
        -------
        str
            The URL of the event.

        """
        return f"{self.base_event_url}{self.slugTitle}"

    def get_image_url(self) -> str | None:
        """
        Return the original image URL.

        Returns
        -------
        Optional[str]
            The original URL of the image, or `None` if there were not image.

        """
        if self.imgSrc:
            return f"{self.base_event_img_url}{self.imgSrc}"
        return None

    # Sentence boundary: . ! ? followed by whitespace or end of string.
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
        cut = text.rfind(" ", 0, max_length + 1)
        if cut == -1:
            return text[:max_length] + placeholder
        return text[:cut].rstrip() + placeholder

    @classmethod
    def _ends_with_abbreviation(cls, text: str) -> bool:
        """Return True if `text` ends with a known abbreviation or initial."""
        if not text:
            return False
        m = cls._LAST_WORD_RE.search(text)
        if not m:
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
        Return a title with part of the short description `self.otd`.

        .. versionchanged:: 0.8.0
           Truncate at a word boundary, then at a sentence boundary.
           The ``max_length`` now includes the placeholder (``"..."``).
           Common abbreviations (``Dr.``, ``Mr.``, ``U.S.``, initials
           like ``V.``) are not treated as sentence ends.

        .. versionchanged:: 0.7.0
           It returns the text before the latest dot+space.

        Parameters
        ----------
        max_length : Optional[int], optional
            The max length of the **returned string, including the
            placeholder**. When not informed, it returns ``self.title``
            + ``self.otd``. The default is None.

        Returns
        -------
        str
            A nice title, with at most ``max_length`` characters.

        """
        title = self.title or ""
        otd = self.otd or ""
        full = f"{title} {otd}".strip()
        full = re.sub(r"\s+", " ", full)

        if not max_length or len(full) <= max_length:
            return full

        placeholder = "..."
        truncate_at = max_length - len(placeholder)
        if truncate_at <= 0:
            return placeholder[:max_length]

        truncated = self._truncate_at_word(full, truncate_at, placeholder)
        truncated = self._clean_ellipsis(truncated)
        if not truncated.endswith(placeholder):
            return truncated

        body = truncated[: -len(placeholder)].rstrip()
        end = self._last_sentence_end_that_is_not_abbreviation(body)
        if end is None:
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
        # Replace asterisks * with heavy asterisk ✱
        nice_desc = self.description.replace("*", "✱")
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

        .. versionchanged:: 5.5.1
           Remove spaces from tags and their search link.

        """
        ret = f"## {self.title}\n\n"

        if self.date:
            ret += f"### {self.date.strftime('%a %b %d, %Y')}\n"

        if self.get_image_url() is not None:
            if self.NSFW:
                ret += "::: spoiler Image (NSFW):\n"
            ret += f"![Image]({self.get_image_url()})\n"
            if self.NSFW:
                ret += ":::\n"
            if self.imgAltText is not None:
                ret += f"\nImage: *{self.imgAltText}*\n"
            ret += "\n---\n"

        ret += self.nice_description() + "\n\n---\n"

        if self.date is not None:
            ret += f"- Date: {self.date}\n"

        if len(self.links) > 0:
            ret += "- Learn More: "
            for i, link in enumerate(self.links):
                if link is None:
                    warnings.warn(
                        (f"Link '{i}' missed, it's None."),
                        stacklevel=2,
                    )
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

        ret += (
            f"- Source: [{urlsplit(self.get_event_url()).netloc}]"
            f"({self.get_event_url()})"
        )

        return ret

    def __eq__(self, other: object) -> bool:
        """
        Compare 2 event objects.

        Parameters
        ----------
        other : Event
            The other event to compare.

        Returns
        -------
        bool
            True if they share the same content.

        """
        if not isinstance(other, Event):
            return NotImplemented
        return self.__dict__ == other.__dict__

    def __hash__(self) -> int:
        """
        Return a hash of the object.

        Returns
        -------
        int
            The hashed integer of the representation of the object __dict__.

        """
        return hash(repr(self.__dict__))


def get_dated_events(
    date: datetime.date = TODAY,
    url: str | None = apc_lb_conf.supabase.url,
    key: str | None = apc_lb_conf.supabase.key,
    base_event_url: str | None = apc_lb_conf.supabase.base_event_url,
    base_event_img_url: str | None = apc_lb_conf.supabase.base_event_img_url,
    force_langcode: str | None = None,
) -> list[Event]:
    """
    Get the dated events of a day looking for them in a *Supabase* database.

    Parameters
    ----------
    date : datetime.date, optional
        The date to use to look for events. The default is
        `datetime.datetime.now(tz=datetime.UTC).date()`.
    url : Optional[str], optional
        The URL of the database. The default is apc_lb_conf.supabase.url.
    key : Optional[str], optional
        The access key to the database. The default is
        apc_lb_conf.supabase.key.
    base_event_url : Optional[str], optional
        The base/common URL where the event can be shown. The default is
        apc_lb_conf.supabase.base_event_url.
    base_event_img_url : Optional[str], optional
        The base/common URL where the event image can be shown. The default is
        apc_lb_conf.supabase.base_event_img_url.
    force_langcode : Optional[str], optional
        The ISO 639-2 `langcode` in which the event has been written. The
        default is None.

    Returns
    -------
    list[Event]
        A list of events.

    """
    apc_lb_conf.supabase.url = url if url else ""
    apc_lb_conf.supabase.key = key if key else ""
    apc_lb_conf.supabase.base_event_url = (
        base_event_url if base_event_url else ""
    )
    apc_lb_conf.supabase.base_event_img_url = (
        base_event_img_url if base_event_img_url else ""
    )

    supabase: Client = create_client(
        apc_lb_conf.supabase.url,
        apc_lb_conf.supabase.key,
    )
    response = (
        supabase.table("events")
        .select("*")
        .eq("month", str(date.month))
        .eq("day", str(date.day))
        .execute()
    )
    # Assert we pulled real data.
    assert len(response.data) > 0

    events: list[Event] = []
    for ev in response.data:
        if not isinstance(ev, dict):
            msg = "Expected each Supabase event to be a dictionary"
            raise TypeError(msg)
        events.append(
            Event(ev, base_event_url, base_event_img_url, force_langcode)
        )

    return events
