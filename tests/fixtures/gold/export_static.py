"""Fixture 014 travada: reutiliza o produtor e o seed existentes, sem dbt/rede."""

import hashlib
import json
import shutil

import pyarrow.parquet as pq

from pipelines.gold.prepare import prepare_gold
from tests.fixtures.gold.ci_seed import seed

TABLES = {
    "criteria_catalog": "gold_criteria_catalog",
    "criteria_normalization": "gold_criteria_normalization",
    "data_quality": "gold_data_quality",
    "municipality_indicator": "gold_municipality_indicator",
    "parish_indicator": "gold_parish_indicator",
    "climate_monthly": "gold_municipality_climate_monthly",
    "rent_municipality": "gold_rent_by_municipality_typology",
    "rent_parish": "gold_rent_by_parish_typology",
    "rent_district": "gold_rent_by_district_typology",
    "rent_region": "gold_rent_by_region_typology",
}


def seed_gold(root):
    seed(root)
    prepared = root / "prepared-fixture"
    prepare_gold(root, prepared, criteria_path=root / "criteria.yml", processed_at_utc="2026-11-30T00:00:00Z")
    for source, target in TABLES.items():
        destination = root / "lake/gold" / target / "data.parquet"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(prepared / f"{source}.parquet", destination)
    return root


def rows(root, table):
    return pq.read_table(root / "lake/gold" / table / "data.parquet").to_pylist()


def digest(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def document_examples(root):
    indicators = rows(root, "gold_municipality_indicator")
    own = dict(next(r for r in indicators if r["criterion_id"] == "cultura_cinemas_10k" and r["dico"] == "0102"))
    own["origin_reference"] = None
    missing = dict(next(r for r in indicators if r["value"] is None))
    missing["origin_reference"] = None
    inherited = dict(next(r for r in indicators if r["origin"] == "herdado"))
    inherited["origin_reference"] = {"level": "distrito", "territory": "Aveiro",
                                      "criterion_id": inherited["criterion_id"], "variant": inherited["variant"]}
    pending = dict(next(r for r in rows(root, "gold_criteria_catalog") if r["status"] == "fonte_pendente"))
    for field in ("levels", "modes", "options", "source_ids", "dataset_ids", "license_ids", "attributions",
                  "usage_restrictions", "reference_periods"):
        if isinstance(pending[field], str):
            pending[field] = json.loads(pending[field])
    return own, missing, inherited, pending
