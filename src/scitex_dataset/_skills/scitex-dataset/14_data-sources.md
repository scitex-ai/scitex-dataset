---
description: |
  [TOPIC] Data Sources
  [DETAILS] All supported repositories + the shared dataset index.
tags: [scitex-dataset-data-sources, scitex-dataset]
---


# Data Sources

The shared search index covers **11 catalog sources** by default.
Use **HuggingFace Hub** on demand to fetch a repository by ID.

Every catalog source exposes the same two callables —
``fetch_all_datasets()`` and ``format_dataset(ds)`` — so they plug
uniformly into ``database.build()`` and ``search.search_datasets()``.

## Catalog sources

Try MoleculeNet first for a local example. Other catalog requests use the
network. `max_datasets` limits the records returned. A provider may send a
larger page or require several requests for one record.

### OpenNeuro — BIDS neuroimaging
```python
from scitex_dataset.neuroscience.openneuro import fetch_all_datasets, format_dataset
datasets = [format_dataset(d) for d in fetch_all_datasets(batch_size=1, max_datasets=1)]
```

### DANDI Archive — NWB neurophysiology
```python
from scitex_dataset.neuroscience import dandi
datasets = [dandi.format_dataset(d) for d in dandi.fetch_all_datasets(max_datasets=1)]
```

### PhysioNet — EEG / ECG / clinical waveforms
```python
from scitex_dataset.neuroscience import physionet
help(physionet.fetch_all_datasets)
```

PhysioNet reads the full project listing even for one result. The example
above shows the function help without requesting that listing.

### GIN — G-Node research repositories
```python
from scitex_dataset.neuroscience import gin
datasets = gin.fetch_all_datasets(max_datasets=1)
```

```bash
scitex-dataset neuroscience gin fetch -n 1
```

### Zenodo — general scientific data (CERN)
```python
from scitex_dataset.general import zenodo
datasets = zenodo.fetch_all_datasets(query="neural network", max_datasets=1, page_size=1)
```

### Figshare — general research data
```python
from scitex_dataset.general import figshare
datasets = figshare.fetch_all_datasets(query="biology", max_datasets=1, page_size=1)
```

Figshare refused this client with HTTP 403 on 2026-12-25; the call then raises
`CatalogFetchError`.

### OpenML — ML datasets / benchmarks
```python
from scitex_dataset.general import openml
datasets = openml.fetch_all_datasets(max_datasets=1)
```

### MoleculeNet — molecular ML benchmarks
```python
from scitex_dataset.pharmacology import moleculenet
datasets = moleculenet.fetch_all_datasets(max_datasets=1)
print(len(datasets))
```

### GEO — Gene Expression Omnibus (NCBI)
```python
from scitex_dataset.biology import geo
datasets = geo.fetch_all_datasets(max_datasets=1)
```

### ChEMBL — bioactivity (EBI)
```python
from scitex_dataset.pharmacology import chembl
datasets = chembl.fetch_all_datasets(max_datasets=1)
```

### ClinicalTrials.gov — interventional / observational studies
```python
from scitex_dataset.medical import clinicaltrials
datasets = clinicaltrials.fetch_all_datasets(max_datasets=1)
```

## On-demand source

### HuggingFace Hub — datasets and models

HF has no bounded catalog (millions of datasets), so it isn't indexed
by ``database.build()`` by default. Three workflows:

```python
from scitex_dataset.general import huggingface as hf

# 1) Search the live catalog by keyword
results = hf.search_hub("biology", limit=1)

# 2) Inspect a specific repo before downloading
info = hf.dataset_info("Anthropic/BioMysteryBench-full")

# 3) Inspect download options without fetching a full snapshot
help(hf.fetch_dataset)
```

To include up to 1,000 Hub records, check the destination first. Uncomment
the last line only if you want to update that shared index.

```python
from scitex_dataset import database
print(database.store_description())
# database.build(sources=["huggingface"])
```

CLI mirror: ``scitex-dataset general huggingface (fetch | search | info | download-file)``.

## The Dataset Index

Preview the destination without connecting. The optional refresh writes
without prompting. Search and statistics can create missing tables on
the first connection.

```python
from scitex_dataset import database as db
print(db.store_description())
# db.build()  # Refresh the default catalog sources
# results = db.search("EEG")
# stats = db.get_stats()
```
