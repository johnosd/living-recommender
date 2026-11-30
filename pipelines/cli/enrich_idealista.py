"""Prepara amostra local e executa somente piloto com gates explícitos."""

import argparse
import json
import os
import sys
from pathlib import Path

import yaml

from pipelines.cli._common import utc_now
from pipelines.collectors.idealista.enrichment import (
    load_parish_geometries,
    make_decision_package,
    policy_gate,
    prepare_sample,
    run_pilot,
)
from pipelines.collectors.idealista.google import GoogleGeocodingProvider
from pipelines.collectors.idealista.opencage import OpenCageProvider
from pipelines.collectors.idealista.snapshot import validate_month
from pipelines.collectors.idealista.transaction import confined, safe_id, write_json
from pipelines.collectors.mobility.secrets import resolve_api_key


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".data"))
    parser.add_argument("--snapshot-month", required=True)
    parser.add_argument("--policy", type=Path, default=Path("config/idealista_enrichment.yml"))
    parser.add_argument("--pilot-id", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--reviews", type=Path, help="revisões independentes de avaliação já executada; não faz rede")
    args = parser.parse_args(argv)
    try:
        safe_id(args.pilot_id)
        validate_month(args.snapshot_month)
        policy = yaml.safe_load(args.policy.read_text(encoding="utf-8"))
        output = confined(args.root, f"enrichment/idealista/{args.snapshot_month}/{args.pilot_id}")
        sample_path = output / "sample.json"
        sample = prepare_sample(args.root, args.snapshot_month, seed=policy.get("seed", "idealista-013-v1"))
        if sample_path.exists() and json.loads(sample_path.read_text(encoding="utf-8")) != sample:
            raise ValueError("amostra existente mudou; não substituir pacote revisado")
        if not sample_path.exists():
            write_json(sample_path, sample)
        if args.reviews:
            evaluation = json.loads((output / "evaluation.json").read_text(encoding="utf-8"))
            decisions = json.loads(args.reviews.read_text(encoding="utf-8"))
            package = make_decision_package(args.root, snapshot_sha256=sample["snapshot_sha256"],
                                            decisions=decisions, pilot_id=args.pilot_id, evaluation=evaluation, policy=policy)
            write_json(output / "accepted.json", package)
            print(f"Pacote validado: {len(package['decisions'])} decisões privadas.")
            return 0

        def provider(query):
            # O segredo só é acessado se run_pilot passar por todos os gates.
            if policy["provider"] == "google_geocoding":
                key = resolve_api_key(os.environ, {"key_env": policy.get("key_env", "GOOGLE_CV20_API_KEY")}, root=Path.cwd())
                return GoogleGeocodingProvider(key)(query)
            return OpenCageProvider(os.environ.get("OPENCAGE_API_KEY"))(query)

        effective = dict(policy)
        if not args.execute:
            effective["enabled"] = False
        gate = policy_gate(effective, sample["queries"], output.name)
        territories = load_parish_geometries(args.root) if args.execute and gate is None else None
        result = run_pilot(queries=sample["queries"], policy=effective, output_dir=output, provider=provider,
                           checked_at_utc=utc_now(), territories=territories, storage_root=args.root)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"Piloto reprovado ({type(exc).__name__}); dados privados preservados.", file=sys.stderr)
        return 1
    print(f"Piloto: {result['status']} | tentativas={result['requests']} | amostra={len(sample['queries'])}")
    print(f"Pacote privado: {output}")
    if result["status"] == "completed_evaluation":
        return 0
    return 1 if result["status"] == "failed" else 3


if __name__ == "__main__":
    raise SystemExit(main())
