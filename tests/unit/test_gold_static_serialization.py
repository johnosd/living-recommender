"""Ausência Arrow, precisão e representação do catálogo são preservadas."""

import math

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from pipelines.export.serialization import load_tables
from pipelines.export.validation import PackageError, canonical, decode
from tests.fixtures.gold.export_static import seed_gold


def test_arrow_null_and_valid_nan_are_distinct_and_precision_roundtrips(tmp_path):
    root = seed_gold(tmp_path / "data")
    path = root / "lake/gold/gold_municipality_indicator/data.parquet"
    table = pq.read_table(path)
    rows = table.to_pylist()
    assert any(row["value"] is None for row in rows)
    normalized = load_tables(root)
    assert normalized["criteria_catalog"][0]["source_ids"] == "idealista"
    assert isinstance(normalized["criteria_catalog"][0]["levels"], list)
    value = math.nextafter(1.234567890123456, math.inf)
    assert decode(canonical({"x": value}))["x"] == value
    rows[0]["value"] = float("nan")
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), path)
    assert pq.read_table(path).column("value")[0].is_valid
    with pytest.raises(PackageError, match="nonfinite_number"):
        load_tables(root)


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), 9007199254740992])
def test_unrepresentable_numbers_fail_without_null_or_zero_substitution(value):
    with pytest.raises(PackageError):
        canonical({"x": value})
