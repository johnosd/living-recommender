"""JSON estrito, schemas offline e leitura com integridade do contrato estático."""

import hashlib
import json
import math
import re
import stat
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker, validators

from pipelines.export.model import CONTRACT_VERSION, SCHEMA_PATH

# Só resultados positivos de schema, nunca dados, integridade ou relações. Cada consulta
# recalcula o digest do conteúdo atual; alterar um objeto retornado invalida a chave.
_VERIFIED_SCHEMAS = set()


class PackageError(ValueError):
    """Diagnóstico público estável, sem valores arbitrários dos insumos."""


def fail(code, detail=""):
    raise PackageError(f"{code}: {detail}" if detail else code)


def safe_path(path):
    path = Path(path)
    if ".." in path.parts:
        fail("unsafe_path")
    path = path.absolute()
    for part in (path, *path.parents):
        if part.is_symlink() or part.is_junction():
            fail("unsafe_path", "redirecionamento")
        if part.exists():
            meta = part.stat(follow_symlinks=False)
            if getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                fail("unsafe_path", "reparse")
            if part.is_file() and meta.st_nlink > 1:
                fail("unsafe_path", "hardlink")
    return path


def confined(root, relative):
    root = safe_path(root)
    relative = Path(relative)
    if relative.is_absolute() or relative.drive or ".." in relative.parts:
        fail("unsafe_path")
    target = safe_path(root / relative)
    if not target.is_relative_to(root):
        fail("unsafe_path")
    return target


def numeric_and_private(value):
    if type(value) is float and not math.isfinite(value):
        fail("nonfinite_number")
    if type(value) is int and abs(value) > 9007199254740991:
        fail("schema_invalid", "integer_precision")
    if isinstance(value, str) and re.search(
        r"(?i)((?<![a-z0-9])[a-z]:[\\/]|\\\\|(?:^|\s)/(?:Users|home|private|tmp|mnt)/|AIza[\w-]{30,}|sk-proj-[\w-]+)", value
    ):
        fail("schema_invalid", "private_metadata")
    if isinstance(value, dict):
        for item in value.values():
            numeric_and_private(item)
    elif isinstance(value, list):
        for item in value:
            numeric_and_private(item)


