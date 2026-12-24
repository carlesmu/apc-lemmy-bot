#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: ChatGPT [GPT-6] (2026-12)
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
"""Integration tests for the cron execution wrapper."""

import os
import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.name == "nt",
    reason="The cron wrapper integration tests require a POSIX environment.",
)

PROJECT_DIR = Path(__file__).resolve().parents[2]
WRAPPER = PROJECT_DIR / "examples" / "cron" / "apc-lemmy-bot-cron.sh"


def prepare_wrapper(tmp_path: Path) -> tuple[Path, Path]:
    """Create a test wrapper with a fake script and logger."""
    test_script = tmp_path / "test-bot.sh"
    fake_logger = tmp_path / "logger"
    test_wrapper = tmp_path / "wrapper.sh"

    test_script.write_text(
        """#!/bin/sh
printf 'First message\\n'
if [ -n "${WAIT_FOR_FILE:-}" ]; then
    while [ ! -e "$WAIT_FOR_FILE" ]; do
        sleep 0.01
    done
fi
printf 'Second message\\n'
exit "${TEST_EXIT_CODE:-0}"
"""
    )
    test_script.chmod(0o755)

    fake_logger.write_text(
        """#!/bin/sh
while [ "$#" -gt 0 ]; do
    shift
done
cat >> "$LOGGER_OUTPUT"
if [ "${LOGGER_FAIL:-0}" -eq 1 ]; then
    exit 1
fi
"""
    )
    fake_logger.chmod(0o755)

    wrapper_content = WRAPPER.read_text()
    wrapper_content = wrapper_content.replace(
        'SCRIPT="/path/to/apc-lemmy-bot.sh"',
        f'SCRIPT="{test_script}"',
    )
    wrapper_content = wrapper_content.replace(
        'LOGGER="/usr/bin/logger"',
        f'LOGGER="{fake_logger}"',
    )

    test_wrapper.write_text(wrapper_content)
    test_wrapper.chmod(0o755)

    return test_wrapper, tmp_path / "output.log"


@pytest.mark.parametrize("exit_code", [0, 2])
def test_wrapper_preserves_exit_code(
    tmp_path: Path,
    exit_code: int,
) -> None:
    """The wrapper must preserve the execution script's exit code."""
    wrapper, log_file = prepare_wrapper(tmp_path)

    env = os.environ.copy()
    env["TEST_EXIT_CODE"] = str(exit_code)
    env["LOGGER_OUTPUT"] = str(log_file)

    result = subprocess.run(
        [str(wrapper)],
        env=env,
        check=False,
        timeout=10,
    )

    assert result.returncode == exit_code
    assert "First message" in log_file.read_text()
    assert "Second message" in log_file.read_text()


def test_wrapper_forwards_output_in_real_time(
    tmp_path: Path,
) -> None:
    """The wrapper must forward output before the script finishes."""
    wrapper, log_file = prepare_wrapper(tmp_path)
    release_file = tmp_path / "continue"

    env = os.environ.copy()
    env["TEST_EXIT_CODE"] = "0"
    env["LOGGER_OUTPUT"] = str(log_file)
    env["WAIT_FOR_FILE"] = str(release_file)

    process = subprocess.Popen(
        [str(wrapper)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        deadline = time.monotonic() + 1.5

        while time.monotonic() < deadline:
            if log_file.exists() and "First message" in log_file.read_text():
                break
            if process.poll() is not None:
                break
            time.sleep(0.02)

        assert process.poll() is None, (
            "The execution script finished before the real-time check."
        )
        assert log_file.exists()
        assert "First message" in log_file.read_text()

    finally:
        release_file.touch()
        stdout, stderr = process.communicate(timeout=10)

    assert process.returncode == 0
    assert stdout == b""
    assert stderr == b""
    assert "Second message" in log_file.read_text()


@pytest.mark.parametrize(
    ("exit_code", "expected_code"),
    [(0, 1), (2, 2)],
)
def test_wrapper_reports_logger_failure(
    tmp_path: Path,
    exit_code: int,
    expected_code: int,
) -> None:
    """A logger failure must not hide an execution script failure."""
    wrapper, log_file = prepare_wrapper(tmp_path)

    env = os.environ.copy()
    env["TEST_EXIT_CODE"] = str(exit_code)
    env["LOGGER_OUTPUT"] = str(log_file)
    env["LOGGER_FAIL"] = "1"

    result = subprocess.run(
        [str(wrapper)],
        env=env,
        check=False,
        timeout=10,
    )

    assert result.returncode == expected_code
    assert "First message" in log_file.read_text()
    assert "Second message" in log_file.read_text()
