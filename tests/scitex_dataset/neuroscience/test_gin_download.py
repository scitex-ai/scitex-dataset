"""GIN downloads from a local Git clone with real git-annex worktree entries."""

import subprocess

from scitex_dataset._fetch_file import FetchError
from scitex_dataset.cache import _checksum_tree
from tests._local_https import run_local


def _clone(tmp_path):
    source = tmp_path / "source"
    subprocess.run(["git", "init", "-q", source], check=True)
    key = "MD5E-s5--" + "ab" * 16 + ".edf"
    (source / "locked.edf").symlink_to(f".git/annex/objects/ab/cd/{key}/{key}")
    (source / "unlocked.edf").write_text(f"/annex/objects/{key}\n")
    (source / "README").write_text("metadata")
    (source / "alias").symlink_to("README")
    subprocess.run(["git", "add", "."], cwd=source, check=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
         "commit", "-qm", "sample"],
        cwd=source, check=True,
    )
    repo = tmp_path / "data"
    subprocess.run(["git", "clone", "-q", source, repo], check=True)
    return repo


def test_gin_fetches_locked_and_unlocked_files(tmp_path):
    # Arrange
    repo = _clone(tmp_path)
    replies = [(200, {}, "edf")] * 2
    code = """
import sys
from scitex_dataset.neuroscience.gin import gin_download
result = gin_download("user/data", local_dir=sys.argv[1], prefer="https")
print([item["path"].name for item in result["files"]])
"""
    # Act
    result = run_local(tmp_path, "gin.g-node.org", replies, code)
    # Assert
    assert (result, (repo / "locked.edf").exists(), (repo / "alias").is_symlink()) == (
        ("['locked.edf', 'unlocked.edf']", 2), True, True
    )


def test_gin_refuses_unresolved_link(tmp_path):
    # Arrange
    repo = _clone(tmp_path)
    (repo / "broken").symlink_to("missing")
    code = """
import sys
from scitex_dataset._fetch_file import FetchError
from scitex_dataset.neuroscience.gin import gin_download
try:
    gin_download("user/data", local_dir=sys.argv[1], prefer="https")
except FetchError:
    print("incomplete")
else:
    print("complete")
"""
    # Act
    status, _ = run_local(tmp_path, "gin.g-node.org", [(200, {}, "edf")] * 2, code)
    # Assert
    assert status == "incomplete"


def test_cache_refuses_dangling_annex_link(tmp_path):
    # Arrange
    repo = _clone(tmp_path)
    # Act
    try:
        _checksum_tree(repo, lambda *_: None)
    except FetchError as exc:
        failure = str(exc)
    else:
        failure = ""
    # Assert
    assert "locked.edf" in failure


def test_gin_reports_missing_locked_content(tmp_path):
    # Arrange
    _clone(tmp_path)
    code = """
import sys
from scitex_dataset._fetch_file import FetchError
from scitex_dataset.neuroscience.gin import gin_download
try:
    gin_download("user/data", local_dir=sys.argv[1], prefer="https", first_only=True)
except FetchError as exc:
    print(exc)
"""
    # Act
    message, _ = run_local(tmp_path, "gin.g-node.org", [(404, {}, {})], code)
    # Assert
    assert "locked.edf" in message
