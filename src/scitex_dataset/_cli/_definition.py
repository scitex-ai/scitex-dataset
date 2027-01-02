"""``scitex-dataset definition``: say what a dataset is, sign it, check it, lock it."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import click

from .._definition import (
    DEFINITION_NAME,
    check_dataset_definition,
    create_dataset_definition,
    lock_dataset,
    sign_dataset_definition,
)

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}
_FOLDER = click.Path(exists=True, file_okay=False)
_KEY = click.Path(exists=True, dir_okay=False)


def _run(call, *args, **kwargs):
    """A refusal is one line and exit 1, not a traceback."""
    try:
        return call(*args, **kwargs)
    except (OSError, RuntimeError, ValueError) as exc:
        raise click.ClickException(f"{type(exc).__name__}: {exc}") from exc


@click.group(
    "definition", invoke_without_command=True, context_settings=CONTEXT_SETTINGS
)
@click.pass_context
def definition(ctx: click.Context) -> None:
    """Signed definition (dataset.json) of a folder of data."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@definition.command("create", context_settings=CONTEXT_SETTINGS)
@click.argument("folder", type=_FOLDER)
@click.option("--name", required=True, help="Name of the dataset.")
@click.option("--version", "version_", required=True, help="Version of the data.")
@click.option("--origin", required=True, help="Where the data come from.")
@click.option("--license", "license_", required=True, help="Licence of the data.")
@click.option("--doi", help="DOI of the dataset or its paper.")
@click.option("--overwrite", is_flag=True, help="Replace an existing definition.")
@click.option("--dry-run", is_flag=True, help="Say what would be written, and stop.")
@click.option(
    "--yes", "-y", is_flag=True, help="Confirm that --overwrite may drop a signature."
)
def create(
    folder, name, version_, origin, license_, doi, overwrite, dry_run, yes
) -> None:
    """List every file of FOLDER with its SHA256 in dataset.json, unsigned.

    \b
    Example:
      scitex-dataset definition create ./data --name rivers --version 1.0 \\
        --origin "field visits 2026" --license CC-BY-4.0
    """
    if dry_run:
        click.echo(f"would write {folder}/{DEFINITION_NAME}")
        return
    if overwrite and not yes and (Path(folder) / DEFINITION_NAME).exists():
        raise click.ClickException(
            "a definition exists and its signature would be lost; add --yes to replace"
        )
    details = {"doi": doi} if doi else {}
    path = _run(
        create_dataset_definition,
        folder,
        name=name,
        version=version_,
        origin=origin,
        license=license_,
        overwrite=overwrite,
        **details,
    )
    click.echo(f"wrote {path} (unsigned)")


@definition.command("sign", context_settings=CONTEXT_SETTINGS)
@click.argument("folder", type=_FOLDER)
@click.option("--key", required=True, type=_KEY, help="Private key, outside FOLDER.")
@click.option("--dry-run", is_flag=True, help="Compare the files only, sign nothing.")
def sign(folder, key, dry_run) -> None:
    """Sign dataset.json. A person does this, not the AI that uses the data.

    The key pair comes from `clew keygen`.

    \b
    Example:
      scitex-dataset definition sign ./data --key ~/keys/me.key
    """
    if dry_run:
        found = _run(check_dataset_definition, folder)
        click.echo("files fit the definition" if found.files_ok else "files differ")
        raise SystemExit(0 if found.files_ok else 1)
    click.echo(f"signed {_run(sign_dataset_definition, folder, key)}")


@definition.command("check", context_settings=CONTEXT_SETTINGS)
@click.argument("folder", type=_FOLDER)
@click.option("--public-key", required=True, type=_KEY, help="From outside FOLDER.")
@click.option("--json", "as_json", is_flag=True, help="Emit structured JSON output.")
def check(folder, public_key, as_json) -> None:
    """Exit 0 only if the signature is valid and every file is the signed one.

    \b
    Example:
      scitex-dataset definition check ./data --public-key ~/keys/me.pub
    """
    found = _run(check_dataset_definition, folder, public_key)
    if as_json:
        click.echo(json.dumps({"ok": found.ok, **asdict(found)}, indent=2))
    else:
        click.echo(f"signature: {found.signature}")
        for word in ("changed", "missing", "added"):
            for path in getattr(found, word):
                click.echo(f"{word}: {path}")
        click.echo("OK" if found.ok else "REFUSED")
    raise SystemExit(0 if found.ok else 1)


@definition.command("lock", context_settings=CONTEXT_SETTINGS)
@click.argument("folder", type=_FOLDER)
@click.option("--dry-run", is_flag=True, help="Say what would change, and stop.")
def lock(folder, dry_run) -> None:
    """Make every file and folder of a defined dataset read-only.

    \b
    Example:
      scitex-dataset definition lock ./data
    """
    if dry_run:
        click.echo(f"would take the write permission below {folder}")
        return
    click.echo(f"read-only: {_run(lock_dataset, folder)} files and folders")
