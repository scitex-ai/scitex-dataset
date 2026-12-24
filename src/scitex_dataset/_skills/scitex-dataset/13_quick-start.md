---
description: |
  [TOPIC] Quick Start
  [DETAILS] OpenNeuro, DANDI, PhysioNet.
tags: [scitex-dataset-quick-start, scitex-dataset]
---


# Quick Start

```python
from scitex_dataset import filter_results, format_dataset, openneuro_fetch

records = [format_dataset(r) for r in openneuro_fetch(max_datasets=200)]
for ds in filter_results(records, modality="eeg", min_subjects=20, limit=5):
    print(ds["id"], ds["name"], ds["n_subjects"])
```

More: [02_quick-start.md](02_quick-start.md).
