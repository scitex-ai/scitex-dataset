# Release checks

The release workflow runs on GitHub-hosted Ubuntu runners.
See `.github/workflows/pypi-publish-and-github-release-on-tag.yml`.

| Stage | Required evidence |
| --- | --- |
| Prove | A version tag on the first-parent history of main, a matching project version, and nonempty release notes under `## [X.Y.Z]` |
| Review | One merged pull request into main, matching trees across the previous ten main revisions, successful Python 3.11–3.13, import, audit, documentation and CLA checks |
| Build | One wheel and one source archive from the proven commit |
| Inspect | Safe archive members, matching package metadata, secret and path checks, and SHA-256 sums |
| Install | Matching sums, valid metadata, successful installation, dependency checks and imports |
| Publish | Matching sums and unchanged tag before PyPI and GitHub Releases |

Manual dispatch from main takes an existing tag. The release uses the
pull request's test results. Check individual skipped tests before tagging.

## Local documentation check

With the wheel and source archive in `dist/`, run
`python docs/check_documentation_artifacts.py` from the repository root.
For a build made with `python -m build --outdir "$RUNNER_TEMP/dist"`, use
`python docs/check_documentation_artifacts.py --dist-dir "$RUNNER_TEMP/dist"`
in the same checkout. Only the selected directory is checked.
The command checks that the wheel and source archive agree on the package
name and version in their filenames and internal metadata. It also checks
the version against the checkout's `pyproject.toml` so an old pair of archives
cannot pass alongside an outdated manual. The command compares public
documentation and skill pages byte for byte with the checkout. The manual
must contain `index.html` at its root and the skill must contain `SKILL.md`
at its root. The command checks local links, images and heading IDs in the
manual without contacting external sites.
Each HTML title must show the distribution version. The integration test
compares the same titles with the version in `pyproject.toml`.
The release workflow checks the tag. Run this local command separately.

Python 3.11 and newer use the standard library. Python 3.10 needs
`tomli` from the docs extra.

Hatch reads the first root VCS ignore file. Nested Git ignore exceptions keep
inputs tracked but are not sufficient for Hatch selection. The narrow
`tool.hatch.build.artifacts` patterns admit public documentation source copies,
and icons for both targets without disabling VCS exclusions elsewhere
or adding a duplicate directory through force-include.
Both distributions exclude `examples/*_out/` and `GITIGNORED/`.
The local check rejects either archive if it contains records under
`.scitex/session/environments/`.

## Shipped documentation qualification

The Sphinx configuration reads the selected checkout's `pyproject.toml`, even
when the package is not installed or the build starts from another directory.
The docs extra selects Sphinx 7/8 for sphinx-click's supported autodoc API;
docutils errors must remain visible. Keep source links at defining modules,
where re-export aliases cannot give an entire module the wrong backlink prefix.

After version or interface changes, use the complete `all,dev,docs` profile.
Build into a fresh directory so old pages cannot survive a rebuild.

```bash
output=$(mktemp -d) &&
  sphinx-build -E -a -W -d "$output/doctrees" -b html docs/sphinx "$output/html"
```

After a successful build, refresh `src/scitex_dataset/_sphinx_html/`
from `$output/html/`, preserving its
public asset ignore exceptions and keeping doctrees outside the bundle. Stage
the public HTML, source-link copies and icons. Keep the theme license and
exclude fonts and `.buildinfo`. The checks in
`tests/integration/test_shipped_documentation.py` cover version/import identity,
tracked build inputs and representative rendered CLI commands. They do not
accept every prose claim, external link, public wheel or served web page.
