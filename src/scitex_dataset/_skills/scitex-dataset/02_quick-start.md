---
description: |
  [TOPIC] Quick start
  [DETAILS] Smallest examples — fetch from OpenNeuro and filter; search the index by words.
tags: [scitex-dataset-quick-start]
---

# Quick Start

## Fetch, filter and rank

A fetch returns the records of the source. `format_dataset` gives them the common
fields that the filter reads.

```python
from scitex_dataset import filter_results, format_dataset, openneuro_fetch

records = [format_dataset(r) for r in openneuro_fetch(max_datasets=200)]
for ds in filter_results(records, modality="mri", min_subjects=20, limit=5):
    print(ds["id"], ds["name"], ds["n_subjects"])
```

## Search the index by words

```python
from scitex_dataset import db_search

for ds in db_search("EEG epilepsy", limit=5):
    print(ds["id"], ds["name"])
```

`scitex_dataset.database` searches the shared PostgreSQL index.
Preview the destination with `scitex-dataset db build --dry-run` before
connecting. Searching or checking statistics can create missing tables
on the first connection. Use `scitex-dataset db show-stats` to check the record count.
If you need to populate the index, `scitex-dataset db build` writes to that store.

## CLI

```bash
scitex-dataset --help
scitex-dataset neuroscience openneuro fetch -n 10
```

## Domains

- `scitex_dataset.neuroscience` — OpenNeuro, DANDI Archive, PhysioNet, GIN (G-Node Infrastructure)
- `scitex_dataset.biology` — GEO
- `scitex_dataset.medical` — ClinicalTrials.gov
- `scitex_dataset.pharmacology` — ChEMBL, MoleculeNet
- `scitex_dataset.general` — Zenodo, Figshare, OpenML, HuggingFace Hub, Reference files
- `scitex_dataset.ai_for_science` — CORE-Bench, BixBench, BioMysteryBench

## Next

- [03_python-api.md](03_python-api.md) — full surface
- [04_cli-reference.md](04_cli-reference.md) — CLI commands + flags
- [13_quick-start.md](13_quick-start.md), [14_data-sources.md](14_data-sources.md) — historical notes
