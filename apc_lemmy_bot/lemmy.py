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
"""apc_lemmy_bot Lemmy module."""

import logging
import time
from typing import Any, cast

from pythorhead import Lemmy
from pythorhead.types import LanguageType

from apc_lemmy_bot import LEMMY_MAX_TITLE_LENGTH, apc_lb_conf
from apc_lemmy_bot.event import Event

__all__ = ["LemmyError", "create_event_post", "login", "upload_img"]

logger = logging.getLogger(__name__)


class LemmyError(Exception):
    """Exception raised for errors connecting to the Lemmy instance."""


def login(
    instance: str = apc_lb_conf.lemmy.instance,
    user: str = apc_lb_conf.lemmy.user,
    password: str = apc_lb_conf.lemmy.password,
) -> Lemmy:
    """Login into a Lemmy instance."""
    apc_lb_conf.lemmy.instance = instance
    apc_lb_conf.lemmy.user = user
    apc_lb_conf.lemmy.password = password

    lemmy = Lemmy(instance, raise_exceptions=True, request_timeout=10)
    if not lemmy.nodeinfo:
        msg = f"Sorry, cannot connect to the Lemmy instance {instance}."
        raise LemmyError(msg)

    if not lemmy.log_in(user, password):
        msg = (
            f"Sorry, cannot login {user} into {instance}. Bad user "
            "or wrong password."
        )
        raise LemmyError(msg)

    return lemmy


def upload_img(lemmy: Lemmy, file_name: str) -> str:
    """
    Upload an image to a Lemmy instance.

    Parameters
    ----------
    lemmy : pythorhead.Lemmy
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
        or "image_url" not in uploaded[0]
        or "delete_url" not in uploaded[0]
    ):
        msg = f"Sorry, cannot upload {file_name}: {uploaded}"
        raise LemmyError(msg)
    print(uploaded)
    return f"{uploaded[0]['image_url']}"


def _create_post(
    lemmy: Lemmy,
    title: str,
    url: str,
    body: str,
    nsfw: bool,
    community: str,
    honeypot: str | None = None,
    langcode: str | None = None,
) -> dict[Any, Any] | None:
    """Create a Lemmy post."""
    # Look for the language_id
    language_id = 0  # any
    if langcode is not None:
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


def _find_post(
    lemmy: Lemmy, community: str, title: str
) -> dict[Any, Any] | None:
    """
    Find a post with the given title in the community.

    Parameters
    ----------
    lemmy : Lemmy
        The Lemmy instance.
    community : str
        The community name.
    title : str
        The post title to look for.

    Returns
    -------
    dict or None
        The ``post_view`` if found, ``None`` otherwise.
    """
    try:
        community_id = lemmy.discover_community(community)
        if community_id is None:
            return None
        posts = lemmy.post.list(community_id=community_id, limit=10)
        for post_view in posts:
            if post_view["post"]["name"] == title:
                return cast("dict[Any, Any]", post_view)
    except Exception:
        # Best-effort check: if the lookup fails for any reason
        # (network error, API error, unexpected response format),
        # assume the post does not exist and let the caller retry.
        # Log the exception so the failure is not silent.
        logger.exception(
            "Could not check if post '%s' exists in community '%s'",
            title,
            community,
        )
    return None


def _find_post_with_retries(
    lemmy: Lemmy,
    community: str,
    title: str,
    retries: int = 3,
    delay: float = 1.0,
) -> dict[Any, Any] | None:
    """
    Find a post with retries, in case Lemmy has not propagated it yet.

    Parameters
    ----------
    lemmy : Lemmy
        The Lemmy instance.
    community : str
        The community name.
    title : str
        The post title to look for.
    retries : int, optional
        Number of attempts. The default is 3.
    delay : float, optional
        Seconds to wait between attempts. The default is 1.0.

    Returns
    -------
    dict or None
        The ``post_view`` if found, ``None`` otherwise.
    """
    for attempt in range(retries):
        if (post := _find_post(lemmy, community, title)) is not None:
            return post
        if attempt < retries - 1:
            time.sleep(delay)
    return None


def create_event_post(
    event: Event,
    lemmy: Lemmy,
    community: str = apc_lb_conf.lemmy.community,
    honeypot: str | None = None,
    langcode: str | None = None,
    retries: int = 3,
) -> dict[Any, Any] | None:
    """
    Create a Lemmy post using an event.

    When we don't have a link to the event, we upload the image to the Lemmy
    instance.
    """
    apc_lb_conf.lemmy.community = community

    # We post the image, if it not exists, the link to the event:
    if (_url := event.get_image_url()) is None:
        _url = event.get_event_url()
    for try_num in range(retries):
        try:
            return _create_post(
                lemmy,
                title=event.nice_title(LEMMY_MAX_TITLE_LENGTH),
                url=_url,
                body=event.get_content(),
                nsfw=event.NSFW if event.NSFW else False,
                community=community,
                honeypot=honeypot,
                langcode=langcode,
            )
        except Exception as err:
            logger.warning(
                "[%d/%d] Error creating post for event %s (%s): %s",
                try_num + 1,
                retries,
                event.id,
                type(err).__name__,
                err,
                exc_info=True,
            )
            if try_num == retries - 1:
                raise
    msg = "This code cannot be executed. Contacts devs."
    raise LemmyError(msg)
