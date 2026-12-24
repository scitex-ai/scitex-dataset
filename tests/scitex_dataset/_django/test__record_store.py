#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# File: tests/scitex_dataset/_django/test__record_store.py

"""Which record store the providers read, and what the page says without one."""

from __future__ import annotations

import sys

import pytest
from conftest import get
from django.test import override_settings

from scitex_dataset._django._record_store import host_record_store

STORES = "_dataset_test_host.PerProjectStores"


def test_a_host_without_project_stores_reports_no_error():
    # Arrange
    project = "owner/alpha"
    # Act
    answer = host_record_store(None, project)
    # Assert
    assert answer == (None, None)


@override_settings(SCITEX_PROJECT_STORE=STORES)
def test_the_store_of_the_project_is_passed_on():
    # Arrange
    project = "owner/alpha"
    # Act
    routing, error = host_record_store(None, project)
    # Assert
    assert (routing["project_scope"], error) == ("owner/alpha", None)


@override_settings(SCITEX_PROJECT_STORE=STORES)
def test_a_project_without_a_store_gets_the_reason():
    # Arrange
    project = "owner/beta"
    # Act
    answer = host_record_store(None, project)
    # Assert
    assert answer == (None, "Private store is not configured")


@pytest.fixture
def installed_provider(tmp_path_factory):
    """A provenance provider installed as a distribution of its own."""
    site = tmp_path_factory.mktemp("site")
    info = site / "fixture_readers-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: fixture-readers\nVersion: 1.0\n")
    (info / "entry_points.txt").write_text(
        "[scitex.dataset.provenance]\nfixture = fixture_readers:Readers\n"
    )
    (site / "fixture_readers.py").write_text(
        "class Readers:\n"
        "    name = 'fixture'\n"
        "    contract_version = '1.1.0'\n"
        "    def readers(self, project_root, paths, *, store=None):\n"
        "        return {}\n"
    )
    sys.path.insert(0, str(site))
    yield "fixture"
    sys.path.remove(str(site))
    sys.modules.pop("fixture_readers", None)


def test_the_page_of_an_empty_project_says_nothing_was_looked_up(
    client, hub, installed_provider
):
    # Arrange
    url = "/apps/dataset/project/?project=owner/alpha"
    # Act
    page = get(client, url, "owner").content.decode()
    # Assert
    assert "<strong>fixture</strong>: installed, nothing to look up yet" in page


@override_settings(SCITEX_PROJECT_STORE="_dataset_test_host.NoStores")
def test_the_page_shows_why_the_project_has_no_store(client, hub, installed_provider):
    # Arrange
    url = "/apps/dataset/project/?project=owner/alpha"
    # Act
    page = get(client, url, "owner").content.decode()
    # Assert
    assert "Private store is not configured" in page


# EOF
