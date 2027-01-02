---
name: scitex-dataset
description: |
  [WHAT] Discover open scientific datasets and track their source, licence, and cached files.
  [WHEN] Use for public catalog searches, project dataset receipts, and masked AI-for-science inputs.
  [HOW] Search the catalog, inspect the dataset card, then fetch and verify the versioned files.
tags: [scitex-dataset]
allowed-tools: mcp__scitex__dataset_*
primary_interface: python
interfaces:
  python: 3
  cli: 1
  mcp: 2
  skills: 2
  hook: 0
  http: 2
---


# scitex-dataset

Catalog discovery covers OpenNeuro, DANDI, PhysioNet, GIN, Zenodo, Figshare,
OpenML, MoleculeNet, GEO, ChEMBL and ClinicalTrials.gov. HuggingFace Hub
supports on-demand access by repository ID. The `ai-for-science` domain
provides preparation, validation and scoring for CORE-Bench, BixBench and
BioMysteryBench; see [15_ai-for-science.md](15_ai-for-science.md).
`fetch_file` / `fetch_reference("mnist", dest)` download a known file,
verify its sha256, cache it and return a provenance record (url, sha256,
size, path, retrieved_at, cached, license, citation); see
[03_python-api.md](03_python-api.md).

## Installation & import (two equivalent paths)

The same module is reachable via two install paths. Both forms work at
runtime; which one a user has depends on their install choice.

```python
# Standalone — pip install scitex-dataset
import scitex_dataset
scitex_dataset.fetch_all_datasets(max_datasets=5)

# Umbrella — pip install scitex
import scitex.dataset
scitex.dataset.fetch_all_datasets(max_datasets=5)
```

`pip install scitex-dataset` alone does NOT expose the `scitex` namespace;
`import scitex.dataset` raises `ModuleNotFoundError`. To use the
`scitex.dataset` form, also `pip install scitex`.

See [03_python-api.md](03_python-api.md) for the package's Python interfaces.

## Sub-skills

### Mandatory
- [01_installation.md](01_installation.md) — pip install + extras + verify
- [02_quick-start.md](02_quick-start.md) — search / fetch / sort
- [03_python-api.md](03_python-api.md) — Public callables + domain submodules
- [04_cli-reference.md](04_cli-reference.md) — `scitex-dataset` console entry

### Workflows
- [17_portable-file-manifests.md](17_portable-file-manifests.md) — export and replay pinned files under another data root
- [18_project-datasets.md](18_project-datasets.md) — find open datasets, use them in a project (sources.json, shared cache), the Dataset app, the /api/v1/dataset REST + MCP operations, provenance-readers 1.1
- [19_signed-definitions.md](19_signed-definitions.md) — `dataset.json`: what a dataset is and the SHA256 of every file, signed by a person, checked before use
- [15_ai-for-science.md](15_ai-for-science.md) — preparation, public validation,
  reference identity and scoring boundaries for agentic benchmarks
- [16_eligibility-screening.md](16_eligibility-screening.md) — declarative
  eligibility criteria → ordered, audited unit selection (`screen`)
- [10_cli-reference.md](10_cli-reference.md) — historical CLI notes
- [11_mcp-tools.md](11_mcp-tools.md) — MCP tools for AI agents
- [13_quick-start.md](13_quick-start.md) — historical quick-start
- [14_data-sources.md](14_data-sources.md) — OpenNeuro, DANDI, PhysioNet details

## CLI

```bash
scitex-dataset --help
scitex-dataset neuroscience openneuro fetch -n 50
scitex-dataset general zenodo fetch -q "EEG epilepsy" -n 20
scitex-dataset general reference fetch mnist --dest ./data
```

Commands follow `<domain> <source> <action>`. OpenNeuro's `fetch` enumerates
catalog records; it does not take a dataset ID as a positional argument.
`fetch_all_datasets` is a Python callable, not a CLI command. See the
[CLI reference](04_cli-reference.md) for command-specific flags.

## MCP Tools

Use these names with the standalone server. Run
`scitex-dataset mcp list-tools -v` for all tools and parameters.

| Tool | Description |
|------|-------------|
| `list_sources` | List supported repositories |
| `openneuro_fetch` | Fetch OpenNeuro metadata |
| `filter_results` | Filter and rank records in memory |
| `huggingface_search` | Search HuggingFace Hub |
| `fetch_reference` | Fetch a reference file and verify its checksum |
| `db_search` | Search the dataset index |
| `db_show_stats` | Show index statistics |
| `skills_get` | Read a bundled guide |

See the [full tool list](11_mcp-tools.md) for project and benchmark operations.

## Environment

- [12_env-vars.md](12_env-vars.md) — SCITEX_* env vars read by scitex-dataset at runtime
