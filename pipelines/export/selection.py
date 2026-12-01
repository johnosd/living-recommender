"""Seleção local com ponto de commit único e recuperação explícita por journal."""

import os
import re
from collections.abc import Callable
from pathlib import Path

from pipelines.export.package import validate_package
from pipelines.export.transaction import root_lock, safe_id, sync_directory, write_json
from pipelines.export.validation import (
    PackageError,
    canonical,
    confined,
    decode,
    fail,
    file_sha,
    read_json,
    require,
    safe_path,
    sha,
    validate_document,
)


def version_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"v[0-9a-f]{64}", value):
        fail("version_missing", "identidade inválida")
    return value


def package_digest(package):
    return {path.relative_to(package).as_posix(): file_sha(path)
            for path in sorted(package.rglob("*")) if safe_path(path).is_file()}


def target_package(root, version):
    package = confined(root, "published/" + version_id(version))
    if not package.is_dir():
        fail("version_missing")
    report = validate_package(package)
    require(report["version"] == version, "integrity_failed", "target_version")
    return package


def read_current(root):
    path = confined(root, "published/current.json")
    if not path.exists():
        return None, None
    try:
        raw = path.read_bytes()
        current = decode(raw)
        validate_document("current", current)
        package = target_package(root, current["data_version"])
        require(file_sha(package / "manifest.json") == current["manifest_sha256"], "current_invalid")
        return current, raw
    except (PackageError, OSError):
        fail("current_invalid")


def journals(root):
    parent = confined(root, ".exports/selection")
    for path in sorted(parent.glob("*/journal.json")):
        yield safe_path(path), read_json(path)


def raw_current(root):
    path = confined(root, "published/current.json")
    return path.read_bytes() if path.exists() else None


def select_version(root: Path, version: str, *, run_id: str, operation: str = "activate",
                   event: Callable[[str], None] | None = None) -> dict:
    root = safe_path(root)
    safe_id(run_id)
    version_id(version)
    require(operation in {"activate", "rollback"}, "schema_invalid", "operation")
    work = confined(root, ".exports/selection/" + run_id)
    with root_lock(root):
        if work.exists():
            fail("run_exists")
        history = list(journals(root))
        if any(row.get("status") not in {"committed", "aborted"} for _, row in history):
            fail("recovery_required", "operação pendente")
        before, before_raw = read_current(root)
        package = target_package(root, version)
        if operation == "rollback":
            known = {row["after"]["data_version"] for _, row in history if row["status"] == "committed"}
            require(before is not None and version in known, "previous_missing")
        if before is not None and before["data_version"] == version:
            return {"operation": operation, "operation_id": run_id, "version": version, "status": "unchanged"}
        baseline = package_digest(package)
        after = {"contract_version": "1.0.0", "data_version": version,
                 "manifest_sha256": baseline["manifest.json"], "operation_id": run_id,
                 "previous_version": before["data_version"] if before else None}
        after_raw = canonical(after)
        journal = {"format": 1, "operation_id": run_id, "operation": operation, "status": "prepared",
                   "before": before, "after": after, "before_sha256": sha(before_raw) if before_raw else None,
                   "after_sha256": sha(after_raw)}
        work.mkdir(parents=True)
        journal_path = work / "journal.json"
        write_json(journal_path, journal)
        pointer = confined(root, "published/current.json")
        temporary = confined(root, "published/current." + run_id + ".tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(after_raw)
                stream.flush()
                os.fsync(stream.fileno())
            if event:
                event("before_replace")
            require(raw_current(root) == before_raw and package_digest(package) == baseline,
                    "integrity_failed", "concurrent_change")
            os.replace(temporary, pointer)  # ponto único de commit
            sync_directory(pointer.parent)
            if event:
                event("after_replace")
            journal["status"] = "committed"
            write_json(journal_path, journal)
            return {"operation": operation, "operation_id": run_id, "version": version, "status": "committed"}
        except Exception as exc:
            actual = raw_current(root)
            if actual == before_raw:
                journal["status"] = "aborted"
                write_json(journal_path, journal)
                if isinstance(exc, PackageError):
                    raise
                fail("selection_aborted", "seleção anterior preservada")
            if actual == after_raw:
                journal["status"] = "committed"
                write_json(journal_path, journal)
                return {"operation": operation, "operation_id": run_id, "version": version,
                        "status": "committed", "diagnostic": "post_commit_error"}
            journal["status"] = "recovery_required"
            write_json(journal_path, journal)
            fail("recovery_required")


def recover_selection(root: Path, *, run_id: str) -> dict:
    root = safe_path(root)
    safe_id(run_id)
    with root_lock(root):
        path = confined(root, ".exports/selection/" + run_id + "/journal.json")
        journal = read_json(path)
        require(journal.get("format") == 1 and journal.get("operation_id") == run_id, "recovery_required", "journal")
        before, after = journal["before"], journal["after"]
        validate_document("current", after)
        if before is not None:
            validate_document("current", before)
        actual = raw_current(root)
        try:
            current, _ = read_current(root)
        except PackageError:
            fail("recovery_required", "current inválido")
        if actual is not None and sha(actual) == journal["after_sha256"] and current == after:
            status, version = "committed", after["data_version"]
        elif ((actual is None and before is None and journal["before_sha256"] is None)
              or (actual is not None and sha(actual) == journal["before_sha256"] and current == before)):
            status, version = "aborted", before["data_version"] if before else None
        else:
            fail("recovery_required", "estado divergente")
        require(journal["status"] not in {"committed", "aborted"} or journal["status"] == status,
                "recovery_required", "journal terminal divergente")
        journal["status"] = status
        write_json(path, journal)
        return {"operation": "recover", "operation_id": run_id, "status": status, "version": version}


def inspect_selection(root):
    root = safe_path(root)
    current, _ = read_current(root)
    return {"operation": "inspect", "status": "current" if current else "no_current",
            "version": current["data_version"] if current else None, "current": current,
            "operations": [{"operation_id": row["operation_id"], "status": row["status"]}
                           for _, row in journals(root)]}
