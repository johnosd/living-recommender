"""Mapeamento fechado do contrato Gold 1.0.0, independente do produtor/lake."""

from pathlib import Path

CONTRACT_VERSION = "1.0.0"
PROJECT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = PROJECT / "packages/contracts/gold-v1.schema.json"
TABLES = {
    "criteria_catalog": ("criteria.json", ("criterion_id",)),
    "criteria_normalization": ("normalization.json", ("criterion_id", "level", "variant")),
    "data_quality": ("quality.json", ("criterion_id", "level", "variant")),
    "municipality_indicator": ("municipalities/indicators.json", ("dico", "criterion_id", "variant")),
    "parish_indicator": ("parishes/{dico}/indicators.json", ("dicofre", "criterion_id", "variant")),
    "municipality_climate_monthly": ("municipalities/climate-monthly.json", ("dico", "year_month")),
    "rent_by_municipality_typology": ("municipalities/rent.json", ("dico", "typology")),
    "rent_by_parish_typology": ("parishes/{dico}/rent.json", ("dicofre", "typology")),
    "rent_by_district_typology": ("rent/district.json", ("district_or_island", "typology")),
    "rent_by_region_typology": ("rent/region.json", ("source_region", "typology")),
    "municipality": ("territories/municipalities.json", ("dico",)),
    "parish": ("parishes/{dico}/territories.json", ("dicofre",)),
}
ARRAY_COLUMNS = ("levels", "modes", "options", "reference_periods")
DIMENSIONS = {"municipality": "dim_municipality", "parish": "dim_parish"}
RENT_MEASURES = {"custo_aluguel_mediana": ("rent_median", "n_eligible"),
                 "custo_aluguel_m2": ("eur_m2_median", "n_eur_m2")}
CHECKS = ["schema", "keys", "territories", "provenance", "inheritance", "samples", "quality", "roundtrip"]


def table_id(kind):
    return DIMENSIONS.get(kind, "gold_" + kind)


def input_path(kind):
    layer = "silver" if kind in DIMENSIONS else "gold"
    return Path("lake") / layer / table_id(kind) / "data.parquet"
