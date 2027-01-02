# stx-allow-file: STX-S001  (reason: Pre-install archive validation must run without SciTeX or session outputs.)
"""Verify documentation and skill page bytes in built artifacts before publication."""

import argparse  # stx-allow: STX-S003 (reason: This pre-install check runs with the standard library alone.)
import hashlib
import json
import pathlib
import posixpath
import sys
import tarfile
import zipfile
from email.parser import BytesHeaderParser
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

MARKERS = {".gitignore", ".buildinfo", ".nojekyll"}
SOURCE_REQUIREMENTS = (
    "docs/sphinx/requirements.txt",
    "tests/scitex_dataset/ai_for_science/fixtures/hosting_identifiers/"
    "capsule-7654321/code/requirements.txt",
)
# Exact LICENSE shipped by sphinx-rtd-theme 3.1.1, including its copyright.
THEME_LICENSE = ("_sphinx_html", "_static/LICENSE-sphinx-rtd-theme.txt")
THEME_SHA256 = "4864896421b8a49112eefa899a6b4366329bd6fe669f38efefb29f81487cef1e"
BUNDLES = {"_sphinx_html": "documentation", "_skills/scitex-dataset": "skill page"}


def _read_bundle(bundle, label):
    """Return the bytes of every public file of a source folder by relative name."""
    if bundle.is_symlink() or not bundle.is_dir():
        raise ValueError(f"Source {label} directory is missing or symbolic")
    expected = {}
    for path in bundle.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symbolic {label} input is not admitted")
        if path.is_file() and path.name not in MARKERS:
            expected[path.relative_to(bundle).as_posix()] = path.read_bytes()
    if not expected:
        raise ValueError(f"No public source {label} was checked")
    return expected


class _Page(HTMLParser):
    def __init__(self, content):
        super().__init__()
        self.ids = set()
        self.links = []
        self.title = ""
        self.in_title = False
        self.feed(content.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        for name, value in attrs:
            if name == "id" and value:
                self.ids.add(value)
            elif name in {"href", "src"} and value:
                self.links.append(value)

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False


def _check_pages(files, version):
    """Check local references and the release shown on each page."""
    if "index.html" not in files:
        raise ValueError("Missing documentation entry page: index.html")
    pages = {
        name: _Page(data) for name, data in files.items() if name.endswith(".html")
    }
    for name, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = name
            if url.path:
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(name), unquote(url.path))
                )
            if target not in files or (
                url.fragment
                and target in pages
                and unquote(url.fragment) not in pages[target].ids
            ):
                raise ValueError(f"Broken documentation link in {name}: {link}")
        expected = f"scitex-dataset v{version}"
        if page.title.strip().rsplit(" — ", 1)[-1] != expected:
            raise ValueError(f"Expected {expected} in title of {name}")


def _check_metadata(data, version):
    headers = BytesHeaderParser().parsebytes(data)
    names = [name.lower().replace("_", "-") for name in headers.get_all("Name", [])]
    if names != ["scitex-dataset"] or headers.get_all("Version") != [version]:
        raise ValueError("Distribution metadata does not match filename")


def _check_session_records(names):
    for name in names:
        path = pathlib.PurePosixPath(name)
        if "/.scitex/session/environments/" in f"/{path}/":
            raise ValueError("Local session environment record in distribution")


def check(source_root, distribution_root):
    package = pathlib.Path(source_root) / "src/scitex_dataset"
    expected = {
        (folder, name): content
        for folder, label in BUNDLES.items()
        for name, content in _read_bundle(package / folder, label).items()
    }
    if ("_skills/scitex-dataset", "SKILL.md") not in expected:
        raise ValueError("Missing skill entry page: SKILL.md")
    if hashlib.sha256(expected.get(THEME_LICENSE, b"")).hexdigest() != THEME_SHA256:
        raise ValueError("Missing or changed Sphinx theme license")
    dist = pathlib.Path(distribution_root)
    wheels, archives = list(dist.glob("*.whl")), list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(archives) != 1:
        raise ValueError("Expected exactly one wheel and one source archive")
    release = archives[0].name.removesuffix(".tar.gz")
    version = release.removeprefix("scitex_dataset-")
    if (
        not version
        or version == release
        or wheels[0].name != f"{release}-py3-none-any.whl"
    ):
        raise ValueError("Distribution filenames do not match")
    with (pathlib.Path(source_root) / "pyproject.toml").open("rb") as project:
        declared = tomllib.load(project)["project"]["version"]
    if version != declared:
        raise ValueError(
            f"Distribution version {version} differs from pyproject.toml {declared}"
        )
    _check_pages(
        {
            name: data
            for (folder, name), data in expected.items()
            if folder == "_sphinx_html"
        },
        version,
    )
    with zipfile.ZipFile(wheels[0]) as wheel:
        _check_session_records(wheel.namelist())
        if len(wheel.namelist()) != len(set(wheel.namelist())):
            raise ValueError("Duplicate wheel members are not admitted")
        metadata = f"{release}.dist-info/METADATA"
        if metadata not in wheel.namelist():
            raise ValueError("Missing wheel metadata")
        _check_metadata(wheel.read(metadata), version)
        for (folder, name), content in expected.items():
            member = f"scitex_dataset/{folder}/{name}"
            if member not in wheel.namelist() or wheel.read(member) != content:
                raise ValueError(f"Wheel {BUNDLES[folder]} missing or changed: {name}")
    with tarfile.open(archives[0]) as archive:
        _check_session_records(archive.getnames())
        members = [member for member in archive.getmembers() if member.isfile()]
        names = [member.name for member in members]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate source archive members are not admitted")
        metadata = f"{release}/PKG-INFO"
        if metadata not in names:
            raise ValueError("Missing source archive metadata")
        _check_metadata(archive.extractfile(metadata).read(), version)
        for name in SOURCE_REQUIREMENTS:
            member = f"{release}/{name}"
            path = pathlib.Path(source_root) / name
            if (
                member not in names
                or archive.extractfile(member).read() != path.read_bytes()
            ):
                raise ValueError(f"Source requirements missing or changed: {name}")
        for (folder, name), content in expected.items():
            member = f"{release}/src/scitex_dataset/{folder}/{name}"
            if member not in names or archive.extractfile(member).read() != content:
                raise ValueError(
                    f"Source archive {BUNDLES[folder]} missing or changed: {name}"
                )
    return {
        "public_docs_files": sum(folder == "_sphinx_html" for folder, _ in expected),
        "skill_pages": sum(folder != "_sphinx_html" for folder, _ in expected),
        "wheel": wheels[0].name,
        "sdist": archives[0].name,
    }


if __name__ == "__main__":
    source = pathlib.Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dist-dir",
        type=pathlib.Path,
        default=source / "dist",
        help="Directory containing one wheel and one sdist (default: checkout dist/)",
    )
    args = parser.parse_args()
    result = check(source, args.dist_dir)
    print(
        json.dumps(  # stx-allow: STX-IO006 (reason: JSON on stdout before installation)
            result, sort_keys=True
        )
    )
