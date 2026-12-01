"""Captura identificada e testes dbt em cópia privada; nunca reconstrói a Gold."""

import os
import shutil
import subprocess

import duckdb
import pyarrow.parquet as pq
import yaml

from pipelines.collectors.idealista.transaction import root_lock as idealista_guard
from pipelines.export.model import PROJECT, SCHEMA_PATH, TABLES, input_path, table_id
from pipelines.export.transaction import root_lock, safe_id, write_json
from pipelines.export.validation import (
    canonical,
    confined,
    fail,
    file_sha,
    read_json,
    safe_path,
    sha,
)


def rule_fingerprints():
    paths = [SCHEMA_PATH, *sorted((PROJECT / "pipelines/export").glob("*.py")),
             *sorted((PROJECT / "analytics/dbt/models/gold").glob("*.*")),
             *sorted((PROJECT / "analytics/dbt/tests").rglob("*.sql")),
             *sorted((PROJECT / "analytics/dbt/macros").rglob("*.sql")),
             PROJECT / "uv.lock", PROJECT / "pyproject.toml",
             PROJECT / "analytics/dbt/models/bronze/schema.yml",
             PROJECT / "analytics/dbt/profiles.yml", PROJECT / "analytics/dbt/dbt_project.yml"]
    return {p.relative_to(PROJECT).as_posix(): file_sha(p) for p in paths if p.is_file()}


def fingerprint(root):
    result = []
    for kind in TABLES:
        path = confined(root, input_path(kind))
        if not path.is_file():
            fail("input_missing", kind)
        before = path.stat()
        digest = file_sha(path)
        try:
            count = pq.ParquetFile(path).metadata.num_rows
        except (ValueError, OSError):
            fail("schema_invalid", kind)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            fail("input_changed", kind)
        result.append({"id": table_id(kind), "sha256": digest, "bytes": after.st_size, "rows": count})
    return sorted(result, key=lambda row: row["id"])


def check_coherence(data):
    versions, stamps = set(), set()
    for kind, rows in data.items():
        if kind in {"municipality", "parish"}:
            continue
        versions.update(r["catalog_version"] for r in rows)
        stamps.update(r["processed_at_utc"] for r in rows)
    if len(versions) != 1 or len(stamps) != 1 or None in versions or None in stamps:
        fail("input_incoherent", "catalog_version/processed_at_utc")
    caops = {r["caop_version"] for k in ("municipality", "parish") for r in data[k]}
    if len(caops) != 1 or None in caops:
        fail("input_incoherent", "caop_version")
    return next(iter(versions))


def run_quality(snapshot, work):
    # Rejeitar hooks/overrides antes de entregar o controle ao dbt.
    config_paths = [PROJECT / "analytics/dbt/dbt_project.yml",
                    *sorted((PROJECT / "analytics/dbt/models").rglob("*.yml"))]

    def safe_config(value):
        if isinstance(value, dict):
            for key, item in value.items():
                normalized = str(key).lstrip("+").replace("-", "_")
                if normalized in {"on_run_start", "on_run_end", "pre_hook", "post_hook", "store_failures_as", "store_failures"} and item:
                    fail("quality_failed", "unsafe_dbt_config")
                safe_config(item)
        elif isinstance(value, list):
            for item in value:
                safe_config(item)

    for path in config_paths:
        safe_config(yaml.safe_load(path.read_text(encoding="utf-8")))
    database = work / "quality.duckdb"
    with duckdb.connect(str(database)) as connection:
        for kind in TABLES:
            if kind in {"municipality", "parish"}:
                continue
            path = (snapshot / input_path(kind)).as_posix().replace("'", "''")
            connection.execute(f"create view main.{table_id(kind)} as select * from read_parquet('{path}')")
    env = os.environ.copy()
    env.update({"CAOP_DUCKDB_PATH": database.as_posix(), "OBS_SILVER_DIR": (snapshot / "lake/silver").as_posix(),
                "DBT_TARGET_PATH": (work / "dbt-target").as_posix(), "DBT_LOG_PATH": (work / "dbt-logs").as_posix(),
                "DBT_SEND_ANONYMOUS_USAGE_STATS": "false", "DBT_STORE_FAILURES": "false"})
    executable = shutil.which("dbt")
    if not executable:
        fail("quality_failed", "dbt_not_found")
    command = [executable, "test", "--project-dir", "analytics/dbt", "--profiles-dir", "analytics/dbt",
               "--target", "local", "--select", "tag:gold"]
    outcome = subprocess.run(command, cwd=PROJECT, env=env, text=True, capture_output=True, check=False)
    (work / "dbt-output.log").write_text(outcome.stdout + "\n" + outcome.stderr, encoding="utf-8")
    if outcome.returncode:
        fail("quality_failed", "dbt_test; consultar relatório privado")
    results = read_json(work / "dbt-target/run_results.json")["results"]
    manifest = read_json(work / "dbt-target/manifest.json")
    models = {key for key, node in manifest["nodes"].items()
              if node["resource_type"] == "model" and "gold" in node.get("tags", [])}
    expected = {key for key, node in manifest["nodes"].items() if node["resource_type"] == "test"
                and ("gold" in node.get("tags", []) or models.intersection(node["depends_on"]["nodes"]))}
    ids = [r["unique_id"] for r in results]
    if not results or set(ids) != expected or len(ids) != len(set(ids)) or any(r["status"] != "pass" for r in results):
        fail("quality_failed", "dbt_tests_incomplete")
    for key in expected:
        config = manifest["nodes"][key].get("config", {})
        if config.get("store_failures") or config.get("store_failures_as"):
            fail("quality_failed", "store_failures_override")
    return sorted(ids)


