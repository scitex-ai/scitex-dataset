#!/usr/bin/env python3
"""scitex-dataset quickstart (offline-safe, no umbrella deps).

Imports the package and demonstrates non-network introspection.
Real data fetching is shown in 01_fetch_openneuro.py / 02_search_datasets.py
(those use @stx.session and require the umbrella `scitex` package).

This file deliberately stays dependency-light so it can run in a fresh
venv with only `pip install scitex-dataset`.

Usage:
    From the repository root, run python examples/quickstart.py.
    The filtered sample contains only ds-001 (MRI).
"""

from __future__ import annotations

import scitex_dataset as sxd


def main() -> int:
    print(f"scitex-dataset modules: {[m for m in dir(sxd) if not m.startswith('_')]}")
    print(f"OpenNeuro API endpoint: {sxd.OPENNEURO_API}")

    # search_datasets is pure-python over local list — exercise without network
    sample = [
        {"name": "ds-001", "primary_modality": "mri", "n_subjects": 10},
        {"name": "ds-002", "primary_modality": "eeg", "n_subjects": 5},
    ]
    mri = sxd.search_datasets(sample, modality="mri")
    print(f"Filtered MRI sample: {mri}")

    print("scitex-dataset import + offline API OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
