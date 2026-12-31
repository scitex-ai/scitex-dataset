"""Exercise the workflow's main-history, version and release-notes checks."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"


@pytest.fixture
def repository(tmp_path):
    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "-C",
                str(tmp_path),
                "-c",
                "user.name=Release fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            text=True,
        ).strip()

    git("init", "-q", "--initial-branch=main")
    (tmp_path / "pyproject.toml").write_text('[project]\nversion="1.2.3"\n')
    (tmp_path / "CHANGELOG.md").write_text(
        "## [1.2.3] - 2026-01-01\n\nNew notes\n## [1.2.2]\nOld notes\n"
    )
    git("add", "CHANGELOG.md", "pyproject.toml")
    git("commit", "-qm", "Release fixture")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path, git


def _prove(root, tag):
    steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["prove"]["steps"]
    script = next(s["run"] for s in steps if s.get("id") == "commit")
    env = dict(
        os.environ, TAG=tag, RUNNER_TEMP=str(root), GITHUB_OUTPUT=str(root / "output")
    )
    return subprocess.run(["bash", "-ec", script], cwd=root, env=env).returncode


def test_matching_release_exports_commit_and_notes(repository):
    # Arrange
    root, git = repository
    # Act
    code = _prove(root, "v1.2.3")
    # Assert
    assert (
        code,
        (root / "output").read_text(),
        (root / "notes/notes.md").read_text().strip(),
    ) == (0, "commit=" + git("rev-parse", "HEAD") + "\n", "New notes")


def test_mismatched_version_stops_release(repository):
    # Arrange
    root, _ = repository
    # Act
    code = _prove(root, "v1.2.2")
    # Assert
    assert code != 0


@pytest.mark.parametrize(
    "notes", ["## [1.2.2]\nOld notes", "## [1.2.3]\n\n## [1.2.2]\nOld notes"]
)
def test_missing_release_notes_stop_publication(repository, notes):
    # Arrange
    root, git = repository
    (root / "CHANGELOG.md").write_text(notes)
    git("commit", "-qam", "Change notes")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    # Act
    code = _prove(root, "v1.2.3")
    # Assert
    assert code != 0


def test_commit_outside_main_is_refused(repository):
    # Arrange
    root, git = repository
    git("checkout", "-qb", "topic")
    git("commit", "--allow-empty", "-qm", "Unmerged change")
    # Act
    code = _prove(root, "v1.2.3")
    # Assert
    assert code != 0
