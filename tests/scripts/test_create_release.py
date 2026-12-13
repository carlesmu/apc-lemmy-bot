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
"""Tests for the GitHub release creation script."""

import subprocess
from pathlib import Path

import pytest

from scripts import create_release


def test_get_project_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The project version must be read from pyproject.toml."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "example"\nversion = "1.2.3"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    assert create_release.get_project_version() == "1.2.3"


def test_get_project_version_rejects_missing_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing project version must raise ValueError."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "example"\n', encoding="utf-8")
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="Project version not found"):
        create_release.get_project_version()


def test_get_repository_url(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The repository URL must be read from project metadata."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        "[project]\n"
        'name = "example"\n'
        'version = "1.2.3"\n'
        "[project.urls]\n"
        'Repository = "https://github.com/example/project"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    assert (
        create_release.get_repository_url()
        == "https://github.com/example/project"
    )


def test_get_repository_url_rejects_missing_url(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing repository URL must raise ValueError."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        '[project]\nname = "example"\nversion = "1.2.3"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="Repository URL not found"):
        create_release.get_repository_url()


def test_get_head_tags(monkeypatch: pytest.MonkeyPatch) -> None:
    """All tags pointing at HEAD must be returned."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v0.9.0\nv0.8.2\n",
            stderr="",
        ),
    )

    assert create_release.get_head_tags() == ["v0.9.0", "v0.8.2"]


def test_get_head_tags_without_tags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HEAD without tags must return an empty list."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="",
            stderr="",
        ),
    )

    assert create_release.get_head_tags() == []


def test_get_previous_tag_returns_latest_ancestor_before_current(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The highest earlier version among ancestor tags must be returned."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout=("v0.7.0\nv0.9.0\nv0.8.2\nv0.8.1\nv1.0.0\ninvalid\n"),
            stderr="",
        ),
    )

    assert create_release.get_previous_tag("v0.9.0") == "v0.8.2"


def test_get_previous_tag_without_previous_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No earlier ancestor version must return None."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v0.9.0\nv1.0.0\ninvalid\n",
            stderr="",
        ),
    )

    assert create_release.get_previous_tag("v0.9.0") is None


def test_get_release_notes_includes_full_changelog_link(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Release notes must include the comparison with the previous tag."""
    (tmp_path / "CHANGELOG.md").write_text(
        "## v1.2.0 (2026-12-13)\n\n"
        "### Added\n\n"
        "- New feature.\n\n"
        "## v1.1.0 (2026-12-01)\n\n"
        "- Previous feature.\n",
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "example"\nversion = "1.2.0"\n'
        '[project.urls]\nRepository = "https://github.com/example/project"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    notes = create_release.get_release_notes("v1.2.0", "v1.1.0")

    assert "## v1.2.0 (2026-12-13)" in notes
    assert "- New feature." in notes
    assert "Previous feature" not in notes
    assert (
        "[Full Changelog]"
        "(https://github.com/example/project/compare/v1.1.0...v1.2.0)" in notes
    )


def test_get_release_notes_without_previous_tag(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The first release must not include a comparison link."""
    (tmp_path / "CHANGELOG.md").write_text(
        "## v1.0.0 (2026-12-13)\n\n- Initial release.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    notes = create_release.get_release_notes("v1.0.0", None)

    assert "- Initial release." in notes
    assert "Full Changelog" not in notes


def test_get_release_notes_rejects_missing_section(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing changelog section must raise ValueError."""
    (tmp_path / "CHANGELOG.md").write_text(
        "## v1.1.0 (2026-12-01)\n\n- Previous release.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="Changelog section not found"):
        create_release.get_release_notes("v1.2.0", None)


def test_get_dist_files_returns_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """All regular files in dist must be returned in sorted order."""
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "example-1.0.0.tar.gz").touch()
    (dist_dir / "example-1.0.0.whl").touch()
    (dist_dir / "subdirectory").mkdir()
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    assert create_release.get_dist_files() == [
        dist_dir / "example-1.0.0.tar.gz",
        dist_dir / "example-1.0.0.whl",
    ]


def test_get_dist_files_rejects_missing_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing dist directory must raise ValueError."""
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="Distribution directory not found"):
        create_release.get_dist_files()


def test_get_dist_files_rejects_empty_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An empty dist directory must raise ValueError."""
    (tmp_path / "dist").mkdir()
    monkeypatch.setattr(create_release, "ROOT", tmp_path)

    with pytest.raises(ValueError, match="No distribution files found"):
        create_release.get_dist_files()


def test_release_exists_returns_true(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An existing GitHub release must be detected."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v1.2.0\nv1.1.0\n",
            stderr="",
        ),
    )

    assert create_release.release_exists("v1.2.0") is True


def test_release_exists_returns_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing GitHub release must not be detected."""
    monkeypatch.setattr(
        create_release.subprocess,
        "run",
        lambda *args, **_kwargs: subprocess.CompletedProcess(
            args[0],
            0,
            stdout="v1.1.0\n",
            stderr="",
        ),
    )

    assert create_release.release_exists("v1.2.0") is False


def test_create_release_passes_expected_arguments(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The release command must include notes, tag verification and files."""
    dist_files = [
        tmp_path / "example-1.0.0.tar.gz",
        tmp_path / "example-1.0.0.whl",
    ]
    for path in dist_files:
        path.touch()

    calls: list[list[str]] = []

    def fake_run(
        args: list[str],
        **_kwargs: object,
    ) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        notes_path = Path(args[args.index("--notes-file") + 1])
        assert notes_path.read_text(encoding="utf-8") == "Release notes"
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(create_release.subprocess, "run", fake_run)

    create_release.create_release(
        "v1.0.0",
        "Release notes",
        dist_files,
    )

    assert len(calls) == 1
    assert calls[0][:5] == [
        "gh",
        "release",
        "create",
        "v1.0.0",
        "--title",
    ]
    assert "--verify-tag" in calls[0]
    assert [str(path) for path in dist_files] == calls[0][-2:]
    notes_path = Path(calls[0][calls[0].index("--notes-file") + 1])
    assert not notes_path.exists()


def test_validate_head_tag_accepts_expected_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The expected release tag must be accepted."""
    monkeypatch.setattr(
        create_release,
        "get_head_tags",
        lambda: ["v1.2.0"],
    )

    create_release.validate_head_tag("v1.2.0")


def test_validate_head_tag_rejects_missing_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing release tag must raise ValueError."""
    monkeypatch.setattr(
        create_release,
        "get_head_tags",
        lambda: ["v1.1.0"],
    )

    with pytest.raises(ValueError, match="HEAD is not tagged"):
        create_release.validate_head_tag("v1.2.0")


def test_validate_release_not_exists_accepts_new_release(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A release that does not exist must be accepted."""
    monkeypatch.setattr(
        create_release,
        "release_exists",
        lambda _tag: False,
    )

    create_release.validate_release_not_exists("v1.2.0")


def test_validate_release_not_exists_rejects_existing_release(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An existing release must raise ValueError."""
    monkeypatch.setattr(
        create_release,
        "release_exists",
        lambda _tag: True,
    )

    with pytest.raises(ValueError, match="already exists"):
        create_release.validate_release_not_exists("v1.2.0")


def test_main_dry_run_displays_release_information(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Dry run must display release information without publishing."""
    monkeypatch.setattr(create_release, "get_project_version", lambda: "1.2.0")
    monkeypatch.setattr(create_release, "validate_head_tag", lambda _tag: None)
    monkeypatch.setattr(
        create_release, "get_previous_tag", lambda _tag: "v1.1.0"
    )
    monkeypatch.setattr(
        create_release,
        "get_release_notes",
        lambda _tag, _previous: "Release notes",
    )
    monkeypatch.setattr(
        create_release,
        "get_dist_files",
        lambda: [Path("dist/example-1.2.0.whl")],
    )
    monkeypatch.setattr(create_release, "check_gh_available", lambda: None)
    monkeypatch.setattr(
        create_release,
        "validate_release_not_exists",
        lambda _tag: None,
    )

    def unexpected_call(*_args: object) -> None:
        msg = "Dry run must not create a release."
        raise AssertionError(msg)

    monkeypatch.setattr(create_release, "create_release", unexpected_call)

    assert create_release.main(["--dry-run"]) == 0

    output = capsys.readouterr().out
    assert "Dry run" in output
    assert "v1.2.0" in output
    assert "v1.1.0" in output
    assert "example-1.2.0.whl" in output
    assert "Release notes" in output


def test_main_dry_run_without_previous_release(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Dry run must support the first release."""
    monkeypatch.setattr(create_release, "get_project_version", lambda: "1.0.0")
    monkeypatch.setattr(create_release, "validate_head_tag", lambda _tag: None)
    monkeypatch.setattr(create_release, "get_previous_tag", lambda _tag: None)
    monkeypatch.setattr(
        create_release,
        "get_release_notes",
        lambda _tag, _previous: "Initial release",
    )
    monkeypatch.setattr(
        create_release,
        "get_dist_files",
        lambda: [Path("dist/example-1.0.0.whl")],
    )
    monkeypatch.setattr(create_release, "check_gh_available", lambda: None)
    monkeypatch.setattr(
        create_release,
        "validate_release_not_exists",
        lambda _tag: None,
    )
    monkeypatch.setattr(
        create_release,
        "create_release",
        lambda *_args: pytest.fail("Dry run must not create a release."),
    )

    assert create_release.main(["--dry-run"]) == 0

    output = capsys.readouterr().out
    assert "Previous release: None" in output
    assert "Initial release" in output
