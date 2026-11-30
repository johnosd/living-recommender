"""Dados sintéticos e colaboradores públicos para os cinco contratos 013."""

import hashlib
import json
from pathlib import Path

import duckdb
import pandas as pd

from pipelines.collectors.idealista.reprocess import ReprocessSteps
from tests.contracts.test_idealista_import_contract import listing, write_file

MONTH = "2026-11"
NOW = "2026-11-28T12:50:00Z"


def capture_source(base):
    source = Path(base) / "source"
    first = write_file(source, "Porto-Paginas1.json", [listing("101")])
    second = write_file(source, "Lisboa-Paginas1.json", [listing("102"), listing("103")])
    write_file(source, "backup/Porto-Paginas1.json", [listing("old")])
    record = Path(base) / "record.json"
    record.write_text(json.dumps({
        "schemaVersion": 1, "sessionId": "synthetic-session", "yearMonth": "202611",
        "generatedAt": NOW, "areas": [], "items": [
            {"path": "porto", "distrito": "Porto", "concelho": "Porto", "freguesia": None,
             "url": "https://example.invalid/porto", "state": "completo", "declaredTotal": 1,
             "obtained": 1, "pages": 1, "file": first.name},
            {"path": "lisboa", "distrito": "Lisboa", "concelho": "Lisboa", "freguesia": None,
             "url": "https://example.invalid/lisboa", "state": "limitado", "declaredTotal": 3,
             "obtained": 2, "pages": 1, "file": second.name},
            {"path": "vazio", "distrito": "Porto", "concelho": "Vazio", "freguesia": None,
             "url": "https://example.invalid/vazio", "state": "sem_anuncios", "declaredTotal": 0,
             "obtained": 0, "pages": 1, "file": None},
        ]}, ensure_ascii=False), encoding="utf-8")
    return source, record


def digests(root):
    root = Path(root)
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


def seed_outputs(root):
    root = Path(root)
    outputs = {
        "lake/bronze/idealista_occurrences/data.parquet": b"old-occurrences",
        "lake/silver/idealista_listings/data.parquet": b"old-listings",
        "lake/bronze/idealista_reports/report.md": b"old-report",
        "lake/gold/gold_rent_by_municipality_typology/data.parquet": b"old-gold",
        "catalog.duckdb": b"old-catalog",
        "lake/bronze/stg_observation/data.parquet": b"protected-observations",
        "lake/silver/dim_municipality/data.parquet": b"protected-dimension",
        "raw/source=idealista/historic.json": b"immutable-history",
    }
    for relative, payload in outputs.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    return root


def build_steps(*, fail_catalog=False):
    def idealista(candidate):
        rows = pd.DataFrame({"listing_id": ["new"], "snapshot_month": [MONTH], "dico": ["1312"]})
        for relative in ("lake/bronze/idealista_occurrences", "lake/silver/idealista_listings"):
            folder = candidate / relative
            folder.mkdir(parents=True, exist_ok=True)
            rows.to_parquet(folder / "data.parquet", index=False)
        reports = candidate / "lake/bronze/idealista_reports"
        reports.mkdir(parents=True, exist_ok=True)
        (reports / "report.md").write_text("captura nova; cobertura parcial declarada", encoding="utf-8")

    def gold(candidate):
        # Colaborador de teste: a correção estatística já tem contratos 011/012.
        folder = candidate / "lake/gold/gold_rent_by_municipality_typology"
        folder.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"dico": ["1312"], "typology": ["ALL"], "n_eligible": [10],
                      "rent_median": [900.0], "reference_level": ["municipio"]}).to_parquet(
                          folder / "data.parquet", index=False)

    def catalog(candidate, destination):
        if fail_catalog:
            raise OSError("synthetic catalog unavailable")
        path = (destination / "lake/silver/idealista_listings/data.parquet").as_posix().replace("'", "''")
        with duckdb.connect(str(candidate / "catalog.duckdb")) as connection:
            connection.execute("create schema silver")
            connection.execute(f"create view silver.idealista_listings as select * from read_parquet('{path}')")

    return ReprocessSteps(idealista=idealista, gold=gold, catalog=catalog)
