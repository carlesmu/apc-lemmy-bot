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
Event models and retrieval operations.

This module provides the application model for individual events and the
function used to retrieve dated events from a Supabase database.

Public interface
----------------
The module exports two public objects:

:class:`Event`
    Represents an event returned by Supabase and provides its application
    representation and related event operations.

:func:`get_dated_events`
    Retrieves events matching a calendar date and converts the returned
    database rows into :class:`Event` instances. The function receives an
    explicit :class:`~apc_lemmy_bot.config.SupabaseConfig`, keeping database
    access independent of the global application configuration.

Date resolution
---------------
The date used by :func:`get_dated_events` is resolved in the following
order:

1. An explicitly supplied ``date`` takes precedence over every other source.
2. Otherwise, the ``utc_date`` of the supplied
   :class:`~apc_lemmy_bot.context.ExecutionContext` is used.
3. If neither is supplied, a new execution context is captured for that call.

An execution context represents a stable reference instant. Its dates do
not change when the system clock advances. Callers coordinating multiple
operations within the same logical execution should therefore pass the
same context to every related call.

Independent calls without an explicit date or shared context capture their
own reference instant and may consequently use different dates.

The default date is UTC. Callers requiring local calendar-date semantics
can supply an explicit date, such as ``context.local_date``.

Database retrieval
------------------
The database query matches the event's ``month`` and ``day`` fields against
the resolved date. Each returned row must be a dictionary; unexpected row
types raise :class:`TypeError`.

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
from apc_lemmy_bot.context import ExecutionContext

__all__ = ["Event", "get_dated_events"]

logger = logging.getLogger(__name__)


