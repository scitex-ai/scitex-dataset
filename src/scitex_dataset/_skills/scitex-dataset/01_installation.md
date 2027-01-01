---
description: |
  [TOPIC] Installation
  [DETAILS] pip install scitex-dataset. Pulls httpx + click + scitex-dev + scitex-config. Optional [mcp] adds MCP server.
tags: [scitex-dataset-installation]
---

# Installation

## Standard

```bash
pip install scitex-dataset
```

Pulls `httpx>=0.24`, `click>=8.0`, `scitex-dev`, and `scitex-config`.

## Optional extras

| Extra | Purpose |
|---|---|
| `mcp` | MCP server (`scitex-dataset mcp serve`) |
| `huggingface` | Search and download from Hugging Face Hub |
| `server` | Django app for a SciTeX host |
| `dev` | Test + lint tooling |
| `docs` | Sphinx + RTD theme |
| `all` | Everything above |

> Note: the umbrella ``scitex`` package is installed separately via ``pip install scitex`` — it is not a ``scitex-dataset`` extra.

```bash
pip install 'scitex-dataset[mcp]'
```

## Verify

```bash
python -c "import scitex_dataset; print(scitex_dataset.__version__)"
scitex-dataset --version
scitex-dataset --help
```

## Editable install (development)

```bash
git clone https://github.com/scitex-ai/scitex-dataset.git
cd scitex-dataset
pip install -e '.[dev]'
```

## Umbrella alternative

`pip install scitex` exposes the same module as `scitex.dataset`.