def canonical(value):
    numeric_and_private(value)
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    path = safe_path(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("schema_invalid", "duplicate_json_key")
        result[key] = value
    return result


def decode(data):
    try:
        return json.loads(data, object_pairs_hook=unique_pairs,
                          parse_constant=lambda _: fail("nonfinite_number"))
    except (ValueError, UnicodeError) as exc:
        if isinstance(exc, PackageError):
            raise
        fail("schema_invalid", "json")


def read_json(path):
    try:
        return decode(safe_path(path).read_bytes())
    except OSError:
        fail("integrity_failed", "arquivo ausente ou ilegível")


@lru_cache(maxsize=1)
def schema():
    value = read_json(SCHEMA_PATH)
    Draft202012Validator.check_schema(value)
    return value


@lru_cache(maxsize=64)
def validator(kind):
    document = schema()
    if kind not in document["$defs"]:
        fail("schema_invalid", "entidade desconhecida")
    strict = validators.extend(Draft202012Validator, type_checker=Draft202012Validator.TYPE_CHECKER.redefine(
        "integer", lambda _, item: type(item) is int))
    return strict({"$ref": "#/$defs/" + kind, "$defs": document["$defs"]}, format_checker=FormatChecker())


def validate_document(kind, document, *, contract_version=CONTRACT_VERSION):
    if contract_version != CONTRACT_VERSION:
        fail("contract_version")
    key = kind, hashlib.sha256(canonical(document)).digest()
    if key in _VERIFIED_SCHEMAS:
        return
    error = next(validator(kind).iter_errors(document), None)
    if error:
        # Não reproduzir mensagens de jsonschema: elas incluem o valor privado inválido.
        path = "/".join(str(p) if isinstance(p, int) else re.sub(r"[^a-zA-Z0-9_]", "?", p)
                        for p in error.absolute_path)
        fail("schema_invalid", f"{kind}/{path}: {error.validator}")
    if len(_VERIFIED_SCHEMAS) >= 350_000:
        _VERIFIED_SCHEMAS.clear()
    _VERIFIED_SCHEMAS.add(key)


def read_manifest(package):
    package = safe_path(package)
    manifest = read_json(package / "manifest.json")
    if not isinstance(manifest, dict):
        fail("schema_invalid", "manifest/object")
    if manifest.get("contract_version") != CONTRACT_VERSION:
        fail("contract_version")
    validate_document("manifest", manifest)
    if re.fullmatch(r"v[0-9a-f]{64}", package.name) and package.name != manifest["data_version"]:
        fail("integrity_failed", "directory_version")
    descriptor = {k: v for k, v in manifest.items() if k != "data_version"}
    if "v" + sha(canonical(descriptor)) != manifest["data_version"]:
        fail("integrity_failed", "data_version")
    paths = [entry["path"] for entry in manifest["files"]]
    if len(set(paths)) != len(paths):
        fail("duplicate_key", "files")
    for path in paths:
        confined(package, path)
    return manifest


def read_content(package, manifest, kind, relative):
    entries = [entry for entry in manifest["files"] if entry["path"] == relative]
    if len(entries) != 1:
        fail("integrity_failed", "inventory")
    entry = entries[0]
    from pipelines.export.model import table_id
    require(entry["table"] == table_id(kind), "integrity_failed", "table_binding")
    try:
        raw = confined(package, relative).read_bytes()
    except OSError:
        fail("integrity_failed", "arquivo ausente")
    if len(raw) != entry["bytes"] or sha(raw) != entry["sha256"]:
        fail("integrity_failed", relative)
    document = decode(raw)
    require(isinstance(document, dict) and isinstance(document.get("rows"), list), "schema_invalid", "envelope")
    validate_document(kind + "_envelope", {**document, "rows": []})
    for row in document["rows"]:
        validate_document(kind, row)
    if document["catalog_version"] != manifest["catalog_version"] or len(document["rows"]) != entry["rows"]:
        fail("integrity_failed", "envelope")
    return document["rows"]


def require(condition, code="invalid_reference", detail=""):
    if not condition:
        fail(code, detail)


def validate_tables(data, catalog_version, *, validate_rows=True):
    """Conferir domínio/relações sem recalcular indicadores ou parâmetros de normalização."""
    from collections import defaultdict

    from pipelines.export.model import DIMENSIONS, RENT_MEASURES, TABLES

    indexes = {}
    for kind, (_, keys) in TABLES.items():
        index = {}
        for row in data[kind]:
            if validate_rows:
                validate_document(kind, row)
            if kind not in DIMENSIONS:
                require(row["catalog_version"] == catalog_version, "input_incoherent", "catalog_version")
            key = tuple(row[k] for k in keys)
            require(key not in index, "duplicate_key", kind)
            index[key] = row
        indexes[kind] = index
    municipalities, parishes = indexes["municipality"], indexes["parish"]
    require(bool(municipalities), "invalid_reference", "empty_municipalities")
    caops = {r["caop_version"] for k in DIMENSIONS for r in data[k]}
    require(len(caops) == 1, "input_incoherent", "caop_version")
    for row in data["parish"]:
        require((row["dico"],) in municipalities and row["dicofre"].startswith(row["dico"]),
                detail="parish_parent")
        for field in ("district_or_island", "autonomous_region"):
            if row.get(field) is not None:
                require(row[field] == municipalities[(row["dico"],)].get(field), detail="parish_context")
    catalog = {r["criterion_id"]: r for r in data["criteria_catalog"]}
    require(bool(catalog), detail="catalog")
    for row in catalog.values():
        require(all(isinstance(row[k], str) and row[k] for k in
                    ("label_pt", "label_en", "category_label_pt", "category_label_en", "unit", "methodology_pt")),
                "schema_invalid", "catalog_labels")
        low, high = row["default_range_min"], row["default_range_max"]
        require(low is None or high is None or low <= high, "schema_invalid", "range")
        for option in row["options"] or []:
            low, high = option["range"]
            require(low is None or high is None or low <= high, "schema_invalid", "option_range")

    hierarchy = {}
    for kind in ("rent_by_municipality_typology", "rent_by_parish_typology",
                 "rent_by_district_typology", "rent_by_region_typology"):
        for row in data[kind]:
            n, m = row["n_eligible"], row["n_eur_m2"]
            require(row["n_listings"] == n + row["n_outliers"] and m <= n, "quality_failed", "rent_counts")
            for metric in ("rent_median", "rent_p25", "rent_p75"):
                require((row[metric] is not None) == (n >= 10), "quality_failed", "rent_sample")
            require((row["eur_m2_median"] is not None) == (m >= 10), "quality_failed", "eur_m2_sample")
            if n >= 10:
                require(row["rent_p25"] <= row["rent_median"] <= row["rent_p75"], "quality_failed", "quartiles")
            expected = "suficiente" if n >= 10 else "amostra_insuficiente" if n else "sem_anuncios"
            require(row["sample_status"] == expected, "quality_failed", "sample_status")
            if "dico" in row:
                require((row["dico"],) in municipalities, detail="rent_dico")
            if "dicofre" in row:
                require((row["dicofre"],) in parishes and parishes[(row["dicofre"],)]["dico"] == row["dico"],
                        detail="rent_parish")
            if kind == "rent_by_municipality_typology":
                context = row["district_or_island"], row["source_region"]
                require(row["district_or_island"] == municipalities[(row["dico"],)].get("district_or_island"),
                        detail="rent_district")
                require(row["dico"] not in hierarchy or hierarchy[row["dico"]] == context, detail="hierarchy")
                hierarchy[row["dico"]] = context
    districts = {r.get("district_or_island") for r in data["municipality"]}
    regions = {context[1] for context in hierarchy.values() if context[1] is not None}
    for row in data["rent_by_district_typology"]:
        require(row["district_or_island"] in districts, detail="district")
    for row in data["rent_by_region_typology"]:
        require(row["source_region"] in regions, detail="source_region")
    typologies = {"ALL", "T0", "T1", "T2", "T3", "T4+"}
    for kind, places in (("rent_by_municipality_typology", municipalities), ("rent_by_parish_typology", parishes)):
        require(set(indexes[kind]) == {(place[0], t) for place in places for t in typologies},
                "quality_failed", "rent_coverage")

    profiles = {}
    for kind, level, key, places in (("municipality_indicator", "municipio", "dico", municipalities),
                                    ("parish_indicator", "freguesia", "dicofre", parishes)):
        grouped = defaultdict(list)
        for row in data[kind]:
            require((row[key],) in places, detail="indicator_territory")
            if level == "freguesia":
                require(row["dico"] == parishes[(row["dicofre"],)]["dico"], detail="indicator_parent")
            criterion = catalog.get(row["criterion_id"])
            require(criterion is not None and criterion["status"] == "disponivel", detail="criterion")
            require(row["category"] == criterion["category"] and row["unit"] == criterion["unit"],
                    "quality_failed", "indicator_metadata")
            grouped[(row["criterion_id"], row["variant"])].append(row)
            if row["value"] is not None:
                require(all(bool(row[field]) for field in ("source_id", "dataset_id", "period", "license_id")),
                        "quality_failed", "provenance")
            if row["source_id"] == "google_distances" and row["value"] is not None:
                require("Google" in row["attribution"], "quality_failed", "attribution")
            if row["origin"] == "proprio":
                require(row["origin_level"] == level, detail="own_level")
            if row["origin"] == "ausente":
                continue
            measure = RENT_MEASURES.get(row["criterion_id"])
            source = None
            if row["origin"] == "herdado":
                ref = row["origin_reference"]
                require(ref["level"] == row["origin_level"] and ref["criterion_id"] == row["criterion_id"]
                        and ref["variant"] == row["variant"], detail="origin_reference")
                source_level = row["origin_level"]
                if source_level == "municipio":
                    require(level == "freguesia" and ref["territory"] == row["dico"], detail="municipal_origin")
                    source = indexes["municipality_indicator"].get((row["dico"], row["criterion_id"], row["variant"]))
                    require(source is not None and source["origin"] == "proprio", detail="municipal_origin")
                    require(row["value"] == source["value"], "quality_failed", "inherited_value")
                    if measure:
                        source = indexes["rent_by_municipality_typology"].get((row["dico"], row["variant"]))
                else:
                    require(measure is not None and source_level in {"distrito", "regiao"}, detail="rent_origin")
                    context = hierarchy[row["dico"]][0 if source_level == "distrito" else 1]
                    require(ref["territory"] == context, detail="source_territory")
                    source = indexes["rent_by_district_typology" if source_level == "distrito" else
                                     "rent_by_region_typology"].get((context, row["variant"]))
            elif measure:
                source = indexes["rent_by_municipality_typology" if level == "municipio" else
                                 "rent_by_parish_typology"].get((row[key], row["variant"]))
            if source is not None or measure is not None or row["origin"] == "herdado":
                require(source is not None, detail="source_missing")
                if measure:
                    metric, count = measure
                    require(source[count] >= 10 and source[metric] == row["value"], "quality_failed", "origin_sample/value")
                for field in ("source_id", "license_id", "attribution"):
                    require(row[field] == source[field], "quality_failed", "inherited_provenance")
                require(row["period"] == source["snapshot_month" if measure else "period"],
                        "quality_failed", "inherited_period")
            if level == "municipio" and measure:
                stats = indexes["rent_by_municipality_typology"][(row["dico"], row["variant"])]
                field = "reference_level" if measure[0] == "rent_median" else "reference_level_eur_m2"
                require(stats[field] == row["origin_level"], detail=field)
        for group in grouped.values():
            require({(r[key],) for r in group} == set(places), "quality_failed", "indicator_coverage")
        profiles[level] = grouped
    for row in data["municipality_climate_monthly"]:
        require((row["dico"],) in municipalities, detail="climate_dico")
        require(row["window_start"] <= row["window_end"], "quality_failed", "climate_window")
        require(all(bool(row[k]) for k in ("source_id", "license_id")),
                "quality_failed", "climate_provenance")

    expected_quality, expected_norm = set(), set()
    for criterion in catalog.values():
        cid = criterion["criterion_id"]
        for level in criterion["levels"]:
            if criterion["status"] == "fonte_pendente":
                expected_quality.add((cid, level, ""))
                continue
            groups = [(variant, rows) for (c, variant), rows in profiles[level].items() if c == cid]
            require(bool(groups), "quality_failed", "available_without_profile")
            for variant, group in groups:
                key = cid, level, variant
                expected_quality.add(key)
                quality = indexes["data_quality"].get(key)
                require(quality is not None, "quality_failed", "quality_missing")
                own = [r for r in group if r["origin"] == "proprio"]
                inherited = [r for r in group if r["origin"] == "herdado"]
                counts = {"territories_expected": len(group), "with_value": len(own),
                          "missing": len(group) - len(own), "inherited": len(inherited),
                          "zero_by_convention": sum(r["value_status"] == "zero_convencao_fonte" for r in own),
                          "older_period": sum(r["is_older_period"] for r in own), "stale": sum(r["is_stale"] for r in own)}
                for origin in ("municipio", "distrito", "regiao"):
                    counts["inherited_" + origin] = sum(r["origin_level"] == origin for r in inherited)
                stats = data["rent_by_municipality_typology" if level == "municipio" else "rent_by_parish_typology"]
                counts["outliers"] = (sum(r["n_outliers"] for r in stats if r["typology"] == variant)
                                      if any(r["source_id"] == "idealista" for r in group) else 0)
                require(all(quality[k] == value for k, value in counts.items()), "quality_failed", "quality_counts")
                latest = max((r["dataset_latest_period"] for r in group if r["dataset_latest_period"] is not None), default=None)
                require(quality["dataset_latest_period"] == latest and quality["status"] == criterion["status"],
                        "quality_failed", "quality_period/status")
                if own:
                    expected_norm.add(key)
                    normal = indexes["criteria_normalization"].get(key)
                    require(normal is not None and normal["n"] == len(own), "quality_failed", "normalization_population")
                    require(normal["min"] <= normal["p5"] <= normal["p95"] <= normal["max"]
                            and normal["is_degenerate"] == (normal["p5"] == normal["p95"]),
                            "quality_failed", "normalization_parameters")
    require(set(indexes["data_quality"]) == expected_quality, "quality_failed", "quality_keys")
    require(set(indexes["criteria_normalization"]) == expected_norm, "quality_failed", "normalization_keys")
    for key in expected_quality:
        row = indexes["data_quality"][key]
        if catalog[key[0]]["status"] == "fonte_pendente":
            counts = [v for k, v in row.items() if type(v) is int]
            require(all(v == 0 for v in counts) and bool(row["pending_reason"]), "quality_failed", "pending_quality")
    return indexes
