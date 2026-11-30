"""CLI sem orçamento e incorporação de pacote offline; nunca rede real."""

import json

import pandas as pd
import pytest
import yaml

from pipelines.cli import enrich_idealista as cli
from pipelines.collectors.idealista.enrichment import fingerprint, make_decision_package
from pipelines.collectors.idealista.prepare import prepare_snapshot
from pipelines.collectors.idealista.snapshot import IdealistaError
from tests.contracts.test_idealista_import_contract import (
    NOW,
    dimensions,
    import_run,
    listing,
    write_file,
)
from tests.fixtures.idealista.reprocess import capture_source
from tests.unit.test_idealista_capture import ingest
from tests.unit.test_idealista_enrichment import approved


def test_cli_without_budget_does_not_construct_provider(tmp_path, monkeypatch):
    source, record = capture_source(tmp_path)
    ingest(tmp_path, source, record)
    policy = tmp_path / "policy.yml"
    policy.write_text(yaml.safe_dump({"enabled": True, "budget_status": "no_budget", "max_cost": None}), encoding="utf-8")
    calls = []
    monkeypatch.setattr(cli, "OpenCageProvider", lambda *args: calls.append(args))
    assert cli.main(["--root", str(tmp_path / "lake"), "--snapshot-month", "2026-11", "--policy", str(policy),
                     "--pilot-id", "pilot", "--execute"]) == 3
    assert calls == []


def test_only_reviewed_snapshot_bound_codes_can_be_consumed_offline(tmp_path):
    root, source = tmp_path / "lake", tmp_path / "source"
    dimensions(root)
    write_file(source, "Porto.json", [listing(**{"Região": "Norte", "Sub-região": "Porto", "Município": "Porto",
                                                "Freguesia": "Bonfin"})])
    manifest = import_run(source, root)
    policy = approved([])
    evaluation = {"status": "completed_evaluation", "policy_sha256": fingerprint(policy),
                  "sample_sha256": policy["sample_sha256"], "results": [
                      {"query_id": "q", "listing_ids": ["101"], "dico": "1312", "dicofre": "131203"}]}
    decision = {"query_id": "q", "listing_id": "101", "dico": "1312", "dicofre": "131203", "status": "accepted",
                "independent": True, "reviewed_by": "synthetic-reviewer", "evidence_ref": "synthetic-independent-reference"}
    package = make_decision_package(root, snapshot_sha256=manifest["snapshot_sha256"], decisions=[decision],
                                     pilot_id="pilot", evaluation=evaluation, policy=policy)
    path = tmp_path / "accepted.json"
    path.write_text(json.dumps(package), encoding="utf-8")
    prepare_snapshot(root, tmp_path / "prepared", snapshot_month="2025-08", processed_at_utc=NOW, enrichment_path=path)
    actual = pd.read_parquet(tmp_path / "prepared/listings.parquet").iloc[0]
    assert actual.dicofre == "131203" and actual.source_parish == "Bonfin"
    audit = pd.read_parquet(tmp_path / "prepared/territory_resolution.parquet")
    assert audit.loc[audit.field == "parish", "status"].item() == "recovered_validated"
    package["snapshot_sha256"] = "0" * 64
    path.write_text(json.dumps(package), encoding="utf-8")
    with pytest.raises(IdealistaError, match="snapshot"):
        prepare_snapshot(root, tmp_path / "bad", snapshot_month="2025-08", processed_at_utc=NOW, enrichment_path=path)


def test_google_indicators_build_without_a_usage_restriction_gate(tmp_path):
    from pipelines.cli.build_gold import build_gold
    from tests.fixtures.gold.ci_seed import seed

    root = tmp_path / "lake"
    seed(root)
    source = root / "lake/bronze/stg_municipality_pole_distance/data.parquet"
    frame = pd.read_parquet(source)
    frame["usage_restriction"] = None
    frame.to_parquet(source, index=False)
    build_gold(root, criteria_path=root / "criteria.yml")
    indicators = pd.read_parquet(root / "lake/gold/gold_municipality_indicator/data.parquet")
    google = indicators[indicators.source_id.eq("google_distances") & indicators.value.notna()]
    assert not google.empty and google.usage_restriction.isna().all()
    assert google.attribution.eq("Tempos de viagem: Google").all()
