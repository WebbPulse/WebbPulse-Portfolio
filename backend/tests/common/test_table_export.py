"""`terraform/dynamodb_tables.json` is generated from `ALL_TABLES`, so it cannot drift.

Terraform provisions the tables from that file. When this fails, regenerate it from
`backend/` with `uv run webbpulse-tables export-json --specs app.common.db.tables:ALL_TABLES
--out ../terraform/dynamodb_tables.json` rather than editing the JSON.
"""

import json
from pathlib import Path
from typing import Final

from webbpulse.ops.tables import render_table_definitions

from app.common.db.tables import ALL_TABLES

EXPORTED: Final = Path(__file__).resolve().parents[3] / "terraform" / "dynamodb_tables.json"


def test_the_exported_tables_match_the_declarations() -> None:
    """The committed JSON is byte for byte what the exporter renders today."""
    assert EXPORTED.read_text(encoding="utf-8") == render_table_definitions(ALL_TABLES), (
        "terraform/dynamodb_tables.json is out of date with app.common.db.tables:ALL_TABLES; "
        "regenerate it with webbpulse-tables export-json"
    )


def test_every_declared_table_is_exported_with_its_keys() -> None:
    """Each spec appears once in the export with its partition key and TTL."""
    exported = json.loads(EXPORTED.read_text(encoding="utf-8"))

    assert set(exported) == {spec.logical_name for spec in ALL_TABLES}
    for spec in ALL_TABLES:
        assert exported[spec.logical_name]["hash_key"] == spec.partition_key.name
        assert exported[spec.logical_name]["ttl_attribute"] == spec.ttl_attribute
