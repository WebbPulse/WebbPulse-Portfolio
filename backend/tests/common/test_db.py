"""The DynamoDB wiring: physical table names and the repository's settings."""

from typing import Any

import pytest

from app.common.config import settings
from app.common.db.client import repository
from app.common.db.tables import PUBLIC_CACHE, table_definition


def test_table_definition_names_the_table_under_the_prefix() -> None:
    """The CreateTable spec carries the prefixed physical name and the registry's key schema."""
    spec = table_definition("webbpulse-staging", PUBLIC_CACHE)

    assert spec["TableName"] == "webbpulse-staging-public-cache"
    assert spec["KeySchema"] == [{"AttributeName": "pk", "KeyType": "HASH"}]


def test_repository_targets_the_configured_prefix() -> None:
    """The repository resolves the physical table under the settings' prefix."""
    assert repository(PUBLIC_CACHE).table_name == f"{settings.DYNAMODB_TABLE_PREFIX}-{PUBLIC_CACHE}"


def test_repository_reads_and_writes_the_mocked_table(dynamodb_resource: Any) -> None:
    """An item written through the repository is in the table the suite created."""
    repository(PUBLIC_CACHE).put({"pk": "probe", "value": 1})

    stored = dynamodb_resource.Table(f"webbpulse-test-{PUBLIC_CACHE}").get_item(Key={"pk": "probe"})["Item"]
    assert stored == {"pk": "probe", "value": 1}


def test_repository_follows_a_changed_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    """A changed endpoint setting reaches the next repository without a cache reset."""
    monkeypatch.setattr(settings, "DYNAMODB_ENDPOINT_URL", "http://localhost:8001")

    table = repository(PUBLIC_CACHE).table

    assert table.meta.client.meta.endpoint_url == "http://localhost:8001"
