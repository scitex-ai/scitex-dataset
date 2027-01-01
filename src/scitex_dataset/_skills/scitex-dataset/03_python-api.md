---
description: |
  [TOPIC] Python API
  [DETAILS] Top-level exports (search/sort/fetch + per-source aliases),
  the domain submodules, and the database / filter / list_sources
  helpers that mirror the MCP tool surface.
tags: [scitex-dataset-python-api]
---

# Python API

```python
import scitex_dataset
```

## Top-level exports (`__all__`)

### Convenience (OpenNeuro defaults)

| Symbol | Purpose |
|---|---|
| `fetch_datasets(first=10)` | Fetch from OpenNeuro |
| `fetch_all_datasets()` | Iterate full OpenNeuro catalog |
| `format_dataset(ds)` | Normalize a record |
| `__version__` | Package version |

### Search + filter

| Symbol | Purpose |
|---|---|
| `search_datasets(records, **filters)` | Filter an in-memory list |
| `sort_datasets(records, by=...)` | Sort by `downloads`, `created`, … |
| `filter_results(records, **filters, sort_by=...)` | Search + sort + slice (matches the ``filter_results`` MCP tool) |
| `list_sources()` | Dict of the supported sources (matches ``list_sources``) |

### Per-source `<src>_fetch` aliases

Each catalog source exposes its `fetch_all_datasets` function as
`<src>_fetch`. For GIN, use `gin_fetch` or the command line.
See [MCP tools](11_mcp-tools.md) for the available server commands.

```python
from scitex_dataset import (
    openneuro_fetch, dandi_fetch, physionet_fetch, gin_fetch,
    zenodo_fetch, figshare_fetch, openml_fetch,
    moleculenet_fetch, geo_fetch, chembl_fetch, clinicaltrials_fetch,
)
```

Failure contract (OpenNeuro, PhysioNet, Zenodo, OpenML):

- Requests are paced per source (Zenodo: one per 2 s, under its anonymous
  30/minute limit). A 429 or 5xx answer is retried with bounded exponential
  backoff, honouring `Retry-After` (capped at 120 s).
- When retries run out, or a page fails, `CatalogFetchError` is raised. The
  records read before the failure are on `exc.partial`; a truncated catalog
  is never returned as if it were complete.
- OpenNeuro returns a few broken datasets with a `null` draft (or node) and
  a GraphQL error. The walk keeps going. The result is a `CatalogRecords`
  list with `.complete == False` and the server messages on `.errors`, and
  an `IncompleteCatalogWarning` is emitted. On 2026-12-03 that was 7
  datasets out of 1,969.
- OpenNeuro records carry `modalities`: the lower-cased union of OpenNeuro's
  `modalities`, `primaryModality` and `secondaryModalities`. Filter with
  `"eeg" in record["modalities"]` (also `ieeg`, `meg`, `mri`, `pet`, `nirs`,
  `beh`, `motion`, ...), or use `search_datasets(records, modality="eeg")`.

### HuggingFace family

| Symbol | Purpose |
|---|---|
| `huggingface_fetch(query, ...)` | Search the catalog and return matching records |
| `huggingface_search(query, ...)` | Live HuggingFace Hub search |
| `huggingface_info(repo_id, ...)` | Dataset / model metadata |
| `huggingface_download_file(repo_id, filename, local_dir)` | Return the path to one cached file |
| `download_dataset("hf", repo_id, dest)` | Download a snapshot and return its directory |

Each revision has its own directory in the cache. Replace the example repository and file.

```python
import scitex_dataset as sd
snapshot = sd.download_dataset("hf", "demo/sample", "cache")
print(snapshot / "data.csv")
```

In 0.18.3 the shared function searches the catalog. Download directly instead.

```python
from scitex_dataset.general.huggingface import fetch_dataset
snapshot = fetch_dataset("demo/sample", local_dir="cache")
print(snapshot / "data.csv")
```

The MCP tool named `huggingface_fetch` downloads a snapshot.

### Fetch a known file with provenance (matches `fetch_file` / `fetch_reference` / `list_references`)

| Symbol | Purpose |
|---|---|
| `fetch_file(url, sha256, dest_dir, filename=None, *, timeout=60.0, replace=False, license=None, citation=None)` | Download one file, verify its sha256, keep it in `dest_dir`, return a `FetchRecord` |
| `fetch_reference(name, dest_dir, *, timeout=60.0, replace=False)` | One record for a single file, a list for a group |
| `list_references()` | Entries with `url` and `sha256` or a `files` list |
| `FetchRecord` | Frozen dataclass: `url`, `sha256`, `size_bytes`, `path`, `retrieved_at` (ISO UTC), `cached`, `license`, `citation`; `.to_dict()` |
| `FetchError` | Raised on a sha256 mismatch or truncated body |

