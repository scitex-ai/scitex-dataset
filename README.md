# SciTeX Dataset (<code>scitex-dataset</code>)

<p align="center">
  <a href="https://scitex.ai">
    <img src="https://raw.githubusercontent.com/scitex-ai/scitex-dataset/v0.19.0/docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="80">
  </a>
</p>

<p align="center"><b>Unified access to neuroscience and scientific datasets</b></p>

<p align="center">
  Version 0.19.0 · <a href="https://scitex-dataset.readthedocs.io/">Full Documentation</a> · <code>python -m pip install scitex-dataset</code>
</p>

<!-- scitex-badges:start -->
<p align="center">
  <a href="https://pypi.org/project/scitex-dataset/"><img src="https://img.shields.io/pypi/v/scitex-dataset?label=pypi" alt="pypi"></a>
  <a href="https://pypi.org/project/scitex-dataset/"><img src="https://img.shields.io/pypi/pyversions/scitex-dataset?label=python" alt="python"></a>
  <a href="https://scitex-dataset.readthedocs.io/en/latest/"><img src="https://img.shields.io/readthedocs/scitex-dataset?label=docs" alt="docs"></a>
</p>
<p align="center">
  <a href="https://github.com/scitex-ai/scitex-dataset/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/scitex-ai/scitex-dataset/ci.yml?branch=develop&amp;label=tests" alt="tests"></a>
  <a href="https://codecov.io/gh/scitex-ai/scitex-dataset"><img src="https://img.shields.io/codecov/c/github/scitex-ai/scitex-dataset/develop?label=cov" alt="cov"></a>
</p>
<!-- scitex-badges:end -->

---

## Problem and Solution

| # | Problem | Solution |
|---|---------|----------|
| 1 | Find studies across repositories | Filter records in memory or search a shared PostgreSQL index. |
| 2 | Get the files for a study | OpenNeuro search returns metadata. For files, use the repository link. GIN, Hugging Face and registered reference files have download tools. |

## Supported repositories

| Domain | Repository | Description | Data Types |
|--------|------------|-------------|------------|
| neuroscience | **OpenNeuro** | Open BIDS neuroimaging platform | MRI, EEG, MEG, iEEG, PET |
| neuroscience | **DANDI** | BRAIN Initiative archive (NWB) | Electrophysiology, Ophys |
| neuroscience | **PhysioNet** | Physiological signal databases | ECG, EEG, clinical data |
| neuroscience | **GIN** | G-Node Infrastructure (Gogs + git-annex) | iEEG, ephys, behaviour |
| general | **Zenodo** | General scientific data (CERN) | Any research data |
| general | **Figshare** | Research data sharing platform | Any research data |
| general | **OpenML** | Machine-learning datasets | Tabular ML benchmarks |
| general | **HuggingFace Hub** | ML datasets / models (on-demand) | Any |
| general | **Reference files** | Well-known files pinned by sha256 (MNIST, ...) with license + citation | Single files or groups |
| biology | **GEO** | Gene Expression Omnibus (NCBI) | Transcriptomics, microarray |
| pharmacology | **MoleculeNet** | Molecular ML benchmark suite | SMILES, properties |
| pharmacology | **ChEMBL** | Bioactivity database (EBI) | IC50/Ki/EC50 assays |
| medical | **ClinicalTrials.gov** | NIH study registry | Trial metadata |
| benchmarks | **CORE-Bench** | Reproduce published analyses | Code and data |
| benchmarks | **BixBench** | Bioinformatics analysis | Tasks and data |
| benchmarks | **BioMysteryBench** | Biology problems | Preview and restricted full set |

<p align="center"><sub><b>Table 1.</b> Access requirements vary by source. Some collections require approval.</sub></p>

## Quick Start

Filter an invented dataset catalogue by modality and number of subjects. The example does not fetch dataset files.

```bash
python -m pip install scitex-dataset
```

Copy this into `example.py` and run `python example.py`.

```python
from scitex_dataset import filter_results

catalogue = [
    {"name": "Practice EEG", "primary_modality": "eeg", "n_subjects": 4},
    {"name": "Practice MRI", "primary_modality": "mri", "n_subjects": 8},
]
matches = filter_results(catalogue, modality="eeg", min_subjects=2)
print(matches[0]["name"])
```

It prints:

```text
Practice EEG
```

Run `python examples/quickstart.py` from a checkout for a second offline example.
The filtered result contains only `ds-001`. The numbered examples have extra requirements.

| Example | Requires | What it does |
|---|---|---|
| 01 and 02 | `scitex` and internet access | Save OpenNeuro metadata in the session output directory. |
| 03 | `scitex-dataset[huggingface]` and internet access | Replace `examples/03_cli_usage_out/datasets.json` with OpenNeuro records and search the Hub. |
| 04 | `scitex-dataset[mcp]` | Run two tools offline. |

## Demo

