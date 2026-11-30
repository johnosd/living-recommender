"""Piloto territorial limitado, com gates antes de rede e decisões separadas dos brutos."""

import hashlib
import json
import math
import re
import time
from collections import Counter
from decimal import Decimal
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import contains_properly, from_wkb, union_all
from shapely.geometry import box

from pipelines.collectors._shared.catalog import get_geocoding_source, load_catalog
from pipelines.collectors.idealista.opencage import GeocodingError
from pipelines.collectors.idealista.transaction import (
    digest_path,
    root_lock,
    write_json,
)


def fingerprint(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def policy_gate(policy, queries, pilot_id):
    if policy.get("budget_status") != "approved" or policy.get("max_cost") is None:
        return "no_budget"
    if policy.get("enabled") is not True:
        return "disabled"
    ceiling = policy.get("max_cost")
    if (isinstance(ceiling, bool) or not isinstance(ceiling, (int, float)) or not math.isfinite(ceiling)
            or ceiling < 0):
        return "invalid_limits"
    provider = policy.get("provider")
    if (provider not in {"opencage", "google_geocoding"} or policy.get("purpose") != "evaluation"
            or not policy.get("approval_ref") or policy.get("pilot_id") != pilot_id
            or policy.get("precision_policy") != "unique_caop_envelope_independent_review"
            or policy.get("sample_sha256") != fingerprint(queries)):
        return "gate_pending"
    if ceiling == 0:
        if policy.get("approved_zero_cost") is not True:
            return "gate_pending"
    else:
        unit_cost = policy.get("unit_cost_upper_bound")
        if (provider != "google_geocoding" or policy.get("approved_zero_cost") is not False
                or policy.get("currency") != "USD" or not policy.get("cost_estimate_ref")):
            return "gate_pending"
        if (isinstance(unit_cost, bool) or not isinstance(unit_cost, (int, float))
                or not math.isfinite(unit_cost) or unit_cost < 0.005):
            return "invalid_limits"
    if provider == "opencage" and (policy.get("account_mode") != "trial" or policy.get("account_eligible") is not True
                                  or policy.get("license_review") != "approved" or not policy.get("terms_checked_at")):
        return "gate_pending"
    for key, ceiling in (("max_queries", 100), ("max_requests", 120), ("max_retries", 1)):
        if type(policy.get(key)) is not int or not 0 <= policy[key] <= ceiling:
            return "invalid_limits"
    rate = policy.get("requests_per_second")
    if (not isinstance(rate, (int, float)) or isinstance(rate, bool) or not math.isfinite(rate)
            or not 0 < rate <= 1 or not 0 < policy["max_queries"] or not 0 < policy["max_requests"]
            or len(queries) > policy["max_queries"]):
        return "invalid_limits"
    identities = [query.get("query_id") for query in queries]
    if (not queries or any(not isinstance(identity, str) or not identity.strip() for identity in identities)
            or len(set(identities)) != len(identities) or any(not isinstance(q.get("text"), str)
                                                    or not q["text"].strip() for q in queries)):
        return "invalid_sample"
    return None


def load_parish_geometries(root):
    """A Bronze conserva geometrias e CRS originais; a Silver não contém os polígonos."""
    frame = pd.read_parquet(Path(root) / "lake/bronze/stg_caop_parishes/data.parquet")
    parts = []
    for crs, group in frame.groupby("source_crs"):
        geometries = gpd.GeoSeries(from_wkb(group.geometry_wkb.to_numpy()), index=group.index, crs=crs).to_crs(4326)
        parts.append(gpd.GeoDataFrame(group[["dico", "dicofre"]], geometry=geometries, crs=4326))
    return pd.concat(parts, ignore_index=True)


def evaluate_response(response, territories, *, expected_dico=None):
    """O envelope completo, não o ponto central ou confidence, limita a atribuição."""
    results = response.get("results", [])
    if not results:
        return {"status": "no_match", "dico": None, "dicofre": None}
    alternatives = []
    for result in results:
        if str(result.get("components", {}).get("country_code", "")).lower() != "pt":
            return {"status": "conflicting", "dico": None, "dicofre": None}
        try:
            bounds = result["bounds"]
            left, bottom = bounds["southwest"]["lng"], bounds["southwest"]["lat"]
            right, top = bounds["northeast"]["lng"], bounds["northeast"]["lat"]
            if (not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                        for v in (left, bottom, right, top)) or not -180 <= left < right <= 180
                    or not -90 <= bottom < top <= 90):
                raise ValueError
            envelope = box(left, bottom, right, top)
        except (KeyError, TypeError, ValueError):
            return {"status": "candidate_unvalidated", "dico": None, "dicofre": None}
        matches = territories[territories.geometry.intersects(envelope)]
        parents = set(matches.dico)
        if (len(parents) != 1 or not contains_properly(union_all(matches.geometry.to_numpy()), envelope)
                or (expected_dico and expected_dico not in parents)):
            return {"status": "ambiguous", "dico": None, "dicofre": None}
        parish = (matches.iloc[0].dicofre if len(matches) == 1
                  and contains_properly(matches.iloc[0].geometry, envelope) else None)
        alternatives.append((next(iter(parents)), parish))
    if len(set(alternatives)) != 1:
        return {"status": "ambiguous", "dico": None, "dicofre": None}
    dico, parish = alternatives[0]
    return {"status": "candidate_unvalidated" if parish else "ambiguous", "dico": dico, "dicofre": parish}


