---
description: |
  [TOPIC] Quick start
  [DETAILS] Filter two local records, inspect one OpenNeuro result and search the shared index.
tags: [scitex-dataset-quick-start]
---

# Quick Start

## Find MRI studies with at least 20 participants

Try these two fictional records offline. Only `demo-b` meets the cutoff.

```python
from scitex_dataset import filter_results

records = [
    {"id": "demo-a", "modalities": ["mri"], "n_subjects": 12},
    {"id": "demo-b", "modalities": ["mri"], "n_subjects": 24},
]
for ds in filter_results(records, modality="mri", min_subjects=20):
    print(ds["id"], ds["n_subjects"])
```

Expected output is `demo-b 24`.

## Inspect one OpenNeuro record online

This requests catalog information in pages of one. It leaves the scans
on OpenNeuro. `format_dataset` converts the result to the fields used above.

```python
from scitex_dataset import format_dataset, openneuro_fetch

for raw in openneuro_fetch(batch_size=1, max_datasets=1):
    ds = format_dataset(raw)
    print(ds["id"], ds["name"], ds["n_subjects"])
```

## Search the shared index by words

`scitex_dataset.database` searches the shared PostgreSQL index.
Preview the destination with `scitex-dataset db build --dry-run` before
connecting. Searching or checking statistics can create missing tables
on the first connection. Use `scitex-dataset db show-stats` to check the record count.
If you need to populate the index, `scitex-dataset db build` writes to that store.

```python
from scitex_dataset import db_search

for ds in db_search("EEG epilepsy", limit=5):
    print(ds["id"], ds["name"])
```

## CLI

```bash
scitex-dataset --help
scitex-dataset pharmacology moleculenet fetch -n 1 -v
```

Look for `delaney: Delaney (ESOL)`. This reads one catalog entry offline.
It leaves the measurements at the source and saves no file.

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
- [13_quick-start.md](13_quick-start.md), [14_data-sources.md](14_data-sources.md) — more examples and sources
