"""Gera, valida e seleciona pacotes estáticos Gold somente no filesystem local."""

import argparse
import json
import os
import sys
from pathlib import Path

from pipelines.export.package import (
    PackageError,
    capture_inputs,
    export_gold,
    read_municipal,
    read_parishes,
    validate_package,
)
from pipelines.export.validation import read_content, read_manifest


def json_ready(value):
    if isinstance(value, Path):
        return os.path.relpath(value, Path.cwd()).replace("\\", "/")
    if isinstance(value, dict):
        return {k: json_ready(v) for k, v in value.items()}
    if isinstance(value, list):
        return [json_ready(v) for v in value]
    return value


def demo(package, dico):
    municipal, parishes = read_municipal(package), read_parishes(package, dico)
    manifest = read_manifest(package)
    return {"operation": "demo", "version": manifest["data_version"],
            "territory": next((r for r in municipal["territories"] if r["dico"] == dico), None),
            "indicators": [r for r in municipal["indicators"] if r["dico"] == dico],
            "rent": [r for r in municipal["rent"] if r["dico"] == dico],
            "climate_monthly": [r for r in municipal["climate_monthly"] if r["dico"] == dico],
            "parishes": parishes,
            **{label: read_content(package, manifest, kind, name) for label, kind, name in
               (("criteria", "criteria_catalog", "criteria.json"),
                ("normalization", "criteria_normalization", "normalization.json"),
                ("quality", "data_quality", "quality.json"))}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for operation in ("capture", "generate", "activate", "rollback", "recover", "inspect"):
        command = sub.add_parser(operation)
        command.add_argument("--root", type=Path, default=Path(".data"))
        if operation != "inspect":
            command.add_argument("--run-id", required=True)
        if operation in {"activate", "rollback"}:
            command.add_argument("--version", required=True)
        if operation == "generate":
            command.add_argument("--selection", type=Path, required=True)
    for operation in ("validate", "demo"):
        command = sub.add_parser(operation)
        command.add_argument("--package", type=Path, required=True)
        if operation == "demo":
            command.add_argument("--dico", required=True)
    args = parser.parse_args(argv)
    try:
        if args.operation == "capture":
            selection = capture_inputs(args.root, run_id=args.run_id)
            result = {"operation": "capture", "run_id": args.run_id, "status": "approved", "selection": selection}
        elif args.operation == "generate":
            result = export_gold(args.root, run_id=args.run_id, selection=args.selection)
        elif args.operation == "validate":
            result = {"operation": "validate", **validate_package(args.package)}
        elif args.operation == "demo":
            result = demo(args.package, args.dico)
        else:
            from pipelines.export.selection import (
                inspect_selection,
                recover_selection,
                select_version,
            )
            if args.operation == "recover":
                result = recover_selection(args.root, run_id=args.run_id)
            elif args.operation == "inspect":
                result = inspect_selection(args.root)
            else:
                result = select_version(args.root, args.version, run_id=args.run_id, operation=args.operation)
        # JSON ASCII é UTF-8 válido e preserva Unicode via escapes mesmo em pipes cp1252.
        print(json.dumps(json_ready(result), ensure_ascii=True, allow_nan=False))
        return 0
    except PackageError as exc:
        print(json.dumps({"status": "failed", "diagnostic": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError):
        print(json.dumps({"status": "failed", "diagnostic": "io_failed: consultar relatório privado"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
