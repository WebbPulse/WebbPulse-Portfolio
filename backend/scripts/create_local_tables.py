"""Create every DynamoDB table locally, with its TTL attribute where it has one."""

import argparse
import os
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from webbpulse.dynamodb import create_tables  # noqa: E402

from app.common.db.tables import ALL_TABLES  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Parse the prefix, endpoint and region for the local DynamoDB.

    Returns:
        The parsed `prefix`, `endpoint_url` and `region`.
    """
    parser = argparse.ArgumentParser(description="Create DynamoDB tables locally")
    parser.add_argument(
        "--prefix",
        default=os.environ.get("DYNAMODB_TABLE_PREFIX", "webbpulse-development"),
    )
    parser.add_argument(
        "--endpoint-url",
        default=os.environ.get("DYNAMODB_ENDPOINT_URL", "http://localhost:8001"),
    )
    parser.add_argument("--region", default=os.environ.get("AWS_DEFAULT_REGION", "us-west-2"))
    return parser.parse_args()


def create_local_tables(prefix: str, endpoint_url: str, region: str) -> list[str]:
    """Create any missing table and enable its TTL attribute against DynamoDB Local.

    Existing tables are left alone, so the script is safe to rerun. An AWS endpoint is
    refused by `create_tables`, since deployed tables belong to Terraform.

    Args:
        prefix: The environment's table prefix.
        endpoint_url: The DynamoDB Local endpoint.
        region: The region the client signs for.

    Returns:
        The physical names of the tables this run created.
    """
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "local")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "local")
    client = boto3.client("dynamodb", endpoint_url=endpoint_url, region_name=region)
    created = create_tables(client, ALL_TABLES, prefix)
    for spec in ALL_TABLES:
        name = spec.table_name(prefix)
        print(f"{'created' if name in created else 'exists '} {name}")
    return created


if __name__ == "__main__":
    args = parse_args()
    create_local_tables(args.prefix, args.endpoint_url, args.region)
