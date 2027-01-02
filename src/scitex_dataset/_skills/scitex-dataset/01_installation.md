---
description: |
  [TOPIC] Installation
  [DETAILS] Install the base package, check it offline, and choose optional extras.
tags: [scitex-dataset-installation]
---

# Installation

## Standard

```bash
python -m pip install scitex-dataset
```

Run `python -m pip show scitex-dataset`. The `Requires` line lists the direct dependencies of the installed version.

## Optional extras

| Extra | Purpose |
|---|---|
| `mcp` | MCP server (`scitex-dataset mcp start`) |
| `huggingface` | Search and download from Hugging Face Hub |
| `server` | Django app for a SciTeX host |
| `dev` | Test + lint tooling |
| `docs` | Sphinx + RTD theme |
| `all` | Everything above |

> Note: the umbrella ``scitex`` package is installed separately via ``pip install scitex`` — it is not a ``scitex-dataset`` extra.

```bash
python -m pip install 'scitex-dataset[mcp]'
```

## Verify offline

Use the same Python interpreter as for installation.

```bash
python -m scitex_dataset --version
python -m scitex_dataset pharmacology moleculenet fetch -n 1 -v
```

Look for `Delaney (ESOL)` and `Fetched 1 catalog record`. No file is saved.
Use `python -m scitex_dataset --help` if your shell cannot find `scitex-dataset`.

## Editable install (development)

```bash
git clone https://github.com/scitex-ai/scitex-dataset.git
cd scitex-dataset
python -m pip install -e '.[dev]'
```

## Umbrella alternative

`pip install scitex` exposes the same module as `scitex.dataset`.
