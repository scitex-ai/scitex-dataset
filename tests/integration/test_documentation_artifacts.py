"""Real ZIP/tar fixtures cover the local documentation archive check."""

import importlib.util
import io
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

SKILL_PAGE = ("_skills/scitex-dataset/SKILL.md", b"Dataset skill")
ROOT = Path(__file__).resolve().parents[2]
THEME_LICENSE = "_static/LICENSE-sphinx-rtd-theme.txt"
SPEC = importlib.util.spec_from_file_location(
    "documentation_artifacts", ROOT / "docs/check_documentation_artifacts.py"
)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


@pytest.fixture
def docs_tree(tmp_path):
    for name in CHECK.SOURCE_REQUIREMENTS:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    (tmp_path / "pyproject.toml").write_bytes(b'[project]\nversion = "0.8.3"\n')
    contents = {
        THEME_LICENSE: (
            ROOT / "src/scitex_dataset/_sphinx_html" / THEME_LICENSE
        ).read_bytes(),
        "index.html": b'<title>Home &mdash; scitex-dataset v0.8.3</title><img src="_static/icon.svg">',
        "_static/icon.svg": b"<svg></svg>",
        "_sources/index.rst.txt": b"Dataset documentation",
    }
    bundle = tmp_path / "src/scitex_dataset/_sphinx_html"
    for name, data in contents.items():
        path = bundle / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    page = tmp_path / "src/scitex_dataset" / SKILL_PAGE[0]
    page.parent.mkdir(parents=True)
    page.write_bytes(SKILL_PAGE[1])
    dist = tmp_path / "dist"
    dist.mkdir()
    return tmp_path, dist, contents


def test_previous_release_with_matching_pages_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    (root / "pyproject.toml").write_bytes(b'[project]\nversion = "0.8.4"\n')
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Distribution version 0.8.3 differs from pyproject.toml 0.8.4"


def _metadata(version):
    return f"Name: scitex-dataset\nVersion: {version}\n\n".encode()


def _archives(
    dist,
    wheel_files,
    source_files,
    wheel_skills=True,
    source_skills=True,
    *,
    wheel_version="0.8.3",
    source_version="0.8.3",
    omit_requirement=None,
    extra_member=None,
):
    wheel_files = {"_sphinx_html/" + k: v for k, v in wheel_files.items()}
    source_files = {"_sphinx_html/" + k: v for k, v in source_files.items()}
    wheel_files.update([SKILL_PAGE] if wheel_skills else [])
    source_files.update([SKILL_PAGE] if source_skills else [])
    if extra_member:
        wheel_files.update(extra_member.get("wheel", {}))
    with zipfile.ZipFile(dist / "scitex_dataset-0.8.3-py3-none-any.whl", "w") as wheel:
        wheel.writestr(
            "scitex_dataset-0.8.3.dist-info/METADATA", _metadata(wheel_version)
        )
        for name, data in wheel_files.items():
            wheel.writestr("scitex_dataset/" + name, data)
    with tarfile.open(dist / "scitex_dataset-0.8.3.tar.gz", "w:gz") as source:
        data = _metadata(source_version)
        info = tarfile.TarInfo("scitex_dataset-0.8.3/PKG-INFO")
        info.size = len(data)
        source.addfile(info, io.BytesIO(data))
        for name in CHECK.SOURCE_REQUIREMENTS:
            if name != omit_requirement:
                source.add(ROOT / name, arcname="scitex_dataset-0.8.3/" + name)
        if extra_member:
            for name, data in extra_member.get("source", {}).items():
                info = tarfile.TarInfo("scitex_dataset-0.8.3/" + name)
                info.size = len(data)
                source.addfile(info, io.BytesIO(data))
        for name, data in source_files.items():
            info = tarfile.TarInfo("scitex_dataset-0.8.3/src/scitex_dataset/" + name)
            info.size = len(data)
            source.addfile(info, io.BytesIO(data))


def _rejection(root, dist):
    try:
        CHECK.check(root, dist)
    except ValueError as error:
        return str(error)
    return None


