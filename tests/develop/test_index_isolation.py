"""Check the provider choice without opening a database connection."""

import pytest
from scitex_dev.store.testing import ephemeral_cluster_dsn, writable_dsn

from tests.conftest import _index_cluster


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"SCITEX_STORE_DSN": "postgresql://shared.invalid/db"},
        {"GITHUB_ACTIONS": "false", "SCITEX_STORE_DSN": "dbname=shared"},
    ],
)
def test_local_index_uses_private_cluster(env):
    # Arrange
    expected = ephemeral_cluster_dsn
    # Act
    provider = _index_cluster(env)
    # Assert
    assert provider is expected


def test_github_index_uses_test_service():
    # Arrange
    env = {"GITHUB_ACTIONS": "true", "SCITEX_STORE_DSN": "dbname=test"}
    # Act
    provider = _index_cluster(env)
    # Assert
    assert provider is writable_dsn
