---
description: |
  [TOPIC] MCP Tools
  [DETAILS] MCP tools for dataset search and fetch.
tags: [scitex-dataset-mcp-tools, scitex-dataset]
---


# MCP Tools

Install `scitex-dataset[mcp]` and set your MCP client to launch
`scitex-dataset mcp start`. Run `scitex-dataset mcp list-tools -v` in a
terminal to see the parameters. A client that combines servers may add a
prefix to the names below.

For an offline first call, choose `list_references` and pass `{}`.
Look for `mnist` and `mnist-idx` in the returned IDs. This reads the bundled
list without downloading files or connecting to a database.

## Discovery and catalog access

The ten tools from `openneuro_fetch` through `clinicaltrials_fetch` return
catalog records. To save files, use `fetch_reference` for a registered ID,
`fetch_file` for a URL with a known SHA-256, or `huggingface_fetch` for a
repository snapshot.

| Tool | Description |
|------|-------------|
| `list_sources` | List the supported sources |
| `filter_results` | Filter / rank fetched datasets in memory |
| `openneuro_fetch` | Fetch from OpenNeuro |
| `dandi_fetch` | Fetch from DANDI |
| `physionet_fetch` | Fetch from PhysioNet |
| `zenodo_fetch` | Fetch from Zenodo |
| `figshare_fetch` | Fetch from Figshare |
| `openml_fetch` | Fetch from OpenML |
| `moleculenet_fetch` | Fetch from MoleculeNet |
| `geo_fetch` | Fetch from GEO |
| `chembl_fetch` | Fetch from ChEMBL |
| `clinicaltrials_fetch` | Fetch from ClinicalTrials.gov |
| `huggingface_fetch` | Snapshot-download an HF repo |
| `huggingface_search` | Search HuggingFace Hub |
| `huggingface_info` | Get HF dataset/model metadata |
| `huggingface_download_file` | Download one file from an HF repo |
| `fetch_file` | Download one file by URL, verify sha256, cache, return provenance record |
| `fetch_reference` | Fetch a registered reference file (e.g. `mnist`) with license + citation |
| `list_references` | List registered reference files |
| `db_build` | Write to the shared PostgreSQL index. To preview the sources first, run `scitex-dataset db build --dry-run` in a terminal. |
| `db_search` | Search the dataset index |
| `db_show_stats` | Dataset-index statistics |
| `skills_list` | List bundled skill pages |
| `skills_get` | Read a bundled skill page by name |

## Benchmark preparation

| Tool | Description |
|------|-------------|
| `corebench_standardize` | Prepare CORE-Bench files |
| `bixbench_standardize` | Prepare BixBench files |
| `biomysterybench_standardize` | Prepare BioMysteryBench files |

Keep evaluation files outside the solver's accessible directories.

## Dataset and project operations

| Tool | Description |
|------|-------------|
| `dataset_datasets_list` | Search the dataset catalog |
| `dataset_datasets_get` | Read one dataset record |
| `dataset_curated_datasets_list` | List curated datasets |
| `dataset_curated_datasets_get` | Read one curated dataset |
| `dataset_cache_entries_get` | Inspect a cache entry |
| `dataset_jobs_get` | Check a project job |
| `dataset_project_datasets_list` | List datasets in a project |
| `dataset_project_datasets_create` | Add a dataset to a project |
| `dataset_project_datasets_fetch` | Request a project dataset download |