```mermaid
flowchart LR
    A["OpenNeuro metadata"] --> B["format_dataset()"]
    B --> C["filter_results()"]
    C --> D["Matching records in memory"]
    E["Configured catalog sources"] --> F["db_build()"]
    F --> G["Shared PostgreSQL index"]
    G --> H["db_search()"]
```

<p align="center"><sub><b>Figure 1.</b> Filter records in memory or search a shared index.</sub></p>

## Installation

The Quick Start needs only `scitex-dataset` on Python 3.10 or later.
For all extras, including development and documentation tools, run

```bash
uv pip install "scitex-dataset[all]"
```

For MCP alone, use `python -m pip install "scitex-dataset[mcp]"`.

<details>
<summary><strong>Per-feature extras</strong></summary>

<br>

| Extra | Provides |
|-------|----------|
| `mcp` | MCP server (`scitex-dataset mcp ...`, 20+ FastMCP tools) |
| `huggingface` | HuggingFace Hub fetch/search/download (`huggingface-hub`) |
| `server` | Run the Dataset app in a SciTeX host |
| `dev` | Run tests and development tools |
| `docs` | Build the documentation |
| `all` | All five extras above. Examples 01 and 02 still need the separate `scitex` package. |

</details>

<details>
<summary><strong>Targeting a specific Python (agent containers, system venvs, Spartan modules)</strong></summary>

<br>

When the host has multiple Python interpreters — e.g. a pre-built
agent venv at `/opt/venv-agent`, a Spartan `module load Python/3.11.3`,
or an existing `~/.venv` you want to leave alone — point `uv` at the
exact interpreter you want with `--python`:

```bash
# install into a specific venv WITHOUT touching project-local .venv
uv pip install --python /opt/venv-agent/bin/python "scitex-dataset[all]"

# one-shot CLI run under that interpreter
uv run --python /opt/venv-agent/bin/python scitex-dataset list-python-apis

# install the CLI as a tool, pinned to the same interpreter
uv tool install --python /opt/venv-agent/bin/python "scitex-dataset[mcp]"

# in a downstream script that bootstraps scitex-dataset, honour
# SCITEX_PYTHON if the caller sets it:
SCITEX_PYTHON="${SCITEX_PYTHON:-/opt/venv-agent/bin/python}"
uv pip install --python "$SCITEX_PYTHON" "scitex-dataset[all]"
```

The Makefile honours `PYTHON=`:

```bash
PYTHON=/opt/venv-agent/bin/python make install
```

