Installation
============

Requirements
------------

- Python 3.10 or higher
- pip (Python package installer)

Basic Installation
------------------

Install from PyPI:

.. code-block:: bash

    pip install scitex-dataset

Development Installation
------------------------

Clone and install in development mode:

.. code-block:: bash

    git clone https://github.com/scitex-ai/scitex-dataset.git
    cd scitex-dataset
    pip install -e ".[dev]"

Optional Dependencies
---------------------

Choose the features you need. The ``all`` extra includes development
and documentation tools as well as the server and client integrations.

.. code-block:: bash

    # MCP server
    pip install "scitex-dataset[mcp]"

    # Hugging Face Hub
    pip install "scitex-dataset[huggingface]"

    # Django app
    pip install "scitex-dataset[server]"

    # Build the manual
    pip install "scitex-dataset[docs]"

    # Tests and linting
    pip install "scitex-dataset[dev]"

    # All of the above
    pip install "scitex-dataset[all]"

Verification
------------

Verify the installation:

.. code-block:: bash

    scitex-dataset --version
    scitex-dataset --help