def capture(root, *, run_id):
    from pipelines.export.serialization import add_references, load_tables
    from pipelines.export.validation import validate_tables

    root = safe_path(root)
    safe_id(run_id)
    work = confined(root, ".exports/runs/" + run_id)
    baseline = fingerprint(root)
    if work.exists():
        fail("run_exists")
    with root_lock(root), idealista_guard(root):
        if work.exists():
            fail("run_exists")
        rules = rule_fingerprints()
        work.mkdir(parents=True)
        snapshot = work / "snapshot"
        try:
            for kind in TABLES:
                destination = confined(snapshot, input_path(kind))
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(confined(root, input_path(kind)), destination)
            if fingerprint(root) != baseline or fingerprint(snapshot) != baseline:
                fail("input_changed")
            data = add_references(load_tables(snapshot))
            version = check_coherence(data)
            validate_tables(data, version)
            tests = run_quality(snapshot, work)
            if fingerprint(root) != baseline or fingerprint(snapshot) != baseline or rule_fingerprints() != rules:
                fail("input_changed")
            receipt = {"format": 1, "run_id": run_id, "catalog_version": version, "inputs": baseline,
                       "rules": rules, "rules_digest": sha(canonical(rules)), "dbt_tests": tests, "status": "pass"}
            write_json(work / "selection.json", receipt)
            return work / "selection.json"
        except Exception:
            write_json(work / "result.json", {"operation": "capture", "run_id": run_id, "status": "failed"})
            raise


def load_selection(root, selection):
    root = safe_path(root)
    selection = safe_path(selection)
    parent = confined(root, ".exports/runs")
    if not selection.is_relative_to(parent) or selection.name != "selection.json" or selection.parent.parent != parent:
        fail("unsafe_path", "selection")
    receipt = read_json(selection)
    if receipt.get("format") != 1 or receipt.get("status") != "pass" or receipt.get("run_id") != selection.parent.name:
        fail("input_incoherent", "selection")
    rules = rule_fingerprints()
    if receipt.get("rules") != rules or receipt.get("rules_digest") != sha(canonical(rules)):
        fail("input_changed", "rules")
    snapshot = selection.parent / "snapshot"
    if fingerprint(root) != receipt["inputs"] or fingerprint(snapshot) != receipt["inputs"]:
        fail("input_changed")
    # Recibo e resultados são rechecados; status pass sozinho não basta.
    results = read_json(selection.parent / "dbt-target/run_results.json").get("results", [])
    if (not results or any(r.get("status") != "pass" for r in results)
            or sorted(r["unique_id"] for r in results) != receipt["dbt_tests"]):
        fail("quality_failed", "selection")
    return receipt, snapshot
