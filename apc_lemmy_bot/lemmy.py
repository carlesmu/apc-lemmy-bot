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
"""apc_lemmy_bot Lemmy module."""

import datetime
import logging
import time
from typing import Any, cast

from pythorhead import Lemmy
from pythorhead.types import LanguageType

from apc_lemmy_bot import LEMMY_MAX_TITLE_LENGTH
from apc_lemmy_bot.config import LemmyConfig, PostingConfig
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.exceptions import LemmyError
from apc_lemmy_bot.network import is_network_error, sleep_before_retry

__all__ = ["LemmyError", "create_event_post", "login", "upload_img"]

logger = logging.getLogger(__name__)

_IMAGE_URL_KEY = "image_url"
_DELETE_URL_KEY = "delete_url"


def login(lemmy_config: LemmyConfig) -> Lemmy:
    """Login into a Lemmy instance.

    Parameters
    ----------
    lemmy_config : LemmyConfig
        Immutable connection settings for the Lemmy instance.

    Returns
    -------
    Lemmy
        The authenticated Lemmy client.

    Raises
    ------
    LemmyError
        If the instance cannot be reached or authentication fails.

    Notes
    -----
    .. versionchanged:: 0.11.0
       Authentication settings are now supplied through ``LemmyConfig``.
    """
    lemmy = Lemmy(
        lemmy_config.instance,
        raise_exceptions=True,
        request_timeout=lemmy_config.request_timeout_seconds,
    )
    if not lemmy.nodeinfo:
        msg = f"Sorry, cannot connect to the Lemmy instance {lemmy_config.instance}."
        raise LemmyError(msg)

    if not lemmy.log_in(lemmy_config.user, lemmy_config.password):
        msg = (
            f"Sorry, cannot login {lemmy_config.user} into {lemmy_config.instance}. Bad user "
            "or wrong password."
        )
        raise LemmyError(msg)

    return lemmy


def upload_img(lemmy: Lemmy, file_name: str) -> str:
    """
    Upload an image to a Lemmy instance.

    Parameters
    ----------
    lemmy : ``pythorhead.Lemmy``
        The Lemmy instance obtained after login.
    file_name : str
        The path of the image to upload.

    Returns
    -------
    str
        The URL of the uploaded image.

    Raises
    ------
    LemmyError
        If the upload fails.
    """
    if not (uploaded := lemmy.image.upload(file_name)):
        msg = f"Sorry, cannot upload {file_name}."
        raise LemmyError(msg)

    if (
        len(uploaded) != 1
        or _IMAGE_URL_KEY not in uploaded[0]
        or _DELETE_URL_KEY not in uploaded[0]
    ):
        msg = f"Sorry, cannot upload {file_name}: {uploaded}"
        raise LemmyError(msg)
    logger.debug(
        "Uploaded image URL: %s",
        uploaded[0][_IMAGE_URL_KEY],
    )
    return f"{uploaded[0][_IMAGE_URL_KEY]}"


def _create_post(
    lemmy: Lemmy,
    title: str,
    url: str | None,
    body: str,
    nsfw: bool,
    community: str,
    honeypot: str | None = None,
    langcode: str | None = None,
) -> dict[Any, Any] | None:
    """Create a Lemmy post with an optional external URL.

    When no URL is available, Lemmy creates a text post.

    Parameters
    ----------
    langcode : str or None, optional
        Language code to assign to the post. When absent or empty,
        ``language_id=0`` is sent to Lemmy, meaning that no language
        restriction is specified.
    """
    # Lemmy language ID 0 means no language restriction (any language).
    language_id = 0
    if langcode:
        try:
            language_id = LanguageType[langcode].value
        except KeyError:
            logger.warning(
                "Langcode '%s' not defined in pythorhead.",
                langcode,
            )

    if (community_id := lemmy.discover_community(community)) is None:
        msg = f"Sorry, cannot find community '{community}'"
        raise LemmyError(msg)

    created: dict[Any, Any] | None = lemmy.post.create(
        community_id,
        name=title,
        url=url,
        body=body,
        nsfw=nsfw,
        honeypot=honeypot,
        language_id=language_id,
    )

    if not created:
        msg = (
            f"Sorry, cannot create post {title} in community_id={community_id}"
        )
        raise LemmyError(msg)

    return created


