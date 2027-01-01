"""Check documentation identity in a genuinely uninstalled interpreter."""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import tomllib

ROOT = Path(__file__).resolve().parents[2]
GUIDES = ROOT / "src/scitex_dataset/_skills/scitex-dataset"


async def _server_tool_names():
    from fastmcp import Client

    from scitex_dataset._mcp.server import mcp

    async with Client(mcp) as client:
        return {tool.name for tool in await client.list_tools()}


def test_mcp_reference_matches_standalone_server():
    # Arrange
    reference = (GUIDES / "11_mcp-tools.md").read_text(encoding="utf-8")
    names = re.findall(r"^\| `(\w+)` \|", reference, re.MULTILINE)
    # Act
    registered = asyncio.run(_server_tool_names())
    # Assert
    assert sorted(names) == sorted(registered)


@pytest.mark.parametrize(
    "page, heading",
    [(ROOT / "README.md", "<strong>MCP Server"), (GUIDES / "SKILL.md", "## MCP Tools")],
)
def test_mcp_examples_use_registered_names(page, heading):
    # Arrange
    reference = (GUIDES / "11_mcp-tools.md").read_text(encoding="utf-8")
    table = (
        page.read_text(encoding="utf-8").split(heading, 1)[1].split("| Tool |", 1)[1]
    )
    pattern = r"^\| `(\w+)` \|"
    # Act
    examples = set(re.findall(pattern, table.split("\n\n", 1)[0], re.MULTILINE))
    names = set(re.findall(pattern, reference, re.MULTILINE))
    # Assert
    assert examples and examples <= names


def test_catalog_guides_cover_registered_sources():
    # Arrange
    from scitex_dataset._sources import CATALOG_SOURCES

    sources = (GUIDES / "14_data-sources.md").read_text(encoding="utf-8")
    api = (GUIDES / "03_python-api.md").read_text(encoding="utf-8")
    # Act
    examples = sources.split("## Catalog sources")[1].split("## On-demand")[0]
    missing = [
        name
        for name in CATALOG_SOURCES
        if not re.search(rf"\b{name}\b", examples) or f"{name}_fetch" not in api
    ]
    # Assert
    assert not missing and f"{len(CATALOG_SOURCES)} catalog sources" in sources


def test_cli_guide_lists_visible_utilities():
    # Arrange
    from scitex_dataset._cli import main
    from scitex_dataset._sources import SOURCE_INFO

    guide = (GUIDES / "04_cli-reference.md").read_text(encoding="utf-8")
    domains = {source["domain"] for source in SOURCE_INFO.values()}
    # Act
    utilities = {
        name for name, cmd in main.commands.items() if not cmd.hidden
    } - domains
    table = guide.split("## Top-level groups")[1].split("## Legacy aliases")[0]
    # Assert
    assert utilities <= set(re.findall(r"\| `([\w-]+)` \|", table))


@pytest.mark.parametrize("section", ["scitex-dataset", "scitex-dataset-mcp"])
def test_readme_links_to_command_sections(section):
    # Arrange
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    page = "cli_reference.html"
    reference = ROOT / "src/scitex_dataset/_sphinx_html" / page
    url = f"https://scitex-dataset.readthedocs.io/en/latest/{page}#{section}"
    # Act
    linked = f"]({url})" in readme
    present = f'id="{section}"' in reference.read_text(encoding="utf-8")
    # Assert
    assert linked and present


def test_readme_quick_start_prints_documented_output(tmp_path):
    # Arrange
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("\n## Quick Start\n", 1)[1].split("\n## ", 1)[0]
    example = tmp_path / "example.py"
    example.write_text(section.split("```python\n", 1)[1].split("```", 1)[0])
    expected = section.split("```text\n", 1)[1].split("```", 1)[0]
    # Act
    result = subprocess.run(
        [sys.executable, "example.py"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
        capture_output=True,
        text=True,
    )
    # Assert
    assert result.stdout == expected


@pytest.fixture
def isolated_configuration(tmp_path):
    """Read the real config without site packages or the checkout as cwd."""
    code = (
        "import json,runpy,sys; "
        "config=runpy.run_path(sys.argv[1]); "
        "print(json.dumps({'release':config['release'],'root':sys.path[0]}))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", code, str(ROOT / "docs/sphinx/conf.py")],
        cwd=tmp_path,
        env={"PATH": os.defpath, "LANG": "C.UTF-8"},
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return json.loads(result.stdout)


def test_uninstalled_documentation_uses_declared_source_version(isolated_configuration):
    # Arrange
    expected = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
        "version"
    ]
    # Act
    observed = isolated_configuration["release"]
    # Assert
    assert observed == expected


def test_documentation_import_root_is_independent_of_cwd(isolated_configuration):
    # Arrange
    expected = str(ROOT / "src")
    # Act
    observed = isolated_configuration["root"]
    # Assert
    assert observed == expected


def test_shipped_documentation_identifies_its_source_version():
    # Arrange
    expected = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
        "version"
    ]
    options = ROOT / "src/scitex_dataset/_sphinx_html/_static/documentation_options.js"
    # Act
    observed = re.search(r"\bVERSION:\s*(['\"])([^'\"]+)\1", options.read_text())
    # Assert
    assert observed is not None and observed.group(2) == expected


@pytest.mark.parametrize(
    "command",
    [
        "neuroscience-openneuro-fetch",
        "biology-geo-fetch",
        "completion-install",
    ],
)
def test_shipped_cli_reference_contains_rendered_commands(command):
    # Arrange
    reference = ROOT / "src/scitex_dataset/_sphinx_html/cli_reference.html"
    # Act
    anchors = set(re.findall(r'id="([^"]+)"', reference.read_text()))
    # Assert
    assert "scitex-dataset-" + command in anchors


def test_cli_reference_omits_build_environment_version():
    # Arrange
    reference = ROOT / "src/scitex_dataset/_sphinx_html/cli_reference.html"
    # Act
    description = (
        reference.read_text(encoding="utf-8")
        .split('<section id="scitex-dataset">', 1)[1]
        .split("<p>", 1)[1]
        .split("</p>", 1)[0]
    )
    # Assert
    assert description.startswith("scitex-dataset — ")


def test_documentation_excludes_build_cache_and_fonts():
    # Arrange
    bundle = ROOT / "src/scitex_dataset/_sphinx_html"
    fonts = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
    # Act
    unexpected = [
        path.relative_to(bundle)
        for path in bundle.rglob("*")
        if path.name in {".buildinfo", ".doctrees"}
        or path.suffix.lower() in fonts
        or (path.is_file() and "fonts" in path.relative_to(bundle).parts)
    ]
    # Assert
    assert not unexpected


def test_shipped_manual_loads_navigation_without_icon_fonts():
    # Arrange
    bundle = ROOT / "src/scitex_dataset/_sphinx_html"
    css = (bundle / "_static/navigation.css").read_text(encoding="utf-8")
    # Act
    missing = [
        page.relative_to(bundle)
        for page in bundle.rglob("*.html")
        if "_static/navigation.css" not in page.read_text(encoding="utf-8")
    ]
    # Assert
    assert (missing, 'content: "Menu"' in css) == ([], True)
