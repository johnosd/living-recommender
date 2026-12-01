"""Aceitação local: exportação fiel, proteção de fontes e seleção A/B isolada."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import pyarrow.parquet as pq

from pipelines.export.model import DIMENSIONS, TABLES, input_path, table_id
from pipelines.export.package import capture_inputs, export_gold, validate_package
from pipelines.export.selection import inspect_selection, select_version
from pipelines.export.transaction import safe_id, write_json
from pipelines.export.validation import PackageError, require, safe_path
from tests.fixtures.gold.export_static import seed_gold

DIM_FIELDS = {"dico", "dicofre", "official_name", "normalized_name", "district_or_island", "autonomous_region",
              "parish_type", "area_km2", "caop_version", "source_run_id", "reference_period", "license_id",
              "collected_at_utc", "processed_at_utc"}


def progress(message):
    print("prova014: " + message, file=sys.stderr, flush=True)


def raw_sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def protected_files(root, proof):
    """Sem seguir links históricos de testes nem decodificar conteúdo privado."""
    result = {}
    for parent, directories, files in os.walk(root, followlinks=False):
        parent = Path(parent)
        for name in list(directories):
            path = parent / name
            if path == proof:
                directories.remove(name)
            elif path.is_symlink() or path.is_junction():
                directories.remove(name)
                result[path.relative_to(root).as_posix()] = {"link": hashlib.sha256(os.readlink(path).encode()).hexdigest()}
        for name in files:
            path = parent / name
            relative = path.relative_to(root).as_posix()
            if relative == ".locks/gold-export.guard":
                continue
            if path.is_symlink():
                result[relative] = {"link": hashlib.sha256(os.readlink(path).encode()).hexdigest()}
            else:
                result[relative] = {"bytes": path.stat().st_size, "sha256": raw_sha(path)}
    return result


def independent_reconciliation(root, package):
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    counts, excluded, missing_attribution = {}, {}, {}
    for kind in TABLES:
        source = pq.read_table(root / input_path(kind)).to_pylist()
        actual = []
        for entry in manifest["files"]:
            if entry["table"] == table_id(kind):
                actual.extend(json.loads((package / entry["path"]).read_text(encoding="utf-8"))["rows"])
        require(len(source) == len(actual), "quality_failed", "proof_count")
        if kind in DIMENSIONS:
            excluded[table_id(kind)] = sorted(set(source[0]) - DIM_FIELDS) if source else []
            source = [{k: v for k, v in row.items() if k in DIM_FIELDS} for row in source]
        if kind == "criteria_catalog":
            for row in source:
                for key in ("levels", "modes", "options", "reference_periods"):
                    if isinstance(row[key], str):
                        row[key] = json.loads(row[key])
        keys = set(source[0]) if source else set()
        projected = [{k: row[k] for k in keys} for row in actual]
        key = lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False, allow_nan=False)
        require(sorted(source, key=key) == sorted(projected, key=key), "quality_failed", "proof_roundtrip")
        counts[table_id(kind)] = len(source)
        if kind in {"municipality_indicator", "parish_indicator"}:
            missing_attribution[table_id(kind)] = sum(r["value"] is not None and r["attribution"] is None for r in source)
    return {"counts": counts, "excluded_dimension_columns": excluded, "missing_attribution": missing_attribution,
            "equivalence": "100% of included keys, values, nulls and metadata"}


def prove(root, proof_root, run_id, evidence_kind):
    root, proof = safe_path(root), safe_path(proof_root)
    safe_id(run_id)
    require(proof != root and not root.is_relative_to(proof), "unsafe_path", "proof_root")
    require(not proof.exists(), "run_exists", "proof_root")
    for relative in ("lake", "raw", "manifests", "enrichment", "published", ".exports"):
        require(not proof.is_relative_to(root / relative), "unsafe_path", "proof_overlap")
    input_bytes = sum((root / input_path(kind)).stat().st_size for kind in TABLES)
    require(shutil.disk_usage(root).free >= max(512 * 1024 * 1024, input_bytes * 30), "quality_failed", "disk_space")
    start = perf_counter()
    progress("inventariando arquivos protegidos")
    before = protected_files(root, proof)
    pointer = root / "published/current.json"
    pointer_before = pointer.read_bytes() if pointer.exists() else None
    proof.mkdir(parents=True)
    write_json(proof / "protected-before.json", before)
    progress("capturando Gold selecionada e executando dbt test em cópia")
    selection = capture_inputs(root, run_id=run_id + "-inputs")
    progress("gerando pacote A e reconciliando todas as tabelas")
    first = export_gold(root, run_id=run_id + "-a", selection=selection)
    progress("validando pacote A e conferindo equivalência independente")
    validate_package(first["package"])
    reconciliation = independent_reconciliation(root, first["package"])
    progress("repetindo geração: identidade deve permanecer igual")
    again = export_gold(root, run_id=run_id + "-again", selection=selection)
    require(again["status"] == "unchanged" and again["version"] == first["version"], "quality_failed", "proof_repeat")
    sandbox = proof / "selection-sandbox"
    destination = sandbox / "published" / first["version"]
    destination.parent.mkdir(parents=True)
    shutil.copytree(first["package"], destination)
    progress("criando B sintético identificado em raiz isolada")
    fixture = seed_gold(proof / "synthetic-b")
    second = export_gold(fixture, run_id="b", selection=capture_inputs(fixture, run_id="b-inputs"))
    shutil.copytree(second["package"], sandbox / "published" / second["version"])
    progress("ativando A, B e retornando A somente no sandbox")
    a = select_version(sandbox, first["version"], run_id="activate-a")
    b = select_version(sandbox, second["version"], run_id="activate-b")
    rollback = select_version(sandbox, first["version"], run_id="return-a", operation="rollback")
    noop = select_version(sandbox, first["version"], run_id="same-a")
    require(a["status"] == b["status"] == rollback["status"] == "committed" and noop["status"] == "unchanged",
            "quality_failed", "proof_selection")
    require(raw_sha(destination / "manifest.json") == raw_sha(first["package"] / "manifest.json"),
            "quality_failed", "proof_restoration")
    require(validate_package(destination)["version"] == first["version"], "quality_failed", "proof_restored_package")
    (sandbox / "published" / second["version"] / "quality.json").write_text("{}", encoding="utf-8")
    rejected = False
    try:
        select_version(sandbox, second["version"], run_id="reject-tampered")
    except PackageError:
        rejected = True
    require(rejected and inspect_selection(sandbox)["version"] == first["version"], "quality_failed", "proof_rejection")
    # Restaurar somente a cópia de B no sandbox; os pacotes aprovados originais são imutáveis.
    shutil.copyfile(second["package"] / "quality.json", sandbox / "published" / second["version"] / "quality.json")
    progress("conferindo preservação de todos os arquivos preexistentes")
    after = protected_files(root, proof)
    require(all(after.get(path) == value for path, value in before.items()), "quality_failed", "protected_data_changed")
    allowed = (".exports/", "published/", ".locks/")
    require(all(path in before or path.startswith(allowed) for path in after), "quality_failed", "unexpected_new_file")
    require((pointer.read_bytes() if pointer.exists() else None) == pointer_before, "quality_failed", "live_current_changed")
    write_json(proof / "protected-after.json", after)
    manifest = json.loads((first["package"] / "manifest.json").read_text(encoding="utf-8"))
    parquet_rows = {entry["id"]: entry["rows"] for entry in manifest["inputs"]}
    git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    municipal_bytes = sum(e["bytes"] for e in manifest["files"] if not e["path"].startswith("parishes/"))
    parish_sizes = {}
    for entry in manifest["files"]:
        if entry["path"].startswith("parishes/"):
            dico = entry["path"].split("/")[1]
            parish_sizes[dico] = parish_sizes.get(dico, 0) + entry["bytes"]
    result = {"run_id": run_id, "status": "pass", "evidence_kind": evidence_kind, "commit": git.stdout.strip(),
              "version_a": first["version"], "version_b": second["version"], "version_b_origin": "synthetic-demo",
              "root_current_preserved": True, "selection_environment": "isolated-local-sandbox",
              "catalog_version": manifest["catalog_version"], "contract_version": manifest["contract_version"],
              "rules_digest": manifest["rules_digest"], "dbt_tests": len(manifest["quality"]["dbt_tests"]),
              "counts": parquet_rows, "reconciliation": reconciliation, "protected_files": len(before),
              "input_bytes": input_bytes, "data_bytes": sum(e["bytes"] for e in manifest["files"]),
              "municipal_common_bytes": municipal_bytes, "largest_parish_partition_bytes": max(parish_sizes.values(), default=0),
              "files": len(manifest["files"]), "seconds": round(perf_counter() - start, 3),
              "repeated_generation": "unchanged", "activation_rollback": "A -> B -> A", "invalid_target_rejected": rejected,
              "limitations": ["B is synthetic, not another production capture", "No cloud publication or browser/ranker proof",
                              "Existing null attribution preserved; no new source values or enrichment"]}
    write_json(proof / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--proof-root", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence-kind", choices=("real-local", "synthetic-ci"), required=True)
    args = parser.parse_args()
    print(json.dumps(prove(args.root, args.proof_root, args.run_id, args.evidence_kind), ensure_ascii=False))


if __name__ == "__main__":
    main()
