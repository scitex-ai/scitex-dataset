Data Sources
============

The shared search index covers **11 catalog sources** by default.
Use **HuggingFace Hub** on demand to fetch a repository by ID.
See :ref:`benchmarks-and-references` for the other four registered sources.

Every catalog source exposes the same two callables —
``fetch_all_datasets()`` and ``format_dataset(ds)`` — so they plug
uniformly into ``scitex_dataset.database.build()`` and
``scitex_dataset.search.search_datasets()``. The package also
re-exports each as ``<src>_fetch`` at the top level.

Catalog sources
---------------

OpenNeuro — BIDS neuroimaging
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`OpenNeuro <https://openneuro.org>`_ — MRI / fMRI / EEG / MEG / iEEG / PET in BIDS.

.. code-block:: bash

    scitex-dataset neuroscience openneuro fetch -n 50

.. code-block:: python

    from scitex_dataset import openneuro_fetch
    records = openneuro_fetch(max_datasets=50)

DANDI Archive — NWB neurophysiology
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`DANDI <https://dandiarchive.org>`_ — electrophysiology + ophys, NWB-format.

.. code-block:: bash

    scitex-dataset neuroscience dandi fetch -v

.. code-block:: python

    from scitex_dataset import dandi_fetch
    records = dandi_fetch(max_datasets=100)

PhysioNet — physiological waveforms
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`PhysioNet <https://physionet.org>`_ — ECG, EEG, EMG, MIMIC, sleep / arrhythmia studies.

.. code-block:: bash

    scitex-dataset neuroscience physionet fetch

.. code-block:: python

    from scitex_dataset import physionet_fetch
    records = physionet_fetch()

GIN — G-Node research repositories
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`GIN <https://gin.g-node.org>`_ hosts neuroscience data and analysis code.

.. code-block:: bash

    scitex-dataset neuroscience gin fetch -n 50

.. code-block:: python

    from scitex_dataset import gin_fetch
    records = gin_fetch(max_datasets=50)

Zenodo — general scientific data (CERN)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`Zenodo <https://zenodo.org>`_ — research data, software, publications.

.. code-block:: bash

    scitex-dataset general zenodo fetch -q "neural network" -n 20

.. code-block:: python

    from scitex_dataset import zenodo_fetch
    records = zenodo_fetch(query="neural network", max_datasets=20)

Figshare — research data sharing
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`Figshare <https://figshare.com>`_.

.. code-block:: bash

    scitex-dataset general figshare fetch -q "biology"

OpenML — ML datasets and benchmarks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`OpenML <https://www.openml.org>`_.

.. code-block:: bash

    scitex-dataset general openml fetch -n 100

MoleculeNet — molecular ML benchmarks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`MoleculeNet <https://moleculenet.org>`_ — BBBP, ClinTox, Tox21, ESOL, FreeSolv, …

.. code-block:: bash

    scitex-dataset pharmacology moleculenet fetch

GEO — Gene Expression Omnibus (NCBI)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`GEO <https://www.ncbi.nlm.nih.gov/geo/>`_ — RNA-seq, microarray, GSE / GDS series.

.. code-block:: bash

    scitex-dataset biology geo fetch

ChEMBL — bioactivity (EBI)
~~~~~~~~~~~~~~~~~~~~~~~~~~

`ChEMBL <https://www.ebi.ac.uk/chembl/>`_ — IC50 / Ki / EC50 assays.

.. code-block:: bash

    scitex-dataset pharmacology chembl fetch

ClinicalTrials.gov — interventional / observational studies
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`ClinicalTrials.gov <https://clinicaltrials.gov>`_ — NIH study registry.

.. code-block:: bash

    scitex-dataset medical clinicaltrials fetch

On-demand source
----------------

HuggingFace Hub
~~~~~~~~~~~~~~~

`HuggingFace Hub <https://huggingface.co>`_ has no bounded catalog, so
the standard ``fetch_all_datasets()`` adapter calls
``search_hub(query="", limit=1000)``. Three workflows:

.. code-block:: python

    from scitex_dataset import huggingface_search, huggingface_info

    # 1) Search the live catalog.
    results = huggingface_search("biology", limit=50)

    # 2) Inspect a specific repo.
    info = huggingface_info("Anthropic/BioMysteryBench-full")

    # 3) Download a snapshot of a repository you can access.
    from scitex_dataset.general.huggingface import fetch_dataset
    path = fetch_dataset(
        "Anthropic/BioMysteryBench-full",
        local_dir="./data/biomysterybench",
    )

To see the available commands without fetching data:

.. code-block:: bash

    scitex-dataset general huggingface --help

To index up to 1,000 HuggingFace records, check the destination first.
Uncomment the last line to write to that store without prompting.

.. code-block:: python

    from scitex_dataset import db_build
    from scitex_dataset.database import store_description
    print(store_description())
    # db_build(sources=["huggingface"])

.. _benchmarks-and-references:

Science benchmarks and reference files
--------------------------------------

These sources are outside the default search index.

- **CORE-Bench** tests whether a published analysis can be reproduced.
- **BixBench** contains bioinformatics analysis tasks.
- **BioMysteryBench** contains biological research questions.
  Access to the full collection requires approval.

Inspect each workflow without downloading data. When preparing a task,
keep reference answers and grading files out of the solver's inputs.

.. code-block:: bash

    scitex-dataset ai-for-science corebench --help
    scitex-dataset ai-for-science bixbench --help
    scitex-dataset ai-for-science biomysterybench --help

**Reference files** such as MNIST have a recorded checksum, license and
citation. List the available files before choosing one.

.. code-block:: bash

    scitex-dataset general reference list

.. _local-database:

Shared dataset index
--------------------

.. code-block:: python

    from scitex_dataset import db_build, db_search, db_show_stats
    from scitex_dataset.database import store_description
    print(store_description())
    # db_build()  # Optional. Refreshes the shared index without prompting.
    # Search and statistics can create missing tables on first connection.
    results = db_search("EEG")    # Search the shared index
    stats = db_show_stats()       # Counts by source and last build time
