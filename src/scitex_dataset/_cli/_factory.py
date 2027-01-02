#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: src/scitex_dataset/_cli/_factory.py

"""Factory that turns a source's ``fetch_all_datasets / format_dataset``
pair into a uniform ``fetch`` click command.

Each catalog source under ``scitex_dataset.<domain>.<src>`` exposes the
two-callable contract; the factory wires the standard flags
(``-n / -o / -v`` and, where supported, ``-q``) once instead of
copy-pasting per source.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import click

from .._http import CatalogFetchError
from .._sources import DOMAIN_OF


def _resolve_module(source: str):
    """Locate the ``scitex_dataset.<domain>.<source>`` module."""
    domain = DOMAIN_OF[source]
    return importlib.import_module(f"..{domain}.{source}", package=__package__)


def make_fetch_command(
    source: str,
    *,
    accepts_query: bool = False,
    accepts_batch_size: bool = False,
    label: str = "datasets",
    description: str = "",
) -> click.Command:
    """Build a ``fetch`` click command for ``source``."""
    module = _resolve_module(source)
    fetch_all_datasets = module.fetch_all_datasets
    format_dataset = module.format_dataset
    domain = DOMAIN_OF[source]

    @click.command("fetch")
    @click.option(
        "-n",
        "--max-datasets",
        default=0,
        help="Maximum records returned. Default 0 requests all.",
    )
    @click.option(
        "-o",
        "--output",
        type=click.Path(),
        help="Save records as JSON. Replaces an existing file.",
    )
    @click.option("-v", "--verbose", is_flag=True, help="Verbose output.")
    @(
        click.option("-q", "--query", default="", help="Search query.")
        if accepts_query
        else (lambda f: f)
    )
    @(
        click.option("-b", "--batch-size", default=100, help="Datasets per request.")
        if accepts_batch_size
        else (lambda f: f)
    )
    def _cmd(max_datasets: int, output, verbose: bool, **extra) -> None:
        kwargs = {"max_datasets": max_datasets if max_datasets > 0 else None}
        if accepts_query:
            kwargs["query"] = extra.get("query", "")
        if accepts_batch_size:
            kwargs["batch_size"] = extra.get("batch_size", 100)

        if verbose:
            click.echo(f"Fetching {label} from {source}...")

        try:
            datasets = fetch_all_datasets(**kwargs)
            formatted = [format_dataset(ds) for ds in datasets]
        except CatalogFetchError as exc:
            raise click.ClickException(str(exc)) from exc

        if not formatted:
            click.echo(
                f"No catalog records returned by {source}. No output file was written.",
                err=True,
            )
            raise SystemExit(1)

        count = len(formatted)
        summary = (
            f"{count} catalog record" if count == 1 else f"{count} catalog records"
        )
        if output:
            Path(output).write_text(json.dumps(formatted, indent=2))
            click.echo(f"Saved {summary} to {output}")
        else:
            if verbose:
                for ds in formatted[:10]:
                    name = ds.get("name", "")[:60]
                    click.echo(f"  {ds.get('id', '?')}: {name}")
            click.echo(f"Fetched {summary}")
            click.echo("Nothing was saved; -o FILE saves the records.", err=True)

    example = (
        f"\n\n\b\nExample:\n"
        f"  $ scitex-dataset {domain} {source} fetch -n 1\n"
        f"  $ scitex-dataset {domain} {source} fetch -n 10 -o {source}.json"
    )
    base_help = description or f"Fetch {label} from {source}."
    _cmd.help = base_help + example
    return _cmd


__all__ = ["make_fetch_command"]

# EOF
