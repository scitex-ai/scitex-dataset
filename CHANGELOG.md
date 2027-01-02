# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- A dataset can say what it is and carry a person's signature:
  `scitex-dataset definition create|sign|check|lock FOLDER`. `dataset.json`
  lists name, version, origin, licence and every file with its SHA256. The
  check refuses a changed, missing or added file and a wrong signature.
  Needs `pip install 'scitex-dataset[sign]'`; keys from `clew keygen` work.

## [0.19.2] - 2027-01-02

- Setting `limit=0` in `filter_results` now returns no matches. When you
  sort by date, entries without a date come last in either direction.
- A project now stops looking for settings at its own Git root. Older
  Hugging Face downloads stay in your personal cache when you switch
  to a project cache. Invalid cache settings no longer break size checks.
- Hugging Face model results now link to the model page and work even
  when a model has no description.
- You can edit the file list returned by `list_references()` without
  changing the list used for future downloads.
- MCP clients can read the full README after installation. Startup
  messages no longer interrupt the connection. The guide shows how to
  filter catalog entries, fetch files and reuse a custom project folder.
- `scitex-dataset --help-recursive` now leaves out hidden commands.

## [0.19.1] - 2027-01-02

- Try the first Python and command-line examples in the manual without
  an internet connection. The README lists which examples need extra
  packages, contact a data source or replace an existing file.
- Preview the shared index in the README and manual without running
  a search or connecting to the database.
- Preview where a dataset will be stored and try restoring a small CSV
  file from a saved record. Both examples work offline.
- Preview the Bash completion file location before writing the file.
- The source archive now includes the missing requirements files for
  the manual and a sample project used in tests.

## [0.19.0] - 2027-01-02

- Try a catalog search offline. The first online examples request one
  record, and the Hugging Face example shows help before you download
  a whole repository.
- Preview the shared index destination and its 11 default sources with
  `scitex-dataset db build --dry-run`. This makes no connection and writes
  nothing to the index.
- See how many catalog records were fetched or saved. These counts refer
  to catalog entries, not downloaded files.
- Copy commands from the bundled manual with quotes and dashes intact.
  Download progress and hints are easier to read in light and dark themes.
- Keep local session records out of source archives and check that both
  downloads include the manual for the correct version.
- Record masked locations in `eval/masked_places.json` and flag questions
  that may depend on a word removed from a program. Include shell, Julia,
  MATLAB and Stata scripts in the same checks. Prepare a fresh solver
  directory for older projects. Existing directories are preserved.

## [0.18.5] - 2027-01-01

- Replace the cached Hugging Face file tree on refresh. Removed paths no
  longer linger, and files can become folders or vice versa. Reject empty
  snapshots before replacing the previous files.
- Generate catalog examples that use the standalone package, look up exact
  records and handle reference datasets with multiple files.
- Fix the offline filter and MCP examples and clarify which sources provide
  metadata, downloads or restricted content.
- Wrap commands and source headings on narrow screens and show the manual
  index in one column on phones.

## [0.18.4] - 2027-01-01

- Fix `download_dataset` for `hf` and `huggingface` so it downloads the requested
  repository into the selected cache and returns the snapshot path.
- Keep only the downloaded Hugging Face snapshot in the shared dataset cache.
  Interrupted downloads restart from scratch.
- Keep identical files at different paths independently editable. Fetching
  again restores the cache without overwriting edits in the project.
- Cover all registered sources in the manual and distinguish the 11 default
  catalog sources from on-demand access, benchmarks and reference files.
- Correct Python examples, installation instructions and repository links.
- Wrap long API signatures and paths on narrow screens and enlarge the manual's
  menu buttons for touch navigation.

## [0.18.3] - 2027-01-01

- Update the README badges and link directly to the CLI and MCP command references.
- Keep the documentation builder's installed version out of the bundled CLI guide.
- Check links, images and section references in the bundled manual before release.
- Include GIN and the API inventory in the bundled guides. Match the MCP tool
  list and examples to the standalone server.

## [0.18.2] - 2027-01-01

- Keep the Quick Start example in sync with its output and use portable
  image links in the package description.
