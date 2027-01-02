Quickstart
==========

Find one EEG study in a sample catalog. The first Python and command-line
examples run offline after installation and leave your files unchanged.

Install
-------

.. code-block:: bash

    python -m pip install scitex-dataset

Optional extras are only needed for specific tools. Uncomment the line
for the tool you want.

.. code-block:: bash

    # python -m pip install "scitex-dataset[huggingface]"   # Hub access
    # python -m pip install "scitex-dataset[mcp]"           # MCP server

Python API
----------

Copy this example into a Python session. It filters two invented records
by measurement type and minimum number of participants.

.. code-block:: python

    from scitex_dataset import filter_results

    catalog = [
        {"name": "Practice EEG", "primary_modality": "eeg", "n_subjects": 4},
        {"name": "Practice MRI", "primary_modality": "mri", "n_subjects": 8},
    ]
    matches = filter_results(catalog, modality="eeg", min_subjects=2)
    print(matches[0]["name"])

The result is ``Practice EEG``. To see which sources you can search,
run the following in the same session.

.. code-block:: python

    from scitex_dataset import list_sources

    print(list_sources()["count"])

There are 16 registered sources, 11 indexed by default.

**Online catalogs.** OpenNeuro returns study descriptions. This example
requests one record and prints its name. It leaves the study files on
OpenNeuro. A provider may send a larger page even for a single result.

.. code-block:: python

    from scitex_dataset import openneuro_fetch, format_dataset

    for record in openneuro_fetch(max_datasets=1):
        print(format_dataset(record)["name"])

**Optional Hub search.** With the ``huggingface`` extra installed,
search online for one matching record.

.. code-block:: python

    from scitex_dataset import huggingface_search

    print(huggingface_search("biology", limit=1))

**Shared index.** Preview the destination without connecting. Only enable
the last two lines if you have access to the shared store. A search can
create missing tables on first connection.

.. code-block:: python

    from scitex_dataset.database import store_description

    print(store_description())
    # from scitex_dataset import db_search
    # print(db_search("EEG"))

CLI
---

Try a built-in catalog first. The command shows one entry, Delaney (ESOL),
without downloading the data or writing a file.

.. code-block:: bash

    scitex-dataset pharmacology moleculenet fetch -n 1 -v

**Online catalogs.** Use ``-v`` to preview names. To save records as JSON,
add ``-o FILE`` with a new filename. A successful fetch replaces an existing file.

.. code-block:: bash

    scitex-dataset neuroscience openneuro fetch -n 1 -v
    scitex-dataset general zenodo fetch -q "neuroscience" -n 1 -v

**Optional Hub access.** Check download options before fetching a repository.
The search contacts the Hub.

.. code-block:: bash

    scitex-dataset general huggingface fetch --help
    scitex-dataset general huggingface search "biology" -n 1 --json

**Shared index.** Leave the last three commands commented out for a preview.
A refresh writes without prompting. Search and statistics can create tables.

.. code-block:: bash

    scitex-dataset db build --dry-run
    # scitex-dataset db build
    # scitex-dataset db search "EEG"
    # scitex-dataset db show-stats

With the ``mcp`` extra installed, run ``scitex-dataset mcp list-tools -v``.
See :doc:`cli_reference` for all commands, or run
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
