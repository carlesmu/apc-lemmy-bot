#!/usr/bin/env python3
#    Copyright (C) 2023-2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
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
"""scripts/clean.py utility."""

import contextlib
import shutil
from pathlib import Path

# Directories to remove entirely.
_DIRECTORIES = (
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "apc_lemmy_bot.egg-info",
    "build",
    "dist",
    "docs/build",
    "docs/site",
    "htmlcov",
)

# Files to remove.
_FILES = (".coverage",)

# Project directories to scan for __pycache__.
_PROJECT_DIRS = (
    "apc_lemmy_bot",
    "examples",
    "tests",
    "scripts",
)


def _remove_directory(path: Path) -> None:
    """Remove a directory if it exists."""
    if not path.exists():
        print(f"  - '{path}' not found.")
        return
    print(f"  - deleting '{path}'", end=" ... ")
    shutil.rmtree(path, ignore_errors=True)
    print("Done.")


def _remove_file(path: Path) -> None:
    """Remove a file if it exists."""
    if not path.exists():
        print(f"  - '{path}' not found.")
        return
    print(f"  - deleting '{path}'", end=" ... ")
    with contextlib.suppress(FileNotFoundError):
        path.unlink()
    print("Done.")


def _remove_pycache() -> None:
    """Remove every __pycache__ directory inside the project."""
    for base in _PROJECT_DIRS:
        base_path = Path(base)
        if not base_path.exists():
            continue
        for path in base_path.rglob("__pycache__"):
            _remove_directory(path)


def make_clean() -> None:
    """Clean the build artifacts and caches."""
    print("- Cleaning environment:")
    for directory in _DIRECTORIES:
        _remove_directory(Path(directory))
    for file in _FILES:
        _remove_file(Path(file))
    _remove_pycache()


if __name__ == "__main__":
    make_clean()