- Allow documentation tests to run from the source archive without Git
  history or GitHub workflow files.
- Use system fonts for the bundled documentation instead of shipping font files.
- Verify the release notes alongside both distribution files before upload.

## [0.18.1]

- Count both references and files in the reference list. Clarify where
  Hugging Face downloads are cached and where to find the downloaded files.
- Explain when a fetch timestamp records cache verification and which
  source details remain in a portable file manifest.
- Check documentation in a selected build directory and reject mismatched
  wheel and source versions. Use portable paths in the bundled examples.
- Include the full MIT license and copyright for sphinx-rtd-theme alongside
  the bundled documentation assets in the wheel and source distribution.

## [0.18.0] - 2026-12-31

- Search now applies the page size and offset to reference and indexed
  datasets together, keeping the first indexed matches on the correct page.
- The curated dataset list skips unreadable or malformed manifests. Requests
  for those entries return 404. Other datasets remain available.
- CORE-Bench can prepare staged training data offline. Use `train_only=True` with
  `skip_download=True` and empty output directories. To select one staged capsule,
  use `only` and omit `capsule_ids`. The default still reads both splits.
- SpreadsheetBench 2 Verified now has an internal Python adapter for preparing one
  or more tasks from a local ZIP whose SHA-256 matches the expected value. Give
  solvers access only to their selected capsule directory.
- The internal Spider 2.0-DBT catalog matches project names to input and reference
  database filenames in local ZIP archives. It does not open the databases.
- GIN downloads fetch locked git-annex files, and unresolved links prevent downloads and cache entries from being marked complete.
- GIN recognizes unlocked annex pointers with single or compound file extensions such as `.edf` and `.nii.gz`.
- Masking an answer preserves non-UTF-8 bytes and line endings. Prepare affected tasks again to restore lost characters and units.
- Numeric scoring now allows half a unit in the last written digit of a single or repeated reference.
- DANDI, ClinicalTrials.gov, ChEMBL, GEO and GIN retry transient page failures and report incomplete walks with earlier records on `CatalogFetchError.partial`.
- Subject-count filters exclude records with missing or null counts and still match recorded zeros. Rebuild existing indexes to update missing counts.
- Figshare retries temporary article detail failures, reports persistent errors and retains listing metadata omitted from successful replies.
- Manifest versions and identifiers such as `1.10` and `007` stay strings when read back.
- The test database of the release check listens on the local machine only and gets a new password
  for each run.

## [0.17.2] - 2026-12-25

- Fixed: the package holds its 14 skill pages again. They were missing in 0.17.0 and 0.17.1, so
  `scitex-dataset skills list` was empty. The release now stops when a page is missing.
- Fixed: a refused or failed `fetch` prints the reason in one line, not a traceback.
- `fetch` without `-o` says that nothing was saved.
- The examples that filter OpenNeuro records find something: the first records are MRI, not EEG. On two pages of the
  documentation site and in the server instructions the records did not pass through `format_dataset`, so the filter
  always gave an empty list.
- The documentation no longer says "11 supported sources"; `list_sources()` gives the present ones.

## [0.17.1] - 2026-12-25

- Fixed: `openneuro_fetch(max_datasets=30)` returned a whole page of 100 records; it returns 30.
- Fixed: `search_datasets("words")` returned the words themselves. It raises `TypeError` and names `db_search`.
- Fixed: `scitex-dataset general reference list` stopped at the entry with several files (`KeyError`).
- A refusal by Figshare (HTTP 403) raises `CatalogFetchError` with the reason.
- The quick start and the README examples run: records pass through `format_dataset` before a filter.
- CI: the tests run on GitHub's own machines when the organization
  variable `CI_CHECKS_RUNS_ON` says so. Releases stay on our runners.
- CI: the release workflow also names its database service in `SCITEX_TEST_PG_DSN`.
  The next scitex-dev takes a test server from that variable only.

## [0.17.0] - 2026-12-25

