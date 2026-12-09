"""The DynamoDB wiring: physical table names and the repository's settings."""

from typing import Any

import pytest

from app.common.config import settings
from app.common.db.tables import ALL_TABLES, PUBLIC_CACHE, PUBLIC_CACHE_TABLE, repository


def test_public_cache_create_request_is_the_deployed_shape() -> None:
    """The CreateTable request is the on-demand, string-`pk` table under the prefixed name."""
    assert PUBLIC_CACHE_TABLE.create_table_request("webbpulse-staging") == {
        "TableName": "webbpulse-staging-public-cache",
        "BillingMode": "PAY_PER_REQUEST",
        "KeySchema": [{"AttributeName": "pk", "KeyType": "HASH"}],
        "AttributeDefinitions": [{"AttributeName": "pk", "AttributeType": "S"}],
    }


def test_registry_holds_every_table_once() -> None:
    """The registry lists the public cache table and no logical name twice."""
    names = [spec.logical_name for spec in ALL_TABLES]

    assert names == [PUBLIC_CACHE]


def test_suite_tables_carry_the_ttl(dynamodb_resource: Any) -> None:
    """The table the suite created from the registry has TTL enabled on `ttl`."""
    description = dynamodb_resource.meta.client.describe_time_to_live(TableName=f"webbpulse-test-{PUBLIC_CACHE}")[
        "TimeToLiveDescription"
    ]

    assert description["TimeToLiveStatus"] == "ENABLED"
    assert description["AttributeName"] == "ttl"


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
