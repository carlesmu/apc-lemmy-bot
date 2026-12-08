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
"""Tests for the apc_lemmy_bot package configuration."""

from apc_lemmy_bot import ApcLemmyBotLemmyConf


def test_default_lemmy_config_has_no_personal_values() -> None:
    """The default Lemmy config must not contain personal values.

    The defaults used to be the original author's values (``roig`` and
    ``workingclasscalendar@lemmy.world``). They made no sense for
    other users and were shown in the ``--help`` output and in the
    manpage.
    """
    conf = ApcLemmyBotLemmyConf()
    assert conf.user == ""
    assert conf.community == ""


def test_default_lemmy_instance_is_lemmy_ml() -> None:
    """The default Lemmy instance must be https://lemmy.ml."""
    conf = ApcLemmyBotLemmyConf()
    assert conf.instance == "https://lemmy.ml"
