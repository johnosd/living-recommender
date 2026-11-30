"""Limites cumulativos, privacidade e incerteza; geocoder sempre simulado."""

import json
import logging

import geopandas as gpd
import httpx
import pytest
from shapely.geometry import box

from pipelines.collectors.idealista.enrichment import (
    evaluate_response,
    fingerprint,
    run_pilot,
)
from pipelines.collectors.idealista.opencage import GeocodingError, OpenCageProvider

NOW = "2026-11-28T12:00:00Z"


def approved(queries, **changes):
    return {"enabled": True, "provider": "opencage", "purpose": "evaluation", "account_mode": "trial",
            "account_eligible": True, "budget_status": "approved", "max_cost": 0, "currency": "USD",
            "approved_zero_cost": True, "approval_ref": "synthetic-approval", "license_review": "approved",
            "terms_checked_at": NOW, "pilot_id": "pilot", "precision_policy": "unique_caop_envelope_independent_review",
            "sample_sha256": fingerprint(queries), "max_queries": 100, "max_requests": 120,
            "max_retries": 1, "requests_per_second": 1, **changes}


def response(left=-8.9, right=-8.8):
    return {"results": [{"components": {"country_code": "pt"}, "confidence": 10,
                         "bounds": {"southwest": {"lng": left, "lat": 38.1},
                                    "northeast": {"lng": right, "lat": 38.2}}}]}


def territories():
    return gpd.GeoDataFrame({"dico": ["0101", "0101"], "dicofre": ["010101", "010102"]},
                            geometry=[box(-9, 38, -8.5, 39), box(-8.5, 38, -8, 39)], crs=4326)


def test_confidence_does_not_approve_boundary_or_missing_uncertainty():
    clear = evaluate_response(response(), territories())
    assert clear["status"] == "candidate_unvalidated" and clear["dicofre"] == "010101"
    crossing = evaluate_response(response(left=-8.6, right=-8.4), territories())
    assert crossing["status"] == "ambiguous" and crossing["dicofre"] is None
    no_bounds = {"results": [{"confidence": 10, "components": {"country_code": "pt"}}]}
    assert evaluate_response(no_bounds, territories())["dicofre"] is None
    assert evaluate_response(response(), territories(), expected_dico="9999")["status"] == "ambiguous"


def test_pilot_retries_count_and_cache_survives_reentry(tmp_path):
    queries = [{"query_id": "q", "text": "Localidade sintética, Portugal"}]
    calls = []

    def provider(query):
        calls.append(query)
        if len(calls) == 1:
            raise GeocodingError("provider_transport_error", retryable=True)
        return response()

    options = {"queries": queries, "policy": approved(queries), "output_dir": tmp_path / "pilot",
               "provider": provider, "checked_at_utc": NOW, "sleep": lambda _: None, "territories": territories(),
               "storage_root": tmp_path / "storage"}
    first = run_pilot(**options)
    assert first["status"] == "completed_evaluation" and first["requests"] == 2 and first["accepted"] == 0
    assert run_pilot(**options)["requests"] == 2 and len(calls) == 2
    assert list((tmp_path / "storage/raw/source=opencage").rglob("*.json"))
    assert list((tmp_path / "storage/manifests/opencage").glob("*.json"))


def test_request_ceiling_cannot_be_reset_by_reentry(tmp_path):
    queries = [{"query_id": str(i), "text": f"Local sintético {i}"} for i in range(2)]
    calls = []

    def provider(query):
        calls.append(query)
        return {"results": []}

    options = {"queries": queries, "policy": approved(queries, max_requests=1), "output_dir": tmp_path / "pilot",
               "provider": provider, "checked_at_utc": NOW, "sleep": lambda _: None}
    assert run_pilot(**options)["status"] == "request_limit"
    assert run_pilot(**options)["requests"] == 1 and len(calls) == 1


def test_provider_exception_is_not_serialized(tmp_path):
    queries = [{"query_id": "q", "text": "Localidade, Portugal"}]

    def provider(query):
        raise ValueError("https://provider.invalid/?key=PRIVATE-SECRET")

    result = run_pilot(queries=queries, policy=approved(queries), output_dir=tmp_path / "pilot",
                       provider=provider, checked_at_utc=NOW, sleep=lambda _: None)
    assert result["status"] == "failed"
    assert "PRIVATE-SECRET" not in "".join(p.read_text() for p in (tmp_path / "pilot").glob("*.json"))


def test_http_error_never_logs_authenticated_url(caplog):
    caplog.set_level(logging.INFO)
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(401, json={"error": "PRIVATE-SECRET"}))) as client:
        provider = OpenCageProvider("PRIVATE-SECRET", client=client)
        with pytest.raises(GeocodingError) as error:
            provider({"text": "Localidade, Portugal"})
    assert str(error.value) == "provider_http_401" and not error.value.retryable
    assert "PRIVATE-SECRET" not in caplog.text


@pytest.mark.parametrize("change", [{"license_review": "pending"}, {"max_requests": 121},
                                    {"max_cost": None}, {"max_cost": True}, {"sample_sha256": "wrong"}])
def test_gate_pending_never_invokes_provider(tmp_path, change):
    queries = [{"query_id": "q", "text": "Localidade, Portugal"}]
    calls = []
    result = run_pilot(queries=queries, policy=approved(queries, **change), output_dir=tmp_path / "pilot",
                       provider=lambda q: calls.append(q), checked_at_utc=NOW, sleep=lambda _: None)
    assert result["requests"] == 0 and calls == []
    assert json.loads((tmp_path / "pilot/gate.json").read_text())["status"] != "completed_evaluation"
