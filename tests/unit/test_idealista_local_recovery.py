"""Similaridade propõe candidatos; recuperação aceita depende de evidência explícita."""

import pandas as pd

from pipelines.collectors.idealista.prepare import prepare_snapshot
from pipelines.collectors.idealista.territory import TerritoryResolver
from tests.contracts.test_idealista_import_contract import (
    NOW,
    dimensions,
    import_run,
    listing,
    write_file,
)


def test_unique_similar_candidate_does_not_approve_code():
    municipalities = pd.DataFrame({"dico": ["1312"], "official_name": ["Porto"]})
    parishes = pd.DataFrame({"dicofre": ["131203"], "dico": ["1312"], "official_name": ["Bonfim"]})
    resolver = TerritoryResolver(municipalities, parishes, parish_synonyms=[])
    row = {"Município": "Porto", "Sub-região": "Porto", "Região": "Norte", "Freguesia": "Bonfin"}
    assert resolver.resolve_metadata(row)["dicofre"] is None
    proposals = resolver.propose_parishes("1312", "Bonfin")
    assert len(proposals) == 1 and proposals[0]["status"] == "candidate_unvalidated"
    assert resolver.propose_parishes("1106", "Bonfin") == []


def test_candidate_is_recorded_but_not_counted_as_resolved(tmp_path):
    root, source = tmp_path / "lake", tmp_path / "source"
    dimensions(root)
    write_file(source, "Porto.json", [listing(**{"Município": "Porto", "Sub-região": "Porto", "Região": "Norte",
                                                "Freguesia": "Bonfin"})])
    import_run(source, root)
    summary = prepare_snapshot(root, tmp_path / "prepared", snapshot_month="2025-08", processed_at_utc=NOW)
    assert summary["listings_with_parish"] == 0
    audit = pd.read_parquet(tmp_path / "prepared/territory_resolution.parquet")
    parish = audit[audit.field == "parish"].iloc[0]
    assert parish.status == "candidate_unvalidated" and pd.isna(parish.accepted_code)


def test_autonomous_region_is_proven_but_does_not_become_nuts(tmp_path):
    root, source = tmp_path / "lake", tmp_path / "source"
    dimensions(root)
    path = root / "lake/silver/dim_municipality/data.parquet"
    frame = pd.read_parquet(path)
    frame.loc[frame.dico == "1312", "autonomous_region"] = "Região Autónoma dos Açores"
    frame.to_parquet(path, index=False)
    write_file(source, "Porto.json", [listing(**{"Município": "Porto", "Sub-região": "Porto", "Região": None,
                                                "Freguesia": None})])
    import_run(source, root)
    prepare_snapshot(root, tmp_path / "prepared", snapshot_month="2025-08", processed_at_utc=NOW)
    row = pd.read_parquet(tmp_path / "prepared/listings.parquet").iloc[0]
    assert pd.isna(row.source_region) and row.resolved_region == "Açores"
