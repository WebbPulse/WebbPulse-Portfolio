"""Wiring from this backend's settings to the shared webbpulse DynamoDB repository."""

from webbpulse.dynamodb import Repository

from ..config import settings


def repository(entity: str) -> Repository:
    """The repository for one entity's table, under the configured prefix and endpoint.

    The settings are read on every call and the boto3 resource behind it is the package's
    cached one, keyed by endpoint, so a changed endpoint or prefix takes effect without a reset.

    Args:
        entity: The logical table name, one of the names in `tables.TABLES`.

    Returns:
        A repository over the physical table, pointed at DynamoDB Local when
        `DYNAMODB_ENDPOINT_URL` is set.
    """
    return Repository(
        entity,
        prefix=settings.DYNAMODB_TABLE_PREFIX,
        endpoint_url=settings.DYNAMODB_ENDPOINT_URL,
    )