def run_pilot(*, queries, policy, output_dir, provider, checked_at_utc, territories=None, sleep=time.sleep,
              storage_root=None):
    """Reserva tentativas antes de chamar; reexecuções conservam consumo e respostas privadas."""
    output_dir = Path(output_dir)
    gate = policy_gate(policy, queries, output_dir.name)
    if gate:
        result = {"status": gate, "requests": 0, "checked_at_utc": checked_at_utc}
        write_json(output_dir / "gate.json", result)
        return result
    source = get_geocoding_source(load_catalog(), policy["provider"])
    with root_lock(output_dir):
        ledger_path = output_dir / "ledger.json"
        policy_sha = fingerprint(policy)
        if ledger_path.exists():
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            if ledger["policy_sha256"] != policy_sha:
                raise ValueError("política do piloto mudou; não reiniciar consumo existente")
        else:
            ledger = {"policy_sha256": policy_sha, "sample_sha256": fingerprint(queries), "requests": 0,
                      "cache": {}, "attempts": {}, "status": "running"}
        raw_directory = output_dir / "raw-responses"
        raw_directory.mkdir(parents=True, exist_ok=True)
        evaluated = []
        for query in queries:
            cache_key = fingerprint({"text": query["text"], "countrycode": "pt", "language": "pt",
                                     "provider": policy["provider"]})
            cached = ledger["cache"].get(cache_key)
            response = cached
            while response is None and ledger["attempts"].get(cache_key, 0) <= policy["max_retries"]:
                if ledger["requests"] >= policy["max_requests"]:
                    ledger["status"] = "request_limit"
                    break
                unit_cost = Decimal(str(policy.get("unit_cost_upper_bound", 0))) if policy["max_cost"] > 0 else Decimal(0)
                reserved_cost = unit_cost * (ledger["requests"] + 1)
                if reserved_cost > Decimal(str(policy["max_cost"])):
                    ledger["status"] = "budget_limit"
                    break
                ledger["requests"] += 1
                ledger["estimated_cost_upper_bound"] = float(reserved_cost)
                ledger["attempts"][cache_key] = ledger["attempts"].get(cache_key, 0) + 1
                write_json(ledger_path, ledger)
                sleep(1 / policy["requests_per_second"])
                try:
                    response = provider(query)
                    if not isinstance(response, dict) or not isinstance(response.get("results"), list):
                        raise GeocodingError("provider_invalid_response")
                    ledger["cache"][cache_key] = response
                    response_path = raw_directory / f"{cache_key}.json"
                    if not response_path.exists():
                        with response_path.open("x", encoding="utf-8") as stream:
                            json.dump(response, stream, ensure_ascii=False, allow_nan=False)
                    write_json(ledger_path, ledger)
                except GeocodingError as exc:
                    ledger["last_error"] = (exc.code if re.fullmatch(r"provider_(http_\d{3}|transport_error|invalid_response|api_error)",
                                                                   exc.code) else "provider_failure")
                    if not exc.retryable:
                        ledger["status"] = "failed"
                        break
                    sleep(exc.retry_after)
                except (OSError, ValueError, RuntimeError):
                    ledger["last_error"] = "provider_failure"
                    ledger["status"] = "failed"
                    break
            if response is None:
                ledger["status"] = "failed" if ledger["status"] == "running" else ledger["status"]
                write_json(ledger_path, ledger)
                break
            decision = (evaluate_response(response, territories, expected_dico=query.get("dico"))
                        if territories is not None else {"status": "not_evaluable", "dico": None, "dicofre": None})
            evaluated.append({"query_id": query["query_id"], "cache_key": cache_key,
                              "listing_ids": query.get("listing_ids", []), **decision})
        if len(evaluated) == len(queries):
            ledger["status"] = "completed_evaluation"
        write_json(ledger_path, ledger)
        counts = dict(Counter(item["status"] for item in evaluated))
        result = {"status": ledger["status"], "requests": ledger["requests"],
                  "cost": 0 if policy["provider"] == "opencage" else None,
                  "cost_basis": "trial" if policy["provider"] == "opencage" else "pending_billing_evidence",
                  "estimated_cost_upper_bound": ledger.get("estimated_cost_upper_bound", 0),
                  "approved_max_cost": policy["max_cost"],
                  "currency": policy["currency"], "counts": counts, "results": evaluated,
                  "checked_at_utc": checked_at_utc, "provider": source["id"], "sample_sha256": fingerprint(queries),
                  "independent_validation": "pending", "accepted": 0, "policy_sha256": policy_sha}
        write_json(output_dir / "evaluation.json", result)
        if storage_root is not None:
            from pipelines.collectors._shared.manifest import encode_manifest
            from pipelines.collectors._shared.storage import LocalStorage
            storage = LocalStorage(storage_root)
            files = []
            for response_path in sorted(raw_directory.glob("*.json")):
                payload = response_path.read_bytes()
                key = f"raw/source={source['id']}/run_id={output_dir.name}/{response_path.name}"
                if not storage.local_path(key).exists():
                    storage.put(key, payload)
                elif storage.get(key) != payload:
                    raise ValueError("resposta raw existente diverge; preservar e inspecionar")
                files.append({"key": key, "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)})
            manifest_key = f"manifests/{source['id']}/{output_dir.name}-{ledger['requests']}-{ledger['status']}.json"
            if not storage.local_path(manifest_key).exists():
                storage.put(manifest_key, encode_manifest({"source_id": source["id"], "run_id": output_dir.name,
                            "status": "changed" if ledger["status"] == "completed_evaluation" else "failed",
                            "checked_at_utc": checked_at_utc, "reference_period": policy.get("snapshot_month", "pilot"),
                            "license_id": source["license_id"], "files": files,
                            "requests": ledger["requests"], "policy_sha256": policy_sha}))
        return result


def prepare_sample(root, snapshot_month, *, seed="idealista-013-v1", maximum=100):
    """Somente localidades declaradas, sem títulos, endereços, contatos ou identificadores enviados."""
    from pipelines.collectors._shared.storage import LocalStorage
    from pipelines.collectors.idealista.snapshot import latest_snapshot, read_rows
    manifest = latest_snapshot(LocalStorage(root), snapshot_month)
    if manifest is None:
        raise ValueError("snapshot não importado")
    contexts = {}
    path = Path(root) / "lake/silver/idealista_listings/data.parquet"
    listings = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    if not listings.empty and set(listings.source_run_id) != {manifest["run_id"]}:
        raise ValueError("reconstrua o snapshot selecionado antes de preparar amostra")
    canonical = listings.set_index("listing_id").to_dict("index") if not listings.empty else {}
    audit_path = Path(root) / "lake/silver/idealista_territory_resolution/data.parquet"
    ambiguous_ids = set()
    if audit_path.exists():
        audit = pd.read_parquet(audit_path)
        ambiguous_ids = set(audit.loc[audit.field.eq("parish") & audit.status.eq("ambiguous"), "listing_id"])
    for entry in manifest["files"]:
        if hashlib.sha256((Path(root) / entry["key"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("raw mudou antes da preparação da amostra")
        for row in read_rows(Path(root) / entry["key"]):
            parish, town = row.get("Freguesia"), row.get("Município")
            if not parish or not town or re.search(r"[0-9@/:]", parish + town):
                continue
            text = f"{parish}, {town}, Portugal"
            identity = fingerprint({"text": text, "seed": seed})
            listing_id = str(row["id"]).strip()
            resolved = canonical.get(listing_id, {})
            stratum = ("ambiguous" if listing_id in ambiguous_ids else "known_unverified"
                       if pd.notna(resolved.get("dicofre")) else "residual")
            if identity not in contexts:
                contexts[identity] = {"query_id": identity, "text": text, "stratum": stratum,
                                      "independent_reference": None, "dico": resolved.get("dico"), "listing_ids": []}
            contexts[identity]["listing_ids"].append(listing_id)
    selected = []
    quotas = {"residual": 50, "known_unverified": 25, "ambiguous": 25}
    for stratum, quota in quotas.items():
        selected += [key for key in sorted(contexts) if contexts[key]["stratum"] == stratum][:quota]
    selected += [key for key in sorted(contexts) if key not in selected][:max(0, maximum - len(selected))]
    queries = [contexts[key] for key in selected[:maximum]]
    for query in queries:
        query["dico"] = None if pd.isna(query["dico"]) else str(query["dico"])
    return {"snapshot_month": snapshot_month, "source_run_id": manifest["run_id"],
            "snapshot_sha256": manifest["snapshot_sha256"], "queries": queries,
            "sample_sha256": fingerprint(queries), "seed": seed,
            "strata": dict(Counter(query["stratum"] for query in queries)),
            "reference_limit": "localidades declaradas não comprovam endereço do imóvel; revisão independente pendente"}


def make_decision_package(root, *, snapshot_sha256, decisions, pilot_id, evaluation, policy):
    """Valida revisão independente e códigos antes de criar pacote consumível offline."""
    parishes = pd.read_parquet(Path(root) / "lake/silver/dim_parish/data.parquet")
    parents = parishes.set_index("dicofre").dico.to_dict()
    municipalities = set(pd.read_parquet(Path(root) / "lake/silver/dim_municipality/data.parquet").dico)
    if (evaluation.get("status") != "completed_evaluation" or evaluation.get("policy_sha256") != fingerprint(policy)
            or evaluation.get("sample_sha256") != policy.get("sample_sha256")
            or (policy.get("provider") != "google_geocoding" and policy.get("license_review") != "approved")
            or not policy.get("approval_ref")):
        raise ValueError("avaliação real ou gates do pacote ausentes")
    results = {item["query_id"]: item for item in evaluation.get("results", [])}
    accepted, identities = [], set()
    for item in decisions:
        result = results.get(item.get("query_id"), {})
        if (item.get("independent") is not True or not item.get("reviewed_by") or not item.get("evidence_ref")
                or item.get("status") != "accepted" or item.get("dico") not in municipalities
                or (item.get("dicofre") and parents.get(item["dicofre"]) != item["dico"])
                or item.get("listing_id") in identities or not item.get("listing_id")
                or item.get("listing_id") not in result.get("listing_ids", [])
                or item.get("dico") != result.get("dico")
                or item.get("dicofre") != result.get("dicofre")):
            raise ValueError("decisão sem revisão independente ou código territorial válido")
        identities.add(item["listing_id"])
        accepted.append(item)
    return {"snapshot_sha256": snapshot_sha256, "pilot_id": pilot_id,
            "caop_sha256": fingerprint(digest_path(Path(root) / "lake/silver/dim_parish")), "decisions": accepted,
            "sample_sha256": evaluation["sample_sha256"], "evaluation_sha256": fingerprint(evaluation),
            "policy_sha256": fingerprint(policy), "license_review": ("approved" if policy.get("provider") == "google_geocoding"
                                                                    else policy["license_review"]),
            "approval_ref": policy["approval_ref"]}
