"""Sphinx configuration for scitex-dataset documentation."""

# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 documentation environments
    import tomli as tomllib

SOURCE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOURCE_ROOT / "src"))

# -- Project information -----------------------------------------------------

project = "scitex-dataset"
copyright = "2025, Yusuke Watanabe"
author = "Yusuke Watanabe"
with (SOURCE_ROOT / "pyproject.toml").open("rb") as metadata:
    release = tomllib.load(metadata)["project"]["version"]

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "sphinx.ext.coverage",
    "sphinx_rtd_theme",
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_autodoc_typehints",
    "sphinx_click",
]

# sphinx-click 6.2 uses the pre-Sphinx-9 autodoc mock callable. The docs
# dependency range preserves that API; keep directive errors visible.

# Autodoc settings
autodoc_default_options = {
    "members": True,
    "member-order": "bysource",
    "special-members": "__init__",
    "undoc-members": True,
    "exclude-members": "__weakref__",
}

# Mock imports for packages that may not be installed on RTD
autodoc_mock_imports = [
    "fastmcp",
    "scitex",
]

# Autosummary settings
autosummary_generate = True

# Source pages belong to their defining modules. Following root re-export
# aliases makes Sphinx 8 bind a whole module's backlinks to the alias namespace,
# creating targets such as scitex_dataset.build instead of database.build.
viewcode_follow_imported_members = False

# Napoleon settings for numpy/google style docstrings
napoleon_google_docstring = True
napoleon_numpy_docstring = True
napoleon_include_init_with_doc = True
napoleon_include_private_with_doc = True
napoleon_include_special_with_doc = True
napoleon_use_admonition_for_examples = True
napoleon_use_admonition_for_notes = True
napoleon_use_admonition_for_references = True
napoleon_use_ivar = False
napoleon_use_param = True
napoleon_use_rtype = True
napoleon_preprocess_types = False
napoleon_type_aliases = None
napoleon_attr_annotations = True

# Add any paths that contain templates here, relative to this directory.
templates_path = ["_templates"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "to_claude/**"]

# The suffix(es) of source filenames.
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

# -- Options for HTML output -------------------------------------------------

html_theme = "sphinx_rtd_theme"

html_theme_options = {
    "navigation_depth": 4,
    "collapse_navigation": False,
    "sticky_navigation": True,
    "includehidden": True,
    "titles_only": False,
    "prev_next_buttons_location": "bottom",
}

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]
html_css_files = ["navigation.css"]

# RTD-specific configurations
html_title = f"{project} v{release}"
html_short_title = project
html_logo = None  # Add path to logo if available
html_favicon = None  # Add path to favicon if available

# Show "Edit on GitHub" links
html_context = {
    "display_github": True,
    "github_user": "scitex-ai",
    "github_repo": "scitex-dataset",
    "github_version": "main",
    "conf_py_path": "/docs/sphinx/",
}

# MyST parser configuration
myst_enable_extensions = [
    "dollarmath",
    "colon_fence",
    "deflist",
    "html_admonition",
    "html_image",
    "replacements",
    "smartquotes",
    "substitution",
    "tasklist",
]

# -- Options for intersphinx extension ---------------------------------------

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}


def _strip_installed_version(app, ctx, lines):
    """Keep the source release in the page title, not the builder's CLI banner."""
    if ctx.command_path == project and lines and lines[0].startswith(f"{project} (v"):
        lines[0] = lines[0].partition(") — ")[2] or lines[0]


def setup(app):
    from sphinx.transforms import SphinxSmartQuotes, SphinxTransform

    class PreserveCliPunctuation(SphinxTransform):
        """Keep sphinx-click's ordinary text lines usable in a shell."""

        default_priority = SphinxSmartQuotes.default_priority - 1

        def apply(self, **kwargs):
            if self.env.docname == "cli_reference":
                self.document["support_smartquotes"] = False

    app.add_transform(PreserveCliPunctuation)
    app.connect("sphinx-click-process-description", _strip_installed_version)
