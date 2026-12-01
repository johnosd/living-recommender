"""Cinco contratos públicos da 014; sem rede, sem acesso ao lake privado."""

import json
import shutil

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from pipelines.export.package import (
    PackageError,
    capture_inputs,
    export_gold,
    read_municipal,
    read_parishes,
    validate_document,
    validate_package,
)
from pipelines.export.selection import recover_selection, select_version
from tests.fixtures.gold.export_static import digest, document_examples, rows, seed_gold


@pytest.fixture
def gold(tmp_path):
    return seed_gold(tmp_path / "data")


def test_us1_contract_distinguishes_states_and_rejects_incompatible_documents(gold):
    # US1/AC1-3; FR-001,002,004,006,008,013: contrato independente do exportador.
    zero, missing, inherited, pending = document_examples(gold)
    assert zero["value"] == 0 and zero["value_status"] == "zero_convencao_fonte"
    assert missing["value"] is None and missing["missing_reason"]
    for row in (zero, missing, inherited):
        assert validate_document("municipality_indicator", row) is None
    assert validate_document("criteria_catalog", pending) is None
    for bad in ({k: v for k, v in zero.items() if k != "unit"}, {**zero, "dico": 102},
                {**inherited, "origin_reference": None}, {**zero, "value": float("inf")}):
        with pytest.raises(PackageError):
            validate_document("municipality_indicator", bad)
    with pytest.raises(PackageError, match="contract_version"):
        validate_document("municipality_indicator", zero, contract_version="2.0.0")


def test_us2_export_roundtrips_all_tables_and_reads_parishes_on_demand(gold):
    # US2/AC1,3; FR-003-009,011-015,023,024; SC-002,004,007,008.
    before = digest(gold / "lake")
    receipt = capture_inputs(gold, run_id="roundtrip-inputs")
    result = export_gold(gold, run_id="roundtrip", selection=receipt)
    package = result["package"]
    report = validate_package(package)
    assert report["version"] == result["version"]
    assert report["counts"]["gold_parish_indicator"] == len(rows(gold, "gold_parish_indicator"))
    municipal = read_municipal(package)
    assert {r["dico"] for r in municipal["territories"]} == {"0101", "0102", "1106", "3101"}
    assert municipal["climate_monthly"] and municipal["rent"]
    assert len(municipal["indicators"]) == len(rows(gold, "gold_municipality_indicator"))
    for source in rows(gold, "gold_municipality_indicator"):
        exported = next(r for r in municipal["indicators"] if all(
            r[k] == source[k] for k in ("dico", "criterion_id", "variant")))
        assert all(exported[k] == v for k, v in source.items())
    # Leitura municipal não abre partições de freguesias; validação integral é outra operação.
    parish_root = package / "parishes"
    held = package.parent / "held-parishes"
    shutil.move(parish_root, held)
    assert read_municipal(package) == municipal
    shutil.move(held, parish_root)
    parish = read_parishes(package, "0101")
    assert {r["dicofre"] for r in parish["territories"]} == {"010101", "010102"}
    assert all(r["dico"] == "0101" for r in parish["indicators"])
    assert digest(gold / "lake") == before
    assert not (gold / "published/current.json").exists()
    public = "".join(p.read_text(encoding="utf-8") for p in package.rglob("*.json"))
    assert "listing_id" not in public and str(gold.resolve()) not in public


def test_us2_inherited_rent_uses_origin_sample_and_keeps_census_inheritance(gold):
    # FR-008,010,012; SC-003: n do destinatário não invalida amostra da origem.
    receipt = capture_inputs(gold, run_id="inheritance-inputs")
    result = export_gold(gold, run_id="inheritance", selection=receipt)
    municipal = read_municipal(result["package"])
    inherited = next(r for r in municipal["indicators"] if r["dico"] == "0102"
                     and r["criterion_id"] == "custo_aluguel_mediana" and r["variant"] == "T2")
    own = next(r for r in municipal["rent"] if r["dico"] == "0102" and r["typology"] == "T2")
    assert own["n_eligible"] < 10 and own["rent_median"] is None
    assert inherited["origin"] == "herdado" and inherited["value"] is not None
    assert inherited["origin_reference"] == {"level": "distrito", "territory": "Aveiro",
                                             "criterion_id": "custo_aluguel_mediana", "variant": "T2"}
    parish = read_parishes(result["package"], "0101")
    census = next(r for r in parish["indicators"] if r["dicofre"] == "010102"
                  and r["criterion_id"] == "populacao_residentes")
    assert census["origin"] == "proprio" and census["territorial_inheritance"] == "inherited"
    quality = json.loads((result["package"] / "quality.json").read_text(encoding="utf-8"))["rows"]
    q = next(r for r in quality if r["criterion_id"] == "custo_aluguel_mediana"
             and r["level"] == "municipio" and r["variant"] == "T2")
    assert q["with_value"] + q["missing"] == q["territories_expected"]
    assert q["inherited"] > 0 and q["inherited_distrito"] > 0
    assert validate_package(result["package"])["version"] == result["version"]


