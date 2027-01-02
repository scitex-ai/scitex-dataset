"""A dataset that says what it is, signed by a person: ``dataset.json`` beside the data.

The definition names the dataset (name, version, origin, licence) and every
file in the folder with its SHA256 and size. A person signs it with a private
key that stays outside the folder. Anyone with the public key can then see
that the files are the signed ones: none changed, none missing, none added.

The signature has the form of ``clew sign`` (Ed25519 over the sorted, indented
JSON without its ``signature``), so a key pair from ``clew keygen`` works here.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scitex_dataset._file_manifest import _relative_path

DEFINITION_NAME = "dataset.json"
_SCHEMA = "scitex-dataset-definition/v1"
_REQUIRED = ("name", "version", "origin", "license")
_CRYPTO_HINT = (
    "Signing a dataset needs the 'cryptography' package: "
    "pip install 'scitex-dataset[sign]'"
)


@dataclass(frozen=True)
class DefinitionCheck:
    """What :func:`check_dataset_definition` found. ``ok`` only when all holds."""

    signature: str  # "valid", "invalid", "unsigned" or "not checked"
    changed: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)

    @property
    def files_ok(self) -> bool:
        return not (self.changed or self.missing or self.added)

    @property
    def ok(self) -> bool:
        return self.files_ok and self.signature == "valid"


def _crypto():
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ed25519
    except ImportError as exc:
        raise RuntimeError(_CRYPTO_HINT) from exc
    return serialization, ed25519, InvalidSignature


def _folder(folder: str | Path) -> Path:
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(root)
    return root


def _pin(path: Path) -> tuple[str, int]:
    digest, size = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
            size += len(block)
    return digest.hexdigest(), size


def _files(root: Path) -> list[str]:
    """Every file below root except the definition; a link is refused."""
    found = []
    for folder, folders, names in os.walk(root):
        for name in [*folders, *names]:
            path = Path(folder) / name
            if path.is_symlink():
                raise ValueError(f"A dataset cannot hold a symbolic link: {path}")
        found += [(Path(folder) / n).relative_to(root).as_posix() for n in names]
    return sorted(f for f in found if f != DEFINITION_NAME)


def _signed_bytes(definition: Mapping[str, Any]) -> bytes:
    payload = {k: v for k, v in definition.items() if k != "signature"}
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).encode()


def _write(root: Path, definition: Mapping[str, Any]) -> Path:
    target = root / DEFINITION_NAME
    text = json.dumps(
        definition, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
    )
    handle, scratch = tempfile.mkstemp(prefix=".dataset-", dir=root)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text + "\n")
        os.chmod(scratch, 0o644)
        os.replace(scratch, target)
    except BaseException:
        os.unlink(scratch)
        raise
    return target


def read_dataset_definition(folder: str | Path) -> dict[str, Any]:
    """Read and validate ``dataset.json``; the files themselves are not read."""
    path = _folder(folder) / DEFINITION_NAME
    definition = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(definition, dict) or definition.get("schema") != _SCHEMA:
        raise ValueError(f"Expected definition schema {_SCHEMA!r} in {path}")
    for key in _REQUIRED:
        if not isinstance(definition.get(key), str) or not definition[key].strip():
            raise ValueError(f"A dataset definition needs {key!r}")
    files = definition.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("A dataset definition needs at least one file")
    paths = [_relative_path(e.get("path")) for e in files if isinstance(e, dict)]
    if len(paths) != len(files) or len(set(paths)) != len(paths):
        raise ValueError("Every file of a definition needs its own path")
    return definition


def create_dataset_definition(
    folder: str | Path,
    *,
    name: str,
    version: str,
    origin: str,
    license: str,
    overwrite: bool = False,
    **details: Any,
) -> Path:
    """Write ``dataset.json`` for every file in ``folder``, unsigned.

    ``details`` are kept as given: ``doi``, ``citation``, ``columns``, ``steps``
    and whatever else describes the data. An existing definition stays unless
    ``overwrite=True``; a new one always needs a new signature.
    """
    root = _folder(folder)
    given = {"name": name, "version": version, "origin": origin, "license": license}
    for key, value in given.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"A dataset definition needs {key!r}")
    taken = {"schema", "files", "signature"} & details.keys()
    if taken:
        raise ValueError(f"Set by the definition itself: {sorted(taken)}")
    if (root / DEFINITION_NAME).exists() and not overwrite:
        raise FileExistsError(root / DEFINITION_NAME)
    names = _files(root)
    if not names:
        raise ValueError(f"No file to define in {root}")
    files = []
    for path in names:
        digest, size = _pin(root / path)
        files.append(
            {"path": _relative_path(path), "sha256": digest, "size_bytes": size}
        )
    return _write(
        root,
        {"schema": _SCHEMA, **given, **details, "files": files, "signature": None},
    )


def sign_dataset_definition(folder: str | Path, private_key: str | Path) -> Path:
    """Sign ``dataset.json`` with the key file of a person.

    The files are compared with the definition first: a folder that no longer
    fits is not signed. The key must lie outside the folder.
    """
    serialization, ed25519, _ = _crypto()
    root, key_path = _folder(folder), Path(private_key).expanduser().resolve()
    if key_path.is_relative_to(root):
        raise ValueError("The private key must not lie in the dataset folder")
    found = check_dataset_definition(root)
    if not found.files_ok:
        raise ValueError(
            f"The files do not fit the definition (changed {found.changed}, "
            f"missing {found.missing}, added {found.added}); nothing was signed"
        )
    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(key, ed25519.Ed25519PrivateKey):
        raise ValueError("A dataset is signed with an Ed25519 key")
    raw = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    definition = read_dataset_definition(root)
    definition["signature"] = {
        "algo": "ed25519",
        "sig": base64.b64encode(key.sign(_signed_bytes(definition))).decode(),
        "key_id": hashlib.sha256(raw).hexdigest()[:16],
    }
    return _write(root, definition)


def _signature_state(definition: Mapping[str, Any], public_key: Path) -> str:
    serialization, ed25519, InvalidSignature = _crypto()
    key = serialization.load_pem_public_key(public_key.read_bytes())
    if not isinstance(key, ed25519.Ed25519PublicKey):
        raise ValueError("A dataset is checked with an Ed25519 key")
    signature = definition.get("signature")
    if signature is None:
        return "unsigned"
    if not isinstance(signature, dict) or signature.get("algo") != "ed25519":
        return "invalid"
    try:
        key.verify(
            base64.b64decode(str(signature.get("sig")), validate=True),
            _signed_bytes(definition),
        )
    except (InvalidSignature, ValueError):
        return "invalid"
    return "valid"


def check_dataset_definition(
    folder: str | Path, public_key: str | Path | None = None
) -> DefinitionCheck:
    """Compare the folder with its definition, and the definition with a key.

    Take ``public_key`` from the person who signed, never from the dataset
    folder: whoever can change the data could lay a key of their own beside it.
    Without a key the files are compared, but ``ok`` stays False.
    """
    root = _folder(folder)
    definition = read_dataset_definition(root)
    state = "not checked"
    if public_key is not None:
        key_path = Path(public_key).expanduser().resolve()
        if key_path.is_relative_to(root):
            raise ValueError("The public key must come from outside the dataset folder")
        state = _signature_state(definition, key_path)
    wanted = {
        e["path"]: (e.get("sha256"), e.get("size_bytes")) for e in definition["files"]
    }
    present = set(_files(root))
    return DefinitionCheck(
        signature=state,
        changed=sorted(
            p for p in present & wanted.keys() if _pin(root / p) != wanted[p]
        ),
        missing=sorted(wanted.keys() - present),
        added=sorted(present - wanted.keys()),
    )


def lock_dataset(folder: str | Path) -> int:
    """Take the write permission from every file and folder; return how many.

    This stops a mistake, not a person: the owner can give the permission back.
    The signature is what shows a change.
    """
    root = _folder(folder)
    read_dataset_definition(root)
    paths = [root / p for p in _files(root)] + [root / DEFINITION_NAME]
    paths += sorted({p for f in paths for p in f.parents if p.is_relative_to(root)})
    for path in paths:
        mode = stat.S_IMODE(path.stat().st_mode)
        os.chmod(path, mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    return len(paths)


__all__ = [
    "DefinitionCheck",
    "check_dataset_definition",
    "create_dataset_definition",
    "lock_dataset",
    "read_dataset_definition",
    "sign_dataset_definition",
]
