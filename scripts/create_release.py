#!/usr/bin/env python3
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
"""Create a GitHub release from the project ``changelog`` and distribution files."""

import argparse
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_TAG_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_CHANGELOG_HEADER = re.compile(r"^## v\d+\.\d+\.\d+(?:\s|$)")


def _tag_version(tag: str) -> tuple[int, int, int] | None:
    """Return the numeric version of a supported tag."""
    match = _TAG_PATTERN.fullmatch(tag)
    if match is None:
        return None

    return (
        int(match.group(1)),
        int(match.group(2)),
        int(match.group(3)),
    )


def get_project_version() -> str:
    """Read the project version from ``pyproject.toml``.

    Returns
    -------
    str
        The project version.

    Raises
    ------
    ValueError
        If the project version is missing or unsupported.
    """
    pyproject = ROOT / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    project = data.get("project", {})
    version = project.get("version")

    if not isinstance(version, str) or _tag_version(f"v{version}") is None:
        msg = "Project version not found or unsupported in pyproject.toml."
        raise ValueError(msg)

    return version


def get_repository_url() -> str:
    """Read the repository URL from ``pyproject.toml``.

    Returns
    -------
    str
        The repository URL.

    Raises
    ------
    ValueError
        If the repository URL is missing or invalid.
    """
    pyproject = ROOT / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    project = data.get("project", {})
    urls = project.get("urls", {})
    url = urls.get("Repository")

    if not isinstance(url, str) or not url.startswith("https://"):
        msg = "Repository URL not found or invalid in pyproject.toml."
        raise ValueError(msg)

    return url.rstrip("/")


def get_head_tags() -> list[str]:
    """Return all tags pointing at HEAD.

    Returns
    -------
    list[str]
        Tags pointing at HEAD.
    """
    result = subprocess.run(
        ["git", "tag", "--points-at", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.splitlines()


def get_previous_tag(current_tag: str) -> str | None:
    """Find the latest earlier version tag reachable from HEAD.

    Parameters
    ----------
    current_tag : str
        The tag of the release being created.

    Returns
    -------
    str or None
        The previous version tag, or None if no earlier tag exists.

    Raises
    ------
    ValueError
        If the current tag does not use the supported version format.
    """
    current_version = _tag_version(current_tag)
    if current_version is None:
        msg = f"Unsupported version tag: {current_tag}"
        raise ValueError(msg)

    result = subprocess.run(
        ["git", "tag", "--merged", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    previous_tags = [
        (version, tag)
        for tag in result.stdout.splitlines()
        if (version := _tag_version(tag)) is not None
        and version < current_version
    ]

    if not previous_tags:
        return None

    return max(previous_tags)[1]


def get_release_notes(
    current_tag: str,
    previous_tag: str | None,
) -> str:
    """Extract release notes from ``CHANGELOG.md``.

    Parameters
    ----------
    current_tag : str
        The tag of the release being created.
    previous_tag : str or None
        The previous release tag, if one exists.

    Returns
    -------
    str
        Release notes, optionally including a ``Full Changelog`` link.

    Raises
    ------
    ValueError
        If the ``changelog`` section is missing or empty.
    """
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    lines = changelog.splitlines()

    start = next(
        (
            index
            for index, line in enumerate(lines)
            if (
                line == f"## {current_tag}"
                or line.startswith(f"## {current_tag} ")
            )
        ),
        None,
    )

    if start is None:
        msg = f"Changelog section not found for {current_tag}."
        raise ValueError(msg)

    end = next(
        (
            index
            for index in range(start + 1, len(lines))
            if _CHANGELOG_HEADER.match(lines[index])
        ),
        len(lines),
    )

    notes = "\n".join(lines[start:end]).strip()
    if "\n" not in notes:
        msg = f"Changelog section is empty for {current_tag}."
        raise ValueError(msg)

    if previous_tag is not None:
        repository_url = get_repository_url()
        notes += (
            "\n\n"
            f"[Full Changelog]({repository_url}/compare/"
            f"{previous_tag}...{current_tag})"
        )

    return notes


def get_dist_files() -> list[Path]:
    """Return the files to attach to the release.

    Returns
    -------
    list[Path]
        Distribution files.

    Raises
    ------
    ValueError
        If the dist directory is missing or contains no files.
    """
    dist_dir = ROOT / "dist"
    if not dist_dir.is_dir():
        msg = "Distribution directory not found. Run 'poetry run task build'."
        raise ValueError(msg)

    files = sorted(path for path in dist_dir.iterdir() if path.is_file())
    if not files:
        msg = "No distribution files found. Run 'poetry run task build'."
        raise ValueError(msg)

    return files


def check_gh_available() -> None:
    """Check that the GitHub ``CLI`` is installed."""
    subprocess.run(
        ["gh", "--version"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def release_exists(tag: str) -> bool:
    """Check whether a GitHub release already exists for a tag.

    Parameters
    ----------
    tag : str
        The release tag.

    Returns
    -------
    bool
        True if the release exists.
    """
    result = subprocess.run(
        [
            "gh",
            "release",
            "list",
            "--limit",
            "1000",
            "--json",
            "tagName",
            "--jq",
            ".[].tagName",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    return tag in result.stdout.splitlines()


def create_release(
    tag: str,
    notes: str,
    dist_files: list[Path],
) -> None:
    """Create the GitHub release and upload distribution files.

    Parameters
    ----------
    tag : str
        The release tag.
    notes : str
        The release notes.
    dist_files : list[Path]
        Distribution files to upload.
    """
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".md",
        delete=False,
    ) as notes_file:
        notes_file.write(notes)
        notes_path = Path(notes_file.name)

    try:
        subprocess.run(
            [
                "gh",
                "release",
                "create",
                tag,
                "--title",
                tag,
                "--notes-file",
                str(notes_path),
                "--verify-tag",
                *(str(path) for path in dist_files),
            ],
            cwd=ROOT,
            check=True,
        )
    finally:
        notes_path.unlink(missing_ok=True)


def validate_head_tag(tag: str) -> None:
    """Ensure HEAD points at the expected release tag."""
    if tag not in get_head_tags():
        msg = f"HEAD is not tagged with the expected release tag {tag}."
        raise ValueError(msg)


def validate_release_not_exists(tag: str) -> None:
    """Ensure the GitHub release does not already exist."""
    if release_exists(tag):
        msg = f"GitHub release {tag} already exists."
        raise ValueError(msg)


def main(argv: list[str] | None = None) -> int:
    """Validate the release data and create the GitHub release.

    Parameters
    ----------
    ``argv`` : list[str] | None
        Command-line arguments. None uses ``sys.argv``.

    Returns
    -------
    int
        Exit code: 0 on success, 1 on error.
    """
    parser = argparse.ArgumentParser(
        description="Create a GitHub release from the project changelog."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and show the release without creating it.",
    )
    args = parser.parse_args(argv)

    try:
        version = get_project_version()
        tag = f"v{version}"

        validate_head_tag(tag)

        previous_tag = get_previous_tag(tag)
        notes = get_release_notes(tag, previous_tag)
        dist_files = get_dist_files()

        check_gh_available()
        validate_release_not_exists(tag)

        if args.dry_run:
            print(f"Dry run: GitHub release {tag} would be created.")
            print(f"Previous release: {previous_tag or 'None'}")
            print("Distribution files:")
            for path in dist_files:
                print(f"  {path.name}")
            print("\nRelease notes:")
            print(notes)
            return 0

        create_release(tag, notes, dist_files)

    except (
        OSError,
        ValueError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"GitHub release {tag} created successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
