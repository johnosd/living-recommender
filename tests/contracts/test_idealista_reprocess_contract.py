"""Cinco contratos públicos 013, offline; helpers deste arquivo também são travados."""

import json

import duckdb
import pandas as pd
import pytest

from pipelines.collectors._shared.catalog import load_catalog
from pipelines.collectors._shared.storage import LocalStorage
from pipelines.collectors.idealista.capture import import_capture
from pipelines.collectors.idealista.enrichment import run_pilot
from pipelines.collectors.idealista.reprocess import reprocess_snapshot
from pipelines.collectors.idealista.snapshot import IdealistaError
from tests.fixtures.idealista.reprocess import (
    MONTH,
    NOW,
    build_steps,
    capture_source,
    digests,
    seed_outputs,
)


def test_us1_receipts_select_new_files_preserve_empty_and_limited_and_unchanged(tmp_path):
    # US1/AC1-2; FR-001..004; Constitution III/V.
    source, record = capture_source(tmp_path)
    before = digests(source)
    root = tmp_path / "lake"
    options = {"storage": LocalStorage(root), "directory": source, "collection_record": record,
               "snapshot_month": MONTH, "imported_at_utc": NOW}
    result = import_capture(load_catalog(), run_id="one", **options)
    assert result["status"] == "changed" and result["records"] == 3
    assert {f["relative_path"] for f in result["files"]} == {"Porto-Paginas1.json", "Lisboa-Paginas1.json"}
    assert result["collection"]["states"] == {"completo": 1, "limitado": 1, "sem_anuncios": 1}
    assert result["collection"]["excluded_files"] == ["backup/Porto-Paginas1.json"]
    assert (root / result["collection"]["raw_key"]).read_bytes() == record.read_bytes()
    for entry in result["files"]:
        assert (root / entry["key"]).read_bytes() == (source / entry["relative_path"]).read_bytes()
    raw_before = digests(root / "raw")
    repeated = import_capture(load_catalog(), run_id="two", **options)
    assert repeated["status"] == "unchanged" and repeated["source_run_id"] == "one"
    assert digests(root / "raw") == raw_before and digests(source) == before


def test_us1_inconsistent_receipt_is_rejected_before_committing_raw(tmp_path):
    # US1/AC2; FR-002/003; erro técnico não é vazio legítimo.
    source, record = capture_source(tmp_path)
    data = json.loads(record.read_text(encoding="utf-8"))
    data["items"][0]["obtained"] = 9
    record.write_text(json.dumps(data), encoding="utf-8")
    root = tmp_path / "lake"
    with pytest.raises(IdealistaError, match="registro|recibo|contagem"):
        import_capture(load_catalog(), storage=LocalStorage(root), directory=source, collection_record=record,
                       snapshot_month=MONTH, run_id="bad", imported_at_utc=NOW)
    assert not list((root / "raw").rglob("*"))
    manifests = list((root / "manifests/idealista").glob("*.json"))
    assert all(json.loads(path.read_text(encoding="utf-8"))["status"] != "changed" for path in manifests)


def test_us2_reprocess_commits_coherent_outputs_catalog_and_preserves_neighbors(tmp_path):
    # US2/AC1-2; FR-011/014/015/016; colaboradores públicos, não detalhes internos.
    root = seed_outputs(tmp_path / "lake")
    protected = {p: digest for p, digest in digests(root).items()
                 if p.startswith(("raw/", "lake/bronze/stg_observation/", "lake/silver/dim_municipality/"))}
    result = reprocess_snapshot(root, snapshot_month=MONTH, run_id="review", steps=build_steps())
    assert result["status"] == "completed" and result["snapshot_month"] == MONTH
    assert pd.read_parquet(root / "lake/silver/idealista_listings/data.parquet").listing_id.tolist() == ["new"]
    gold = pd.read_parquet(root / "lake/gold/gold_rent_by_municipality_typology/data.parquet")
    assert gold.rent_median.tolist() == [900.0] and gold.reference_level.tolist() == ["municipio"]
    with duckdb.connect(str(root / "catalog.duckdb"), read_only=True) as connection:
        assert connection.execute("select listing_id from silver.idealista_listings").fetchall() == [("new",)]
    assert all(digests(root)[p] == digest for p, digest in protected.items())
    repeated = reprocess_snapshot(root, snapshot_month=MONTH, run_id="review-again", steps=build_steps())
    assert repeated["status"] == "completed"
    assert pd.read_parquet(root / "lake/gold/gold_rent_by_municipality_typology/data.parquet").equals(gold)


def test_us2_catalog_failure_preserves_the_entire_previous_set(tmp_path):
    # US2/AC3; FR-016; falha depois de preparar Silver e Gold não pode deixá-las vigentes.
    root = seed_outputs(tmp_path / "lake")
    before = digests(root)
    with pytest.raises(OSError, match="synthetic catalog unavailable"):
        reprocess_snapshot(root, snapshot_month=MONTH, run_id="failed", steps=build_steps(fail_catalog=True))
    after = digests(root)
    assert all(after[p] == digest for p, digest in before.items())


def test_us4_no_budget_blocks_provider_before_any_call(tmp_path):
    # US4/AC1; FR-020/021; Constitution I/VII. O provedor injetado não pode ser invocado.
    calls = []

    def provider(query):
        calls.append(query)
        raise AssertionError("provider was called before budget approval")

    result = run_pilot(queries=[{"query_id": "synthetic", "text": "Local sintético, Portugal"}],
                       policy={"enabled": True, "provider": "opencage", "max_queries": 100,
                               "max_requests": 120, "max_cost": None, "budget_status": "no_budget"},
                       output_dir=tmp_path / "private", provider=provider, checked_at_utc=NOW)
    assert result["status"] == "no_budget" and result["requests"] == 0 and calls == []
