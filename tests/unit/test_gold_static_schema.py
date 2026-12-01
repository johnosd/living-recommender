"""Cobertura complementar do contrato, sem alterar os cinco casos travados."""

import copy
from pathlib import Path

import pytest

from pipelines.export.package import PackageError, validate_document
from pipelines.export.validation import (
    decode,
    read_content,
    read_json,
    read_manifest,
    schema,
)

EXAMPLE = Path(__file__).resolve().parents[2] / "packages/contracts/examples/gold-v1/valid-package"


def test_every_example_envelope_and_row_matches_the_closed_schema():
    manifest = read_manifest(EXAMPLE)
    for entry in manifest["files"]:
        kind = entry["table"].removeprefix("gold_")
        kind = {"dim_municipality": "municipality", "dim_parish": "parish"}.get(kind, kind)
        assert len(read_content(EXAMPLE, manifest, kind, entry["path"])) == entry["rows"]
    assert len(schema()["$defs"]) == 26


@pytest.mark.parametrize("name", ["numeric-dico", "missing-unit"])
def test_invalid_examples_have_explicit_diagnostics(name):
    with pytest.raises(PackageError, match="schema_invalid"):
        validate_document("municipality_indicator", read_json(EXAMPLE.parent / "invalid" / (name + ".json")))


def test_strict_json_and_no_private_values_in_errors():
    for raw in ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}']:
        with pytest.raises(PackageError):
            decode(raw)
    item = read_json(EXAMPLE / "municipalities/indicators.json")["rows"][0]
    for field, value in [("value", float("nan")), ("value", True), ("dico", "101"),
                         ("dico", 101), ("attribution", "C:/private/credential.txt")]:
        bad = {**item, field: value}
        with pytest.raises(PackageError) as error:
            validate_document("municipality_indicator", bad)
        assert "credential.txt" not in str(error.value)


def test_pending_options_and_integers_have_strict_types():
    item = copy.deepcopy(read_json(EXAMPLE / "criteria.json")["rows"][0])
    validate_document("criteria_catalog", item)
    with pytest.raises(PackageError):
        validate_document("criteria_catalog", {**item, "schema_version": True})
    with pytest.raises(PackageError):
        validate_document("criteria_catalog", {**item, "status": "fonte_pendente", "pending_reason": None})
    with pytest.raises(PackageError):
        validate_document("criteria_catalog", {**item, "modes": ["opcao"], "options": None})


def test_cached_success_does_not_accept_a_mutated_row_or_unknown_version():
    row = read_json(EXAMPLE / "municipalities/indicators.json")["rows"][0]
    validate_document("municipality_indicator", row)
    row["dico"] = 101
    with pytest.raises(PackageError):
        validate_document("municipality_indicator", row)
    with pytest.raises(PackageError, match="contract_version"):
        validate_document("municipality_indicator", row, contract_version="99.0.0")


def test_official_caop_alphanumeric_suffix_is_preserved():
    row = {"dico": "0302", "dicofre": "0302FA", "official_name": "Freguesia exemplo",
           "caop_version": "CAOP2025", "license_id": "CC-BY-4.0"}
    validate_document("parish", row)
    assert row["dicofre"] == "0302FA"
    with pytest.raises(PackageError):
        validate_document("parish", {**row, "dicofre": "302FA"})


def test_public_https_provenance_is_not_misclassified_as_a_windows_path():
    row = read_json(EXAMPLE / "municipalities/indicators.json")["rows"][0]
    attribution = "Fonte: https://example.org/dados/metadata"
    validate_document("municipality_indicator", {**row, "attribution": attribution})
    with pytest.raises(PackageError, match="private_metadata"):
        validate_document("municipality_indicator", {**row, "attribution": "Fonte: C:/private/data"})
