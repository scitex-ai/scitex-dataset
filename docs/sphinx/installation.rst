Installation
============

Requirements
------------

- Python 3.10 or higher
- pip (Python package installer)

Basic Installation
------------------

Install the base package from PyPI. This is enough for the offline
examples in the :doc:`quickstart`.

.. code-block:: bash

    python -m pip install scitex-dataset

Development Installation
------------------------

Only clone the repository if you plan to work on the source code.

.. code-block:: bash

    git clone https://github.com/scitex-ai/scitex-dataset.git
    cd scitex-dataset
    python -m pip install -e ".[dev]"

Optional Dependencies
---------------------

Skip this step for the offline examples. To add a feature, run just
the command in its row.

.. list-table::
   :header-rows: 1

   * - Feature
     - Command
   * - MCP server
     - ``python -m pip install "scitex-dataset[mcp]"``
   * - Hugging Face Hub
     - ``python -m pip install "scitex-dataset[huggingface]"``
   * - Django app
     - ``python -m pip install "scitex-dataset[server]"``
   * - Build the manual
     - ``python -m pip install "scitex-dataset[docs]"``
   * - Tests and linting
     - ``python -m pip install "scitex-dataset[dev]"``
   * - All five extras
     - ``python -m pip install "scitex-dataset[all]"``

The ``all`` extra includes development and documentation tools.
Examples 01 and 02 also require the separate ``scitex`` package.

Verification
------------

Use the same Python interpreter you used for installation. Check the
version and preview one built-in catalog record offline.

.. code-block:: bash

    python -m scitex_dataset --version
    python -m scitex_dataset pharmacology moleculenet fetch -n 1 -v

Look for ``Delaney (ESOL)`` and ``Fetched 1 catalog record``.
The preview does not save a file. To check the installation directory
and required packages, run ``python -m pip show scitex-dataset``.

The installed command ``scitex-dataset --help`` lists the available commands.
If your shell cannot find it, use ``python -m scitex_dataset --help``.
