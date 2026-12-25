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
"""Tests for the documentation landing page builder."""

import subprocess
from pathlib import Path

import pytest

from scripts import build_landing


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("0.8.0", (0, 8, 0)),
        ("1.2.3", (1, 2, 3)),
        ("10.20.30", (10, 20, 30)),
    ],
)
def test_version_tuple(version: str, expected: tuple[int, int, int]) -> None:
    """Semantic versions must be converted to integer tuples."""
    assert build_landing._version_tuple(version) == expected


@pytest.mark.parametrize("version", ["1.2", "1.2.3.4", "v1.2.3", "1.a.3"])
def test_version_tuple_rejects_invalid_versions(version: str) -> None:
    """Invalid semantic versions must raise ValueError."""
    with pytest.raises(ValueError, match="Invalid semantic version"):
        build_landing._version_tuple(version)


@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("v0.8.0", (0, 8, 0)),
        ("v1.2.3", (1, 2, 3)),
        ("1.2.3", None),
        ("v1.2", None),
        ("release-1.2.3", None),
    ],
)
def test_tag_version(
    tag: str,
    expected: tuple[int, int, int] | None,
) -> None:
    """Only valid version tags must be accepted."""
    assert build_landing._tag_version(tag) == expected


def test_has_git_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    """A successful Git working-tree check must return True."""
    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0], 0, stdout="true\n", stderr=""
        ),
    )

    assert build_landing._has_git_repository() is True


def test_has_git_repository_returns_false_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failed Git working-tree check must return False."""
    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0], 128, stdout="", stderr=""
        ),
    )

    assert build_landing._has_git_repository() is False


def test_has_git_repository_returns_false_without_git(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing Git executable must return False."""

    def raise_file_not_found(
        *_args: object,
        **_kwargs: object,
    ) -> None:
        raise FileNotFoundError

    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        raise_file_not_found,
    )

    assert build_landing._has_git_repository() is False


def test_get_versions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supported version tags must be unique and sorted newest first."""
    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v1.0.0\nv0.8.0\nv0.7.9\nv1.2.0\ninvalid\nv1.0.0\n",
            stderr="",
        ),
    )

    assert build_landing.get_versions() == [
        "v1.2.0",
        "v1.0.0",
        "v0.8.0",
    ]


def test_get_head_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """The newest supported tag pointing at HEAD must be returned."""
    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v0.9.0\nv1.0.0\nv0.7.9\ninvalid\n",
            stderr="",
        ),
    )

    assert build_landing.get_head_version() == "v1.0.0"


def test_get_head_version_without_supported_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HEAD without a supported version tag must return None."""
    monkeypatch.setattr(
        build_landing.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0], 0, stdout="v0.7.9\ninvalid\n", stderr=""
        ),
    )

    assert build_landing.get_head_version() is None


