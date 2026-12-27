"""Every DynamoDB table this backend owns, and the repository wiring over them.

One registry of `webbpulse.dynamodb.TableSpec`, so the test suite, `webbpulse-tables
create-local` and Terraform, through the exported `terraform/dynamodb_tables.json`,
describe the same shapes.
"""

from typing import Final

from webbpulse.dynamodb import KeyAttribute, Repository, TableSpec

from app.common.config import settings

PUBLIC_CACHE: Final = "public-cache"
"""The public domain's cache table, keyed by a string `pk` with a `ttl`. It holds
computed public data such as the live system figures."""

TTL_ATTRIBUTE: Final = "ttl"

PUBLIC_CACHE_TABLE: Final = TableSpec(
    PUBLIC_CACHE,
    partition_key=KeyAttribute("pk"),
    ttl_attribute=TTL_ATTRIBUTE,
)
"""The public cache table's keys and TTL."""

ALL_TABLES: Final[tuple[TableSpec, ...]] = (PUBLIC_CACHE_TABLE,)
"""Every table this backend owns, in creation order. The suite passes it to
`webbpulse.dynamodb.create_tables`, and `webbpulse-tables` reads it as
`app.common.db.tables:ALL_TABLES` for `create-local` and `export-json`."""


def repository(entity: str) -> Repository:
    """The repository for one entity's table, under the configured prefix and endpoint.

    The settings are read on every call and the boto3 resource behind it is the package's
    cached one, keyed by endpoint, so a changed endpoint or prefix takes effect without a reset.

    Args:
        entity: The logical table name of one spec in `ALL_TABLES`.

    Returns:
        A repository over the physical table, pointed at DynamoDB Local when
        `DYNAMODB_ENDPOINT_URL` is set.
    """
    return Repository(
        entity,
        prefix=settings.DYNAMODB_TABLE_PREFIX,
        endpoint_url=settings.DYNAMODB_ENDPOINT_URL,
    )
