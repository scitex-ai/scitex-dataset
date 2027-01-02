.. scitex-dataset documentation master file

scitex-dataset - Multi-domain Scientific Dataset Fetcher
=========================================================

**scitex-dataset** provides Python and command-line access to **11 catalog sources**
plus Hugging Face Hub, three science benchmarks and a reference file
registry. See :doc:`sources` for examples.

.. toctree::
   :maxdepth: 2
   :caption: Getting Started

   installation
   quickstart

.. toctree::
   :maxdepth: 2
   :caption: User Guide

   cli_reference
   sources

.. toctree::
   :maxdepth: 2
   :caption: API Reference

   api/scitex_dataset

Key Features
------------

- **Unified Interface**: Search catalog records and fetch files from HuggingFace Hub
- **Multi-domain**: Neuroscience, biology, pharmacology, medical, and general science
- **Full-text Dataset Index**: Build a searchable catalogue in the shared SciTeX store via ``db_build()``
- **CLI & Python API**: Use from command line or import as a library
- **MCP Integration**: AI agents can discover and fetch datasets via MCP server

Supported Sources
-----------------

*Neuroscience*

- **OpenNeuro**: BIDS-formatted neuroimaging (MRI, EEG, MEG, iEEG, PET)
- **DANDI Archive**: NWB-formatted neurophysiology data
- **PhysioNet**: Physiological signal databases (ECG, EEG, waveforms)
- **GIN**: G-Node repositories for neuroscience data

*General Science*

- **Zenodo**: General scientific data repository (CERN)
- **Figshare**: Research data sharing platform
- **OpenML**: Machine learning datasets and benchmarks
- **HuggingFace Hub**: ML datasets and models (on-demand)

*Biology*

- **GEO**: Gene Expression Omnibus (NCBI) — transcriptomics, microarray

*Pharmacology*

- **MoleculeNet**: Molecular ML benchmark suite
- **ChEMBL**: Bioactivity database (EBI) — IC50/Ki/EC50 assays

*Medical*

- **ClinicalTrials.gov**: NIH clinical study registry

*Science benchmarks and reference files*

- **CORE-Bench** checks whether published computational results can be reproduced.
- **BixBench** provides bioinformatics analysis tasks.
- **BioMysteryBench** asks research questions about biological data.
- **Reference files** include MNIST with a checksum, license and citation.

Quick Example
-------------

Python API:

.. code-block:: python

    from scitex_dataset import (
        db_build, db_search, filter_results, format_dataset, openneuro_fetch,
    )

    # Fetch from OpenNeuro, in the common shape that the filter reads
    records = [format_dataset(r) for r in openneuro_fetch(max_datasets=100)]

    # Filter + rank in memory
    top = filter_results(records, modality="mri", min_subjects=20, sort_by="downloads", limit=10)

    # Preview the shared index destination without connecting.
    from scitex_dataset.database import store_description
    print(store_description())
    # db_build()  # Optional. Refreshes the shared index without prompting.
    # Uncomment to search. The first connection can create missing tables.
    # print(db_search("Alzheimer EEG"))

CLI:

.. code-block:: bash

    # Fetch datasets
    scitex-dataset neuroscience openneuro fetch -n 50

    # Search for datasets
    scitex-dataset general huggingface search "biology" -n 20

    # Preview the shared dataset index
    scitex-dataset db build --dry-run  # Preview without connecting
    # scitex-dataset db build          # Optional. Writes without prompting
    # Uncomment to search. The first connection can create missing tables.
    # scitex-dataset db search "Alzheimer EEG"

    # List available sources
    scitex-dataset

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
