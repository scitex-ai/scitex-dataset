"""Signed dataset definitions on real folders with real Ed25519 keys."""

import json
import os

import pytest
from click.testing import CliRunner
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from scitex_dataset import (
    check_dataset_definition,
    create_dataset_definition,
    lock_dataset,
    read_dataset_definition,
    sign_dataset_definition,
)
from scitex_dataset._cli import main

ABOUT = dict(name="rivers", version="1.0", origin="field visits", license="CC0-1.0")


def key_pair(folder):
    folder.mkdir()
    key = ed25519.Ed25519PrivateKey.generate()
    private, public = folder / "me.key", folder / "me.pub"
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    public.write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    return private, public


@pytest.fixture
def signed(tmp_path):
    data = tmp_path / "data"
    (data / "raw").mkdir(parents=True)
    (data / "raw" / "spring.csv").write_text("site,value\nA,1\n")
    (data / "sites.csv").write_text("site,setting\nA,Upland\n")
    create_dataset_definition(data, **ABOUT, columns={"value": "mg/L"})
    private, public = key_pair(tmp_path / "keys")
    sign_dataset_definition(data, private)
    return data, private, public


def test_a_signed_folder_is_accepted(signed):
    # Arrange
    data, _, public = signed
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert found.ok


def test_the_definition_keeps_what_describes_the_data(signed):
    # Arrange
    data, _, _ = signed
    # Act
    definition = read_dataset_definition(data)
    # Assert
    assert definition["columns"] == {"value": "mg/L"}


def test_a_changed_file_is_named(signed):
    # Arrange
    data, _, public = signed
    (data / "raw" / "spring.csv").write_text("site,value\nA,2\n")
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.ok, found.changed) == (False, ["raw/spring.csv"])


def test_a_missing_file_is_named(signed):
    # Arrange
    data, _, public = signed
    (data / "sites.csv").unlink()
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.ok, found.missing) == (False, ["sites.csv"])


def test_an_added_file_is_named(signed):
    # Arrange
    data, _, public = signed
    (data / "offset.txt").write_text("0.8\n")
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.ok, found.added) == (False, ["offset.txt"])


def test_an_edited_definition_breaks_the_signature(signed):
    # Arrange
    data, _, public = signed
    path = data / "dataset.json"
    path.write_text(path.read_text().replace("field visits", "another source"))
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.ok, found.signature) == (False, "invalid")


def test_a_definition_signed_by_somebody_else_is_refused(signed, tmp_path):
    # Arrange
    data, _, public = signed
    (data / "sites.csv").write_text("site,setting\nA,Lowland\n")
    create_dataset_definition(data, **ABOUT, overwrite=True)
    other, _ = key_pair(tmp_path / "other")
    sign_dataset_definition(data, other)
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.files_ok, found.signature) == (True, "invalid")


def test_a_new_definition_is_unsigned(signed):
    # Arrange
    data, _, public = signed
    create_dataset_definition(data, **ABOUT, overwrite=True)
    # Act
    found = check_dataset_definition(data, public)
    # Assert
    assert (found.ok, found.signature) == (False, "unsigned")


def test_without_a_key_it_is_never_ok(signed):
    # Arrange
    data, _, _ = signed
    # Act
    found = check_dataset_definition(data)
    # Assert
    assert (found.files_ok, found.ok) == (True, False)


def test_a_folder_that_changed_is_not_signed(signed):
    # Arrange
    data, private, _ = signed
    (data / "sites.csv").write_text("changed\n")
    # Act
    # Assert
    with pytest.raises(ValueError, match="nothing was signed"):
        sign_dataset_definition(data, private)


def test_a_private_key_in_the_folder_is_refused(signed):
    # Arrange
    data, private, _ = signed
    inside = data / "me.key"
    inside.write_bytes(private.read_bytes())
    # Act
    # Assert
    with pytest.raises(ValueError, match="private key must not lie"):
        sign_dataset_definition(data, inside)


def test_a_public_key_from_the_folder_is_refused(signed):
    # Arrange
    data, _, public = signed
    inside = data / "me.pub"
    inside.write_bytes(public.read_bytes())
    # Act
    # Assert
    with pytest.raises(ValueError, match="outside the dataset folder"):
        check_dataset_definition(data, inside)


def test_a_symbolic_link_is_refused(signed, tmp_path):
    # Arrange
    data, _, public = signed
    (data / "link.csv").symlink_to(tmp_path / "keys" / "me.pub")
    # Act
    # Assert
    with pytest.raises(ValueError, match="symbolic link"):
        check_dataset_definition(data, public)


def test_an_existing_definition_stays(signed):
    # Arrange
    data, _, _ = signed
    # Act
    # Assert
    with pytest.raises(FileExistsError):
        create_dataset_definition(data, **ABOUT)


def test_an_empty_origin_is_refused(tmp_path):
    # Arrange
    (tmp_path / "a.csv").write_text("1\n")
    # Act
    # Assert
    with pytest.raises(ValueError, match="origin"):
        create_dataset_definition(tmp_path, **{**ABOUT, "origin": " "})


def test_lock_takes_every_write_permission(signed):
    # Arrange
    data, _, _ = signed
    # Act
    lock_dataset(data)
    modes = [os.stat(p).st_mode & 0o222 for p in [data, *data.rglob("*")]]
    for path in [data, *data.rglob("*")]:  # so that the folder can be tidied
        path.chmod(path.stat().st_mode | 0o200)
    # Assert
    assert not any(modes)


def test_a_signature_made_here_is_valid_for_clew(signed):
    # Arrange
    signing = pytest.importorskip("scitex_clew._sources._signing")
    data, _, public = signed
    definition = json.loads((data / "dataset.json").read_text())
    # Act
    valid = signing.verify_manifest(definition, public.read_bytes())
    # Assert
    assert valid


def test_the_command_ends_0_for_a_signed_folder(signed):
    # Arrange
    data, _, public = signed
    # Act
    done = CliRunner().invoke(
        main, ["definition", "check", str(data), "--public-key", str(public)]
    )
    # Assert
    assert (done.exit_code, done.output.splitlines()[-1]) == (0, "OK")


def test_the_command_ends_1_for_a_changed_file(signed):
    # Arrange
    data, _, public = signed
    (data / "sites.csv").write_text("changed\n")
    # Act
    done = CliRunner().invoke(
        main, ["definition", "check", str(data), "--public-key", str(public)]
    )
    # Assert
    assert (done.exit_code, "changed: sites.csv" in done.output) == (1, True)


def test_create_and_sign_work_from_the_command_line(tmp_path):
    # Arrange
    data = tmp_path / "data"
    data.mkdir()
    (data / "a.csv").write_text("1\n")
    private, public = key_pair(tmp_path / "keys")
    options = [f"--{k}={v}" for k, v in ABOUT.items()]
    run = CliRunner().invoke
    # Act
    codes = [
        run(main, ["definition", "create", str(data), *options]).exit_code,
        run(main, ["definition", "sign", str(data), "--key", str(private)]).exit_code,
    ]
    # Assert
    assert (codes, check_dataset_definition(data, public).ok) == ([0, 0], True)


def test_replacing_a_signed_definition_needs_yes(signed):
    # Arrange
    data, _, public = signed
    options = [f"--{k}={v}" for k, v in ABOUT.items()]
    # Act
    done = CliRunner().invoke(
        main, ["definition", "create", str(data), *options, "--overwrite"]
    )
    # Assert
    assert (done.exit_code, check_dataset_definition(data, public).ok) == (1, True)
