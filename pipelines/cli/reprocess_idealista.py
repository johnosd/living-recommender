"""Reconstrói o Idealista e dependências locais com journal e recuperação explícita."""

import argparse
import sys
from pathlib import Path

from pipelines.collectors.idealista.reprocess import (
    recover_reprocess,
    reprocess_snapshot,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(".data"))
    parser.add_argument("--snapshot-month", required=True)
    parser.add_argument("--source-run-id")
    parser.add_argument("--run-id")
    parser.add_argument("--criteria", type=Path)
    parser.add_argument("--enrichment", type=Path)
    parser.add_argument("--recover")
    args = parser.parse_args(argv)
    if not args.recover and not args.run_id:
        parser.error("informe --run-id ou --recover")
    try:
        if args.recover:
            result = recover_reprocess(args.root, args.recover)
        else:
            if not args.source_run_id:
                parser.error("informe --source-run-id para fixar o snapshot")
            result = reprocess_snapshot(args.root, snapshot_month=args.snapshot_month, run_id=args.run_id,
                                        source_run_id=args.source_run_id, criteria_path=args.criteria,
                                        enrichment_path=args.enrichment)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Idealista: reconstrução reprovada ({type(exc).__name__}); consulte o journal em "
              f"{args.root / 'reprocess/idealista'}.", file=sys.stderr)
        return 1
    print(f"Idealista: {result['status']} | execução={result['run_id']} | período={result['snapshot_month']}")
    print(f"Journal: {args.root / 'reprocess/idealista' / result['run_id'] / 'journal.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
