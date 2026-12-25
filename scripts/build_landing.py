#!/usr/bin/env python3
#    Copyright (C) 2026 Carles Muñoz Gorriz <carlesmu@internautas.org>
#
#    SPDX-License-Identifier: AGPL-3.0-or-later
#
#    Assisted-by: DeepSeek (2026-12) (https://deepseek.com);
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
"""Build the landing page and prepare the documentation publication."""

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]

TEMPLATE = ROOT / "docs/landing/template_index.html"
OUTPUT = ROOT / "docs/site/index.html"
SITE = ROOT / "docs/site"

HTML_DOCS = ROOT / "docs/build/html"
HTML_COVERAGE = ROOT / "build/htmlcov"

PLACEHOLDER = "<!-- VERSIONS_PLACEHOLDER -->"
RELEASE_PLACEHOLDER = "<!-- RELEASE_PLACEHOLDER -->"
RELEASE_URL_SCHEME = "https"
RELEASE_URL_HOST = "github.com"
RELEASES_FILE_ENV = "GITHUB_RELEASES_FILE"

MIN_VERSION = (0, 8, 0)
VERSION_PATTERN = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def _version_tuple(version: str) -> tuple[int, int, int]:
    """
    Convert a semantic version string to a tuple of integers.

    Parameters
    ----------
    version : str
        Version string in ``X.Y.Z`` format.

    Returns
    -------
    tuple of int
        Version components.
    """
    match = VERSION_PATTERN.fullmatch(version)
    if match is None:
        msg = f"Invalid semantic version: {version}"
        raise ValueError(msg)

    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def _tag_version(tag: str) -> tuple[int, int, int] | None:
    """
    Extract the version from a Git tag.

    Parameters
    ----------
    tag : str
        Git tag.

    Returns
    -------
    tuple of int or None
        Version components, or None if the tag is invalid.
    """
    if not tag.startswith("v"):
        return None

    try:
        return _version_tuple(tag[1:])
    except ValueError:
        return None


