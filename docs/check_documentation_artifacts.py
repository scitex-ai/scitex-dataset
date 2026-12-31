# stx-allow-file: STX-S001  (reason: Pre-install archive validation must run without SciTeX or session outputs.)
"""Verify documentation and skill page bytes in built artifacts before publication."""

import argparse  # stx-allow: STX-S003 (reason: This pre-install check runs with the standard library alone.)
import hashlib
import json
import pathlib
import tarfile
import zipfile

MARKERS = {".gitignore", ".buildinfo", ".nojekyll"}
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


def check(source_root, distribution_root):
    package = pathlib.Path(source_root) / "src/scitex_dataset"
    expected = {
        (folder, name): content
        for folder, label in BUNDLES.items()
        for name, content in _read_bundle(package / folder, label).items()
    }
    if hashlib.sha256(expected.get(THEME_LICENSE, b"")).hexdigest() != THEME_SHA256:
        raise ValueError("Missing or changed Sphinx theme license")
    dist = pathlib.Path(distribution_root)
    wheels, archives = list(dist.glob("*.whl")), list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(archives) != 1:
        raise ValueError("Expected exactly one wheel and one source archive")
    with zipfile.ZipFile(wheels[0]) as wheel:
        if len(wheel.namelist()) != len(set(wheel.namelist())):
            raise ValueError("Duplicate wheel members are not admitted")
        for (folder, name), content in expected.items():
            member = f"scitex_dataset/{folder}/{name}"
            if member not in wheel.namelist() or wheel.read(member) != content:
                raise ValueError(f"Wheel {BUNDLES[folder]} missing or changed: {name}")
    with tarfile.open(archives[0]) as archive:
        members = [member for member in archive.getmembers() if member.isfile()]
        names = [member.name for member in members]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate source archive members are not admitted")
        by_path = {name.split("/", 1)[1]: name for name in names if "/" in name}
        for (folder, name), content in expected.items():
            member = f"src/scitex_dataset/{folder}/{name}"
            if (
                member not in by_path
                or archive.extractfile(by_path[member]).read() != content
            ):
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
