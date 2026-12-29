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
from unittest.mock import MagicMock, call

import pytest

from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.config import SupabaseConfig
from apc_lemmy_bot.context import ExecutionContext
from apc_lemmy_bot.event import Event, get_dated_events


def _make_event(
    title: str | None,
    otd: str | None,
    *,
    nsfw: bool | None = None,
    img_alt_text: str | None = None,
    img_src: str | None = None,
    base_event_url: str | None = None,
    base_event_img_url: str | None = None,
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
        },
        base_event_url=base_event_url,
        base_event_img_url=base_event_img_url,
    )


def test_event_without_explicit_urls_ignores_global_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Event must not obtain missing URLs from global configuration."""
    monkeypatch.setattr(
        apc_lb_conf.supabase,
        "base_event_url",
        "https://global.example/events/",
    )
    monkeypatch.setattr(
        apc_lb_conf.supabase,
        "base_event_img_url",
        "https://global.example/images/",
    )

    event = _make_event("Title", "description", img_src="image.png")

    assert event.base_event_url is None
    assert event.base_event_img_url is None
    assert event.get_event_url() is None
    assert event.get_image_url() is None

    content = event.get_content()
    assert "- Source:" not in content
    assert "![Image]" not in content


def test_event_uses_explicit_base_urls() -> None:
    """Event must use explicitly supplied event and image base URLs."""
    event = _make_event(
        "Title",
        "description",
        img_src="image.png",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )

    assert event.get_event_url() == "https://example.com/events/test"
    assert event.get_image_url() == "https://example.com/images/image.png"


def test_event_equality_and_hash_ignore_persisted_absolute_urls() -> None:
    """Ignore persisted absolute URL snapshots in equality and hashing."""
    original = _make_event(
        "Title",
        "description",
        img_src="image.png",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )
    restored = _make_event(
        "Title",
        "description",
        img_src="image.png",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )
    restored.event_url = original.get_event_url()
    restored.img_url = original.get_image_url()

    assert original.event_url is None
    assert original.img_url is None
    assert restored.event_url == original.get_event_url()
    assert restored.img_url == original.get_image_url()
    assert original == restored
    assert hash(original) == hash(restored)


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


def _fake_create_client_with_data(data: list[object]) -> MagicMock:
    """Return a mocked Supabase client with the supplied response rows."""
    client = MagicMock()
    query = client.table.return_value.select.return_value
    query.eq.return_value.eq.return_value.execute.return_value = (
        SimpleNamespace(data=data)
    )
    return client


def test_get_dated_events_reuses_shared_execution_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reuse the captured UTC date across calls sharing one context."""
    client = _fake_create_client_with_data([])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client", lambda *_args: client
    )

    capture = MagicMock(
        side_effect=AssertionError("Unexpected context capture")
    )
    monkeypatch.setattr(ExecutionContext, "capture", capture)

    config = SupabaseConfig(url="https://example.com", key="test-key")
    context = ExecutionContext(
        started_at_utc=datetime.datetime(
            2026, 12, 31, 23, 59, tzinfo=datetime.UTC
        )
    )

    get_dated_events(config, execution_context=context)
    get_dated_events(config, execution_context=context)

    query = client.table.return_value.select.return_value
    assert [call.args for call in query.eq.call_args_list] == [
        ("month", "12"),
        ("month", "12"),
    ]
    assert [call.args for call in query.eq.return_value.eq.call_args_list] == [
        ("day", "31"),
        ("day", "31"),
    ]
    capture.assert_not_called()


def test_get_dated_events_explicit_date_overrides_execution_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Prefer an explicit date over the execution context date."""
    client = _fake_create_client_with_data([])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client", lambda *_args: client
    )

    capture = MagicMock(
        side_effect=AssertionError("Unexpected context capture")
    )
    monkeypatch.setattr(ExecutionContext, "capture", capture)

    config = SupabaseConfig(url="https://example.com", key="test-key")
    context = ExecutionContext(
        started_at_utc=datetime.datetime(
            2026, 12, 31, 23, 59, tzinfo=datetime.UTC
        )
    )

    get_dated_events(
        config,
        date=datetime.date(2027, 1, 2),
        execution_context=context,
    )

    query = client.table.return_value.select.return_value
    query.eq.assert_called_once_with("month", "1")
    query.eq.return_value.eq.assert_called_once_with("day", "2")
    capture.assert_not_called()


def test_get_dated_events_captures_context_when_date_is_omitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Capture a context when neither a date nor a context is supplied."""
    client = _fake_create_client_with_data([])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client", lambda *_args: client
    )

    context = ExecutionContext(
        started_at_utc=datetime.datetime(2026, 12, 4, tzinfo=datetime.UTC)
    )
    capture = MagicMock(return_value=context)
    monkeypatch.setattr(ExecutionContext, "capture", capture)

    config = SupabaseConfig(url="https://example.com", key="test-key")

    get_dated_events(config)

    query = client.table.return_value.select.return_value
    query.eq.assert_called_once_with("month", "12")
    query.eq.return_value.eq.assert_called_once_with("day", "4")
    capture.assert_called_once_with()