class Event:
    """
    Represent an event record and provide its Lemmy presentation.

    An ``Event`` stores the fields supplied by the event source, together
    with optional URL configuration and persisted URL snapshots. Its
    methods expose the event as serialized data, resolve its event and
    image URLs, and prepare formatted text for a Lemmy post.

    Parameters
    ----------
    event : dict
        Event data returned by the source database. Recognized fields
        populate the corresponding event attributes.
    base_event_url : str or None, optional
        Base URL used to construct the event URL when no persisted URL
        is available.
    base_event_img_url : str or None, optional
        Base URL used to construct the image URL when ``imgSrc`` is
        relative and no persisted image URL is available.
    force_langcode : str or None, optional
        Language code to assign to the event, overriding the value
        supplied in the event data.
    event_url : str or None, optional
        Persisted event URL. When provided, it takes precedence over
        constructing the URL from ``base_event_url`` and ``slugTitle``.
    img_url : str or None, optional
        Persisted image URL. When provided, it takes precedence over
        constructing the image URL from ``imgSrc`` and
        ``base_event_img_url``.

    Attributes
    ----------
    id : str or None
        Identifier supplied by the event source.
    title : str or None
        Event title.
    slugTitle : str or None
        Event slug, appended to ``base_event_url`` when constructing the
        event URL.
    ``otd`` : str or None
        Additional event text appended to ``title`` by
        :meth:`nice_title`.
    description : str or None
        Original event description, processed by :meth:`nice_description`
        before being included in a post.
    imgAltText : str or None
        Descriptive text associated with the event image.
    NSFW : bool or None
        Indicates whether the image should be presented inside a Lemmy
        spoiler block.
    imgSrc : str or None
        Image source supplied by the event record. It may be an absolute
        URL or a relative path.
    date : datetime.date or None
        Calendar date associated with the event.
    links : list of str or None
        Additional links associated with the event. Individual entries
        may be ``None``.
    tags : list of str or None
        Tags associated with the event. Individual entries may be
        ``None``.
    day : int or None
        Day of the month supplied by the event record.
    month : int or None
        Month supplied by the event record.
    langcode : str
        Language code associated with the event. It is initialized from
        ``force_langcode``, or to an empty string when no override is
        supplied.
    base_event_url : str or None
        Base URL used to construct an event URL when ``event_url`` is
        unavailable.
    base_event_img_url : str or None
        Base URL used to resolve a relative image source when ``img_url``
        is unavailable.
    event_url : str or None
        Persisted absolute event URL. It takes precedence over URL
        construction from ``base_event_url`` and ``slugTitle``.
    img_url : str or None
        Persisted absolute image URL. It takes precedence over resolving
        ``imgSrc`` against ``base_event_img_url``.

    Notes
    -----
    Event and image URL resolution does not read global application
    configuration. The relevant base URLs or persisted URL snapshots
    must be provided explicitly.

    Equality and hashing use the event's stored data but exclude the
    persisted ``event_url`` and ``img_url`` snapshots.
    """

    def __init__(  # numpydoc ignore=PR01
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
        Initialize an event from its source record.

        Optional arguments configure its language and event and image URLs.

        Notes
        -----
        The constructor initializes the event attributes before copying the
        source record. Date strings are converted to :class:`datetime.date`
        instances, and the ``day`` and ``month`` fields are converted to
        integers.

        Missing expected fields and unexpected source fields are reported
        through warnings when the source record does not match the initialized
        attributes.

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
        Serialize the event's attributes as an indented JSON string.

        The serialized representation contains the complete instance
        attribute dictionary, including URL configuration and persisted URL
        snapshots. Values requiring conversion by the JSON encoder,
        such as :class:`datetime.date`, are converted to strings.

        Returns
        -------
        str
            The serialized event, formatted with four-space indentation.

        Notes
        -----
        .. versionchanged:: 0.11.0
           Include persisted absolute event and image URLs in the serialized
           representation.
        """
        return json.dumps(self.__dict__, indent=4, default=str)

    def get_event_url(self) -> str | None:
        """
        Return the absolute URL of the event when it can be resolved.

        A persisted ``event_url`` takes precedence. Otherwise, when
        ``base_event_url`` is available, the method concatenates it with
        ``slugTitle``. No URL is returned when neither source is available.

        Returns
        -------
        str or None
            The persisted event URL, the URL constructed from the base URL
            and event slug, or ``None`` when neither is available.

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
        Return the absolute URL of the event image when it can be resolved.

        A persisted ``img_url`` takes precedence. Otherwise, an absolute URL
        in ``imgSrc`` is returned unchanged. A relative ``imgSrc`` is
        concatenated with ``base_event_img_url`` when that base URL is
        available.

        This method does not consult global application configuration.

        Returns
        -------
        str or None
            The persisted image URL, the absolute image source, the resolved
            relative image URL, or ``None`` when no image URL can be resolved.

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
        Build a title from the event title and its additional ``otd`` text.

        The two fields are joined with a space, leading and trailing
        whitespace is removed, and consecutive whitespace is collapsed.
        When truncation is requested, the result is shortened at a word
        boundary and may be shortened further to the last suitable sentence
        boundary. Common abbreviations and single-letter initials are not
        treated as sentence endings.

        Parameters
        ----------
        max_length : int or None, optional
            Maximum length of the returned text, including the ``"..."``
            suffix. ``None`` or ``0`` disables truncation. The default is
            ``None``.

        Returns
        -------
        str
            The combined title and additional text, optionally truncated
            to the requested maximum length.

        Notes
        -----
        .. versionchanged:: 0.8.0
           Truncate at a word boundary, then at a sentence boundary. The
           ``max_length`` now includes the placeholder (``"..."``). Common
           abbreviations are not treated as sentence ends.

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
        Prepare the event description for inclusion in a Lemmy post.

        An empty or missing description produces an empty string. Otherwise,
        line endings are normalized to line feeds, asterisks are replaced
        with the heavy asterisk character, underscores with the full-width
        low line, and grave accents with apostrophes.

        When the description ends with a quoted paragraph followed by a line
        starting with ``"- "``, those final lines are formatted as a
        Markdown block quote.

        Returns
        -------
        str
            The processed description, or an empty string when no
            description is available.
        """
        if not self.description:
            return ""
        # Normalize line endings so the rest of the function can assume \n.
        nice_desc = self.description.replace("\r\n", "\n").replace("\r", "\n")
        # Replace asterisks * with heavy asterisk ✱
        nice_desc = nice_desc.replace("*", "✱")
        # Replace underscore _ with full-width low line: U+FF3F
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
        Build the Markdown content of the event for a Lemmy post.

        The content includes the event title and, when available, its date
        and image. An image description is included when non-empty. For an
        NSFW event, the image and its description are enclosed in a spoiler
        block.

        The processed event description follows the image section. Additional
        sections include the event date, the supplied external links, tags
        linked to Lemmy searches, and the source event URL when one can be
        resolved. The external links are labeled with their host names.

        Returns
        -------
        str
            Markdown-formatted event content suitable for a Lemmy post.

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
        Compare this event with another object.

        The comparison uses the event's instance attributes, except for the
        persisted absolute URL snapshots ``event_url`` and ``img_url``.

        Parameters
        ----------
        other : object
            Object to compare with.

        Returns
        -------
        bool
            ``True`` when ``other`` is an ``Event`` with matching comparison
            data, or ``False`` when it is an ``Event`` with different data.
            Returns ``NotImplemented`` when ``other`` is not an ``Event``,
            allowing Python's comparison protocol to try the other operand.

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

        The hash is calculated from the event's comparison data, excluding
        the persisted absolute URL snapshots ``event_url`` and ``img_url``.

        Returns
        -------
        int
            Hash of the event's comparison data.

        Notes
        -----
        .. versionchanged:: 0.11.0
           Exclude persisted absolute URL snapshots from the hash.
        """
        return hash(repr(self._comparison_dict()))


def get_dated_events(
    supabase_config: SupabaseConfig,
    date: datetime.date | None = None,
    force_langcode: str | None = None,
    *,
    execution_context: ExecutionContext | None = None,
) -> list[Event]:
    """
    Retrieve events matching a calendar day from the Supabase database.

    The query filters the ``events`` table by month and day. The year is
    not part of the database filter, allowing records for recurring
    calendar dates to be retrieved.

    Parameters
    ----------
    supabase_config : SupabaseConfig
        Immutable configuration containing the Supabase connection
        details and the base URLs used by the returned events.
    date : datetime.date or None, optional
        Calendar date used to select events. When supplied, it takes
        precedence over ``execution_context``. When omitted, the UTC
        date from the execution context is used. The default is
        ``None``.
    force_langcode : str or None, optional
        ISO 639-2 language code to associate with each returned event.
        The default is ``None``.
    execution_context : ExecutionContext or None, keyword-only, optional
        Context providing the reference instant for date resolution.
        Its ``utc_date`` is used only when ``date`` is omitted. When no
        context is supplied either, a new context is captured at call
        time.

    Returns
    -------
    list of Event
        Events returned by Supabase for the requested month and day.
        An empty list is returned when no records match.

    Raises
    ------
    TypeError
        If a returned Supabase row is not a dictionary.

    Notes
    -----
    An explicit ``date`` always takes precedence over the execution
    context. Otherwise, the context's captured UTC date is used,
    ensuring that callers sharing the same context also share the same
    reference date.

    .. versionchanged:: 0.11.0
       Require an explicit immutable ``SupabaseConfig`` instead of
       reading and modifying the global application configuration.
       Resolve omitted dates using an optional immutable execution
       context.
    """
    if date is None:
        if execution_context is None:
            execution_context = ExecutionContext.capture()
        date = execution_context.utc_date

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
