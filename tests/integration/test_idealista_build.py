"""Integração local: importação, dbt, promoção e preservação da base vigente."""

import hashlib
import json

import pandas as pd
import pytest

from pipelines.cli import build_idealista as module
from pipelines.collectors._shared.catalog import load_catalog
from pipelines.collectors._shared.storage import LocalStorage
from pipelines.collectors.idealista.snapshot import IdealistaError, import_snapshot
from tests.fixtures.idealista.ci_seed import seed

OUTPUTS = ("lake/bronze/idealista_occurrences/data.parquet", "lake/silver/idealista_listings/data.parquet",
           "lake/bronze/idealista_reports/summary.json", "lake/bronze/idealista_reports/coverage.csv",
           "lake/bronze/idealista_reports/duplicates.csv", "lake/bronze/idealista_reports/report.md",
           "lake/bronze/idealista_reports/statistics.json", "lake/bronze/idealista_reports/municipality_stats.csv",
           "lake/bronze/idealista_reports/municipality_typology_stats.csv", "lake/bronze/idealista_reports/regional_stats.csv")


def digests(root):
    return {relative: hashlib.sha256((root / relative).read_bytes()).hexdigest() for relative in OUTPUTS}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("idealista")
    seed(root, prepare=False)
    result = module.build_idealista(root, snapshot_month="2025-08")
    return root, result


def test_dbt_build_and_reports_match_the_manual_snapshot(built):
    root, result = built
    assert result["unique_listings"] == 4 and result["records"] == 5
    frame = pd.read_parquet(root / OUTPUTS[1]).set_index("listing_id")
    assert len(frame) == 4 and frame.index.is_unique
    assert frame.loc["101", "asking_rent_eur"] == 1200 and frame.loc["101", "duplicate_count"] == 1
    assert frame.loc["103", "dicofre"] == "110601"


    assert pd.isna(frame.loc["104", "dico"]) and frame.loc["104", "locality_level"] == "regiao"
    assert frame["collected_at_utc"].isna().all()
    assert len(pd.read_parquet(root / OUTPUTS[0])) == 5
    coverage = pd.read_csv(root / OUTPUTS[3], sep=";", dtype=str)
    assert coverage.loc[coverage.territory == "0101", "listings"].item() == "0"
    assert json.loads((root / OUTPUTS[2]).read_text(encoding="utf-8"))["snapshot_month"] == "2025-08"
    statistics = json.loads((root / OUTPUTS[6]).read_text(encoding="utf-8"))
    assert statistics["lot"]["n_listings"] == 4 and statistics["lot"]["median_eur"] is None
    assert "amostra insuficiente" in (root / OUTPUTS[5]).read_text(encoding="utf-8")
    for key in ("municipality_stats", "municipality_typology_stats"):
        csv = pd.read_csv(root / f"lake/bronze/idealista_reports/{key}.csv", sep=";", dtype={"dico": str})
        assert csv.n_listings.sum() == sum(row["n_listings"] for row in statistics[key]) == 3
        assert csv.n_eligible.sum() == sum(row["n_eligible"] for row in statistics[key])
        assert csv.median_eur.isna().all() and all(row["median_eur"] is None for row in statistics[key])
    assert "### Por município e tipologia" in (root / OUTPUTS[5]).read_text(encoding="utf-8")


def test_dbt_failure_preserves_every_previous_output_and_other_sources(built, monkeypatch):
    root, _ = built
    before = digests(root)
    dimension = root / "lake/silver/dim_municipality/data.parquet"
    dim_before = dimension.read_bytes()

    def fail(*args):
        raise IdealistaError("dbt falhou propositalmente")

    monkeypatch.setattr(module, "_run_dbt", fail)
    with pytest.raises(IdealistaError, match="dbt"):
        module.build_idealista(root, snapshot_month="2025-08")
    assert before == digests(root) and dim_before == dimension.read_bytes()
    assert not list((root / ".build/idealista").iterdir())


def test_tampered_raw_cannot_replace_previous_outputs(built):
    root, _ = built
    before = digests(root)
    raw = next((root / "raw").rglob("*.json"))
    original = raw.read_bytes()
    try:
        raw.write_text("[]", encoding="utf-8")
        with pytest.raises(IdealistaError, match="checksum"):
            module.build_idealista(root, snapshot_month="2025-08")
        assert before == digests(root)
    finally:
        raw.write_bytes(original)


def test_cli_errors_and_output_are_console_safe(built, capsys):
    root, _ = built
    assert module.main(["--root", str(root), "--snapshot-month", "2025-09"]) == 1
    capsys.readouterr().err.encode("cp1252")


def test_an_empty_snapshot_is_reported_as_zero_without_phantom_listings(tmp_path):
    root = tmp_path / "lake"
    seed(root, prepare=False)
    source = tmp_path / "empty-source"
    source.mkdir()
    (source / "Porto.json").write_text("[]", encoding="utf-8")
    import_snapshot(load_catalog(), storage=LocalStorage(root), directory=source,
                    snapshot_month="2025-08", run_id="zero", imported_at_utc="2026-11-13T13:00:00Z")
    result = module.build_idealista(root, snapshot_month="2025-08")
    assert result["unique_listings"] == 0 and result["records"] == 0
    assert len(pd.read_parquet(root / OUTPUTS[0])) == len(pd.read_parquet(root / OUTPUTS[1])) == 0
    statistics = json.loads((root / OUTPUTS[6]).read_text(encoding="utf-8"))
    assert statistics["lot"]["n_eligible"] == 0 and statistics["lot"]["median_eur"] is None
    assert statistics["municipality_typology_stats"] == []
    assert len(statistics["municipality_stats"]) == result["municipalities_expected"]
    assert all(row["n_listings"] == row["n_eligible"] == 0 and row["median_eur"] is None
               for row in statistics["municipality_stats"])


def test_territorial_audit_has_one_decision_per_occurrence_and_field(built):
    root, result = built
    frame = pd.read_parquet(root / "lake/silver/idealista_territory_resolution/data.parquet")
    assert len(frame) == result["records"] * 4
    assert not frame.duplicated(["source_run_id", "relative_path", "source_row", "field"]).any()
    assert frame.loc[frame.accepted_code.notna(), "status"].isin(["declared_valid", "recovered_validated"]).all()


def test_standalone_ci_fixture_builds_every_idealista_model(tmp_path):
    root = tmp_path / "ci"
    seed(root)
    module._run_dbt(root, root / "lake/silver")
    audit = pd.read_parquet(root / "lake/silver/idealista_territory_resolution/data.parquet")
    assert len(audit) == 20
    results = json.loads((root / "dbt-target/run_results.json").read_text(encoding="utf-8"))["results"]
    assert results and all(result["status"] in {"success", "pass"} for result in results)