def test_get_dated_events_captures_new_context_for_independent_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Capture a separate context for each independent call."""
    client = _fake_create_client_with_data([])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client", lambda *_args: client
    )

    contexts = [
        ExecutionContext(
            started_at_utc=datetime.datetime(
                2026, 12, 31, 23, 59, tzinfo=datetime.UTC
            )
        ),
        ExecutionContext(
            started_at_utc=datetime.datetime(
                2027, 1, 1, 0, 1, tzinfo=datetime.UTC
            )
        ),
    ]
    capture = MagicMock(side_effect=contexts)
    monkeypatch.setattr(ExecutionContext, "capture", capture)

    config = SupabaseConfig(url="https://example.com", key="test-key")

    get_dated_events(config)
    get_dated_events(config)

    query = client.table.return_value.select.return_value
    assert [call.args for call in query.eq.call_args_list] == [
        ("month", "12"),
        ("month", "1"),
    ]
    assert [call.args for call in query.eq.return_value.eq.call_args_list] == [
        ("day", "31"),
        ("day", "1"),
    ]
    capture.assert_has_calls([call(), call()])
    assert capture.call_count == 2


def test_get_dated_events_returns_empty_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Return an empty list when Supabase finds no dated events."""
    client = _fake_create_client_with_data([])
    client_factory = MagicMock(return_value=client)
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        client_factory,
    )

    config = SupabaseConfig(
        url="https://example.com",
        key="test-key",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )
    events = get_dated_events(config, date=datetime.date(2026, 12, 4))

    client_factory.assert_called_once_with("https://example.com", "test-key")

    assert events == []


def test_get_dated_events_builds_events_from_dictionary_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Build Event objects when Supabase returns dictionary rows."""
    row = {"id": "test-event"}
    client = _fake_create_client_with_data([row])
    client_factory = MagicMock(return_value=client)
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        client_factory,
    )

    expected_event = MagicMock(spec=Event)
    event_factory = MagicMock(return_value=expected_event)
    monkeypatch.setattr(
        "apc_lemmy_bot.event.Event",
        event_factory,
    )

    config = SupabaseConfig(
        url="https://example.com",
        key="test-key",
        base_event_url="https://example.com/events/",
        base_event_img_url="https://example.com/images/",
    )
    events = get_dated_events(config, date=datetime.date(2026, 12, 4))

    client_factory.assert_called_once_with("https://example.com", "test-key")
    assert events == [expected_event]
    event_factory.assert_called_once_with(
        row,
        "https://example.com/events/",
        "https://example.com/images/",
        None,
    )


def test_get_dated_events_keeps_supabase_configurations_independent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep separate Supabase configurations independent across fetches."""
    first_row = {"id": "first-event"}
    second_row = {"id": "second-event"}
    first_client = _fake_create_client_with_data([first_row])
    second_client = _fake_create_client_with_data([second_row])

    client_factory = MagicMock(side_effect=[first_client, second_client])
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        client_factory,
    )

    first_event = MagicMock(spec=Event)
    second_event = MagicMock(spec=Event)
    event_factory = MagicMock(side_effect=[first_event, second_event])
    monkeypatch.setattr("apc_lemmy_bot.event.Event", event_factory)

    first_config = SupabaseConfig(
        url="https://first.example",
        key="first-key",
        base_event_url="https://first.example/events/",
        base_event_img_url="https://first.example/images/",
    )
    second_config = SupabaseConfig(
        url="https://second.example",
        key="second-key",
        base_event_url="https://second.example/events/",
        base_event_img_url="https://second.example/images/",
    )

    global_config_before = (
        apc_lb_conf.supabase.url,
        apc_lb_conf.supabase.key,
        apc_lb_conf.supabase.base_event_url,
        apc_lb_conf.supabase.base_event_img_url,
    )

    first_events = get_dated_events(
        first_config,
        date=datetime.date(2026, 12, 4),
    )
    second_events = get_dated_events(
        second_config,
        date=datetime.date(2026, 12, 4),
    )

    assert first_events == [first_event]
    assert second_events == [second_event]
    assert client_factory.call_count == 2
    assert client_factory.call_args_list[0].args == (
        "https://first.example",
        "first-key",
    )
    assert client_factory.call_args_list[1].args == (
        "https://second.example",
        "second-key",
    )
    assert event_factory.call_args_list[0].args == (
        first_row,
        "https://first.example/events/",
        "https://first.example/images/",
        None,
    )
    assert event_factory.call_args_list[1].args == (
        second_row,
        "https://second.example/events/",
        "https://second.example/images/",
        None,
    )
    assert global_config_before == (
        apc_lb_conf.supabase.url,
        apc_lb_conf.supabase.key,
        apc_lb_conf.supabase.base_event_url,
        apc_lb_conf.supabase.base_event_img_url,
    )


def test_get_dated_events_rejects_non_dictionary_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Raise a TypeError when Supabase returns a non-dictionary event row."""
    monkeypatch.setattr(
        "apc_lemmy_bot.event.create_client",
        _fake_create_client,
    )

    # Non-dictionary rows must be rejected before creating Event objects.
    with pytest.raises(TypeError, match="Expected each Supabase event"):
        get_dated_events(
            SupabaseConfig(
                url="https://example.com",
                key="test-key",
                base_event_url="https://example.com/events/",
                base_event_img_url="https://example.com/images/",
            ),
            date=datetime.date(2026, 12, 4),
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
