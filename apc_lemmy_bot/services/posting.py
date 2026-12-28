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

import apc_lemmy_bot.database
from apc_lemmy_bot.config import LemmyConfig, PostingConfig
from apc_lemmy_bot.event import Event
from apc_lemmy_bot.exceptions import LemmyError
from apc_lemmy_bot.lemmy import (
    create_event_post,
    login,
    upload_img,
)
from apc_lemmy_bot.resilient_uuid import UUID

__all__ = ["LemmyError", "post_event"]

logger = logging.getLogger(__name__)


def post_event(
    event: Event,
    lemmy_config: LemmyConfig,
    posting_config: PostingConfig,
    database_obj: apc_lemmy_bot.database.Database | None = None,
    silence: bool = False,
) -> dict[Any, Any] | None:
    """
    Post an event to a Lemmy instance.

    Parameters
    ----------
    event : Event
        The event to post.
    lemmy_config : LemmyConfig
        Lemmy connection and community configuration.
    posting_config : PostingConfig
        Publication timing and retry settings.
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
    LemmyError
        If login, image upload, or a Lemmy lookup operation fails.
    Exception
        If all post creation attempts fail. The final creation exception
        is propagated unchanged.

    Notes
    -----

    .. versionchanged:: 0.11.0
       ``LemmyConfig`` and ``PostingConfig`` are now explicit required
       arguments, allowing callers to control connection and publication
       settings independently.

    .. versionchanged:: 0.10.1
       ``post_event()`` now propagates posting errors instead of converting
       them to ``typer.Exit``. ``CLI`` commands perform that conversion.
    """
    if not silence:
        logger.info(
            "Logging to lemmy instance %s",
            lemmy_config.instance,
        )
    lemmy = login(lemmy_config)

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
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_file = Path(tmp_dir) / f"image{_suffix}"
                tmp_file.write_bytes(
                    apc_lemmy_bot.database.large_binary_to_bytes(
                        view.images[0].img,
                    ),
                )
                img_url = upload_img(lemmy, str(tmp_file))
            event.base_event_img_url = ""
            event.imgSrc = img_url

    if not silence:
        logger.info("Posting %s: %s", event.id, event.slugTitle)
    ret = create_event_post(
        event,
        lemmy,
        lemmy_config,
        langcode=event.langcode,
        posting_config=posting_config,
    )

    if not silence:
        if ret:
            logger.info("Posted: %s", ret["post_view"]["post"]["ap_id"])
        else:
            logger.info("Posted.")
    return ret
