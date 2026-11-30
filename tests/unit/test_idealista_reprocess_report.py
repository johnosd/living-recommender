"""Relatórios agregados de completude não expõem o conteúdo dos anúncios."""

import pandas as pd

from pipelines.collectors.idealista.report import write_report


def test_collection_limit_is_explicit_and_private_listing_is_not_rendered(tmp_path):
    rows = pd.DataFrame([{"dico": "1312", "typology": "T1", "asking_rent_eur": 800,
                          "conflict_fields": "", "listing_id": "PRIVATE-ID"}])
    municipalities = pd.DataFrame({"dico": ["1312"], "official_name": ["Porto"]})
    summary = {"snapshot_month": "2026-11", "source_run_id": "safe-run", "snapshot_sha256": "a" * 64,
               "license_id": "restricted", "attribution": "Idealista", "unique_listings": 1,
               "collection": {"states": {"limitado": 1}, "excluded_files": ["backup/Porto.json"]}}
    write_report(rows, municipalities, summary, tmp_path)
    text = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "limitado" in text and "parciais" in text and "PRIVATE-ID" not in text
    assert "amostra insuficiente" in text and "evolução" in text
