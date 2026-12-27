#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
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
"""
apc_lemmy_bot event tests.

@author: Carles Muñoz Gorriz <carlesmu@internautas.org>
"""

import datetime
import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.event import Event, get_dated_events


def _make_event(
    title: str | None,
    otd: str | None,
    *,
    nsfw: bool | None = None,
    img_alt_text: str | None = None,
    img_src: str | None = None,
) -> Event:
    """Create a minimal Event with the given parameters."""
    return Event(
        {
            "id": None,
            "title": title,
            "slugTitle": "test",
            "otd": otd,
            "description": None,
            "imgAltText": img_alt_text,
            "NSFW": nsfw,
            "imgSrc": img_src,
            "date": "1714-11-09",
            "links": [],
            "tags": [],
            "day": "11",
            "month": "0",
        }
    )


def test_short_title_is_returned_as_is() -> None:
    """Test that a short file is returned."""
    event = _make_event("Short", "description.")
    assert event.nice_title(max_length=200) == "Short description."


def test_truncates_at_word_boundary() -> None:
    """Test truncates when needed."""
    event = _make_event("A very long title", "that goes on and on")
    result = event.nice_title(max_length=20)
    assert len(result) <= 20
    assert result.endswith("...")


def test_truncates_at_sentence_boundary() -> None:
    """Test truncated at sentence boundary."""
    event = _make_event(
        "Dr. Smith went to Washington.",
        "He met the president there.",
    )
    result = event.nice_title(max_length=40)
    # Should end at "Washington..." (sentence end), not mid-sentence.
    assert "Washington..." in result


def test_does_not_split_after_abbreviation() -> None:
    """Test abbreviation don't truncates."""
    event = _make_event("Eugene V. Debs", "was a socialist leader.")
    result = event.nice_title(max_length=20)
    # Should not end at "V...".
    assert "V..." not in result
    assert result.endswith("Debs...")


def test_does_not_split_after_initial() -> None:
    """Do not treat a single uppercase letter + dot as a sentence end."""
    event = _make_event("John F. Kennedy", "was a president.")
    result = event.nice_title(max_length=15)
    assert "...." not in result
    assert result.endswith("John F...")
    # With max_length=15, the useful text is "John F.", so the result
    # is "John F..." (the initial's dot is collapsed into the ellipsis).


def test_handles_none_title_or_otd() -> None:
    """Test none title not breaks logic."""
    event = _make_event(None, "only otd")
    assert event.nice_title(max_length=200) == "only otd"


def test_get_content_encodes_spaces_in_links() -> None:
    """Build an event with a link containing a space."""
    event = Event(
        {
            "id": None,
            "title": "Test event",
            "slugTitle": "test-event",
            "otd": "",
            "description": "",
            "imgAltText": None,
            "NSFW": False,
            "imgSrc": None,
            "date": "1714-11-09",
            "links": ["https://example.com/a page"],
            "tags": [],
            "day": "11",
            "month": "09",
            "langcode": "",
            "base_event_url": "https://example.com/",
            "base_event_img_url": "https://example.com/",
        }
    )

    # Spaces in URLs must be percent-encoded in Markdown links.
    assert "[example.com](https://example.com/a%20page)" in event.get_content()


def _fake_create_client(_url: str, _key: str) -> MagicMock:
    """Return a mocked Supabase client with a non-dictionary event row."""
    client = MagicMock()
    query = client.table.return_value.select.return_value
    query.eq.return_value.eq.return_value.execute.return_value = (
        SimpleNamespace(data=[True])
    )
    return client


def _preserve_supabase_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Restore the shared Supabase configuration after each test."""
    supabase_config = apc_lb_conf.supabase

    for attribute in (
        "url",
        "key",
        "base_event_url",
        "base_event_img_url",
    ):
        monkeypatch.setattr(
            supabase_config,
            attribute,
            getattr(supabase_config, attribute),
        )


def _fake_create_client_with_data(data: list[object]) -> MagicMock:
    """Return a mocked Supabase client with the supplied response rows."""
    client = MagicMock()
    query = client.table.return_value.select.return_value
    query.eq.return_value.eq.return_value.execute.return_value = (
        SimpleNamespace(data=data)
    )
    return client


def test_get_dated_events_returns_empty_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return an empty list when Supabase finds no dated events."""
    _preserve_supabase_config(monkeypatch)

    client = _fake_create_client_with_data([])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        MagicMock(return_value=client),
    )

    events = get_dated_events(
        date=datetime.date(2026, 12, 4),
        url="https://example.com",
        key="test-key",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )

    assert events == []