def test_us2_content_identity_changes_with_same_catalog_and_rejects_changed_inputs(gold):
    # FR-003,015-017; SC-005: hash do catálogo não é identidade do pacote.
    receipt = capture_inputs(gold, run_id="identity-inputs")
    first = export_gold(gold, run_id="identity-first", selection=receipt)
    again = export_gold(gold, run_id="identity-again", selection=receipt)
    assert again["version"] == first["version"] and again["status"] == "unchanged"
    approved = digest(first["package"])
    path = gold / "lake/gold/gold_municipality_climate_monthly/data.parquet"
    table = pq.read_table(path)
    data = table.to_pylist()
    data[0]["temp_mean"] += 0.125  # catálogo e normalização ficam iguais; valor mensal é outro.
    pq.write_table(pa.Table.from_pylist(data, schema=table.schema), path)
    with pytest.raises(PackageError, match="input_changed"):
        export_gold(gold, run_id="identity-stale", selection=receipt)
    second_receipt = capture_inputs(gold, run_id="identity-new-inputs")
    second = export_gold(gold, run_id="identity-new", selection=second_receipt)
    assert second["version"] != first["version"]
    assert digest(first["package"]) == approved
    (second["package"] / "quality.json").write_text("{}", encoding="utf-8")
    with pytest.raises(PackageError):
        validate_package(second["package"])


def test_us3_selection_recovers_interruption_and_preserves_versions_on_reentry(gold):
    # US3/AC1-5; FR-018-022; Constitution V: commit único, retorno explícito e recuperação.
    receipt = capture_inputs(gold, run_id="select-inputs")
    first = export_gold(gold, run_id="select-first", selection=receipt)
    other = seed_gold(gold.parent / "other")
    path = other / "lake/gold/gold_municipality_climate_monthly/data.parquet"
    table = pq.read_table(path)
    data = table.to_pylist()
    data[0]["temp_mean"] += 0.25
    pq.write_table(pa.Table.from_pylist(data, schema=table.schema), path)
    second = export_gold(other, run_id="select-other", selection=capture_inputs(other, run_id="other-inputs"))
    shutil.copytree(second["package"], gold / "published" / second["version"])
    second_version = second["version"]
    first_digest = digest(first["package"])
    assert select_version(gold, first["version"], run_id="activate-first")["version"] == first["version"]
    pointer = gold / "published/current.json"
    previous = pointer.read_bytes()

    def fail_before(stage):
        if stage == "before_replace":
            with pytest.raises(PackageError, match="busy"):
                select_version(gold, second_version, run_id="concurrent")
            raise OSError("falha controlada antes do commit")

    with pytest.raises(PackageError):
        select_version(gold, second_version, run_id="before", event=fail_before)
    assert pointer.read_bytes() == previous

    def interrupt_after(stage):
        if stage == "after_replace":
            raise KeyboardInterrupt("simula interrupção depois do commit")

    with pytest.raises(KeyboardInterrupt):
        select_version(gold, second_version, run_id="after", event=interrupt_after)
    recovered = recover_selection(gold, run_id="after")
    assert recovered["version"] == second_version and recovered["status"] == "committed"
    assert select_version(gold, first["version"], run_id="return", operation="rollback")["version"] == first["version"]
    stable = pointer.read_bytes()
    assert select_version(gold, first["version"], run_id="same")["status"] == "unchanged"
    assert pointer.read_bytes() == stable
    with pytest.raises(PackageError):
        select_version(gold, "v" + "0" * 64, run_id="nonexistent")
    assert pointer.read_bytes() == stable and digest(first["package"]) == first_digest
    assert (gold / "published" / second_version).is_dir()
