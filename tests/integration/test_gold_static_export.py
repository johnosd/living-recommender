"""Prova offline do produtor e rejeição de corrupção além do checksum."""

import json
import shutil

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from pipelines.export import inputs
from pipelines.export.package import (
    capture_inputs,
    export_gold,
    read_municipal,
    validate_package,
)
from pipelines.export.validation import PackageError, canonical, sha
from pipelines.gold.prepare import prepare_gold
from tests.fixtures.gold.export_static import TABLES, digest, seed_gold


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    root = seed_gold(tmp_path_factory.mktemp("export-gold") / "data")
    before = digest(root / "lake")
    selection = capture_inputs(root, run_id="integration-inputs")
    result = export_gold(root, run_id="integration-export", selection=selection)
    assert digest(root / "lake") == before
    return root, result["package"]


def rewrite(package, relative, mutate):
    """Adversário recalcula inventário/identidade: ainda precisa passar semântica."""
    path = package / relative
    document = json.loads(path.read_text(encoding="utf-8"))
    mutate(document["rows"])
    raw = canonical(document)
    path.write_bytes(raw)
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    entry = next(r for r in manifest["files"] if r["path"] == relative)
    entry.update(sha256=sha(raw), bytes=len(raw), rows=len(document["rows"]))
    del manifest["data_version"]
    manifest["data_version"] = "v" + sha(canonical(manifest))
    (package / "manifest.json").write_bytes(canonical(manifest))


def test_roundtrip_every_gold_field_and_preserves_sources(exported):
    root, package = exported
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    report = validate_package(package)
    for table in TABLES.values():
        original = pq.read_table(root / "lake/gold" / table / "data.parquet").to_pylist()
        actual = []
        for entry in manifest["files"]:
            if entry["table"] == table:
                actual += json.loads((package / entry["path"]).read_text(encoding="utf-8"))["rows"]
        assert report["counts"][table] == len(actual) == len(original)
        for row in original:
            if table == "gold_criteria_catalog":
                for field in ("levels", "modes", "options", "reference_periods"):
                    if isinstance(row[field], str):
                        row[field] = json.loads(row[field])
        projected = [{k: row[k] for k in original[0]} for row in actual]
        sort = lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False)
        assert sorted(projected, key=sort) == sorted(original, key=sort)
    assert not (root / "published/current.json").exists()


@pytest.mark.parametrize("case", ["duplicate", "orphan", "quality", "source_sample", "normalization", "metadata", "empty_source"])
def test_semantic_corruption_is_rejected_with_recomputed_inventory(exported, tmp_path, case):
    package = tmp_path / "package"
    shutil.copytree(exported[1], package)
    if case == "duplicate":
        rewrite(package, "municipalities/indicators.json", lambda rows: rows.append(dict(rows[0])))
    elif case == "orphan":
        rewrite(package, "parishes/0101/territories.json", lambda rows: rows[0].update(dico="9901"))
    elif case == "quality":
        rewrite(package, "quality.json", lambda rows: rows[0].update(with_value=999))
    elif case == "source_sample":
        rewrite(package, "rent/district.json", lambda rows: rows[0].update(n_eligible=1))
    elif case == "normalization":
        rewrite(package, "normalization.json", lambda rows: rows[0].update(n=999))
    elif case == "empty_source":
        rewrite(package, "municipalities/indicators.json", lambda rows: rows[0].update(source_id=""))
    else:
        rewrite(package, "municipalities/indicators.json", lambda rows: rows[0].update(unit="inventada"))
    with pytest.raises(PackageError):
        validate_package(package)


def test_extra_missing_and_private_metadata_fail(exported, tmp_path):
    package = tmp_path / "package"
    shutil.copytree(exported[1], package)
    extra = package / "individual.json"
    extra.write_text("{}")
    with pytest.raises(PackageError, match="integrity_failed"):
        validate_package(package)
    extra.unlink()
    original = (package / "quality.json").read_bytes()
    (package / "quality.json").unlink()
    with pytest.raises(PackageError, match="integrity_failed"):
        validate_package(package)
    (package / "quality.json").write_bytes(original)
    document = json.loads((package / "criteria.json").read_text(encoding="utf-8"))
    document["rows"][0]["attributions"] = "C:/private/secret.txt"
    # Raw JSON necessário para provar rejeição do leitor, não apenas do escritor estrito.
    (package / "criteria.json").write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(PackageError):
        validate_package(package)