See issue [#38](https://github.com/scitex-ai/scitex-dataset/issues/38).

</details>

## Architecture

```mermaid
flowchart LR
    U["user code / agent"] --> P["Python API<br/>_api.py"]
    U --> C["CLI<br/>scitex-dataset"]
    C --> D["dispatch<br/>_sources.py"]
    P --> D
    M["MCP server<br/>_mcp/"] --> D
    D --> N["domain fetchers<br/>neuroscience · biology · medical · pharmacology · general"]
    N --> F["filter_results()"]
    F --> S["shared SciTeX store<br/>database.py"]
    S --> O["DataFrame · JSON · download"]
```

<p align="center"><sub><b>Figure 2.</b> Module data flow — every interface funnels through the source registry into domain fetchers and the shared store.</sub></p>

Sub-packages group fetchers by scientific domain; each leaf module
exposes a `<source>_fetch(query, ...)` entry point registered in
`_sources.py` and re-exported from `__init__.py`.

## Four Interfaces (Python · CLI · MCP · Skills)

<details open>
<summary><strong>Python API ⭐⭐⭐ (primary)</strong></summary>

<br>

```python
from scitex_dataset import (
    format_dataset,
    openneuro_fetch, huggingface_search,
    filter_results, list_sources,
    db_build, db_search,
)

# 1) Format raw OpenNeuro records. The openneuro_fetch MCP tool formats them for you.
records = [format_dataset(r) for r in openneuro_fetch(max_datasets=100)]

# 2) Filter + rank in memory.
top = filter_results(
    records, modality="mri", min_subjects=20,
    sort_by="downloads", limit=10,
)

# 3) Search HuggingFace Hub directly (on-demand, no catalog).
hf_hits = huggingface_search("biology", limit=20)

# 4) Preview the shared index destination without connecting.
from scitex_dataset.database import store_description
print(store_description())
# db_build()  # Optional. Refreshes the shared index without prompting.
# Searching can create missing tables on first connection.
db_search("Alzheimer EEG")

# 5) Inspect the supported sources.
list_sources()["count"]

# 6) Fetch a known file with provenance: sha256-verified, cached, and
#    returned as a record (url, sha256, size_bytes, path, retrieved_at,
#    cached, license, citation). A checksum mismatch raises FetchError.
from scitex_dataset import fetch_file, fetch_reference
rec = fetch_reference("mnist", "./data")      # Keras mnist.npz
print("Verified cached copy" if rec.cached else "Downloaded", rec.retrieved_at)
rec.to_dict()
fetch_file(rec.url, rec.sha256, "./data")             # any file you can pin
```

Keep the first download record. On a cache hit, `retrieved_at` is the time
of the latest verification.

> **[Full API reference](https://scitex-dataset.readthedocs.io/en/latest/api/scitex_dataset.html)**

</details>

<details>
<summary><strong>CLI Commands ⭐⭐</strong></summary>

<br>

```bash
scitex-dataset --help-recursive             # Show all commands

# Grammar: scitex-dataset <domain> <dataset> <action>
# Preview one catalog record offline. This does not download the study files.
scitex-dataset pharmacology moleculenet fetch -n 1 -v

# Online previews. A source may send more than one record over the network.
scitex-dataset neuroscience openneuro fetch -n 1 -v
scitex-dataset neuroscience dandi fetch -n 1 -v
scitex-dataset general zenodo fetch -q "neuroscience" -n 1 -v
scitex-dataset neuroscience physionet fetch --help  # A live request reads the full list.

# To save JSON, choose a new filename. A successful fetch replaces an existing file.
# If no records come back, the old file stays unchanged.
# scitex-dataset neuroscience openneuro fetch -n 1 -o datasets.json

# HuggingFace (general/huggingface noun-group has 4 verbs)
# Check size and access before downloading a whole repository.
scitex-dataset general huggingface fetch --help
scitex-dataset general huggingface search "biology" -n 1 --json

# Reference files (sha256-verified, cached, provenance printed)
scitex-dataset general reference list
scitex-dataset general reference fetch mnist --dest ./data --json

# Shared index (requires a configured PostgreSQL store)
scitex-dataset db build --dry-run  # Preview without connecting
# scitex-dataset db build          # Optional. Writes without prompting
# Search and statistics can create missing tables on first connection.
scitex-dataset db search "epilepsy EEG"     # full-text search
scitex-dataset db show-stats                # show statistics

# Introspection
scitex-dataset list-python-apis -v          # list Python API tree
scitex-dataset mcp list-tools -v            # list MCP tools
```

> **[Full CLI reference](https://scitex-dataset.readthedocs.io/en/latest/cli_reference.html#scitex-dataset)**

</details>

<details>
<summary><strong>MCP Server ⭐⭐</strong></summary>

<br>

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

<sub><b>Table 2.</b> Selected standalone MCP tools.</sub>

```bash
scitex-dataset mcp start
```

> **[MCP server commands](https://scitex-dataset.readthedocs.io/en/latest/cli_reference.html#scitex-dataset-mcp)**

</details>

<details>
<summary><strong>Skills ⭐</strong></summary>

<br>

Read the bundled guides offline. Use the full page ID, including its number.

```bash
scitex-dataset skills list              # List available skill pages
scitex-dataset skills get SKILL         # Show main skill page
scitex-dataset skills get 04_cli-reference
scitex-dev skills export --package scitex-dataset  # Export to Claude Code
```

| Page ID | Content |
|-------|---------|
| `01_installation` | Install the package, choose extras and verify the installation |
| `02_quick-start` | Search, fetch and sort datasets |
| `03_python-api` | Python functions, domain modules and examples |
| `04_cli-reference` | Commands, options and configuration precedence |
| `11_mcp-tools` | MCP tool names and descriptions |
| `12_env-vars` | Environment variables |
| `14_data-sources` | Repositories and examples by domain |

</details>

## Part of SciTeX

`scitex-dataset` is part of [**SciTeX**](https://scitex.ai). Install via
the umbrella with `pip install scitex[dataset]` to use as
`scitex.dataset` (Python) or `scitex dataset ...` (CLI).

```python
import scitex
from scitex_dataset import fetch_all_datasets, format_dataset

@scitex.session
def main(logger=scitex.session.INJECTED):
    datasets = fetch_all_datasets(max_datasets=100, logger=logger)
    formatted = [format_dataset(ds) for ds in datasets]
    scitex.io.save(formatted, "openneuro_datasets.json")
    return 0

if __name__ == "__main__":
    main()
```

The SciTeX ecosystem follows the Four Freedoms for Scientific Research, inspired by [the Free Software Definition](https://www.gnu.org/philosophy/free-sw.en.html):

>Four Freedoms for Scientific Research
>
>0. The freedom to **run** your research anywhere -- your machine, your terms.
>1. The freedom to **study** how every step works -- from raw data to final manuscript.
>2. The freedom to **redistribute** your workflows, not just your papers.
>3. The freedom to **modify** any module and share improvements with the community.
>
>AGPL-3.0 -- because we believe research infrastructure deserves the same freedoms as the software it runs on.

---

<p align="center">
  <a href="https://scitex.ai" target="_blank"><img src="https://raw.githubusercontent.com/scitex-ai/scitex-dataset/v0.19.0/docs/scitex-icon-navy-inverted.png" alt="SciTeX" width="40"/></a>
</p>

<!-- EOF -->