def test_get_project_version_from_project_section(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The project version must be read from the project section."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "example"\nversion = "1.2.3"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(build_landing, "ROOT", tmp_path)

    assert build_landing.get_project_version() == "1.2.3"


def test_get_project_version_from_poetry_section(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The Poetry version must be used when project.version is absent."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[tool.poetry]\nname = "example"\nversion = "1.2.3"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(build_landing, "ROOT", tmp_path)

    assert build_landing.get_project_version() == "1.2.3"


def test_get_project_version_rejects_unsupported_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Versions below the minimum supported version must be rejected."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "example"\nversion = "0.7.9"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(build_landing, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="not supported"):
        build_landing.get_project_version()


def test_get_project_version_rejects_missing_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing project version must raise TypeError."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "example"\n', encoding="utf-8")
    monkeypatch.setattr(build_landing, "ROOT", tmp_path)

    with pytest.raises(TypeError, match="Project version not found"):
        build_landing.get_project_version()


def test_discover_versions_without_git(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without Git, discovery must use the project version."""
    monkeypatch.setattr(build_landing, "_has_git_repository", lambda: False)
    monkeypatch.setattr(build_landing, "get_project_version", lambda: "1.2.3")

    assert build_landing.discover_versions() == (["v1.2.3"], "1.2.3", False)


def test_discover_versions_with_untagged_head(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An untagged local HEAD must use the project version."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(build_landing, "_has_git_repository", lambda: True)
    monkeypatch.setattr(build_landing, "get_versions", lambda: ["v1.0.0"])
    monkeypatch.setattr(build_landing, "get_head_version", lambda: None)
    monkeypatch.setattr(build_landing, "get_project_version", lambda: "1.1.0")

    assert build_landing.discover_versions() == (
        ["v1.0.0"],
        "1.1.0",
        False,
    )


def test_discover_versions_rejects_untagged_head_in_ci(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An untagged HEAD must fail in GitHub Actions."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(build_landing, "_has_git_repository", lambda: True)
    monkeypatch.setattr(build_landing, "get_versions", list)
    monkeypatch.setattr(build_landing, "get_head_version", lambda: None)

    with pytest.raises(ValueError, match="HEAD does not point"):
        build_landing.discover_versions()


def test_discover_versions_with_tagged_head(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A tagged HEAD must provide the current project version."""
    monkeypatch.setattr(build_landing, "_has_git_repository", lambda: True)
    monkeypatch.setattr(
        build_landing,
        "get_versions",
        lambda: ["v1.2.0", "v1.1.0"],
    )
    monkeypatch.setattr(
        build_landing,
        "get_head_version",
        lambda: "v1.2.0",
    )

    assert build_landing.discover_versions() == (
        ["v1.2.0", "v1.1.0"],
        "1.2.0",
        True,
    )


def test_build_versions_html() -> None:
    """The version list must contain documentation and coverage links."""
    result = build_landing.build_versions_html(["v1.2.0", "v1.1.0"])

    assert '<a href="versions/1.2.0/">Docs</a>' in result
    assert '<a href="coverage/1.2.0/">Coverage</a>' in result
    assert '<a href="versions/1.1.0/">Docs</a>' in result


def test_load_release_metadata_filters_unpublished_releases(
    tmp_path: Path,
) -> None:
    """Drafts and prereleases must not be included in release metadata."""
    source = tmp_path / "releases.json"
    source.write_text(
        """[
            {
                "tag_name": "v1.2.0",
                "published_at": "2026-12-24T12:30:00Z",
                "html_url": "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0",
                "draft": false,
                "prerelease": false
            },
            {
                "tag_name": "v1.3.0",
                "draft": false,
                "prerelease": true
            },
            {
                "tag_name": "v1.4.0",
                "draft": true,
                "prerelease": false
            }
        ]""",
        encoding="utf-8",
    )

    assert build_landing.load_release_metadata(source) == {
        "v1.2.0": {
            "published_at": "2026-12-24T12:30:00Z",
            "html_url": (
                "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0"
            ),
        }
    }


def test_load_release_metadata_rejects_invalid_payload(
    tmp_path: Path,
) -> None:
    """A response that is not a JSON array must be rejected."""
    source = tmp_path / "releases.json"
    source.write_text("{}", encoding="utf-8")

    with pytest.raises(TypeError, match="JSON array"):
        build_landing.load_release_metadata(source)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ("[null]", "Invalid GitHub release entry"),
        (
            '[{"draft": "false", "prerelease": false}]',
            "Invalid release status fields",
        ),
    ],
)
def test_load_release_metadata_rejects_invalid_release_types(
    tmp_path: Path,
    payload: str,
    message: str,
) -> None:
    """Invalid release entries and status types must raise TypeError."""
    source = tmp_path / "releases.json"
    source.write_text(payload, encoding="utf-8")

    with pytest.raises(TypeError, match=message):
        build_landing.load_release_metadata(source)


def test_build_versions_html_with_release_metadata() -> None:
    """Matching releases must include their publication date and notes."""
    releases = {
        "v1.2.0": {
            "published_at": "2026-12-24T12:30:00Z",
            "html_url": (
                "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0"
            ),
        }
    }

    result = build_landing.build_versions_html(
        ["v1.2.0", "v1.1.0"],
        releases,
    )

    assert '<time datetime="2026-12-24">2026-12-24</time>' in result
    assert "Release notes</a>" in result
    assert "v1.1.0" in result
    assert result.count("Release notes") == 1
    assert len(result.splitlines()) == 2


def test_build_versions_html_without_tags() -> None:
    """An empty version list must display an explanatory message."""
    assert "No released versions available" in (
        build_landing.build_versions_html([])
    )


def test_build_release_html_uses_latest_published_release() -> None:
    """The highlighted release must be selected by publication date."""
    releases = {
        "v1.2.0": {
            "published_at": "2026-12-20T12:00:00Z",
            "html_url": (
                "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0"
            ),
        },
        "v1.1.0": {
            "published_at": "2026-12-24T12:00:00Z",
            "html_url": (
                "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.1.0"
            ),
        },
    }

    result = build_landing.build_release_html(
        ["v1.2.0", "v1.1.0"],
        releases,
    )

    assert "v1.1.0" in result
    assert "2026-12-24" in result
    assert "v1.2.0" not in result


def test_build_release_html_without_matching_releases() -> None:
    """No matching release must produce an explanatory message."""
    result = build_landing.build_release_html(
        ["v1.2.0"],
        {
            "v9.9.9": {
                "published_at": "2026-12-24T12:00:00Z",
                "html_url": (
                    "https://github.com/carlesmu/apc-lemmy-bot/"
                    "releases/tag/v9.9.9"
                ),
            }
        },
    )

    assert "No published GitHub releases available" in result


@pytest.mark.parametrize(
    ("published_at", "html_url"),
    [
        (
            "not-a-date",
            "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0",
        ),
        (
            "2026-12-24T12:00:00Z",
            "javascript:alert(1)",
        ),
        (
            "2026-12-24T12:00:00Z",
            "https://example.com/releases/tag/v1.2.0",
        ),
    ],
)
def test_build_versions_html_rejects_invalid_release_metadata(
    published_at: str,
    html_url: str,
) -> None:
    """Invalid dates and non-canonical release URLs must be rejected."""
    with pytest.raises(ValueError, match="Invalid"):
        build_landing.build_versions_html(
            ["v1.2.0"],
            {
                "v1.2.0": {
                    "published_at": published_at,
                    "html_url": html_url,
                }
            },
        )


def test_build_landing_page(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The landing page must replace both metadata placeholders."""
    template = tmp_path / "template.html"
    output = tmp_path / "site" / "index.html"
    template.write_text(
        f"<html>{build_landing.PLACEHOLDER}"
        f"{build_landing.RELEASE_PLACEHOLDER}</html>",
        encoding="utf-8",
    )
    monkeypatch.setattr(build_landing, "TEMPLATE", template)
    monkeypatch.setattr(build_landing, "OUTPUT", output)

    build_landing.build_landing_page(["v1.2.0"])

    content = output.read_text(encoding="utf-8")
    assert build_landing.PLACEHOLDER not in content
    assert build_landing.RELEASE_PLACEHOLDER not in content
    assert "versions/1.2.0/" in content
    assert "coverage/1.2.0/" in content
    assert "No published GitHub releases available" in content


def test_build_landing_page_rejects_missing_template(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing landing page template must raise FileNotFoundError."""
    monkeypatch.setattr(
        build_landing,
        "TEMPLATE",
        tmp_path / "missing.html",
    )

    with pytest.raises(FileNotFoundError, match="Template not found"):
        build_landing.build_landing_page([])


@pytest.mark.parametrize("placeholder_count", [0, 2])
def test_build_landing_page_rejects_invalid_placeholder_count(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    placeholder_count: int,
) -> None:
    """The template must contain exactly one version placeholder."""
    template = tmp_path / "template.html"
    template.write_text(
        build_landing.PLACEHOLDER * placeholder_count
        + build_landing.RELEASE_PLACEHOLDER,
        encoding="utf-8",
    )
    monkeypatch.setattr(build_landing, "TEMPLATE", template)

    with pytest.raises(ValueError, match="exactly one"):
        build_landing.build_landing_page([])


def test_copy_directory(
    tmp_path: Path,
) -> None:
    """Copying a directory must replace any existing destination."""
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    (source / "new.txt").write_text("new", encoding="utf-8")
    destination.mkdir()
    (destination / "old.txt").write_text("old", encoding="utf-8")

    build_landing.copy_directory(source, destination)

    assert (destination / "new.txt").read_text() == "new"
    assert not (destination / "old.txt").exists()


def test_copy_directory_rejects_missing_source(tmp_path: Path) -> None:
    """Copying a missing source directory must raise FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="Build directory not found"):
        build_landing.copy_directory(
            tmp_path / "missing",
            tmp_path / "destination",
        )


def prepare_publication_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    with_coverage: bool = True,
) -> tuple[Path, Path, Path]:
    """Prepare isolated documentation and coverage build directories."""
    html_docs = tmp_path / "html"
    html_coverage = tmp_path / "htmlcov"
    site = tmp_path / "site"

    html_docs.mkdir()
    (html_docs / "index.html").write_text("docs", encoding="utf-8")

    if with_coverage:
        html_coverage.mkdir()
        (html_coverage / "index.html").write_text(
            "coverage",
            encoding="utf-8",
        )

    monkeypatch.setattr(build_landing, "HTML_DOCS", html_docs)
    monkeypatch.setattr(build_landing, "HTML_COVERAGE", html_coverage)
    monkeypatch.setattr(build_landing, "SITE", site)

    return html_docs, html_coverage, site


def test_prepare_publication_copies_docs_and_coverage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Versioned documentation and coverage must be copied."""
    _, _, site = prepare_publication_paths(tmp_path, monkeypatch)

    build_landing.prepare_publication("1.2.0", ["v1.2.0"], True)

    assert (site / "versions" / "1.2.0" / "index.html").read_text() == "docs"
    assert (
        site / "coverage" / "1.2.0" / "index.html"
    ).read_text() == "coverage"
    assert (site / "latest" / "index.html").read_text() == "docs"
    assert (
        site / "coverage" / "latest" / "index.html"
    ).read_text() == "coverage"


def test_prepare_publication_without_coverage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing coverage output must not prevent documentation publication."""
    _, _, site = prepare_publication_paths(
        tmp_path,
        monkeypatch,
        with_coverage=False,
    )

    build_landing.prepare_publication("1.2.0", ["v1.2.0"], True)

    assert (site / "versions" / "1.2.0" / "index.html").is_file()
    assert not (site / "coverage" / "1.2.0").exists()
    assert (site / "latest" / "index.html").is_file()
    assert not (site / "coverage" / "latest").exists()


@pytest.mark.parametrize(
    ("tags", "head_is_tagged", "expect_latest"),
    [
        (["v1.2.0", "v1.1.0"], False, False),
        (["v1.2.0", "v1.1.0"], True, False),
        (["v1.1.0"], True, True),
        ([], True, False),
    ],
)
def test_prepare_publication_does_not_update_latest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tags: list[str],
    head_is_tagged: bool,
    expect_latest: bool,
) -> None:
    """Latest must only be updated for the newest tagged version."""
    _, _, site = prepare_publication_paths(tmp_path, monkeypatch)

    build_landing.prepare_publication("1.1.0", tags, head_is_tagged)

    assert (site / "versions" / "1.1.0" / "index.html").is_file()
    if expect_latest:
        assert (site / "latest" / "index.html").is_file()
    else:
        assert not (site / "latest").exists()


def test_main_skips_publication_with_untagged_head_in_ci(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An untagged HEAD in CI must skip publication without failing."""
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(build_landing, "get_head_version", lambda: None)

    def unexpected_call(*_args: object) -> None:
        msg = "Publication must be skipped."
        raise AssertionError(msg)

    monkeypatch.setattr(
        build_landing,
        "discover_versions",
        unexpected_call,
    )
    monkeypatch.setattr(
        build_landing,
        "build_landing_page",
        unexpected_call,
    )
    monkeypatch.setattr(
        build_landing,
        "prepare_publication",
        unexpected_call,
    )

    assert build_landing.main() == 0
    assert "skipping publication preparation" in capsys.readouterr().out


def test_main_loads_release_metadata_from_environment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The configured JSON file must be passed to the landing page builder."""
    source = tmp_path / "releases.json"
    source.write_text(
        """[
            {
                "tag_name": "v1.2.0",
                "published_at": "2026-12-24T12:30:00Z",
                "html_url": "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0",
                "draft": false,
                "prerelease": false
            }
        ]""",
        encoding="utf-8",
    )

    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv(build_landing.RELEASES_FILE_ENV, str(source))
    monkeypatch.setattr(
        build_landing,
        "discover_versions",
        lambda: (["v1.2.0"], "1.2.0", True),
    )

    received = []

    monkeypatch.setattr(
        build_landing,
        "build_landing_page",
        lambda _tags, releases: received.append(releases),
    )
    monkeypatch.setattr(
        build_landing,
        "prepare_publication",
        lambda _version, _tags, _tagged: None,
    )

    assert build_landing.main() == 0
    assert received == [
        {
            "v1.2.0": {
                "published_at": "2026-12-24T12:30:00Z",
                "html_url": (
                    "https://github.com/carlesmu/apc-lemmy-bot/releases/tag/v1.2.0"
                ),
            }
        }
    ]


def test_main_returns_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The main function must return zero when publication succeeds."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv(build_landing.RELEASES_FILE_ENV, raising=False)
    monkeypatch.setattr(
        build_landing,
        "discover_versions",
        lambda: (["v1.2.0"], "1.2.0", True),
    )
    monkeypatch.setattr(
        build_landing,
        "build_landing_page",
        lambda _tags, _releases: None,
    )
    monkeypatch.setattr(
        build_landing,
        "prepare_publication",
        lambda _version, _tags, _tagged: None,
    )

    assert build_landing.main() == 0


@pytest.mark.parametrize(
    "error",
    [
        OSError("filesystem error"),
        TypeError("invalid version"),
        ValueError("invalid state"),
        subprocess.CalledProcessError(1, ["git"]),
    ],
)
def test_main_returns_one_on_error(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The main function must report handled errors and return one."""

    def raise_error() -> None:
        raise error

    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(
        build_landing,
        "discover_versions",
        raise_error,
    )

    assert build_landing.main() == 1
    assert "Error:" in capsys.readouterr().err