Contract — no fallback, no silent skip:

- A file already in `dest_dir` with the expected sha256 is reused
  (`cached=True`). In this case `retrieved_at` records the verification time.
- With `cached=False`, the timestamp records this transfer. A transfer from
  a local mirror cannot establish when the publisher's copy was downloaded.
  Keep the original download record alongside the [file manifest](17_portable-file-manifests.md).
- A file already there with a **different** sha256 raises `FetchError` and is
  left untouched, unless `replace=True`.
- A new download streams to a hidden `.part` file in `dest_dir`; it is renamed
  into place only if the byte count matches `Content-Length` and the sha256
  matches. Otherwise the partial file is deleted and `FetchError` is raised.

```python
from scitex_dataset import fetch_reference

rec = fetch_reference("mnist", "./data")
rec.path        # .../data/mnist.npz (x_train, y_train, x_test, y_test)
rec.sha256      # 731c5ac6...b673d1, verified
rec.to_dict()   # JSON-ready provenance (license, citation, retrieved_at, ...)
```

The registry lives in `scitex_dataset.general.reference.REFERENCES` (one
dict per entry). `download_dataset("reference", "mnist", dest)` routes there
too.

### Database (matches `db_*` MCP tools)

| Symbol | Purpose |
|---|---|
| `db_build(sources=None)` | Build / refresh the full-text dataset index |
| `db_search(query, ...)` | Search the index (words AND; `"phrases"`; `or`; `-not`) |
| `db_show_stats()` | Index statistics — per-source counts, total, store, last build |

The index lives in a shared PostgreSQL store. Check the destination with
`scitex_dataset.database.store_description()` before connecting.
`SCITEX_STORE_DSN` selects the store. Both `db_search()` and `db_show_stats()`
can create missing index tables on the first connection.
If `db_show_stats()["exists"]` is
false, the index has no records. The result still includes `store` and
`message`, but no counts or build time.

Query words are stemmed and English stopwords are dropped, which the
previous tokeniser did neither of: `studies` now finds a dataset that says
`study`, and a query made only of stopwords matches nothing rather than
everything.

## Domain submodules

| Submodule | Sources |
|---|---|
| `scitex_dataset.neuroscience` | OpenNeuro, DANDI Archive, PhysioNet, GIN (G-Node Infrastructure) |
| `scitex_dataset.general` | Zenodo, Figshare, OpenML, HuggingFace Hub, Reference files |
| `scitex_dataset.biology` | GEO |
| `scitex_dataset.pharmacology` | MoleculeNet, ChEMBL |
| `scitex_dataset.medical` | ClinicalTrials.gov |
| `scitex_dataset.ai_for_science` | CORE-Bench, BixBench, BioMysteryBench |

Catalog modules expose `fetch_all_datasets()` and `format_dataset(ds)`.

## Examples

```python
from scitex_dataset import (
    format_dataset,
    openneuro_fetch, huggingface_search, filter_results, list_sources,
    db_show_stats, db_search,
)

# 1) Fetch OpenNeuro metadata.
records = [format_dataset(r) for r in openneuro_fetch(max_datasets=200)]

# 2) Filter + rank in memory.
top = filter_results(records, modality="mri", min_subjects=20, sort_by="downloads", limit=10)

# 3) Search HF Hub directly.
hf_hits = huggingface_search("biology", limit=20)

# 4) Search the configured index without rebuilding it.
if db_show_stats()["exists"]:
    hits = db_search("Alzheimer EEG")
```

## See also

- [14_data-sources.md](14_data-sources.md) — per-source endpoint details
- [11_mcp-tools.md](11_mcp-tools.md) — standalone server tool names
- [04_cli-reference.md](04_cli-reference.md) — CLI grammar

## Portable known-file manifests

`create_file_manifest(records, root)` exports relative destination paths.
Source URLs and extra metadata remain intact. Review them before sharing.
`validate_file_manifest(manifest)` checks the complete schema and destination list.
`replay_file_manifest(manifest, dest_root, offline=False)` verifies/materializes the pins.
See [portable manifests](17_portable-file-manifests.md).
