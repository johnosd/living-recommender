"""Snapshot registrado: identidade pinada e verificação do recibo antes da preparação."""

import pytest

from pipelines.collectors.idealista.prepare import prepare_snapshot
from pipelines.collectors.idealista.snapshot import IdealistaError
from tests.contracts.test_idealista_import_contract import dimensions
from tests.fixtures.idealista.reprocess import MONTH, NOW, capture_source
from tests.unit.test_idealista_capture import ingest


def test_receipt_integrity_and_explicit_source_run(tmp_path):
    source, record = capture_source(tmp_path)
    result = ingest(tmp_path, source, record)
    root = tmp_path / "lake"
    dimensions(root)
    summary = prepare_snapshot(root, tmp_path / "out", snapshot_month=MONTH, source_run_id="one",
                               processed_at_utc=NOW, parish_synonyms=[])
    assert summary["records"] == 3 and summary["source_run_id"] == "one"
    (root / result["collection"]["raw_key"]).write_text("{}", encoding="utf-8")
    with pytest.raises(IdealistaError, match="checksum"):
        prepare_snapshot(root, tmp_path / "bad", snapshot_month=MONTH, processed_at_utc=NOW, parish_synonyms=[])
