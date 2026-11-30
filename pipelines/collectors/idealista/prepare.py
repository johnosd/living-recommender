"""Normalização e resolução territorial de snapshots manuais."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

from pipelines.collectors._shared.manifest import file_digest
from pipelines.collectors._shared.storage import LocalStorage
from pipelines.collectors.idealista.normalize import normalize_listing
from pipelines.collectors.idealista.report import write_report
from pipelines.collectors.idealista.snapshot import (
    IdealistaError,
    latest_snapshot,
    read_rows,
)
from pipelines.collectors.idealista.territory import TerritoryResolver

BASE_COLUMNS = [
    "listing_id", "source_id", "snapshot_month", "dico", "dicofre", "locality_level", "locality_raw",
    "source_region", "parish_match_method", "asking_rent_eur", "area_m2", "bedrooms", "typology", "quality_flags",
    "source_subregion", "source_municipality", "source_parish",
    "resolved_region", "region_match_method", "resolution_version", "enrichment_run_id",
    "source_run_id", "raw_key", "raw_sha256", "relative_path", "source_row", "collected_at_utc",
    "imported_at_utc", "processed_at_utc", "license_id", "attribution",
]
CONFLICT_COLUMNS = ("asking_rent_eur", "area_m2", "bedrooms", "dico", "dicofre")


def _typed(frame):
    for column in frame.columns:
        if column in ("asking_rent_eur", "area_m2"):
            frame[column] = frame[column].astype("Float64")
        elif column in ("bedrooms", "source_row", "occurrence_count", "duplicate_count"):
            frame[column] = frame[column].astype("Int64")
        elif column == "has_conflict":
            frame[column] = frame[column].astype(bool)
        else:
            frame[column] = frame[column].astype("string")
    return frame


def _unique(occurrences):
    groups = defaultdict(list)
    for row in occurrences.to_dict("records"):
        groups[row["listing_id"]].append(row)
    rows = []
    for identity in sorted(groups):
        group = groups[identity]
        chosen = dict(group[0])
        conflicts = []
        if len(group) > 1:
            conflicts = [column for column in CONFLICT_COLUMNS
                         if len({None if pd.isna(row[column]) else row[column] for row in group}) > 1]
        chosen.update(occurrence_count=len(group), duplicate_count=len(group) - 1,
                      has_conflict=bool(conflicts), conflict_fields="|".join(conflicts))
        if "dico" in conflicts:
            chosen.update(dico=None, dicofre=None, locality_level="conflict", parish_match_method="conflict")
        elif "dicofre" in conflicts:
            chosen.update(dicofre=None, parish_match_method="conflict")
        rows.append(chosen)
    columns = BASE_COLUMNS + ["occurrence_count", "duplicate_count", "has_conflict", "conflict_fields"]
    return _typed(pd.DataFrame(rows, columns=columns))


def _coverage(listings, municipalities, manifest):
    rows = []
    for municipality in municipalities.itertuples(index=False):
        selected = listings[listings["dico"].eq(municipality.dico).fillna(False)]
        rows.append({"level": "municipio", "territory": municipality.dico, "name": municipality.official_name,
                     "listings": len(selected), "with_price": int(selected.asking_rent_eur.notna().sum()),
                     "with_parish": int(selected.dicofre.notna().sum())})
    regional = listings[listings["locality_level"] == "regiao"]
    for (region, locality), selected in regional.groupby(["source_region", "locality_raw"], dropna=False):
        territory = locality if pd.isna(region) else f"{region}/{locality}"
        rows.append({"level": "regiao", "territory": territory, "name": locality, "listings": len(selected),
                     "with_price": int(selected.asking_rent_eur.notna().sum()), "with_parish": 0})
    conflict = listings[listings["locality_level"] == "conflict"]
    if len(conflict):
        rows.append({"level": "conflict", "territory": "conflict", "name": "Conflitos territoriais",
                     "listings": len(conflict), "with_price": int(conflict.asking_rent_eur.notna().sum()),
                     "with_parish": 0})
    report = pd.DataFrame(rows)
    report["snapshot_month"] = manifest["snapshot_month"]
    report["source_run_id"] = manifest["run_id"]
    report["license_id"] = manifest["license_id"]
    report["attribution"] = manifest["attribution"]
    return report


def prepare_snapshot(root, output_dir, *, snapshot_month, processed_at_utc,
                     file_localities=None, parish_synonyms=None, source_run_id=None, enrichment_path=None):
    """Verifica todo o lote antes de normalizar; só escreve na área candidata."""
    root, output_dir = Path(root), Path(output_dir)
    storage = LocalStorage(root)
    manifest = latest_snapshot(storage, snapshot_month, source_run_id=source_run_id)
    if manifest is None:
        raise IdealistaError(f"snapshot {snapshot_month} não importado; execute import_idealista_snapshot")
    silver = root / "lake" / "silver"
    for dimension in ("dim_municipality", "dim_parish"):
        if not (silver / dimension / "data.parquet").is_file():
            raise IdealistaError("dimensões CAOP ausentes; execute build_caop")
    municipalities = pd.read_parquet(silver / "dim_municipality" / "data.parquet")
    parishes = pd.read_parquet(silver / "dim_parish" / "data.parquet")
    resolver = TerritoryResolver(municipalities, parishes, file_localities=file_localities,
                                 parish_synonyms=parish_synonyms)
    collection = manifest.get("collection")
    if collection:
        from pipelines.collectors.idealista.capture import (
            record_discrepancies,
            validate_record,
        )
        payload = storage.get(collection["raw_key"])
        if hashlib.sha256(payload).hexdigest() != collection["sha256"] or len(payload) != collection["bytes"]:
            raise IdealistaError("checksum do registro da coleta divergente")
        record = json.loads(payload)
        expected, states = validate_record(record, snapshot_month)
        if states != collection["states"] or set(expected) != {e["relative_path"] for e in manifest["files"]}:
            raise IdealistaError("registro e inventário divergentes")
        collection = {**collection, "count_discrepancies": record_discrepancies(record)}
    inputs = []
    for entry in sorted(manifest["files"], key=lambda value: value["relative_path"]):
        path = storage.local_path(entry["key"])
        if not path.is_file():
            raise IdealistaError(f"raw ausente: {entry['key']}")
        digest = file_digest(path, key=entry["key"], region=entry["relative_path"])
        if digest["sha256"] != entry["sha256"] or digest["bytes"] != entry["bytes"]:
            raise IdealistaError(f"checksum/tamanho divergente: {entry['key']}")
        rows = read_rows(path)
        if len(rows) != entry["records"]:
            raise IdealistaError(f"contagem divergente: {entry['key']}")
        # Mesmo arquivos sem anúncios devem ter localidade conhecida.
        territory = (resolver.resolve_file(entry["relative_path"])
                     if not rows or any("Município" not in row for row in rows) else None)
        inputs.append((entry, rows, territory))
    records, proposals = [], []
    for entry, rows, territory in inputs:
        for index, row in enumerate(rows, 1):
            resolution = (resolver.resolve_metadata(row) if "Município" in row
                          else resolver.resolve_listing(territory, row.get("Titulo")))
            if resolution.get("dico") and not resolution.get("dicofre"):
                for proposal in resolver.propose_parishes(resolution["dico"], row.get("Freguesia") or row.get("Titulo")):
                    proposals.append({"listing_id": str(row["id"]).strip(), "relative_path": entry["relative_path"],
                                      "source_row": index, "dico": resolution["dico"], **proposal})
            records.append({
                "listing_id": str(row["id"]).strip(), "source_id": "idealista", "snapshot_month": snapshot_month,
                **resolution, **normalize_listing(row),
                "resolved_region": resolution.get("source_region"), "region_match_method": "declared",
                "resolution_version": "013-v1", "enrichment_run_id": None,
                "source_subregion": row.get("Sub-região"), "source_municipality": row.get("Município"),
                "source_parish": row.get("Freguesia"),
                "source_run_id": manifest["run_id"], "raw_key": entry["key"], "raw_sha256": entry["sha256"],
                "relative_path": entry["relative_path"], "source_row": index, "collected_at_utc": None,
                "imported_at_utc": manifest["imported_at_utc"], "processed_at_utc": processed_at_utc,
                "license_id": manifest["license_id"], "attribution": manifest["attribution"],
            })
    if enrichment_path is not None:
        from pipelines.collectors.idealista.enrichment import fingerprint
        from pipelines.collectors.idealista.transaction import digest_path
        package = json.loads(Path(enrichment_path).read_text(encoding="utf-8"))
        if (package.get("snapshot_sha256") != manifest["snapshot_sha256"]
                or package.get("caop_sha256") != fingerprint(digest_path(silver / "dim_parish"))
                or package.get("license_review") != "approved" or not package.get("approval_ref")
                or not package.get("evaluation_sha256") or not package.get("policy_sha256")):
            raise IdealistaError("enriquecimento não corresponde ao snapshot/CAOP ou gates não aprovados")
        decisions = {}
        for decision in package["decisions"]:
            identity = decision.get("listing_id")
            if (not identity or identity in decisions or decision.get("status") != "accepted"
                    or decision.get("independent") is not True or not decision.get("reviewed_by")
                    or not decision.get("evidence_ref") or decision.get("dico") not in resolver.municipalities
                    or (decision.get("dicofre") and resolver.parishes.get(decision["dicofre"]) != decision["dico"])):
                raise IdealistaError("decisão de enriquecimento inválida ou repetida")
            decisions[identity] = decision
        if set(decisions) - {row["listing_id"] for row in records}:
            raise IdealistaError("enriquecimento contém anúncio fora do snapshot")
        for row in records:
            decision = decisions.get(row["listing_id"])
            if not decision:
                continue
            for field in ("dico", "dicofre"):
                value = decision.get(field)
                if row.get(field) and value and row[field] != value:
                    raise IdealistaError("enriquecimento contradiz território já comprovado")
                if not row.get(field) and value:
                    row[field] = value
                    row["enrichment_run_id"] = package["pilot_id"]
                    if field == "dico":
                        row["locality_level"] = "municipio"
                    if field == "dicofre":
                        row["parish_match_method"] = "external_reviewed"
    occurrences = _typed(pd.DataFrame(records, columns=BASE_COLUMNS))
    # Região ausente: apenas relação única já observada no mesmo concelho ou região autónoma comprovada.
    observed = defaultdict(set)
    for row in records:
        if row["dico"] and row.get("source_municipality") and row.get("source_region"):
            observed[row["dico"]].add(row["source_region"])
    for index, row in occurrences.iterrows():
        if pd.notna(row.resolved_region) and str(row.resolved_region).strip():
            continue
        if pd.isna(row.source_municipality) or not row.source_municipality:
            continue
        matches = observed.get(row.dico, set())
        if len(matches) > 1:
            raise IdealistaError("mais de uma região da fonte para o município")
        region = next(iter(matches)) if matches else resolver.region_by_dico.get(row.dico)
        if region:
            occurrences.loc[index, ["resolved_region", "region_match_method"]] = [region, "caop_context_validated"]
    listings = _unique(occurrences)
    audit = resolution_audit(occurrences, municipalities, manifest)
    candidates = pd.DataFrame(proposals, columns=["listing_id", "relative_path", "source_row", "dico", "dicofre",
                                                 "similarity", "status"])
    if not candidates.empty:
        for (relative, line), group in candidates.groupby(["relative_path", "source_row"]):
            mask = (audit.relative_path.eq(relative) & audit.source_row.eq(line) & audit.field.eq("parish")
                    & audit.accepted_code.isna())
            audit.loc[mask, "status"] = "ambiguous" if len(group) > 1 else "candidate_unvalidated"
            audit.loc[mask, "candidate_code"] = group.dicofre.iloc[0] if len(group) == 1 else None
            audit.loc[mask, "reason"] = "similaridade_sem_validacao_independente"
    for field, code in (("municipality", "dico"), ("parish", "dicofre")):
        identities = listings.loc[listings.conflict_fields.str.split("|").map(lambda values, code=code: code in values),
                                  "listing_id"]
        mask = audit.listing_id.isin(identities) & audit.field.eq(field)
        audit.loc[mask, ["accepted_code", "status", "reason"]] = [None, "conflicting", "ocorrencias_divergentes"]
    coverage = _coverage(listings, municipalities, manifest)
    summary = {"snapshot_month": snapshot_month, "source_run_id": manifest["run_id"],
               "snapshot_sha256": manifest["snapshot_sha256"], "raw_bytes": sum(entry["bytes"] for entry in manifest["files"]),
               "imported_at_utc": manifest["imported_at_utc"], "collected_at_utc": None,
               "processed_at_utc": processed_at_utc, "files": len(inputs), "records": len(occurrences),
               "unique_listings": len(listings), "duplicate_occurrences": len(occurrences) - len(listings),
               "conflicting_listings": int(listings.has_conflict.sum()),
               "municipalities_expected": len(municipalities), "municipalities_with_listings": int(listings.dico.nunique()),
               "regional_listings": int(listings.locality_level.eq("regiao").sum()),
               "territorial_conflicts": int(listings.locality_level.eq("conflict").sum()),
               "listings_with_parish": int(listings.dicofre.notna().sum()),
               "municipal_listings_without_parish": int((listings.dico.notna() & listings.dicofre.isna()).sum()),
               "listings_with_quality_flags": int(listings.quality_flags.ne("").sum()),
               "missing_or_invalid_price": int(listings.asking_rent_eur.isna().sum()),
               "missing_or_invalid_area": int(listings.area_m2.isna().sum()),
               "missing_or_invalid_typology": int(listings.typology.isna().sum()),
               "license_id": manifest["license_id"], "attribution": manifest["attribution"]}
    summary["collection"] = collection
    summary["resolution_statuses"] = {str(k): int(v) for k, v in audit.groupby("status").size().items()}
    output_dir.mkdir(parents=True, exist_ok=True)
    occurrences.to_parquet(output_dir / "occurrences.parquet", engine="pyarrow", index=False)
    listings.to_parquet(output_dir / "listings.parquet", engine="pyarrow", index=False)
    audit.to_parquet(output_dir / "territory_resolution.parquet", index=False)
    candidates.to_parquet(output_dir / "candidates.parquet", index=False)
    coverage.to_csv(output_dir / "coverage.csv", sep=";", index=False, encoding="utf-8-sig")
    listings[listings.duplicate_count > 0].to_csv(output_dir / "duplicates.csv", sep=";", index=False, encoding="utf-8-sig")
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(listings, municipalities, summary, output_dir)
    return summary


def resolution_audit(occurrences, municipalities, manifest):
    """Quatro decisões por ocorrência, sem alterar a evidência declarada."""
    districts = municipalities.set_index("dico").get("district_or_island", pd.Series(dtype=str)).to_dict()
    rows = []
    for row in occurrences.to_dict("records"):
        for field, declared, accepted, method in (
            ("municipality", row["source_municipality"], row["dico"], "caop_context"),
            ("parish", row["source_parish"], row["dicofre"], row["parish_match_method"]),
            ("region", row["source_region"], row["resolved_region"], row["region_match_method"]),
            ("district", row["source_subregion"], districts.get(row["dico"]), "caop_parent"),
        ):
            present = pd.notna(accepted) and str(accepted).strip() != ""
            provided = pd.notna(declared) and str(declared).strip() != ""
            recovered = method == "external_reviewed"
            status = ("recovered_validated" if recovered or not provided else "declared_valid") if present else "missing"
            rows.append({"source_run_id": manifest["run_id"], "snapshot_sha256": manifest["snapshot_sha256"],
                         "relative_path": row["relative_path"], "source_row": row["source_row"],
                         "listing_id": row["listing_id"], "field": field,
                         "declared_value": str(declared) if provided else None,
                         "candidate_code": None, "accepted_code": str(accepted) if present else None,
                         "status": status, "method": method,
                         "reason": "evidencia_territorial" if present else "sem_correspondencia_comprovada",
                         "evidence_ref": f"{row['raw_key']}#row={row['source_row']}",
                         "resolution_version": "013-v1", "enrichment_run_id": row["enrichment_run_id"]})
    columns = ["source_run_id", "snapshot_sha256", "relative_path", "source_row", "listing_id", "field",
               "declared_value", "candidate_code", "accepted_code", "status", "method", "reason", "evidence_ref",
               "resolution_version", "enrichment_run_id"]
    frame = pd.DataFrame(rows, columns=columns)
    for column in columns:
        frame[column] = frame[column].astype("Int64" if column == "source_row" else "string")
    return frame
