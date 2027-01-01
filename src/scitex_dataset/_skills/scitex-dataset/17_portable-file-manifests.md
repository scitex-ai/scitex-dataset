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

```python
import json
from scitex_dataset import create_file_manifest, fetch_reference, replay_file_manifest

records = [fetch_reference("mnist", "./original")]
manifest = create_file_manifest(records, "./original")
with open("original-manifest.json", "x", encoding="utf-8") as stream:
    json.dump(manifest, stream, indent=2)
verified = replay_file_manifest(manifest, "./new-root")
verified_offline = replay_file_manifest(manifest, "./new-root", offline=True)
```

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