@pytest.mark.parametrize("name", CHECK.SOURCE_REQUIREMENTS)
def test_missing_source_requirements_are_refused(docs_tree, name):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents, omit_requirement=name)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == f"Source requirements missing or changed: {name}"


@pytest.mark.parametrize("target", ["wheel", "source"])
def test_local_environment_records_are_refused(docs_tree, target):
    # Arrange
    root, dist, contents = docs_tree
    record = {".scitex/session/environments/example.json": b"{}"}
    _archives(dist, contents, contents, extra_member={target: record})
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Local session environment record in distribution"


@pytest.mark.parametrize("suffix", [".whl", ".tar.gz"])
def test_different_release_filenames_are_refused(docs_tree, suffix):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    path = next(dist.glob("*" + suffix))
    path.rename(path.with_name(path.name.replace("0.8.3", "0.8.4")))
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Distribution filenames do not match"


@pytest.mark.parametrize("field", ["wheel_version", "source_version"])
def test_different_internal_versions_are_refused(docs_tree, field):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents, **{field: "0.8.4"})
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Distribution metadata does not match filename"


def test_complete_documentation_archives_are_accepted(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    # Act
    result = CHECK.check(root, dist)
    # Assert
    assert result["public_docs_files"] == 4


def _check_cli(root, *args):
    script = root / "docs/check_documentation_artifacts.py"
    script.parent.mkdir(exist_ok=True)
    script.write_bytes(Path(CHECK.__file__).read_bytes())
    return subprocess.run(
        [sys.executable, str(script), *args], cwd=root, capture_output=True, text=True
    )


def test_cli_checks_runner_output_directory(docs_tree):
    # Arrange
    root, _, contents = docs_tree
    output = root / "runner temp/dist"
    output.mkdir(parents=True)
    _archives(output, contents, contents)
    # Act
    result = _check_cli(root, "--dist-dir", str(output))
    # Assert
    assert result.returncode == 0, result.stderr


def test_cli_never_falls_back_to_stale_archives(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    # Act
    result = _check_cli(root, "--dist-dir", "missing")
    # Assert
    assert result.returncode != 0


def test_cli_defaults_to_checkout_dist(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    # Act
    result = _check_cli(root)
    # Assert
    assert result.returncode == 0, result.stderr


def test_missing_wheel_theme_license_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    wheel = contents.copy()
    del wheel[THEME_LICENSE]
    _archives(dist, wheel, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == f"Wheel documentation missing or changed: {THEME_LICENSE}"


def test_changed_sdist_theme_license_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    source = {**contents, THEME_LICENSE: b"MIT"}
    _archives(dist, contents, source)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == f"Source archive documentation missing or changed: {THEME_LICENSE}"


def test_incomplete_theme_license_in_every_copy_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    contents[THEME_LICENSE] = b"MIT"
    (root / "src/scitex_dataset/_sphinx_html" / THEME_LICENSE).write_bytes(b"MIT")
    _archives(dist, contents, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Missing or changed Sphinx theme license"


@pytest.mark.parametrize(
    "markup",
    [
        b'<img src="missing.svg">',
        b'<a href="missing.html">Help</a>',
        b'<a href="index.html#missing">Help</a>',
        b'<a href="#missing">Help</a>',
    ],
)
def test_broken_links_in_identical_copies_are_refused(docs_tree, markup):
    # Arrange
    root, dist, contents = docs_tree
    contents["index.html"] = markup
    (root / "src/scitex_dataset/_sphinx_html/index.html").write_bytes(markup)
    _archives(dist, contents, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error and "Broken documentation link in index.html" in error


@pytest.mark.parametrize(
    "title", [b"", b"<title>Guide &mdash; scitex-dataset v0.8.2</title>"]
)
def test_outdated_or_missing_page_version_is_refused(docs_tree, title):
    # Arrange
    root, dist, contents = docs_tree
    contents["guide.html"] = title + b"<p>Current release v0.8.3</p>"
    (root / "src/scitex_dataset/_sphinx_html/guide.html").write_bytes(
        contents["guide.html"]
    )
    _archives(dist, contents, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Expected scitex-dataset v0.8.3 in title of guide.html"


def test_nested_documentation_links_resolve_without_network(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    contents["index.html"] += b'<a href="api/guide.html?q=1#read%2Dme">Guide</a>'
    contents["api/guide.html"] = (
        b"<title>Guide &mdash; scitex-dataset v0.8.3</title>"
        b'<p id="read-me"><img src="../_static/icon.svg"></p>'
        b'<a href="https://example.invalid/">External</a>'
    )
    bundle = root / "src/scitex_dataset/_sphinx_html"
    (bundle / "api").mkdir()
    for name, content in contents.items():
        (bundle / name).write_bytes(content)
    _archives(dist, contents, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error is None


def test_archives_without_manual_index_are_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    index = root / "src/scitex_dataset/_sphinx_html/index.html"
    index.rename(index.with_name("guide.html"))
    contents["guide.html"] = contents.pop("index.html")
    _archives(dist, contents, contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Missing documentation entry page: index.html"


def test_shipped_manual_links_and_release_match():
    # Arrange
    bundle = ROOT / "src/scitex_dataset/_sphinx_html"
    files = CHECK._read_bundle(bundle, "documentation")
    with (ROOT / "pyproject.toml").open("rb") as project:
        version = tomllib.load(project)["project"]["version"]
    # Act
    CHECK._check_pages(files, version)
    # Assert
    assert "index.html" in files


def test_missing_wheel_icon_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(
        dist, {k: v for k, v in contents.items() if k != "_static/icon.svg"}, contents
    )
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Wheel documentation missing or changed: _static/icon.svg"


def test_missing_source_copy_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(
        dist,
        contents,
        {k: v for k, v in contents.items() if k != "_sources/index.rst.txt"},
    )
    # Act
    error = _rejection(root, dist)
    # Assert
    assert (
        error
        == "Source archive documentation missing or changed: _sources/index.rst.txt"
    )


def test_matching_skill_pages_without_entry_are_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    entry = root / "src/scitex_dataset" / SKILL_PAGE[0]
    entry.rename(entry.with_name("guide.md"))
    guide = "_skills/scitex-dataset/guide.md"
    _archives(
        dist,
        contents,
        contents,
        wheel_skills=False,
        source_skills=False,
        extra_member={
            "wheel": {guide: SKILL_PAGE[1]},
            "source": {"src/scitex_dataset/" + guide: SKILL_PAGE[1]},
        },
    )
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Missing skill entry page: SKILL.md"


def test_wheel_without_skill_pages_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents, wheel_skills=False)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Wheel skill page missing or changed: SKILL.md"


def test_source_archive_without_skill_pages_is_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents, source_skills=False)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Source archive skill page missing or changed: SKILL.md"


def test_changed_wheel_bytes_are_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, dict(contents, **{"index.html": b"changed"}), contents)
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Wheel documentation missing or changed: index.html"


def test_changed_source_bytes_are_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, dict(contents, **{"index.html": b"changed"}))
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Source archive documentation missing or changed: index.html"


def test_duplicate_wheel_members_are_refused(docs_tree):
    # Arrange
    root, dist, contents = docs_tree
    _archives(dist, contents, contents)
    wheel = next(dist.glob("*.whl"))
    with zipfile.ZipFile(wheel, "a") as archive:
        archive.writestr(
            "scitex_dataset/_sphinx_html/index.html", contents["index.html"]
        )
    # Act
    error = _rejection(root, dist)
    # Assert
    assert error == "Duplicate wheel members are not admitted"


def test_missing_source_documentation_cannot_pass_vacuously(tmp_path):
    # Arrange
    dist = tmp_path / "dist"
    dist.mkdir()
    # Act
    error = _rejection(tmp_path, dist)
    # Assert
    assert error == "Source documentation directory is missing or symbolic"
