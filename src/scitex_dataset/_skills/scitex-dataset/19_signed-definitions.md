---
description: "[TOPIC] Signed dataset definitions. [DETAILS] dataset.json names a dataset and pins every file by SHA256; a person signs it, anyone with the public key checks it."
tags: [scitex-dataset-signed-definitions]
---
# Signed dataset definitions

`dataset.json` beside the data says what the dataset is (name, version, origin,
licence, and anything else you give) and lists every file with its SHA256 and
size. A person signs it. The AI or program that uses the data only reads it.

```bash
pip install 'scitex-dataset[sign]'
clew keygen --help                       # a key pair; the private key stays with the person
scitex-dataset definition create ./data --name rivers --version 1.0 \
  --origin "field visits 2026" --license CC-BY-4.0
scitex-dataset definition sign  ./data --key ~/keys/me.key
scitex-dataset definition lock  ./data   # files and folders read-only
scitex-dataset definition check ./data --public-key ~/keys/me.pub
```

`check` ends 0 only if the signature is valid and every file is the signed one.
It names each changed, missing or added file, and refuses symbolic links.

## What it does not do

- It does not say that the data are right, only that they are the signed ones.
- `lock` stops a mistake, not the owner of the files. For an AI, mount the
  folder read-only as well.
- Take the public key from the person who signed. A key that lies in the
  dataset folder is refused: whoever can change the data could replace it too.

## From Python

`create_dataset_definition`, `sign_dataset_definition`,
`check_dataset_definition` (gives `ok`, `signature`, `changed`, `missing`,
`added`), `lock_dataset`, `read_dataset_definition`. Extra keywords of
`create_dataset_definition`, such as `columns={"value": "mg/L"}` or `steps=[…]`,
are kept and signed with the rest.
