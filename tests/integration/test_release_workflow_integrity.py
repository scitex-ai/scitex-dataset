"""Check the handoff from the tested commit to both publishers."""

from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / ".github/workflows/pypi-publish-and-github-release-on-tag.yml"
)
JOBS = yaml.safe_load(WORKFLOW.read_text())["jobs"]


def test_build_checks_out_proven_commit():
    # Arrange
    build = JOBS["build"]
    # Act
    checkout = next(
        s for s in build["steps"] if s.get("uses", "").startswith("actions/checkout@")
    )
    # Assert
    assert (build["needs"], checkout["with"]["ref"]) == (
        "prove",
        "${{ needs.prove.outputs.commit }}",
    )


def test_publish_waits_for_all_checks():
    # Arrange
    publish = JOBS["publish"]
    # Act
    dependencies = set(publish["needs"])
    # Assert
    assert dependencies == {"prove", "build", "inspect", "install"}


def test_only_pypi_jobs_may_request_identity_tokens():
    # Arrange
    permissions = {job: spec.get("permissions", {}) for job, spec in JOBS.items()}
    # Act
    writers = {
        job: JOBS[job]["environment"]["name"]
        for job, p in permissions.items()
        if p.get("id-token") == "write"
    }
    # Assert
    assert writers == {"publish": "pypi", "known-publisher": "pypi"}


def test_publisher_probe_requires_manual_request_on_main():
    # Arrange
    probe = JOBS["known-publisher"]
    # Act
    condition = probe["if"]
    # Assert
    assert condition == (
        "github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main' "
        "&& inputs.ask"
    )


@pytest.mark.parametrize("job", ["inspect", "install", "publish", "github-release"])
def test_consumers_download_exact_build_artifact(job):
    # Arrange
    steps = JOBS[job]["steps"]
    # Act
    ids = [
        (s["with"].get("artifact-ids"), s["with"].get("path"))
        for s in steps
        if s.get("uses", "").startswith("actions/download-artifact@")
    ]
    # Assert
    assert ids == [("${{ needs.build.outputs.artifact }}", ".")]


@pytest.mark.parametrize("job", ["inspect", "install", "publish", "github-release"])
def test_consumers_verify_inspected_archive_bytes(job):
    # Arrange
    steps = JOBS[job]["steps"]
    producer = {"inspect": "build"}.get(job, "inspect")
    check = (
        'test "$(for f in dist/*.whl dist/*.tar.gz notes/notes.md; '
        'do sha256sum < "$f"; done)" = "$SUMS"'
    )
    # Act
    checks = [s.get("env", {}).get("SUMS") for s in steps if check in s.get("run", "")]
    # Assert
    assert checks == [f"${{{{ needs.{producer}.outputs.sums }}}}"]


@pytest.mark.parametrize("job", ["publish", "github-release"])
def test_publishers_recheck_tag_before_upload(job):
    # Arrange
    steps = JOBS[job]["steps"]
    # Act
    checks = [
        s.get("env", {}).get("COMMIT")
        for s in steps
        if "commits/refs/tags/$TAG" in s.get("run", "")
    ]
    # Assert
    assert checks == ["${{ needs.prove.outputs.commit }}"]
