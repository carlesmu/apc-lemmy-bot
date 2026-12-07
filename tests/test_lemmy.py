#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""Tests for the apc_lemmy_bot.lemmy module."""

import inspect

from apc_lemmy_bot import lemmy


def test_login_default_instance_is_not_user() -> None:
    """The default value of ``instance`` must not be the Lemmy user.

    The signature used to have ``instance: str = apc_lb_conf.lemmy.user``
    instead of ``apc_lb_conf.lemmy.instance``. This test guards against
    that regression.
    """
    sig = inspect.signature(lemmy.login)
    default_instance = sig.parameters["instance"].default
    default_user = sig.parameters["user"].default

    assert default_instance != default_user, (
        "The default value of `instance` is the same as the default value "
        "of `user`. It should be `apc_lb_conf.lemmy.instance`."
    )
