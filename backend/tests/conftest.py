"""Shared fixtures: a mocked AWS environment with the tables this backend owns."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

pytest_plugins = ["webbpulse.testing"]
"""The package's own fixtures, which is where `primary_keys_only` comes from."""

os.environ.update(
    {
        "TESTING": "1",
        "DYNAMODB_TABLE_PREFIX": "webbpulse-test",
        "ENVIRONMENT": "test",
        "LOG_LEVEL": "WARNING",
    }
)
os.environ.pop("APP_SECRETS_ARN", None)
os.environ.pop("DYNAMODB_ENDPOINT_URL", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from webbpulse.testing import create_table  # noqa: E402

from app.common.config import settings  # noqa: E402
from app.common.db.tables import ALL_TABLES, table_definition  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Iterator

    from webbpulse.testing import CheckedKey


def create_all_tables(resource: Any, prefix: str = settings.DYNAMODB_TABLE_PREFIX) -> None:
    """Create every table this backend owns from its registry spec, TTL included where there is one.

    Args:
        resource: The mocked DynamoDB service resource to create the tables in.
        prefix: The environment's table prefix.
    """
    for entity, ttl_attribute in ALL_TABLES:
        definition = table_definition(prefix, entity)
        create_table(resource, definition["TableName"], ttl_attribute=ttl_attribute, request=definition)


@pytest.fixture(autouse=True)
def _primary_keys_only(primary_keys_only: list[CheckedKey]) -> list[CheckedKey]:
    """Hold every moto test to DynamoDB's exact primary key rule."""
    return primary_keys_only


@pytest.fixture(autouse=True)
def aws_tables(dynamodb_resource: Any) -> Iterator[None]:
    """Run each test against freshly created tables in the package's mocked AWS."""
    create_all_tables(dynamodb_resource)
    yield


@pytest.fixture
def client():
    """The whole surface in one process, built from the domain routers."""
    from app.common.composition.app import build_app

    with TestClient(build_app()) as test_client:
        yield test_client
