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
"""Shared posting logic for the apc_lemmy_bot ``CLI``."""

import logging
import tempfile
from pathlib import Path
from typing import Any

import typer

import apc_lemmy_bot.database
from apc_lemmy_bot import apc_lb_conf
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.lemmy import (
    LemmyError,
    create_event_post,
    login,
    upload_img,
)
from apc_lemmy_bot.resilient_uuid import UUID

__all__ = ["post_event"]

logger = logging.getLogger(__name__)


def post_event(
    event: Event,
    lemmy_instance: str,
    lemmy_user: str,
    lemmy_password: str,
    lemmy_community: str,
    database_obj: apc_lemmy_bot.database.Database | None = None,
    silence: bool = False,
) -> dict[Any, Any] | None:
    """
    Post an event to a Lemmy instance.

    Parameters
    ----------
    event : Event
        The event to post.
    lemmy_instance : str
        The Lemmy instance URL.
    lemmy_user : str
        The Lemmy user.
    lemmy_password : str
        The Lemmy user's password.
    lemmy_community : str
        The community where the post will be created.
    database_obj : Database or None, optional
        The database object, if the event has images to upload. The
        default is ``None``.
    silence : bool, optional
        Whether to suppress output. The default is ``False``.

    Returns
    -------
    dict or None
        The post data if successful, ``None`` otherwise.

    Raises
    ------
    ``typer.Exit``
        If the event cannot be posted.
    """
    if not silence:
        logger.info(
            "Logging to lemmy instance %s",
            apc_lb_conf.lemmy.instance,
        )
    try:
        lemmy = login(lemmy_instance, lemmy_user, lemmy_password)
    except LemmyError as err:
        logger.exception("LemmyError occurred")
        raise typer.Exit(1) from err

    if not silence:
        logger.info("Logged in.")

    # Upload the image if it is in the database and not in Lemmy.
    if database_obj is not None:
        view = database_obj.get_view_by_id(UUID(event.id))
        if (
            view is not None
            and "extended" in view.__dict__
            and "images" in view.__dict__
            and "imgSrc" in event.__dict__
            and event.imgSrc is not None
            and (view.extended.img_url is None or not view.extended.img_url)
            and view.images[0]
            and view.images[0].img
        ):
            if not silence:
                logger.info("Uploading image.")
            _suffix: str = (
                event.imgSrc.replace("/", "_").replace("\\", "_")
                if event.imgSrc is not None
                else ""
            )
            with tempfile.NamedTemporaryFile(
                suffix=_suffix,
                delete=False,
            ) as tmp_file:
                tmp_file.write(
                    apc_lemmy_bot.database.large_binary_to_bytes(
                        view.images[0].img,
                    ),
                )
            tmp_file.close()
            img_url = ""
            try:
                img_url = upload_img(lemmy, tmp_file.name)
            except LemmyError as err:
                Path(tmp_file.name).unlink()
                logger.exception("LemmyError occurred")
                raise typer.Exit(1) from err
            Path(tmp_file.name).unlink()
            event.base_event_img_url = ""
            event.imgSrc = img_url

    if not silence:
        logger.info("Posting %s: %s", event.id, event.slugTitle)
    try:
        ret = create_event_post(
            event,
            lemmy,
            lemmy_community,
            langcode=event.langcode,
        )
    except LemmyError as err:
        logger.exception("LemmyError occurred")
        raise typer.Exit(1) from err

    if not silence:
        if ret:
            logger.info("Posted: %s", ret["post_view"]["post"]["ap_id"])
        else:
            logger.info("Posted.")
    return ret
