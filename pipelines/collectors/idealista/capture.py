"""Importação de uma execução registrada, sem misturar backups e sem modificar a origem."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from pipelines.collectors._shared.catalog import get_manual_snapshot_source
from pipelines.collectors._shared.manifest import encode_manifest
from pipelines.collectors._shared.storage import validate_key
from pipelines.collectors.idealista.snapshot import (
    IdealistaError,
    check_local_paths,
    latest_snapshot,
    read_rows,
    snapshot_fingerprint,
    validate_month,
)


def _regular(path):
    if path.is_symlink() or path.is_junction():
        raise IdealistaError("symlink/junction não permitido no registro ou origem")


def validate_record(data, month):
    """Valida estados e identidade; lista de arquivos é uma allowlist, não uma busca."""
    if (not isinstance(data, dict) or data.get("schemaVersion") != 1
            or data.get("yearMonth") != month.replace("-", "")
            or not isinstance(data.get("sessionId"), str) or not data["sessionId"].strip()
            or not isinstance(data.get("items"), list) or not data["items"]):
        raise IdealistaError("registro da coleta inválido ou de outro mês")
    try:
        stamp = datetime.fromisoformat(data["generatedAt"])
        if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0):
            raise ValueError
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise IdealistaError("registro sem instante UTC válido") from exc
    files, identities, states = {}, set(), Counter()
    for item in data["items"]:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not item["path"]:
            raise IdealistaError("recibo sem identidade")
        if item["path"] in identities:
            raise IdealistaError("recibo repetido no registro")
        identities.add(item["path"])
        state = item.get("state")
        if state not in {"completo", "limitado", "sem_anuncios"}:
            raise IdealistaError("registro contém item pendente/falho, não vazio comprovado")
        for field in ("obtained", "pages"):
            if type(item.get(field)) is not int or item[field] < 0:
                raise IdealistaError("contagem inválida no recibo")
        declared = item.get("declaredTotal")
        if declared is not None and (type(declared) is not int or declared < 0):
            raise IdealistaError("contagem declarada inválida no recibo")
        if item["pages"] < 1:
            raise IdealistaError("recibo sem página confirmada")
        if state == "sem_anuncios":
            if item["obtained"] or declared != 0 or item.get("file"):
                raise IdealistaError("recibo vazio sem comprovação")
        else:
            name = validate_key(item.get("file"))
            # O writer registra caminho relativo à pasta base, ex. 202611/Porto.json.
            name = name.removeprefix(month.replace("-", "") + "/")
            if (not name.lower().endswith(".json") or name == "_collection_record.json"
                    or name in files or "backup" in name.lower().split("/")):
                raise IdealistaError("arquivo inválido/duplicado no recibo")
            files[name] = item
        states[state] += 1
    return files, dict(sorted(states.items()))


def record_discrepancies(record):
    """Estado do coletor não comprova total estável da oferta; preservar as duas contagens."""
    return [{key: item.get(key) for key in ("concelho", "freguesia", "state", "declaredTotal", "obtained", "pages")}
            for item in record["items"] if item.get("declaredTotal") is not None
            and item["declaredTotal"] != item["obtained"]]


def import_capture(catalog, *, storage, directory, collection_record, snapshot_month,
                   run_id, imported_at_utc):
    """Concilia tudo antes do primeiro raw; manifest changed é o commit imutável."""
    validate_month(snapshot_month)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id or ""):
        raise IdealistaError("run_id inválido")
    timestamp = datetime.fromisoformat(imported_at_utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() != timedelta(0):
        raise IdealistaError("imported_at_utc deve ser UTC")
    directory, collection_record = Path(directory), Path(collection_record)
    if hasattr(storage, "root"):
        check_local_paths(directory, storage.root)
        check_local_paths(collection_record, storage.root)
    for parent in (directory, *directory.parents):
        _regular(parent)
    for parent in (collection_record, *collection_record.parents):
        _regular(parent)
    payload = collection_record.read_bytes()
    try:
        record = json.loads(payload.decode("utf-8-sig"))
    except (UnicodeError, ValueError) as exc:
        raise IdealistaError("registro JSON inválido") from exc
    expected, states = validate_record(record, snapshot_month)
    paths = sorted(directory.rglob("*"))
    for path in paths:
        _regular(path)
    actual = {p.relative_to(directory).as_posix(): p for p in paths if p.is_file() and p.suffix.lower() == ".json"}
    missing = set(expected) - set(actual)
    excluded = sorted(set(actual) - set(expected))
    if missing or any("backup" not in p.lower().split("/")[:-1] for p in excluded):
        raise IdealistaError("registro diverge do inventário: arquivo ausente ou extra desconhecido")
    source = get_manual_snapshot_source(catalog)
    manifest_key = f"manifests/idealista/{run_id}.json"
    if manifest_key in storage.list_keys("manifests/idealista/"):
        raise IdealistaError("run_id já usado")
    prefix = f"raw/source=idealista/snapshot={snapshot_month}/run_id={run_id}/"
    collection = {"raw_key": prefix + "_collection_record.json", "sha256": hashlib.sha256(payload).hexdigest(),
                  "bytes": len(payload), "session_id": record["sessionId"], "generated_at_utc": record["generatedAt"],
                  "states": states, "excluded_files": excluded, "count_discrepancies": record_discrepancies(record)}
    with TemporaryDirectory(prefix="idealista-capture-") as temporary:
        entries, staged = [], []
        for index, (name, item) in enumerate(sorted(expected.items())):
            original = actual[name].read_bytes()
            copied = Path(temporary) / f"{index}.json"
            copied.write_bytes(original)
            rows = read_rows(copied)
            if len(rows) != item["obtained"]:
                raise IdealistaError("contagem de anúncios diverge do recibo")
            entries.append({"relative_path": name, "key": prefix + name,
                            "sha256": hashlib.sha256(original).hexdigest(), "bytes": len(original), "records": len(rows)})
            staged.append(copied)
        if collection_record.read_bytes() != payload or any(
                hashlib.sha256(actual[e["relative_path"]].read_bytes()).hexdigest() != e["sha256"] for e in entries):
            raise IdealistaError("origem/registro mudou durante a seleção")
        fingerprint = snapshot_fingerprint(entries, collection)
        result = {"schema_version": 2, "source_id": "idealista", "run_id": run_id, "source_run_id": run_id,
                  "snapshot_month": snapshot_month, "reference_period": snapshot_month,
                  "collected_at_utc": None, "imported_at_utc": imported_at_utc,
                  "source_directory": str(directory.resolve()), "status": "changed", "error": None,
                  "files": entries, "records": sum(e["records"] for e in entries),
                  "snapshot_sha256": fingerprint, "collection": collection,
                  **{k: source[k] for k in ("publisher", "responsible_party", "collection_method", "license_id",
                                           "attribution", "usage_restriction")}}
        previous = latest_snapshot(storage, snapshot_month)
        if previous and fingerprint == previous["snapshot_sha256"]:
            result.update(status="unchanged", source_run_id=previous["run_id"],
                          files=previous["files"], collection=previous["collection"])
        else:
            for entry, copied in zip(entries, staged, strict=True):
                storage.put_file(entry["key"], copied)
            storage.put(collection["raw_key"], payload)
        storage.put(manifest_key, encode_manifest(result))
    return {**result, "manifest_key": manifest_key}
