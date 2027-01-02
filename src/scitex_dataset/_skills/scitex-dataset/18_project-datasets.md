---
description: "[TOPIC] Find open datasets and use them in a project; the Hub Dataset app and the dataset REST/MCP API. [DETAILS] Search public datasets across every repository, pin a dataset (version, DOI, licence, checksums) in .scitex/dataset/sources.json, fetch through the shared cache, list a project's public datasets with the scripts that read them, curated AI-for-science datasets, and the /api/v1/dataset operations."
tags: [scitex-dataset-project-datasets]
---
# Open datasets in a project, the Dataset app and the dataset API

In Python, `project` is a local folder. For REST and MCP use `owner/slug`.
REST paths start with `/api/v1/dataset/`. Each name in braces is also the
MCP argument name. For example, to check the MNIST cache, call
`dataset_cache_entries_get` with `{"cache_entry_id": "reference:mnist-idx"}`.
A `not-cached` result means the cache has no copy. This check does not download MNIST.

| Python (`sd.`) | REST | MCP tool |
|---|---|---|
| `datasets_list(q, repository=, domain=, modality=, license=, min_size_bytes=, max_size_bytes=)` | `GET datasets` | `dataset_datasets_list` |
| `datasets_get(dataset)` | `GET datasets/{dataset_id}` | `dataset_datasets_get` |
| `cache_entries_get(dataset)` | `GET cache-entries/{cache_entry_id}` | `dataset_cache_entries_get` |
| `project_datasets_list(project)` | `GET project-datasets?project=owner/slug` | `dataset_project_datasets_list` |
| `project_datasets_create(project, dataset, local_dir=)` | `POST project-datasets` | `dataset_project_datasets_create` |
| `project_datasets_fetch(project, dataset, local_dir=, wait=)` | `POST project-datasets/{project_dataset_id}/fetch` (202 job) | `dataset_project_datasets_fetch` |
| `jobs_get(project, job)` | `GET jobs/{job_id}?project=owner/slug` | `dataset_jobs_get` |
| `curated_datasets_list()` | `GET curated-datasets` | `dataset_curated_datasets_list` |
| `curated_datasets_get(benchmark)` | `GET curated-datasets/{curated_dataset_id}` | `dataset_curated_datasets_get` |

For a fetch, pass the dataset ID as `project_dataset_id` and specify
`project`. Only Python accepts `wait=True`. With REST or MCP, use the
returned job ID as `job_id` and supply the same `project` to check progress.

## Find a dataset without connecting to the index

Search the bundled references and print the matching dataset IDs.

```python
import scitex_dataset as sd

response = sd.datasets_list("mnist", repository="reference")
print([hit["key"] for hit in response["results"]])
```

For a wider search, omit `repository`. If `response["index"]["status"]`
is `"unavailable"`, only matching references can appear in the results.

## Register a dataset, then download it

Run this in a new project directory. Registration writes the project
manifest without downloading the files.

```python
import scitex_dataset as sd

dataset = "reference:mnist-idx"
folder = "data/digits"
entry = sd.project_datasets_create(".", dataset, local_dir=folder)
print(entry["local_dir"])
```

To download the files, continue in the same Python session. Pass the same
`local_dir` under `data/` again. Omitting it on fetch selects the default
folder (`data/mnist-idx`) even if you registered a different folder.

```python
job = sd.project_datasets_fetch(".", dataset, local_dir=folder, wait=True)
if job["state"] != "done":
    raise RuntimeError(job["message"])
print(job["local_dir"])
```

Both calls print `data/digits`. You can also fetch directly, which registers
the dataset for you. In Python, omit `wait=True` to run in the background
and check progress with `sd.jobs_get(".", job["id"])`.

## Project records and storage

- A dataset id is `<repository>:<accession>` (`openneuro:ds004362`,
  `reference:mnist-idx`); `/` in an accession is written `~` in a URL.
- The project manifest `.scitex/dataset/sources.json` records available version, DOI,
  licence, citation and file checksums; the 0.15 `registry.json` URL
  registrations are migrated into it on the next write.
- Pinned public bytes already under `data/` are DETECTED (sha256 against the
  reference registry), so a project that downloaded MNIST by hand shows it
  as the MNIST dataset. Project outputs (`data/results`, figures) are never
  listed — they belong to the host's file browser.
- Fetching goes through the shared cache (`$SCITEX_DATASET_CACHE`, default
  `~/.scitex/dataset/cache`): downloaded once, hard-linked on the same filesystem. Treat these inputs as read-only.
  Copy them before editing to keep changes out of other projects.
  LRU eviction to `cache.max_bytes` of the dataset config.
- On a host, a fetch is admitted by the host's storage gate
  (`scitex_sdk.host.require_storage_write`: quota and spend controls); with no
  gate the host refuses to write (503), it never assumes.
- REST/MCP are declared once in `scitex_dataset._rest` (scitex-sdk
  `ApiOperation`s, entry point `scitex.apis: dataset`); a host mounts them with
  `scitex_sdk.app.api_serve.api_urlpatterns()` and no dataset code. Scopes are
  derived: `dataset:<resource>:<read|write>`.

Search coverage exceeds download coverage. A catalog record can lack a version,
licence or upstream digest. For pinned files the downloader checks the expected
SHA-256. For repository downloads that supply no digest it computes SHA-256 after
retrieval. To claim replay of a specific upstream revision, verify that the
adapter selected that revision and that the recorded bytes match.

## Which scripts read a dataset — provenance-readers 1.1.0

Providers (e.g. scitex-clew) register in the `scitex.dataset.provenance`
entry-point group. 1.1.0 adds `store=` — the host's routing to the project's
own record store (`scitex_sdk.host.StoreAccess` fields) — so a Hub project's
reads are found in its tenant store; and the result's `sources` names the
public dataset (key, version, DOI, sha256) of each path, so a claim traced
through a script ends at an exact public dataset version.

## Curated AI-for-science datasets

`curated_datasets_get(benchmark)` shows the source snapshot and version, the
derivation chain (raw -> standardize -> for_solver / eval) from
`MANIFEST.yaml`, the masking policies, and COUNTS of held-out content.
Held-out file names are for operators only (`operator=True`); content is
never returned by any surface.