def _lookup_post(
    lemmy: Lemmy, community: str, title: str
) -> tuple[int | None, dict[Any, Any] | None]:
    """Look up a matching post among the ten most recent posts.

    Parameters
    ----------
    lemmy : Lemmy
        The authenticated Lemmy instance.
    community : str
        The community name.
    title : str
        The exact post title to look for.

    Returns
    -------
    tuple
        A pair containing the community ID and the matching post view.

        - ``(community_id, post_view)`` if a matching post is found.
        - ``(community_id, None)`` if the lookup succeeds but no
          matching post exists.
        - ``(None, None)`` if the community cannot be found.

    Notes
    -----
    Exceptions raised by the Lemmy API are propagated to the caller,
    which is responsible for handling lookup failures.
    """
    if (community_id := lemmy.discover_community(community)) is None:
        return None, None

    posts = lemmy.post.list(community_id=community_id, limit=10)
    for post_view in posts:
        if post_view["post"]["name"] == title:
            return community_id, cast("dict[Any, Any]", post_view)

    return community_id, None


def _find_post(
    lemmy: Lemmy, community: str, title: str
) -> dict[Any, Any] | None:
    """Find a post with the given title in the community.

    Parameters
    ----------
    lemmy : Lemmy
        The authenticated Lemmy instance.
    community : str
        The community name.
    title : str
        The post title to look for.

    Returns
    -------
    dict or None
        The post view if found. Returns ``None`` only when the lookup
        succeeds and no post with the requested title exists.

    Raises
    ------
    LemmyError
        If the community cannot be found or the lookup fails.
        The original exception is retained as the cause for API errors.
    """
    try:
        community_id, post = _lookup_post(lemmy, community, title)
    except LemmyError:
        raise
    except Exception as err:
        logger.exception(
            "Could not check if post '%s' exists in community '%s'",
            title,
            community,
        )
        msg = (
            f"Could not check if post '{title}' exists "
            f"in community '{community}'"
        )
        raise LemmyError(msg) from err

    if community_id is None:
        msg = f"Cannot find community '{community}'"
        raise LemmyError(msg)

    return post


def _find_post_with_retries(
    lemmy: Lemmy,
    community: str,
    title: str,
    retries: int = 3,
    delay: float = 1.0,
) -> dict[Any, Any] | None:
    """Find a post, retrying only when the lookup fails.

    A successful lookup returning None confirms that the post does not
    exist. If every lookup attempt fails, propagate the last error.

    Parameters
    ----------
    lemmy : Lemmy
        The authenticated Lemmy instance.
    community : str
        The community name.
    title : str
        The post title to look for.
    retries : int, optional
        Maximum number of lookup attempts. Must be at least one.
        The default is 3.
    delay : float, optional
        Seconds to wait between failed lookup attempts.
        The default is 1.0.

    Returns
    -------
    dict or None
        The post view if found, or None if a successful lookup
        confirms that no matching post exists.

    Raises
    ------
    ValueError
        If retries is less than one.
    LemmyError
        If all lookup attempts fail.
    """
    if retries < 1:
        msg = "retries must be at least 1"
        raise ValueError(msg)

    last_error: LemmyError | None = None

    for attempt in range(retries):
        try:
            post = _find_post(lemmy, community, title)
        except LemmyError as err:
            last_error = err
            logger.warning(
                "Post lookup attempt %d/%d failed for %r in %r: %s",
                attempt + 1,
                retries,
                title,
                community,
                err,
            )

            if attempt < retries - 1:
                time.sleep(delay)
        else:
            if post is not None:
                return post

            # A successful lookup confirms that the post does not exist.
            return None

    if last_error is not None:
        raise last_error

    return None


def _is_recent_post(
    post_view: dict[Any, Any], max_age_minutes: int = 60
) -> bool:
    """
    Check if a post was published recently.

    Parameters
    ----------
    post_view : dict
        The ``post_view`` returned by Lemmy.
    max_age_minutes : int, optional
        Maximum age in minutes to consider the post recent. The default
        is 60.

    Returns
    -------
    bool
        ``True`` if the post was published within ``max_age_minutes``,
        ``False`` otherwise.
    """
    if not (published := post_view.get("post", {}).get("published")):
        return False
    try:
        published_dt = datetime.datetime.fromisoformat(published)
    except (ValueError, TypeError, AttributeError):
        return False
    age = datetime.datetime.now(tz=datetime.UTC) - published_dt
    return age < datetime.timedelta(minutes=max_age_minutes)


