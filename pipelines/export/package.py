"""Interfaces públicas fixadas pelo plano 014; corpos pertencem ao sdd-execute."""

import os
from pathlib import Path

from pipelines.export.model import CHECKS, CONTRACT_VERSION, TABLES, table_id
from pipelines.export.validation import (
    PackageError,
    canonical,
    confined,
    fail,
    read_content,
    read_manifest,
    require,
    safe_path,
    schema,
    sha,
    validate_document,
    validate_tables,
)

__all__ = [
    "PackageError",
    "capture_inputs",
    "export_gold",
    "read_municipal",
    "read_parishes",
    "validate_document",
    "validate_package",
]


def capture_inputs(root: Path, *, run_id: str) -> Path:
    from pipelines.export.inputs import capture
    return capture(root, run_id=run_id)


def export_gold(root: Path, *, run_id: str, selection: Path) -> dict:
    from pipelines.collectors.idealista.transaction import root_lock as idealista_guard
    from pipelines.export.inputs import check_coherence, load_selection
    from pipelines.export.serialization import add_references, load_tables
    from pipelines.export.transaction import (
        root_lock,
        safe_id,
        sync_directory,
        write_json,
    )

    root = safe_path(root)
    safe_id(run_id)
    work = confined(root, ".exports/runs/" + run_id)
    with root_lock(root), idealista_guard(root):
        if work.exists():
            fail("run_exists")
        work.mkdir(parents=True)
        try:
            receipt, snapshot = load_selection(root, selection)
            data = add_references(load_tables(snapshot))
            catalog_version = check_coherence(data)
            require(catalog_version == receipt["catalog_version"], "input_incoherent", "selection_catalog")
            validate_tables(data, catalog_version)
            candidate = work / "candidate"
            candidate.mkdir()
            files = []
            municipalities = sorted(row["dico"] for row in data["municipality"])
            for kind, (template, keys) in TABLES.items():
                groups = {dico: [] for dico in municipalities} if "{dico}" in template else {None: data[kind]}
                if "{dico}" in template:
                    for row in data[kind]:
                        groups[row["dico"]].append(row)
                for dico, rows in groups.items():
                    if kind != "criteria_catalog":
                        rows = sorted(rows, key=lambda row: tuple(row[k] for k in keys))
                    path = template.format(dico=dico)
                    raw = canonical({"contract_version": CONTRACT_VERSION, "catalog_version": catalog_version, "rows": rows})
                    destination = confined(candidate, path)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with destination.open("xb") as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(stream.fileno())
                    files.append({"path": path, "sha256": sha(raw), "bytes": len(raw),
                                  "rows": len(rows), "table": table_id(kind)})
            descriptor = {"contract_version": CONTRACT_VERSION, "catalog_version": catalog_version,
                          "export_rules_version": "1", "rules_digest": receipt["rules_digest"],
                          "inputs": receipt["inputs"], "files": sorted(files, key=lambda row: row["path"]),
                          "quality": {"status": "pass", "dbt_tests": receipt["dbt_tests"], "checks": CHECKS},
                          "climate_units": schema()["$defs"]["manifest"]["properties"]["climate_units"]["const"]}
            version = "v" + sha(canonical(descriptor))
            write_json(candidate / "manifest.json", {**descriptor, "data_version": version})
            _, exported = _read_package(candidate)
            reconcile_tables(data, exported)
            load_selection(root, selection)
            destination = confined(root, "published/" + version)
            status = "approved"
            if destination.exists():
                _read_package(destination)
                expected = {e["path"] for e in files} | {"manifest.json"}
                require(all((candidate / p).read_bytes() == confined(destination, p).read_bytes() for p in expected),
                        "identity_collision")
                status = "unchanged"
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                os.rename(candidate, destination)
                sync_directory(destination.parent)
            result = {"operation": "generate", "run_id": run_id, "version": version, "status": status,
                      "package": destination.relative_to(root).as_posix(),
                      "counts": {table_id(k): len(rows) for k, rows in data.items()},
                      "bytes": sum(e["bytes"] for e in files), "files": len(files), "checks": CHECKS}
            write_json(work / "result.json", result)
            return {**result, "package": destination}
        except Exception as exc:
            write_json(work / "result.json", {"operation": "generate", "run_id": run_id, "status": "failed",
                                               "code": str(exc).split(":")[0] if isinstance(exc, PackageError) else "io_failed"})
            raise


def validate_package(package: Path) -> dict:
    manifest, data = _read_package(package)
    return {"version": manifest["data_version"], "status": "approved",
            "counts": {table_id(kind): len(rows) for kind, rows in data.items()},
            "files": manifest["files"], "checks": manifest["quality"]["checks"]}


def _read_package(package):
    package = safe_path(package)
    manifest = read_manifest(package)
    require(manifest["quality"]["checks"] == CHECKS, "quality_failed", "checks")
    require({row["id"] for row in manifest["inputs"]} == {table_id(kind) for kind in TABLES},
            "integrity_failed", "inputs")
    data, expected = {}, {}
    for kind, (template, _) in TABLES.items():
        if "{dico}" not in template:
            expected[template] = table_id(kind)
            data[kind] = read_content(package, manifest, kind, template)
    municipalities = [row["dico"] for row in data["municipality"]]
    for kind, (template, _) in TABLES.items():
        if "{dico}" in template:
            data[kind] = []
            for dico in municipalities:
                relative = template.format(dico=dico)
                expected[relative] = table_id(kind)
                rows = read_content(package, manifest, kind, relative)
                require(all(row["dico"] == dico for row in rows), "invalid_reference", "partition")
                data[kind].extend(rows)
    inventory = {row["path"]: row["table"] for row in manifest["files"]}
    require(inventory == expected, "integrity_failed", "inventory")
    actual = set()
    for path in package.rglob("*"):
        safe_path(path)
        if path.is_file():
            actual.add(path.relative_to(package).as_posix())
    require(actual == set(expected) | {"manifest.json"}, "integrity_failed", "unexpected_or_missing_file")
    validate_tables(data, manifest["catalog_version"], validate_rows=False)
    for kind, rows in data.items():
        entry = next(item for item in manifest["inputs"] if item["id"] == table_id(kind))
        require(len(rows) == entry["rows"], "integrity_failed", "input_count")
    return manifest, data


def reconcile_tables(expected, actual):
    for kind, (_, keys) in TABLES.items():
        order = lambda row, keys=keys: tuple(row[k] for k in keys)
        left, right = expected[kind], actual[kind]
        if kind != "criteria_catalog":
            left, right = sorted(left, key=order), sorted(right, key=order)
        require(left == right, "quality_failed", "roundtrip/" + kind)


def read_municipal(package: Path) -> dict:
    manifest = read_manifest(package)
    return {label: read_content(package, manifest, kind, TABLES[kind][0]) for label, kind in (
        ("territories", "municipality"), ("indicators", "municipality_indicator"),
        ("rent", "rent_by_municipality_typology"), ("climate_monthly", "municipality_climate_monthly"))}


def read_parishes(package: Path, dico: str) -> dict:
    import re
    if not isinstance(dico, str) or not re.fullmatch(r"[0-9]{4}", dico):
        fail("invalid_reference", "dico")
    manifest = read_manifest(package)
    return {label: read_content(package, manifest, kind, TABLES[kind][0].format(dico=dico))
            for label, kind in (("territories", "parish"), ("indicators", "parish_indicator"),
                                ("rent", "rent_by_parish_typology"))}
