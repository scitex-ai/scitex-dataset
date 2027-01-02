---
description: |
  [TOPIC] Env Vars
  [DETAILS] Environment variables for dataset storage, configuration,
  shell completion and Hugging Face downloads.
tags: [scitex-dataset-env-vars, scitex-dataset]
---

# scitex-dataset — Environment Variables

| Variable | Purpose | Default | Type | Read at |
|---|---|---|---|---|
| `SCITEX_DIR` | Relocates the user-scope state root for every scitex-* package. ``$SCITEX_DIR/dataset/config.yaml`` is the user-scope config and ``$SCITEX_DIR/dataset/runtime/`` holds snapshots, caches and logs when no project-scope override is in scope. It does NOT decide where the dataset index lives — see ``SCITEX_STORE_DSN``. | `~/.scitex` | path | ``_config.py`` |
| `SCITEX_STORE_DSN` | Which store holds the dataset index. An explicit value wins outright over the per-host PostgreSQL default and must start ``postgres://`` or ``postgresql://``; anything else is refused rather than downgraded, because a store that silently became private would accept every write and reach nobody. Read by ``scitex_dev.store.host_store`` — the single resolver — never by this package. | this host's PostgreSQL | DSN | ``scitex_dev.store._host``, via ``database.get_store`` |
| `SCITEX_DATASET_CONFIG` | Config path override read by the Python resolver; an explicit `cli_path` argument takes precedence. Catalog CLI commands do not load this config. | unset | path | ``_config.py:find_config_path`` |
| `SCITEX_DATASET_ROOT` | Parent directory of `ai-for-science/`. An explicit root takes priority. | Project or user dataset directory | path | `ai_for_science/_base.py:_dataset_root` |
| `SCITEX_DATASET_CACHE` | Shared dataset cache. | `$SCITEX_DIR/dataset/cache` | path | `cache/__init__.py:cache_root` |
| `_SCITEX_DATASET_COMPLETE` | Click uses this variable to request shell completion. | unset | string | `_cli/_completion.py` |
| `HF_TOKEN` | HuggingFace Hub token (direct value). Highest priority for gated repos. | unset | string | ``general/huggingface.py:_resolve_token`` |
| `HF_TOKEN_PATH` | Path to a file containing the HuggingFace token. Read when ``HF_TOKEN`` is unset. Falls back to ``~/.bash.d/secrets/access_tokens/huggingface.txt`` if neither is set. | unset | path | ``general/huggingface.py:_resolve_token`` |
| `HF_HOME` | Hugging Face home directory. `--hf-home` temporarily sets this variable during a fetch. Use `--local-dir` to choose the snapshot cache. | unset (HF default) | path | `general/huggingface.py:fetch_dataset` |

## Configuration precedence

The Python helper `_config.find_config_path(cli_path=...)` checks (highest first):

1. An explicit `cli_path` Python argument
2. ``$SCITEX_DATASET_CONFIG`` env var (this file)
3. ``<project>/.scitex/dataset/config.yaml`` (project scope)
4. ``$SCITEX_DIR/dataset/config.yaml`` — default ``~/.scitex/dataset/config.yaml`` (user scope)

The root CLI does not register `--config`, and catalog
commands do not call `load_config`. This is an unresolved integration gap.
See [the CLI reference](04_cli-reference.md#configuration-precedence) for
current behavior and use command-specific flags.

Project scope wins over user scope. ``SCITEX_DIR`` relocates the user
scope atomically without touching the project scope. See
``general/01_ecosystem_06_local-state-directories``.

## Choose where a dataset is stored

Preview the CORE-Bench directory without creating it or downloading data.
An explicit `dataset_root` overrides `SCITEX_DATASET_ROOT`.

```python
from pathlib import Path
from scitex_dataset.ai_for_science import resolve_paths

root = Path.cwd() / "example-datasets"
print(resolve_paths("corebench", dataset_root=root).root)
```

The path ends in `example-datasets/ai-for-science/corebench`.

### Download a Hugging Face snapshot

Run this example from a writable project directory with enough free space.
Replace `owner/dataset` with the repository ID. The command passes
`--local-dir` to the Hub as `cache_dir` and prints the snapshot path.

```bash
scitex-dataset general huggingface fetch "owner/dataset" \
    --local-dir "$PWD/data/hub-cache"
```

## Audit

From the repository root, list candidate names in Python source files.
This command reads source code only and prints no environment values.

```bash
rg --no-filename --only-matching --type py '\b_?(SCITEX|HF)_[A-Z0-9_]+\b' \
    src/scitex_dataset | sort -u
```

Check how each name is used. The list also includes Python constants and
host settings such as Django's `SCITEX_DATASET_CACHE_DIR`. Settings read
by dependencies such as `SCITEX_STORE_DSN` may be absent.
