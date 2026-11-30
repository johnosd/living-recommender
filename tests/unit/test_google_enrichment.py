"""Google com transporte sintético: persistência, alternativas, erros e seleção do provedor."""

import json
import logging

import httpx
import pytest
import yaml

from pipelines.cli import enrich_idealista as cli
from pipelines.collectors.idealista.enrichment import (
    evaluate_response,
    fingerprint,
    run_pilot,
)
from pipelines.collectors.idealista.google import GoogleGeocodingProvider
from pipelines.collectors.idealista.opencage import GeocodingError
from tests.unit.test_idealista_enrichment import NOW, approved, response, territories


def google_response(**changes):
    return {"status": "OK", "results": [{
        "address_components": [{"short_name": "PT", "long_name": "Portugal", "types": ["country"]}],
        "geometry": {"bounds": response()["results"][0]["bounds"],
                     "viewport": response()["results"][0]["bounds"],
                     "location": {"lat": 38.15, "lng": -8.85}, "location_type": "APPROXIMATE"},
        **changes}]}


def google_policy(queries, **changes):
    policy = approved(queries, provider="google_geocoding", **changes)
    for field in ("license_review", "terms_checked_at", "account_mode", "account_eligible"):
        policy.pop(field, None)
    return policy


def test_google_sends_only_geographic_query_and_keeps_bounds(caplog):
    calls = []
    caplog.set_level(logging.INFO)

    def transport(request):
        calls.append(request)
        return httpx.Response(200, json=google_response())

    with httpx.Client(transport=httpx.MockTransport(transport)) as client:
        value = GoogleGeocodingProvider("SYNTHETIC-GEOCODING-KEY", client=client)(
            {"text": "Localidade, Município, Portugal", "listing_ids": ["private-local-id"]})
    params = calls[0].url.params
    assert set(params) == {"key", "address", "components", "language"}
    assert params["components"] == "country:PT" and params["language"] == "pt"
    assert calls[0].headers["user-agent"].startswith("living-recommender/")
    assert "private-local-id" not in str(calls[0].url)
    assert "SYNTHETIC-GEOCODING-KEY" not in caplog.text
    decision = evaluate_response(value, territories())
    assert decision["status"] == "candidate_unvalidated" and decision["dicofre"] == "010101"


@pytest.mark.parametrize("partial,has_bounds", [(True, True), (False, False)])
def test_partial_match_or_viewport_alone_does_not_validate_parish(partial, has_bounds):
    data = google_response(partial_match=partial)
    if not has_bounds:
        data["results"][0]["geometry"].pop("bounds")
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=data))) as client:
        value = GoogleGeocodingProvider("synthetic", client=client)({"text": "Localidade, Portugal"})
    assert evaluate_response(value, territories())["dicofre"] is None


@pytest.mark.parametrize("status,retryable", [("REQUEST_DENIED", False), ("OVER_DAILY_LIMIT", False),
                                             ("OVER_QUERY_LIMIT", True), ("UNKNOWN_ERROR", True)])
def test_http_200_errors_are_failures_without_secret_or_response_message(status, retryable):
    data = {"status": status, "error_message": "SYNTHETIC-SECRET"}
    with (httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=data))) as client,
          pytest.raises(GeocodingError) as error):
        GoogleGeocodingProvider("SYNTHETIC-SECRET", client=client)({"text": "Localidade, Portugal"})
    assert error.value.retryable is retryable and str(error.value) == "provider_api_error"


def test_google_zero_results_is_a_valid_empty_response():
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"status": "ZERO_RESULTS"}))) as client:
        assert GoogleGeocodingProvider("synthetic", client=client)({"text": "Localidade, Portugal"})["results"] == []


def test_google_does_not_reopen_accepted_storage_and_records_its_own_source(tmp_path, monkeypatch):
    from pipelines.collectors._shared.storage import LocalStorage

    monkeypatch.setattr(LocalStorage, "list_keys", lambda *a, **k: pytest.fail("não varrer o lake ao persistir cada resposta"))
    queries = [{"query_id": "q", "text": "Localidade, Portugal"}]
    calls = []

    def provider(query):
        calls.append(query)
        return response()

    options = {"queries": queries, "policy": google_policy(queries), "output_dir": tmp_path / "pilot",
               "provider": provider, "checked_at_utc": NOW, "sleep": lambda _: None,
               "territories": territories(), "storage_root": tmp_path / "lake"}
    first = run_pilot(**options)
    assert first["status"] == "completed_evaluation" and first["provider"] == "google_geocoding"
    assert first["cost"] is None and first["cost_basis"] == "pending_billing_evidence"
    assert run_pilot(**options)["requests"] == 1 and len(calls) == 1
    assert list((tmp_path / "lake/raw/source=google_geocoding").rglob("*.json"))
    assert not (tmp_path / "lake/raw/source=opencage").exists()
    manifests = list((tmp_path / "lake/manifests/google_geocoding").glob("*.json"))
    assert len(manifests) == 1 and json.loads(manifests[0].read_text())["source_id"] == "google_geocoding"