def _has_git_repository() -> bool:
    """Check whether the project is inside a Git working tree."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return False

    return result.returncode == 0 and result.stdout.strip() == "true"


def get_versions() -> list[str]:
    """
    Get supported version tags from Git.

    Returns
    -------
    list of str
        Version tags sorted from newest to oldest.
    """
    result = subprocess.run(
        ["git", "tag", "--list", "v*"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    tags = set()

    for line in result.stdout.splitlines():
        tag = line.strip()
        version = _tag_version(tag)

        if version is None or version < MIN_VERSION:
            continue

        tags.add(tag)

    return sorted(
        tags,
        key=lambda tag: _version_tuple(tag[1:]),
        reverse=True,
    )


def get_head_version() -> str | None:
    """
    Get the supported version tag pointing at HEAD.

    Returns
    -------
    str or None
        Version tag, or None if HEAD has no supported version tag.
    """
    result = subprocess.run(
        ["git", "tag", "--points-at", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    tags = []

    for line in result.stdout.splitlines():
        tag = line.strip()
        version = _tag_version(tag)

        if version is None or version < MIN_VERSION:
            continue

        tags.append(tag)

    if not tags:
        return None

    return max(tags, key=lambda tag: _version_tuple(tag[1:]))


def get_project_version() -> str:
    """
    Get the project version from ``pyproject.toml``.

    Returns
    -------
    str
        Project version in ``X.Y.Z`` format.
    """
    pyproject = ROOT / "pyproject.toml"

    with pyproject.open("rb") as file:
        data = tomllib.load(file)

    version = data.get("project", {}).get("version")

    if version is None:
        version = data.get("tool", {}).get("poetry", {}).get("version")

    if not isinstance(version, str):
        msg = "Project version not found in pyproject.toml"
        raise TypeError(msg)

    if _version_tuple(version) < MIN_VERSION:
        msg = (
            f"Versions older than {MIN_VERSION[0]}.{MIN_VERSION[1]}."
            f"{MIN_VERSION[2]} are not supported: {version}"
        )
        raise ValueError(msg)

    return version


def discover_versions() -> tuple[list[str], str, bool]:
    """
    Discover available versions and the version being prepared.

    Returns
    -------
    tuple
        Available tags, current project version and whether HEAD is tagged.
    """
    if not _has_git_repository():
        version = get_project_version()
        tag = f"v{version}"

        print(f"Git repository not found; using project version {tag}.")

        return [tag], version, False

    tags = get_versions()
    current_tag = get_head_version()

    if current_tag is None:
        if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
            msg = "HEAD does not point to a supported version tag."
            raise ValueError(msg)

        version = get_project_version()
        print(f"HEAD is not tagged; using project version {version}.")

        return tags, version, False

    return tags, current_tag[1:], True


def load_release_metadata(
    path: Path,
) -> dict[str, dict[str, str]]:
    """
    Load published stable releases from a GitHub REST API response.

    Parameters
    ----------
    path : Path
        Path to the JSON response returned by the GitHub releases endpoint.

    Returns
    -------
    dict
        Release metadata indexed by Git tag.

    Raises
    ------
    ValueError
        If the JSON response does not have the expected structure.
    """
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        msg = f"Invalid GitHub releases JSON: {path}"
        raise ValueError(msg) from exc

    if not isinstance(payload, list):
        msg = f"GitHub releases response must be a JSON array: {path}"
        raise TypeError(msg)

    releases: dict[str, dict[str, str]] = {}

    for release in payload:
        if not isinstance(release, dict):
            msg = f"Invalid GitHub release entry in {path}"
            raise TypeError(msg)

        draft = release.get("draft")
        prerelease = release.get("prerelease")

        if not isinstance(draft, bool) or not isinstance(prerelease, bool):
            msg = f"Invalid release status fields in {path}"
            raise TypeError(msg)

        if draft or prerelease:
            continue

        tag = release.get("tag_name")
        published_at = release.get("published_at")
        html_url = release.get("html_url")

        if (
            not isinstance(tag, str)
            or not isinstance(published_at, str)
            or not isinstance(html_url, str)
        ):
            msg = f"Invalid published release field types in {path}"
            raise TypeError(msg)

        if not tag or not published_at or not html_url:
            msg = f"Incomplete published release metadata in {path}"
            raise ValueError(msg)

        releases[tag] = {
            "published_at": published_at,
            "html_url": html_url,
        }

    return releases


def _release_details(
    tag: str,
    releases: dict[str, dict[str, str]],
) -> tuple[datetime, str] | None:
    """Validate and return the publication date and URL for a release."""
    if (metadata := releases.get(tag)) is None:
        return None

    published_at = metadata.get("published_at")
    html_url = metadata.get("html_url")

    if not published_at or not html_url:
        msg = f"Incomplete release metadata for {tag}"
        raise ValueError(msg)

    try:
        published = datetime.fromisoformat(published_at)
    except ValueError as exc:
        msg = f"Invalid publication date for {tag}: {published_at}"
        raise ValueError(msg) from exc

    if published.tzinfo is None:
        msg = f"Publication date must include a timezone for {tag}"
        raise ValueError(msg)

    parsed_url = urlsplit(html_url)
    expected_path = f"/carlesmu/apc-lemmy-bot/releases/tag/{tag}"

    if (
        parsed_url.scheme != RELEASE_URL_SCHEME
        or parsed_url.netloc != RELEASE_URL_HOST
        or parsed_url.path != expected_path
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        msg = f"Invalid GitHub release URL for {tag}: {html_url}"
        raise ValueError(msg)

    return published.astimezone(UTC), html.escape(html_url, quote=True)


def build_versions_html(
    tags: list[str],
    releases: dict[str, dict[str, str]] | None = None,
) -> str:
    """
    Build the HTML for the versions list.

    Parameters
    ----------
    tags : list of str
        Version tags sorted from newest to oldest.
    releases : dict, optional
        Release metadata indexed by version tag.

    Returns
    -------
    str
        HTML list items.
    """
    if not tags:
        return "    <li>No released versions available.</li>"

    release_data = releases or {}
    lines = []

    for tag in tags:
        version = html.escape(tag[1:])
        safe_tag = html.escape(tag)
        release_link = ""
        if (details := _release_details(tag, release_data)) is not None:
            published, url = details
            release_date = published.date().isoformat()
            release_link = (
                f' <span class="version-release">Released '
                f'<time datetime="{release_date}">{release_date}</time> · '
                f'<a href="{url}">Release notes</a></span>'
            )

        lines.append(
            f"    <li>{safe_tag} "
            f'<span class="version-links">'
            f'<a href="versions/{version}/">Docs</a> '
            f'<a href="coverage/{version}/">Coverage</a>'
            f"</span>{release_link}</li>"
        )

    return "\n".join(lines)


def build_release_html(
    tags: list[str],
    releases: dict[str, dict[str, str]] | None = None,
) -> str:
    """Build the highlighted entry for the most recently published release."""
    release_data = releases or {}
    published_releases = []

    for tag in tags:
        if (details := _release_details(tag, release_data)) is not None:
            published, url = details
            published_releases.append((published, tag, url))

    if not published_releases:
        return "<p>No published GitHub releases available.</p>"

    published, tag, url = max(published_releases)
    release_date = published.date().isoformat()
    safe_tag = html.escape(tag)

    return (
        f"<p>{safe_tag} · Released "
        f'<time datetime="{release_date}">{release_date}</time> · '
        f'<a href="{url}">Release notes</a></p>'
    )


def build_landing_page(
    tags: list[str],
    releases: dict[str, dict[str, str]] | None = None,
) -> None:
    """
    Generate the documentation landing page.

    Parameters
    ----------
    tags : list of str
        Available version tags.
    releases : dict, optional
        Release metadata indexed by version tag.
    """
    if not TEMPLATE.is_file():
        msg = f"Template not found: {TEMPLATE}"
        raise FileNotFoundError(msg)

    content = TEMPLATE.read_text(encoding="utf-8")

    for placeholder in (PLACEHOLDER, RELEASE_PLACEHOLDER):
        if content.count(placeholder) != 1:
            msg = f"Template must contain exactly one {placeholder}"
            raise ValueError(msg)

    content = content.replace(
        PLACEHOLDER,
        build_versions_html(tags, releases),
    )
    content = content.replace(
        RELEASE_PLACEHOLDER,
        build_release_html(tags, releases),
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(content, encoding="utf-8")

    print(f"Wrote {OUTPUT} with {len(tags)} versions.")


def copy_directory(source: Path, destination: Path) -> None:
    """
    Replace a destination directory with a copy of a source directory.

    Parameters
    ----------
    source : Path
        Source directory.
    destination : Path
        Destination directory.
    """
    if not source.is_dir():
        msg = f"Build directory not found: {source}"
        raise FileNotFoundError(msg)

    if destination.exists():
        shutil.rmtree(destination)

    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)


def prepare_publication(
    current_version: str,
    tags: list[str],
    head_is_tagged: bool,
) -> None:
    """
    Prepare versioned documentation and coverage directories.

    Parameters
    ----------
    current_version : str
        Version being prepared, without the ``v`` prefix.
    tags : list of str
        Available version tags, sorted from newest to oldest.
    head_is_tagged : bool
        Whether HEAD points to a supported version tag.
    """
    docs_destination = SITE / "versions" / current_version
    coverage_destination = SITE / "coverage" / current_version

    copy_directory(HTML_DOCS, docs_destination)

    if HTML_COVERAGE.is_dir():
        copy_directory(HTML_COVERAGE, coverage_destination)
    else:
        print(f"Coverage directory not found; skipping: {HTML_COVERAGE}")

    latest_version = tags[0][1:] if tags else None

    if head_is_tagged and current_version == latest_version:
        copy_directory(docs_destination, SITE / "latest")
        if coverage_destination.is_dir():
            copy_directory(coverage_destination, SITE / "coverage/latest")

        print(f"Updated latest documentation to v{current_version}.")

    print(f"Prepared documentation and coverage for v{current_version}.")


def main() -> int:
    """
    Build the landing page and prepare the publication.

    Returns
    -------
    int
        Exit code (0 on success or when publication is skipped, 1 on error).
    """
    try:
        if (
            os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
            and get_head_version() is None
        ):
            print(
                "HEAD is not tagged with a supported version; "
                "skipping publication preparation."
            )
            return 0

        tags, current_version, head_is_tagged = discover_versions()

        releases_file = os.environ.get(RELEASES_FILE_ENV)
        releases = (
            load_release_metadata(Path(releases_file))
            if releases_file is not None
            else {}
        )
        build_landing_page(tags, releases)
        prepare_publication(current_version, tags, head_is_tagged)

    except (
        OSError,
        TypeError,
        ValueError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
