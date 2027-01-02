---
description: "[TOPIC] Portable file manifests. [DETAILS] Export known-file provenance with relative paths and replay checksum/size pins under another root, online or offline."
tags: [scitex-dataset-portable-file-manifests]
---
# Portable file manifests

Use `create_file_manifest(records, root)` to export FetchRecord objects or JSON
records. The `scitex-file-manifest/v1` schema retains URL, expected SHA256, size,
license/citation and extra fields such as checksum_basis. Destination paths are
relative POSIX paths; original fetch records are not modified. URL accessibility
and filesystem-specific filename constraints remain the caller's responsibility.

**Before saving or sharing**, check each source URL and any extra fields.
The manifest retains the full URL, including query parameters. Use a stable
public URL for the same bytes when available. Keep signed links, credentials,
private paths and personal identifiers out of shared manifests.

## Restore a small file on the same computer

Run this in an empty directory. The example creates a CSV, saves a manifest,
then restores the CSV under `new-root` and checks it again offline.
Keep this manifest local because its `file:` URL contains an absolute path.

```python
import json
from hashlib import sha256
from pathlib import Path
from scitex_dataset import create_file_manifest, fetch_file, replay_file_manifest

source = Path("sample.csv").resolve()
data = b"day,count\n1,3\n2,5\n"
with source.open("xb") as stream:
    stream.write(data)
record = fetch_file(source.as_uri(), sha256(data).hexdigest(), "./original")
manifest = create_file_manifest([record], "./original")
with open("original-manifest.json", "x", encoding="utf-8") as stream:
    json.dump(manifest, stream, indent=2)
with open("original-manifest.json", encoding="utf-8") as stream:
    saved = json.load(stream)
replay_file_manifest(saved, "./new-root")
verified_offline = replay_file_manifest(saved, "./new-root", offline=True)
print(verified_offline[0]["cached"])
```

Expect `True`. The second replay verified the existing copy without fetching
it again. Each replay result is a list of dictionaries.

Replay leaves the saved manifest unchanged. Each returned record describes
the current call. When `cached` is true, `retrieved_at` is the verification
time. Save replay results separately to preserve the original download time.

All entries/paths are validated before writes. Absolute/parent traversal,
Windows drive paths, duplicate destinations and symlink escapes are rejected.
Existing mismatched files are preserved unless replace=True. Downloads are
staged and checked against both the declared hash and size before installation.
Offline mode verifies only existing files and cannot replace or download.
Installation is atomic per file; previously successful files remain after a
later network error and can be verified/reused on retry.

Pinned observed hashes establish byte identity, not publisher authenticity.
No checksums are automatically learned or updated on replay. A supplied
checksum_basis is preserved. The helpers perform no database/index writes.