def test_copy_race_and_hardlinks_are_rejected_before_publication(tmp_path, monkeypatch):
    root = seed_gold(tmp_path / "data")
    original = inputs.shutil.copyfile
    mutated = False

    def changing_copy(source, destination):
        nonlocal mutated
        result = original(source, destination)
        if not mutated:
            mutated = True
            table = pq.read_table(source)
            rows = table.to_pylist()
            rows[0]["label_pt"] = "alteração concorrente"
            pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), source)
        return result

    monkeypatch.setattr(inputs.shutil, "copyfile", changing_copy)
    with pytest.raises(PackageError, match="input_changed"):
        capture_inputs(root, run_id="race")
    monkeypatch.setattr(inputs.shutil, "copyfile", original)
    path = root / "lake/gold/gold_criteria_catalog/data.parquet"
    (tmp_path / "alias.parquet").hardlink_to(path)
    with pytest.raises(PackageError, match="unsafe_path"):
        capture_inputs(root, run_id="hardlink")
    assert not (root / "published").exists()


def test_monthly_and_eur_m2_have_different_valid_origins(tmp_path):
    root = seed_gold(tmp_path / "data")
    criteria = yaml.safe_load((root / "criteria.yml").read_text(encoding="utf-8"))
    rent = criteria["criteria"][0]
    rent["weight"] = 0.6
    m2 = {**rent, "id": "custo_aluguel_m2", "weight": 0.4,
          "compute": {"kind": "rent", "metric": "eur_m2_median", "variants": ["ALL"]},
          "compute_parish": {"kind": "rent", "metric": "eur_m2_median", "variants": ["ALL"]}}
    criteria["criteria"].append(m2)
    (root / "criteria.yml").write_text(yaml.safe_dump(criteria, allow_unicode=True), encoding="utf-8")
    path = root / "lake/silver/idealista_listings/data.parquet"
    listings = pd.read_parquet(path)
    listings.loc[listings["dico"] == "0101", "area_m2"] = None
    donor = listings.iloc[0].to_dict()
    extra = [{**donor, "listing_id": f"M2FIX{i}", "dico": "0102", "dicofre": "010201",
              "asking_rent_eur": 900.0 + i, "area_m2": 60.0} for i in range(12)]
    listings = pd.concat([listings, pd.DataFrame(extra)], ignore_index=True)
    listings.to_parquet(path, index=False)
    prepared = root / "prepared-m2"
    prepare_gold(root, prepared, criteria_path=root / "criteria.yml", processed_at_utc="2026-12-01T00:00:00Z")
    for source, target in TABLES.items():
        shutil.copyfile(prepared / (source + ".parquet"), root / "lake/gold" / target / "data.parquet")
    selection = capture_inputs(root, run_id="m2-inputs")
    result = export_gold(root, run_id="m2", selection=selection)
    rows = read_municipal(result["package"])["indicators"]
    monthly = next(r for r in rows if r["dico"] == "0101" and r["criterion_id"] == "custo_aluguel_mediana" and r["variant"] == "ALL")
    m2 = next(r for r in rows if r["dico"] == "0101" and r["criterion_id"] == "custo_aluguel_m2")
    assert monthly["origin"] == "proprio" and m2["origin"] == "herdado"
    assert m2["origin_reference"]["level"] == "distrito"


def test_empty_dbt_selection_never_counts_as_quality_pass(tmp_path, monkeypatch):
    root = seed_gold(tmp_path / "data")
    before = digest(root / "lake")
    real = inputs.subprocess.run

    def empty_results(*args, **kwargs):
        outcome = real(*args, **kwargs)
        target = kwargs["env"]["DBT_TARGET_PATH"]
        from pathlib import Path
        path = Path(target) / "run_results.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        document["results"] = []
        path.write_text(json.dumps(document), encoding="utf-8")
        return outcome

    monkeypatch.setattr(inputs.subprocess, "run", empty_results)
    with pytest.raises(PackageError, match="quality_failed"):
        capture_inputs(root, run_id="empty-results")
    assert digest(root / "lake") == before