def test_cli_uses_existing_project_key_only_after_budget_gate(tmp_path, monkeypatch):
    queries = [{"query_id": "q", "text": "Localidade, Portugal"}]
    monkeypatch.setattr(cli, "prepare_sample", lambda *a, **k: {"queries": queries})
    monkeypatch.setattr(cli, "load_parish_geometries", lambda _: None)
    monkeypatch.setenv("GOOGLE_CV20_API_KEY", "SYNTHETIC-PROJECT-KEY")
    calls = []

    def provider(key):
        calls.append(key)
        return lambda _: {"results": []}

    monkeypatch.setattr(cli, "GoogleGeocodingProvider", provider)
    monkeypatch.setattr(cli, "OpenCageProvider", lambda _: pytest.fail("Google selecionado"))
    policy = tmp_path / "policy.yml"
    effective = google_policy(queries)
    policy.write_text(yaml.safe_dump(effective), encoding="utf-8")
    args = ["--root", str(tmp_path / "lake"), "--snapshot-month", "2026-11", "--policy", str(policy),
            "--pilot-id", "pilot", "--execute"]
    assert cli.main(args) == 0 and calls == ["SYNTHETIC-PROJECT-KEY"]
    calls.clear()
    effective.update(budget_status="no_budget", max_cost=None)
    policy.write_text(yaml.safe_dump(effective), encoding="utf-8")
    assert cli.main(args) == 3 and calls == []


def test_paid_pilot_reserves_cost_before_retry_and_cannot_reset_on_resume(tmp_path):
    queries = [{"query_id": str(i), "text": f"Localidade sintética {i}, Portugal"} for i in range(3)]
    policy = google_policy(queries, max_cost=0.02, approved_zero_cost=False,
                           unit_cost_upper_bound=0.008, cost_estimate_ref="synthetic-pricing")
    calls = []

    def provider(query):
        ledger = json.loads((tmp_path / "pilot/ledger.json").read_text())
        assert ledger["estimated_cost_upper_bound"] == (len(calls) + 1) * 0.008
        calls.append(query)
        if len(calls) == 1:
            raise GeocodingError("provider_transport_error", retryable=True)
        return response()

    options = {"queries": queries, "policy": policy, "output_dir": tmp_path / "pilot",
               "provider": provider, "checked_at_utc": NOW, "sleep": lambda _: None}
    first = run_pilot(**options)
    assert first["status"] == "budget_limit" and first["requests"] == 2
    assert first["estimated_cost_upper_bound"] == 0.016 and first["cost"] is None
    assert run_pilot(**options)["requests"] == 2 and len(calls) == 2
    changed = dict(policy, max_cost=1)
    with pytest.raises(ValueError, match="política"):
        run_pilot(**dict(options, policy=changed))
    assert json.loads((tmp_path / "pilot/ledger.json").read_text())["policy_sha256"] == fingerprint(policy)


@pytest.mark.parametrize("change", [{"max_cost": -1}, {"unit_cost_upper_bound": float("nan")},
                                    {"unit_cost_upper_bound": 0.001}, {"unit_cost_upper_bound": True},
                                    {"cost_estimate_ref": None}, {"approval_ref": None}])
def test_paid_pilot_requires_finite_conservative_cost_and_approval(tmp_path, change):
    queries = [{"query_id": "q", "text": "Localidade, Portugal"}]
    policy = google_policy(queries, max_cost=1, approved_zero_cost=False,
                           unit_cost_upper_bound=0.008, cost_estimate_ref="synthetic-pricing")
    policy.update(change)
    result = run_pilot(queries=queries, policy=policy, output_dir=tmp_path / "pilot",
                       provider=lambda _: pytest.fail("gate financeiro não validado"), checked_at_utc=NOW)
    assert result["requests"] == 0 and result["status"] in {"gate_pending", "invalid_limits"}