def test_get_dated_events_builds_events_from_dictionary_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Build Event objects when Supabase returns dictionary rows."""
    _preserve_supabase_config(monkeypatch)

    row = {"id": "test-event"}
    client = _fake_create_client_with_data([row])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        MagicMock(return_value=client),
    )

    expected_event = MagicMock(spec=Event)
    event_factory = MagicMock(return_value=expected_event)
    monkeypatch.setattr(
        "apc_lemmy_bot.event.Event",
        event_factory,
    )

    events = get_dated_events(
        date=datetime.date(2026, 12, 4),
        url="https://example.com",
        key="test-key",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )

    assert events == [expected_event]
    event_factory.assert_called_once_with(
        row,
        "https://example.com/events/",
        "https://example.com/images/",
        None,
    )


def test_get_dated_events_rejects_non_dictionary_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raise a TypeError when Supabase returns a non-dictionary event row."""
    _preserve_supabase_config(monkeypatch)

    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        _fake_create_client,
    )

    # Non-dictionary rows must be rejected before creating Event objects.
    with pytest.raises(TypeError, match="Expected each Supabase event"):
        get_dated_events(
            date=datetime.date(2026, 12, 4),
            url="https://example.com",
            key="test-key",
            base_event_url="https://example.com/events/",
            base_event_img_url="https://example.com/images/",
        )


def test_get_content_no_double_comma_when_link_is_none(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A ``None`` in ``links`` must log a warning and not produce double commas."""
    event = _make_event("Title", "otd")
    event.links = ["https://a.com", None, "https://b.com"]

    with caplog.at_level(logging.WARNING, logger="apc_lemmy_bot.event"):
        content = event.get_content()

    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.WARNING
    assert caplog.records[0].message == "Link '1' missed, it's None."

    assert ", ," not in content
    assert "[a.com]" in content
    assert "[b.com]" in content


def test_get_content_without_missing_links_does_not_log_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Valid links must not produce warnings."""
    event = _make_event("Title", "otd")
    event.links = ["https://a.com", "https://b.com"]

    with caplog.at_level(logging.WARNING, logger="apc_lemmy_bot.event"):
        event.get_content()

    assert not caplog.records


def test_get_content_no_double_comma_when_tag_is_not_str() -> None:
    """A non-``str`` in ``tags`` must not produce a double comma."""
    event = _make_event("Title", "otd")
    event.tags = ["one", None, "two"]  # type: ignore[list-item]
    content = event.get_content()
    assert ", ," not in content
    assert "#one" in content
    assert "#two" in content


def test_nice_description_handles_crlf() -> None:
    r"""``\r\n`` line endings must be treated like ``\n``."""
    event = _make_event("Title", "otd")
    event.description = 'First paragraph.\r\n\r\n"A quote."\r\n\r\n- Author'
    result = event.nice_description()
    # The quote block must be transformed into a blockquote.
    assert "> *" in result
    assert "> `" in result


def test_nice_description_handles_lf() -> None:
    r"""``\n`` line endings must keep working."""
    event = _make_event("Title", "otd")
    event.description = 'First paragraph.\n\n"A quote."\n\n- Author'
    result = event.nice_description()
    assert "> *" in result
    assert "> `" in result


def test_nsfw_image_and_description_inside_spoiler() -> None:
    """NSFW: image and description are both inside the spoiler block."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=True,
        img_src="https://example.com/img.png",
        img_alt_text="A descriptive alt",
    )
    content = event.get_content()
    assert "::: spoiler Image (NSFW):\n" in content
    opening = content.index("::: spoiler Image (NSFW):\n")
    closing = content.index(":::", opening + 1)
    inner = content[opening:closing]
    assert "https://example.com/img.png" in inner
    assert "Image: *A descriptive alt*" in inner


def test_nsfw_image_only_no_description() -> None:
    """NSFW: image without description must not emit 'Image: **'."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=True,
        img_src="https://example.com/img.png",
        img_alt_text="",
    )
    content = event.get_content()
    assert "https://example.com/img.png" in content
    assert "Image:" not in content


def test_nsfw_whitespace_alt_text_skips_description() -> None:
    """NSFW: whitespace-only alt text is treated as empty."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=True,
        img_src="https://example.com/img.png",
        img_alt_text="   ",
    )
    content = event.get_content()
    assert "Image:" not in content


def test_nsfw_padded_alt_text_is_stripped() -> None:
    """NSFW: surrounding whitespace is stripped from the alt text."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=True,
        img_src="https://example.com/img.png",
        img_alt_text="  padded  ",
    )
    content = event.get_content()
    assert "Image: *padded*" in content


def test_non_nsfw_image_and_description_outside_spoiler() -> None:
    """Non-NSFW: image and description stay outside any spoiler."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=False,
        img_src="https://example.com/img.png",
        img_alt_text="hello",
    )
    content = event.get_content()
    assert "::: spoiler" not in content
    assert "https://example.com/img.png" in content
    assert "Image: *hello*" in content


def test_non_nsfw_empty_alt_text_skips_description() -> None:
    """Non-NSFW: empty alt text must not emit 'Image: **'."""
    event = _make_event(
        "Title",
        "otd",
        nsfw=False,
        img_src="https://example.com/img.png",
        img_alt_text="",
    )
    content = event.get_content()
    assert "Image:" not in content
    assert "https://example.com/img.png" in content