- **Behaviour change:** a catalog fetch that fails partway now raises `CatalogFetchError` instead of returning a short list; the records fetched so far are on `.partial`.
- New reference file `ninapro-db2-s1` (NinaPro DB2 subject 1), pinned by URL, size and SHA-256 (#139).
- Add `scitex-dataset api list [--format json|csv|md] [--strict]` (shared scitex-sdk command): the declared `/api/v1/dataset` operations, the MCP tools and the API normalization findings for each. Requires scitex-sdk >= 0.4.1.
- The Dataset app opens on the public search, also inside a project; the project's datasets are at `project/` (#135).
- The project page no longer shows a provenance provider as "ok" when it was not asked, and no longer lets providers read another store when the host has none for the project; it shows the host's reason instead (#135).
- A long button label in "Use in this project" no longer runs out of its button (#135).
- The shared cache verifies checksums on reuse and downloads a changed file again. Cached files are hard-linked into projects, so an edit there used to change the shared copy unnoticed.
- Fixed: BioMysteryBench preparation reads the preview's packed `data.zip` (one `<id>/` folder per problem) as well as `data/<id>.zip`; before, every preview task was written without data and without an error. It now raises when no problem has data, and lists problems without data in `without_data` (#124).
- Export/replay portable checksum-and-size-pinned file manifests across data roots, with offline verification and preserved provenance.
- Configure subprocess coverage declaratively via coverage.py `patch = ["subprocess"]`; `tests/conftest.py` no longer writes `.pth` files into site-packages or overwrites caller-owned coverage environment variables.
- Fixed: catalog fetches fail loudly instead of returning silently truncated results. A failed walk raises `CatalogFetchError`, with the records fetched so far on `.partial`. PhysioNet used to turn an HTTP error into `[]`; 0.14.0 hit a retired endpoint that way and reported zero databases.
- Fixed: OpenML uses `https://openml.org` and follows redirects. `www.openml.org` now answers 301, which raised on the first page. OpenML paging now goes in the path (`/data/list/limit/N/offset/M/status/S`). As query parameters, offset and limit were ignored: the server returned the full list on every request and the walk never finished. A server that ignores the limit now raises `CatalogFetchError` instead of looping.
- Fixed: Zenodo sends at most 30 requests a minute, matching its anonymous limit, and retries 429/5xx answers with bounded backoff that honours `Retry-After`. Before this, a walk hit 429 at about page 31.
- Fixed: OpenNeuro keeps going past partial GraphQL pages, where a broken dataset's draft comes back `null` with an error. The walk used to stop there, at 1,100 of 1,969 datasets. The result is flagged: `CatalogRecords.complete` is False, the server's messages are on `.errors`, and an `IncompleteCatalogWarning` is emitted. `modalities` is the lower-cased union of all modality fields.

## [0.16.0] - 2026-11-27

The Dataset app is now about OPEN datasets: find them, cite them, use them in a
project with version and checksums pinned. Project files are no longer its
business (they belong to the host's file browser).

- Search and browse public datasets across every repository
  (`scitex_dataset.catalog`: one card shape — title, repository, DOI or
  accession, licence, human-readable size, last update, citation, snippet);
  filters for repository, domain, modality, licence and size. Reference files
  are searched without the index; an unavailable index is reported, never
  shown as "no results".
- `database.search` gains `sources`, `license`, `min_size_gb`/`max_size_gb`;
  `search_page`, `get_record`, `facets`. Records that state bytes (Zenodo,
  DANDI) now index their size; NUL characters no longer fail a whole source.
- Fixed: the PhysioNet fetcher used `/rest/database-list/` (404 since
  PhysioNet's API move) and indexed nothing; it reads
  `/api/v1/project/published/` (latest versions, version DOI, size, topics,
  access policy). GIN is now buildable into the index.
- New reference `mnist-idx` (the four original IDX files, sha256 and md5
  verified); multi-file reference entries (`files`); `match_reference`.
- Project manifest `.scitex/dataset/sources.json` (`scitex_dataset.project`):
  record a dataset with version, DOI, licence, citation and file checksums;
  detect pinned public bytes already under `data/`; migrate 0.15
  `registry.json` URL registrations. Upload and path registration are removed
  (the old endpoints answer 410).
- Shared local dataset cache (`scitex_dataset.cache`): fetched once, reused
  across projects and users, hard-linked into projects; cached / partial /
  not-cached status; LRU eviction to `cache.max_bytes`; operator page.
- Background fetch jobs with progress; `fetch_file(progress=)`.
- Curated AI-for-science datasets (`scitex_dataset.curated`): source and
  version, derivation chain, masking policies and held-out counts; held-out
  names for operators only, content never served. `read_manifest`.
- REST + MCP from ONE declaration (`scitex_dataset._rest`, scitex-sdk
  operation layer, `scitex.apis` entry point `dataset`): `/api/v1/dataset/…`
  with derived scopes `dataset:<resource>:<read|write>`, problem+json errors,
  cursor pagination, idempotency keys; MCP tools `dataset_<resource>_<verb>`;
  the same operations as Python functions (`datasets_list`, …,
  `project_datasets_fetch`).
- Provenance-readers contract 1.1.0: providers may receive the host's
  `store` routing to the project's record store; results carry `sources`
  (the public dataset, version, DOI and sha256 of each path).
- Fetching into a hosted project is admitted by the host storage gate
  (`scitex_sdk.host.require_storage_write`); requires scitex-sdk >= 0.3.26.

## [0.15.0] - 2026-11-26

- Dataset app for SciTeX hosts (`scitex-dataset[server]`, `scitex.apps`
  entry point `dataset`, mounted by the Hub at `/apps/dataset/`): a
  project's datasets — files under `data/` and registered datasets — with
  size and SHA-256; maintainers upload a file or register a project path or
  an http(s) URL; registered paths report `unchanged` / `changed` /
  `missing`. Authorization is the host's (`scitex_sdk.host.project_access`):
  members read, members with write permission write, everyone else 404.
- `scitex_dataset.project`: the same logic without a web stack
  (`list_datasets`, `register_dataset`, `save_upload`); registrations live
  in `<project>/.scitex/dataset/registry.json`.
- Provenance hook through a versioned, provider-neutral contract
  (`scitex-dataset.provenance-readers` 1.0.0, entry-point group
  `scitex.dataset.provenance`, JSON Schema shipped in the package): which
  scripts READ each dataset. No provider is imported; a failing or
  incompatible provider is reported per provider and never breaks a listing.

## [0.14.0] - 2026-11-19

- Eligibility screening (`screen_eligibility`, CLI `ai-for-science <bench>
  screen --config criteria.yaml [--fetch] [--out result.json]`). Which units
  qualify for an experiment is now a declarative config
  (`scitex-dataset/eligibility-config-v1`): rules over named facts with
  `equals` / `in` / `not_in` / `min` / `max` / `any_of` / `none_of` /
  `subset_of`, combined by `all` / `any`, plus an `order` (sort keys and an
  optional seeded tie-break) and a `target`. Adapters for CORE-Bench, BixBench
  and BioMysteryBench only supply facts. Metadata facts are split, declared
  language, question and figure-question counts and archive bytes; only
  question text and keys are read, never reference values. Archive facts are
  code/kernel/magic/toolchain languages, deep-learning frameworks, GPU need in
  the environment or code, and the entry's kinds, steps, notebook code cells
  and local imports. One dataset-blind analysis derives them for every
  benchmark. Every unit gets a verdict (`selected`, `excluded`,
  `not_screened` or `eligible_not_needed`), the first failing rule with the
  fact values, every failing rule and its facts with evidence lines. The
  result is deterministic and records the config hash and the sha256 of the
  manifests screened. A needed archive that is not staged raises
  `ArchiveUnavailableError` unless `fetch` is set; then it is downloaded
  through the benchmark's own verified selective download.

## [0.13.0] - 2026-11-19

- `fetch_file(url, sha256, dest_dir, filename=None, *, timeout, replace,
  license, citation)` downloads one known file, verifies its sha256, keeps it
  in `dest_dir` and returns a `FetchRecord` (`url`, `sha256`, `size_bytes`,
  `path`, `retrieved_at` ISO UTC, `cached`, `license`, `citation`;
  `.to_dict()`). A verified existing copy is reused (`cached=True`). An
  existing file with a different hash raises `FetchError` and is left as is
  unless `replace=True`. A download is written to a `.part` file and renamed
  into place only when its length and sha256 match; otherwise the partial
  file is removed and `FetchError` is raised. Stdlib `urllib`, no new
  dependency.
- Reference-file registry (`scitex_dataset.general.reference`):
  `fetch_reference(name, dest_dir)` and `list_references()`. First entry
  `mnist`: the Keras-hosted `mnist.npz` (x_train (60000, 28, 28) uint8,
  y_train, x_test (10000, 28, 28), y_test), sha256
  `731c5ac602752760c8e48fbffcf8c3b850d9dc2a2aedcf2cc48468fc17b673d1`,
  11,490,434 bytes (verified by download), CC BY-SA 3.0, citing LeCun et al.
  (1998) doi:10.1109/5.726791. `download_dataset("reference", name, dest)`
  routes there.
- CLI `general reference list [--json]` and
  `general reference fetch NAME --dest DIR [--replace] [--json]`; MCP tools
  `fetch_file`, `fetch_reference`, `list_references`. `list_sources()` now
  includes the `reference` source (kind `reference`).

## [0.12.0] - 2026-11-19

- Guarded solver projects: `build_solver_project` / `prepare_solver_project`
  (CLI `ai-for-science <bench> build-solver-project <capsule> <out> --mapping`)
  turn one prepared capsule into a neutral agent project (`input/` +
  `questions.json`), with the `q<n> -> task_id` map written outside it, and
  `submission_from_answers` maps the agent's `{"q1": ...}` back to the uniform
  submission. `assert_solver_project_clean` refuses — and the builder removes —
  a project holding an operator/oracle file name, a byte copy of any `eval/`
  file, a symlink out of the project, a task/capsule identifier (text or path,
  incl. the adapter's `PATH_ID_PATTERNS`) or an answer value of its own tasks.
  Moved here from the paper harness so every harness gets one contract.
- BixBench `download(capsule_ids=...)` / `prepare(capsule_ids=...)` (CLI
  `--capsule-ids`) fetch the answer manifest plus only the selected archives
  (native, `capsule-NNN` or `bix-<n>` ids) instead of the ~16 GB snapshot.
- CLI `prepare` accepts `--only` (materialize one capsule) and `--capsule-ids`.
- CORE-Bench `prepare(capsule_ids=...)` is self-contained: after the verified
  capsule download it bootstraps the oracle manifests standardize needs when
  they are not already staged (`download` alone still never touches them).

## [0.11.1] - 2026-11-17

- BixBench answers are now graded against the upstream `ideal` reference
  (#115). Before, the scorer took the first non-null of `value`, `answer`,
  `ideal`; upstream `answer` is a boolean hypothesis flag, so every BixBench
  task scored wrong. Each adapter now declares `REFERENCE_FIELD` (CORE-Bench
  `value`, BixBench `ideal`, BioMysteryBench `rubric`), and both
  `score_submission` and the generated `eval/evaluate.py` read only that key.
  A payload without that key raises an error (scorer `OracleIntegrityError`
  with kind `missing_reference_field`; `evaluate.py` exits with an error)
  instead of scoring as wrong. A null or blank reference gives the verdict
  `invalid_reference` with kind `empty_reference`, and prepare refuses
  upstream BixBench / BioMysteryBench records with no reference. A
  `(lo,hi)` reference is scored as an inclusive interval, and numeric text
  by the numeric policy. `score_submission` fixes existing prepared
  BixBench outputs as they are. The `eval/evaluate.py` copied into an
  existing `eval/` directory is still the old one, so prepare again to
  replace it.

## [0.11.0] - 2026-11-17

- Source identifiers no longer survive in `for_solver` path names (#111).
  Before, an archive whose folder or notebook names embedded the capsule UUID
  or task id (every BixBench archive) showed that id to the solver. Prepare
  now renames such directories and files to `folder_NN/`,
  `notebook_NN.ipynb` or `file_NN.<ext>` for every adapter. It rewrites
  references in text files, notebook cells and symlink targets, so code still
  runs, and writes the old→new mapping to `eval/path_renames.json`. A path
  that still carries an identifier raises `IdentifierPathLeakError`.
  Notebook metadata, cell metadata and outputs are scanned per decoded
  string. The materialization contract is now
  `per-capsule-source-identity-v4`, so prepare older outputs again.

## [0.10.0] - 2026-11-17

- Answer-value redaction now also catches rounded renderings of a reference
  value (#107). A stored `0.873214` is also found as `87.32%`, `0.873`,
  `8.73e-01`, `0,873` or `.873`. Each token is compared within its own
  written precision, including x100 and x0.01 forms. The match must agree on
  at least 3 significant digits, or on 2 next to an answer word such as
  `AUC =`. Common numbers, well-known constants and integer references never
  match. Redaction and the `AnswerLeakError` guard use the same matcher. On a
  seeded synthetic corpus, all 1747 renderings with 3 or more digits were
  found, and 15 of 48084 unrelated tokens (0.03%) were redacted. The
  materialization contract is now `per-capsule-source-identity-v3`, so
  prepare older outputs again.
- CORE-Bench downloads are verified before they count as fetched (#104). The
  checks are `Content-Length`, an atomic `.part` rename, a full `.tar.gz` read
  and an optional published sha256. Failed checks are retried 3 times. A
  failed capsule leaves no file and no ledger entry. `prepare` raises
  `IncompleteDownloadError`, and CLI `download` exits 1. Unrecorded existing
  files are checked as archives before they are skipped.
- Fix `scitex-dataset ai-for-science corebench prepare`, which failed on every
  call with `unexpected keyword argument 'download_full'` (#106). The CLI now
  passes only the options that the adapter's `prepare` accepts.

## [0.9.0] - 2026-11-17

- Redact hosting identifiers from every extracted `for_solver` capsule:
  published environment images (rewritten to `capsule-environment:local`),
  Dockerfile digest headers, capsule-hosting/archive/publisher URLs, remote
  result images and result-path links, DOIs, the native capsule id and the
  oracle paper DOI/title. Fail with `HostingIdentifierLeakError` if any
  survives. Dependency lists, versions, base images and run commands stay.
  The materialization contract is now `per-capsule-source-identity-v2`;
  prepare older outputs afresh.
- BixBench now passes its oracle values (`ideal`, `answer`) to the answer-value
  redaction and guard, as CORE-Bench already did.
- The answer-value scan also covers extensionless text files and never follows
  symlinks.
- Split `_standardize.py` into focused modules (scorer template, capsule
  layout, leak strips, materialization identity); names stay importable from
  `_standardize`.

## [0.8.3] - 2026-11-12

- Share bounded skill-page lookup across CLI and MCP. Refuse parent paths,
  absolute paths and symlinks outside the bundled skill directory, while
  preserving named-page and `SKILL` reads.
- Correct CLI and configuration guidance and refresh the shipped reference
  pages. Explicitly describe the root CLI's unsupported `--config` option
  and the catalog's configuration limits rather than claiming support.
- Add opt-in, bounded generated-evaluator timeout diagnostics. Preserve the
  existing three-second subprocess deadline and test assertions; these
  diagnostics do not establish the cause of earlier runner-load failures.

- Include public documentation fonts, icons and source-link copies through
  explicit Hatch artifact patterns in wheel and source archives. Nested Git
  ignore exceptions alone did not preserve these files in the 0.8.2 release.
- Check built documentation resources against source before artifact upload
  and publication. Keep 0.8.2 immutable; its missing assets fail verification.
- Explicitly exclude regenerable example-session outputs and local evidence
  directories so archive contents do not depend on inherited ignore context.

## [0.8.2] - 2026-11-09

- Integrate main's release safeguards and packaging history: retain the
  requested-interpreter and writable job-store checks, the 30-minute deadline,
  complete public `all` extra, and AGPL-3.0-only license notice.

- Bind documentation version and imports to the selected source checkout,
  including uninstalled builds launched from another working directory.
  Refresh the shipped HTML and use the current SciTeX GitHub organization.
- Render the CLI reference with a compatible Sphinx dependency range, remove
  the blanket docutils suppression, and fix malformed help/docstring markup.
  Document the current completion commands and track public bundle assets.

- Run release tests against a disposable PostgreSQL 16 service on its allocated
  port and install the complete profile in a job-local virtual environment.
  Build in a separate job-local environment, verify tag/version/checkout
  agreement before installation, and refuse a missing test suite.

- Pass release tag inputs as environment data rather than interpolated shell
  code. Reject branch refs, malformed tags, output injection, and unexpected
  events before checkout in both release test and build jobs. Checkouts use
  explicit tag refs so a same-named branch cannot substitute. This validates
  tag syntax; release identity and artifact qualification remain separate gates.

- Keep the release test install on the complete `all,dev` profile and stop on
  installation failure. Main-sync automation opens or reuses a pull request
  for normal checks and review without attempting an admin merge.

- Keep runtime placeholders out of the Git index and retain their documentation
  in the parent configuration scope. Ignore all per-host runtime contents and
  seed the local ignore policy when cache consumers recreate the directory,
  preserving existing policies and data. Completion installers use the same
  policy and repair a missing policy on repeated installs.

- Ship the existing dataset CLI vocabulary in wheels and source archives, so
  installed audit dispatchers recognize dataset and benchmark identifiers.

## [0.8.1] - 2026-10-10

### Added
- Fleet-standard shell tab-completion drop-in v1: `scitex-dataset completion
  install` writes the click-generated script to
  `$SCITEX_DIR/dataset/runtime/completion/scitex-dataset` atomically and
  idempotently, then prints the path. Never touches shell rc files
  (plus `completion status` and legacy `install-shell-completion` /
  `print-shell-completion` shims).

### Changed
- CLI completion now uses the local drop-in instead of scitex-dev's
  rc-appending attach helper (avoids the `completion` name collision and
  the rc-edit path).
- Declared `scitex-logging>=0.2.0` dependency; cross-package import gate
  regenerated (scitex-dev 0.62.2).

## [0.8.0] - 2026-10-03

### Fixed
- CORE-Bench now assigns one task per exact question key and retains all
  reference runs under that task ID. Reference positions no longer create
  synthetic hard/medium/easy questions. Inventory counts questions and
  reference samples separately.
- Preparation forwards acquisition and materialization selectors explicitly.
  HuggingFace revision requests are forwarded and reported as requested
  revisions. BioMysteryBench full acquisition and outputs use separate
  namespaces from preview; full no longer mixes both repositories.
- Materialization checks source, mapping, archive and existing output identity
  before changing cached outputs. Unqualified or changed caches refuse reuse,
  including with `force`; prepare a fresh output root instead.
- Host scoring rejects duplicate or unassigned submission IDs and reports
  invalid numeric references separately from solver errors. Public host
  scoring refuses malformed oracle records by default. Generated
  evaluators retain repeated references and count missing/malformed answers as
  failures when their references are gradeable.

### Added
- Strict Pydantic submission validation without coercion. Public task rows may
  declare `answer_type`; validation and the submission gate use those public
  declarations and selected task membership, with oracle-free repair feedback.
  Missing assignment metadata is explicitly reported as shape-only validation.
- Explicit generated-evaluator `invalid_reference` and
  `needs_reference_policy` statuses. Multiple numeric/string references need a
  defined aggregation policy; they are ungradeable in the generated evaluator.
  An entirely ungradeable cohort reports `score: null`, rather than measured
  zero. The host API's prediction-interval/significant-figure policy is unchanged.

### Changed
- CORE task IDs use the full SHA256 of the exact UTF-8 question key. Use fresh
  assignments and outputs; old difficulty-bearing results are not migrated.
  Consumers must group repeated private oracle rows into reference lists,
  rather than overwrite them in a dictionary.

## [0.7.1] - 2026-07-19

### Changed
- `validate_submission` now enforces the honest-abstention half of the
  submission contract: an entry whose `answer` is `null` MUST carry a
  non-empty `reason`. A missing `reason` key, `reason: null`, `""`, or a
  whitespace-only reason yields a hard `missing_reason` finding naming the
  offending `task_id` (`ok=False`); previously such reasonless nulls were
  silently accepted. Answered (non-null) claims are unaffected — `reason`
  stays optional there. The `dataset-submission-format` pre-submission gate
  inherits the rule (with a `missing_reason` fix-hint), closing the gap
  where the gate accepted silent no-answers.

## [0.7.0] - 2026-07-03

### Added
- Submission-gate plugin provider for `scitex-dev gate` — registers a
  `pre-submission` `GateCheck` (`id="dataset-submission-format"`) under the
  `scitex_dev.gate.checks` entry-point group. It locates the bound capsule's
  submission file (`submission/submission.json` by default; overridable via
  the gate config's `submission_file`) and runs the oracle-free
  `validate_submission`, mapping the result to a `GateResult` +
  format-specific `Finding` fix-hints. benchmark + expected task_ids are
  read from the capsule's own `task.jsonl` (per-capsule), with a
  structure-only fallback when absent. The check is fail-closed and the
  plugin shim defers its `scitex_dev.gate` import, so importing
  `scitex_dataset` never requires scitex-dev to be installed.

## [0.6.0] - 2026-07-03

### Added
- `score_submission()` API + `score` CLI verb — host-side submission grading
  primitive with a 5-way verdict (correct / wrong / abstain / malformed /
  needs_rubric) and numeric (Student-t 95% prediction interval with sig-fig
  fallback), string, and order-insensitive set-equality evaluators.
- `validate_submission()` API + `validate` CLI verb — oracle-free structural
  schema conformance for a submission, pairing with the scorer.
- CORE-Bench `download --full` oracle bootstrap — auto-fetch + GPG-decrypt of
  `core_train` / `core_test` into the operator-private `raw/` (never mounted),
  with a sha256 checksum ledger for resumable re-runs.
- Per-capsule **source registration** — host-side `eval/sources.jsonl` marking
  each capsule's legitimate sources (raw problem data/code + the computed
  output of running the analysis, captured from the pristine raw archive) and
  excluding README / REPRODUCING / paper docs, closing the README
  score-table grounding leak.

### Changed
- `for_solver/` standardized into the per-capsule contract — one
  self-contained `capsule-NNN/` dir (extracted `input/`, `task.jsonl`, uniform
  submission schema/example, README) plus a root `index.jsonl` mapper
  (`friendly_id` ↔ `native_id`) — across CORE-Bench, BixBench, and
  BioMysteryBench.

### Fixed
- BixBench `task_id` now keys on the unique `question_id` (all 205 questions)
  instead of the capsule `short_id`, which collapsed them to 54.
- CI test failures on `develop` from the incomplete per-capsule migration.

## [0.3.1] - 2026-03-29

### Fixed
- Version consistency: aligned __version__, pyproject.toml, and sphinx conf to match
- Fixed __version__ showing 0.2.1 instead of correct version in CLI output

## [0.3.0] - 2026-03-29

### Added
- Scientific Data (Nature) integration
- Zenodo repository support
- GEO (Gene Expression Omnibus) integration
- ChEMBL pharmacology database support
- ClinicalTrials.gov integration
- Domain-based module organization (neuroscience, biology, general, medical, pharmacology)
- Database build and search across all sources

### Changed
- Reorganized package structure into domain submodules
- Improved unified search across all repositories
- Updated CLI with domain-specific commands

## [0.2.0] - 2026-02-15

### Added
- Local database indexing for fast searching
- Batch fetching improvements
- Enhanced metadata parsing

### Fixed
- Rate limiting for API calls
- Pagination handling for large result sets

## [0.1.0] - 2026-01-29

### Added
- Initial release
- OpenNeuro dataset fetching and search
- DANDI Archive integration
- PhysioNet database support
- Unified search across repositories
- CLI with `openneuro`, `dandi`, `physionet`, `search` commands
- MCP server with 8 tools for AI agent integration
- Database module for local caching
- SciTeX session integration support

### MCP Tools
- `dataset_openneuro_fetch` - Fetch OpenNeuro datasets
- `dataset_openneuro_search` - Search OpenNeuro
- `dataset_dandi_fetch` - Fetch DANDI datasets
- `dataset_dandi_search` - Search DANDI
- `dataset_physionet_fetch` - Fetch PhysioNet datasets
- `dataset_physionet_search` - Search PhysioNet
- `dataset_search` - Unified cross-repository search
- `dataset_stats` - Repository statistics
