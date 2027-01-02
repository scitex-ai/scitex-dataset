Quickstart
==========

Fetch dataset records, filter them in memory, and search the shared
index or Hugging Face Hub.

Install
-------

.. code-block:: bash

    pip install scitex-dataset
    # Optional extras:
    pip install "scitex-dataset[huggingface]"   # HF Hub access
    pip install "scitex-dataset[mcp]"           # MCP server

Python API
----------

Use a source's ``<src>_fetch`` function to retrieve records and
``filter_results`` to narrow the results. For available MCP tools,
run ``scitex-dataset mcp list-tools -v``.

There are 16 registered sources, 11 indexed by default.

.. code-block:: python

    from scitex_dataset import (
        openneuro_fetch, huggingface_search,
        filter_results, format_dataset, list_sources,
        db_build, db_search,
    )

    # 1) Fetch from a catalog source, in the common shape that the filter reads.
    records = [format_dataset(r) for r in openneuro_fetch(max_datasets=200)]

    # 2) Filter + rank in memory.
    top = filter_results(
        records, modality="mri", min_subjects=20,
        sort_by="downloads", limit=10,
    )

    # 3) Search HuggingFace Hub directly.
    hf_hits = huggingface_search("biology", limit=20)

    # 4) Preview the shared index destination without connecting.
    from scitex_dataset.database import store_description
    print(store_description())
    # db_build()  # Optional. Refreshes the shared index without prompting.
    # Searching can create missing tables on first connection.
    db_search("Alzheimer EEG")

    # 5) Inspect the supported sources.
    list_sources()["count"]

CLI
---

The CLI uses the SciTeX 3-level grammar
``scitex-dataset <domain> <dataset> <action>``:

.. code-block:: bash

    # Catalog fetch
    scitex-dataset neuroscience openneuro fetch -n 50 -o openneuro.json
    scitex-dataset general zenodo fetch -q "neuroscience" -n 20

    # Hugging Face. Check size and access before downloading a whole repository.
    scitex-dataset general huggingface fetch --help
    scitex-dataset general huggingface search "biology" -n 1 --json

    # Shared index
    scitex-dataset db build --dry-run  # Preview without connecting
    # scitex-dataset db build          # Optional. Writes without prompting
    # Search and statistics can create missing tables on first connection.
    scitex-dataset db search "Alzheimer EEG"
    scitex-dataset db show-stats

See :doc:`cli_reference` for the full subtree, or run
``scitex-dataset --help-recursive``.

Configuration
-------------

The Python config resolver supports explicit paths, environment overrides,
project scope and user scope. The CLI's advertised ``--config`` option is
not currently registered, and catalog commands do not load these settings.
Use command-specific flags; see :doc:`cli_reference` for the resolver's
precedence and this unresolved integration gap.

Runtime artifacts (snapshots, caches, logs) live under
``<scope-root>/runtime/``. The dataset index does not — it lives in the
SciTeX store selected for this host. Hosts that use the same store share
one catalogue. Use ``scitex-dataset db build --dry-run`` to check the
destination without opening a connection.

Next steps
----------

- :doc:`cli_reference` — full CLI grammar and per-action flags.
- :doc:`sources` — every supported repository.
- :doc:`api/scitex_dataset` — generated Python API reference.