def create_event_post(
    event: Event,
    lemmy: Lemmy,
    lemmy_config: LemmyConfig,
    honeypot: str | None = None,
    langcode: str | None = None,
    retries: int = 3,
    check_retries: int = 3,
    check_before_create: bool = False,
    *,
    posting_config: PostingConfig,
) -> dict[Any, Any] | None:
    """Create a Lemmy post using an event.

    When the event has no direct image URL, its image is uploaded to
    the Lemmy instance before creating the post.

    After a creation error, the function checks whether Lemmy actually
    created the post. A recently created matching post is returned
    instead of being published again. If the lookup succeeds but finds
    no recent matching post (including when only an older post with the
    same title exists), creation is retried. If the lookup remains
    inconclusive after all check attempts, the lookup error is propagated
    and creation is not retried.

    Parameters
    ----------
    event : Event
        Event whose content will be published.
    lemmy : Lemmy
        Authenticated Lemmy instance.
    lemmy_config : LemmyConfig
        Connection settings and destination community for the
        authenticated Lemmy instance.
    honeypot : str or None, optional
        Honeypot value passed to Lemmy.
    langcode : str or None, optional
        Language code supplied by the event. If absent or empty,
        ``posting_config.default_language_code`` is used when configured.
        If neither provides a language, Lemmy receives language ID ``0``,
        meaning that no language restriction is specified.
    retries : int, optional
        Maximum number of post creation attempts. The default is 3.
    check_retries : int, optional
        Maximum number of attempts to verify whether a post exists.
        The default is 3.
    check_before_create : bool, optional
        Check for an existing post before the first creation attempt.
        The lookup compares titles among the ten most recent posts;
        it does not use a unique event identifier.

        Disabled by default because different events may share the
        same title. Enabling this option could therefore cause a
        legitimate publication to be skipped. The ``CLI`` does not enable
        this option. When enabled explicitly, the lookup uses
        ``check_retries`` and the lookup retry delay in
        ``posting_config``. The default is False.
    posting_config : PostingConfig
        Publication timing settings used for lookup and creation retries.

    Returns
    -------
    dict or None
        The created post or an existing post found during verification.

    Raises
    ------
    LemmyError
        If a required lookup remains inconclusive or the community
        cannot be found.
    Exception
        If all creation attempts fail, the final creation exception
        is propagated.

    Notes
    -----
    .. versionchanged:: 0.11.0
       The destination community and publication retry delays are now
       supplied through ``LemmyConfig`` and ``PostingConfig``.
    """
    # Prefer the event language; use the configured default when absent.
    effective_langcode = (
        langcode or posting_config.default_language_code or None
    )

    # We post the image, if it not exists, the link to the event:
    if (_url := event.get_image_url()) is None:
        _url = event.get_event_url()

    title = event.nice_title(LEMMY_MAX_TITLE_LENGTH)

    # Case 7: check if the post already exists (e.g. the process died
    # after creating it in a previous run).
    if check_before_create:
        existing = _find_post_with_retries(
            lemmy,
            lemmy_config.community,
            title,
            retries=check_retries,
            delay=posting_config.post_lookup_retry_delay_seconds,
        )
        if existing is not None:
            logger.warning(
                "Post %r already exists in community %r, skipping.",
                title,
                lemmy_config.community,
            )
            return {"post_view": existing}

    last_error: Exception | None = None

    for try_num in range(retries):
        try:
            return _create_post(
                lemmy,
                title=title,
                url=_url,
                body=event.get_content(),
                nsfw=event.NSFW or False,
                community=lemmy_config.community,
                honeypot=honeypot,
                langcode=effective_langcode,
            )
        except Exception as err:
            # The Lemmy client and transport expose different exception types.
            # Catch any creation failure to verify whether the post was created
            # before retrying; otherwise, a retry could create a duplicate.
            last_error = err
            is_network = is_network_error(err)
            logger.warning(
                "[%d/%d] Error creating post for event %s (%s): %s",
                try_num + 1,
                retries,
                event.id,
                type(err).__name__,
                err,
                exc_info=True,
            )

            # Case 1, 3, 6: if the error is a network error, the post
            # may have been created but not propagated yet. Wait a bit
            # before checking.
            if is_network:
                sleep_before_retry(
                    posting_config.network_error_recovery_delay_seconds,
                    "network error, the post may have been created",
                    logger,
                )

            # Case 1, 5: check if the post was actually created.
            if (
                existing := _find_post_with_retries(
                    lemmy,
                    lemmy_config.community,
                    title,
                    retries=check_retries,
                    delay=posting_config.post_lookup_retry_delay_seconds,
                )
            ) is not None:
                if _is_recent_post(existing):
                    logger.warning(
                        "Post %r already exists in community %r "
                        "(created without confirmation), not retrying.",
                        title,
                        lemmy_config.community,
                    )
                    return {"post_view": existing}
                logger.warning(
                    "Post %r found in community %r but it is not recent, "
                    "ignoring it and retrying.",
                    title,
                    lemmy_config.community,
                )

            # Case 6: if the error was a network error and no recent
            # matching post was found, wait a bit more before retrying.
            if is_network:
                sleep_before_retry(
                    posting_config.post_creation_retry_delay_seconds,
                    "network error and post not found, retrying",
                    logger,
                )

            if try_num == retries - 1:
                raise

    # All retries exhausted.
    if last_error is not None:
        raise last_error
    msg = "This code cannot be executed. Contacts devs."
    raise LemmyError(msg)
