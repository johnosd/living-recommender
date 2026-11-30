"""Casos adversos da seleção registrada; não alteram os contratos travados."""

import json

import pytest

from pipelines.collectors._shared.catalog import load_catalog
from pipelines.collectors._shared.storage import LocalStorage
from pipelines.collectors.idealista.capture import import_capture
from pipelines.collectors.idealista.snapshot import (
    IdealistaError,
    validate_snapshot_manifest,
)
from tests.fixtures.idealista.reprocess import MONTH, NOW, capture_source


def ingest(tmp_path, source, record, run="one"):
    return import_capture(load_catalog(), storage=LocalStorage(tmp_path / "lake"), directory=source,
                          collection_record=record, snapshot_month=MONTH, run_id=run, imported_at_utc=NOW)


@pytest.mark.parametrize("change", ["traversal", "extra", "pending", "false_empty", "count", "duplicate"])
def test_bad_inventory_never_commits_raw(tmp_path, change):
    source, record = capture_source(tmp_path)
    data = json.loads(record.read_text(encoding="utf-8"))
    if change == "traversal":
        data["items"][0]["file"] = "../Porto.json"
    elif change == "extra":
        (source / "unexpected.json").write_text("[]")
    elif change == "pending":
        data["items"][0]["state"] = "pendente"
    elif change == "false_empty":
        data["items"][2]["pages"] = 0
    elif change == "count":
        data["items"][0]["obtained"] = 2
    else:
        data["items"].append(data["items"][0])
    record.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        ingest(tmp_path, source, record)
    assert not (tmp_path / "lake/raw").exists()


def test_writer_month_prefix_and_record_only_change_have_distinct_identity(tmp_path):
    source, record = capture_source(tmp_path)
    data = json.loads(record.read_text(encoding="utf-8"))
    for item in data["items"]:
        if item["file"]:
            item["file"] = "202611/" + item["file"]
    record.write_text(json.dumps(data), encoding="utf-8")
    first = ingest(tmp_path, source, record)
    validate_snapshot_manifest(first)
    data["generatedAt"] = "2026-11-28T13:00:00Z"
    record.write_text(json.dumps(data), encoding="utf-8")
    second = ingest(tmp_path, source, record, run="two")
    assert second["status"] == "changed" and first["snapshot_sha256"] != second["snapshot_sha256"]


def test_symlink_is_rejected_without_reading_target(tmp_path):
    source, record = capture_source(tmp_path)
    (source / "linked.json").symlink_to(source / "Porto-Paginas1.json")
    with pytest.raises(IdealistaError, match="symlink"):
        ingest(tmp_path, source, record)


def test_declared_offer_mismatch_is_reported_but_file_must_match_obtained(tmp_path):
    source, record = capture_source(tmp_path)
    data = json.loads(record.read_text(encoding="utf-8"))
    data["items"][0]["declaredTotal"] = 2
    record.write_text(json.dumps(data), encoding="utf-8")
    result = ingest(tmp_path, source, record)
    differences = result["collection"]["count_discrepancies"]
    assert any(item["state"] == "completo" and item["declaredTotal"] == 2 and item["obtained"] == 1
               for item in differences)
