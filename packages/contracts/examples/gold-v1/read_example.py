"""Consumidor do contrato, independente do produtor e do lake (somente arquivos locais)."""

import argparse
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--dico", required=True)
    args = parser.parse_args()
    schema = json.loads((Path(__file__).resolve().parents[2] / "gold-v1.schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((args.package / "manifest.json").read_text(encoding="utf-8"))
    Draft202012Validator({"$ref": "#/$defs/manifest", "$defs": schema["$defs"]}).validate(manifest)

    def rows(relative, kind):
        entry = next(e for e in manifest["files"] if e["path"] == relative)
        raw = (args.package / relative).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]:
            raise ValueError("integrity_failed")
        content = json.loads(raw)
        Draft202012Validator({"$ref": "#/$defs/" + kind + "_envelope", "$defs": schema["$defs"]}).validate(content)
        return content["rows"]

    catalog = rows("criteria.json", "criteria_catalog")
    selected = [r for r in rows("municipalities/indicators.json", "municipality_indicator") if r["dico"] == args.dico]
    output = {
        "version": manifest["data_version"],
        "municipality": next(r for r in rows("territories/municipalities.json", "municipality") if r["dico"] == args.dico),
        "criteria": catalog,
        "normalization": rows("normalization.json", "criteria_normalization"),
        "indicators": selected,
        "rent": [r for r in rows("municipalities/rent.json", "rent_by_municipality_typology") if r["dico"] == args.dico],
        "climate_monthly": [r for r in rows("municipalities/climate-monthly.json", "municipality_climate_monthly") if r["dico"] == args.dico],
        "quality": rows("quality.json", "data_quality"),
        "parishes": rows(f"parishes/{args.dico}/territories.json", "parish"),
        "parish_indicators": rows(f"parishes/{args.dico}/indicators.json", "parish_indicator"),
    }
    print(json.dumps(output, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
