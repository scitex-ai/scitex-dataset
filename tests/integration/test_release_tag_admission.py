"""Exercise the release workflow's actual Bash tag guard."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"
)
RELEASE = yaml.safe_load(WORKFLOW.read_text())


@pytest.mark.parametrize(
    "tag,accepted",
    [
        ("v0.18.0", True),
        ("v1.2.3rc1", True),
        ("v1.2.3a2", True),
        ("v1.2.3b3", True),
        ("", False),
        ("0.18.0", False),
        ("refs/heads/main", False),
        ("v0.18", False),
        ("v0.18.0\nextra", False),
        ("v0.18.0; exit 0", False),
    ],
)
def test_tag_guard_accepts_only_release_versions(tmp_path, tag, accepted):
    # Arrange
    script = RELEASE["jobs"]["prove"]["steps"][0]["run"]
    # Act
    result = subprocess.run(
        ["bash", "-ec", script], cwd=tmp_path, env=dict(os.environ, TAG=tag)
    )
    # Assert
    assert (result.returncode == 0) is accepted


def test_release_checkout_uses_explicit_tag_namespace():
    # Arrange
    prove = RELEASE["jobs"]["prove"]
    # Act
    checkout = next(
        s for s in prove["steps"] if s.get("uses", "").startswith("actions/checkout@")
    )
    # Assert
    assert checkout["with"]["ref"] == "refs/tags/${{ inputs.tag || github.ref_name }}"


def test_manual_release_requires_main_branch():
    # Arrange
    prove = RELEASE["jobs"]["prove"]
    # Act
    condition = prove["if"]
    # Assert
    assert condition == (
        "github.event_name == 'push' || (github.ref == 'refs/heads/main' && !inputs.ask)"
    )
