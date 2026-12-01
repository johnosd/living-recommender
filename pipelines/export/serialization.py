"""Leitura Arrow sem colapsar null/NaN e projeção reversível do contrato."""

import pyarrow.parquet as pq

from pipelines.export.model import ARRAY_COLUMNS, DIMENSIONS, TABLES, input_path
from pipelines.export.validation import (
    decode,
    fail,
    numeric_and_private,
    safe_path,
    schema,
)


def load_tables(root):
    data = {}
    for kind in TABLES:
        try:
            table = pq.read_table(safe_path(root / input_path(kind)))
        except (OSError, ValueError):
            fail("input_missing", kind)
        rows = table.to_pylist()  # Arrow null bitmap distingue null de float NaN válido.
        fields = schema()["$defs"][kind]["properties"]
        expected = set(fields) - {"origin_reference"}
        if kind not in DIMENSIONS and set(table.column_names) != expected:
            fail("schema_invalid", f"columns/{kind}")
        for row in rows:
            if kind in DIMENSIONS:
                for key in list(row):
                    if key not in fields:
                        del row[key]
            if kind == "criteria_catalog":
                for key in ARRAY_COLUMNS:
                    if isinstance(row[key], str):
                        row[key] = decode(row[key])
            numeric_and_private(row)
        data[kind] = rows
    return data


def add_references(data):
    hierarchy = {}
    for row in data["rent_by_municipality_typology"]:
        context = (row["district_or_island"], row["source_region"])
        if row["dico"] in hierarchy and hierarchy[row["dico"]] != context:
            fail("invalid_reference", "hierarchy")
        hierarchy[row["dico"]] = context
    for kind in ("municipality_indicator", "parish_indicator"):
        for row in data[kind]:
            row["origin_reference"] = None
            if row["origin"] != "herdado":
                continue
            level = row["origin_level"]
            if level == "municipio":
                territory = row["dico"]
            elif level in {"distrito", "regiao"}:
                place = hierarchy.get(row["dico"])
                if place is None:
                    fail("invalid_reference", "hierarchy")
                territory = place[0 if level == "distrito" else 1]
            else:
                fail("invalid_reference", "origin_level")
            row["origin_reference"] = {"level": level, "territory": territory,
                                       "criterion_id": row["criterion_id"], "variant": row["variant"]}
    return data
