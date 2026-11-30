"""Reconstrução coordenada com candidato, journal, rollback e catálogo em duas etapas."""

import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from pipelines.cli.build_gold import PROMOTED as GOLD_OUTPUTS
from pipelines.cli.build_idealista import PROMOTED as IDEALISTA_OUTPUTS
from pipelines.collectors.idealista.snapshot import (
    IdealistaError,
    latest_snapshot,
    validate_month,
)
from pipelines.collectors.idealista.transaction import (
    confined,
    digest_path,
    remove_owned,
    root_lock,
    safe_id,
    write_json,
)

OUTPUTS = (*IDEALISTA_OUTPUTS, *GOLD_OUTPUTS, "catalog.duckdb")


def rule_fingerprints(criteria_path=None):
    project = Path(__file__).resolve().parents[3]
    paths = [project / "config/criteria.yml", project / "config/sources.yml"]
    paths += sorted((project / "pipelines/collectors/idealista").glob("*.py"))
    paths += sorted((project / "pipelines/gold").glob("*.py"))
    paths += sorted((project / "analytics/dbt/seeds").glob("idealista*.csv"))
    paths += sorted((project / "analytics/dbt/models").rglob("*.sql"))
    paths += sorted((project / "analytics/dbt/models").rglob("*.yml"))
    paths += sorted((project / "pipelines/cli").glob("*.py"))
    paths += sorted((project / "pipelines/modeldocs").glob("*.py"))
    if criteria_path is not None:
        paths.append(Path(criteria_path).resolve())
    return {str(p): digest_path(p) for p in paths if p.exists()}


@dataclass(frozen=True)
class ReprocessSteps:
    """Colaboradores públicos: cada build recebe só a raiz candidata.

    O catálogo recebe também a raiz definitiva, usada nas views persistidas.
    """

    idealista: Callable[[Path], None]
    gold: Callable[[Path], None]
    catalog: Callable[[Path, Path], None]


def default_steps(month, source_run_id, criteria_path, enrichment_path):
    from pipelines.cli.build_gold import build_gold
    from pipelines.cli.build_idealista import build_idealista
    from pipelines.modeldocs.catalog import build_catalog
    from pipelines.modeldocs.model import load_model, run_dbt_parse

    def idealista(candidate):
        build_idealista(candidate, snapshot_month=month, source_run_id=source_run_id,
                        enrichment_path=enrichment_path)

    def gold(candidate):
        build_gold(candidate, criteria_path=criteria_path)

    def catalog(candidate, destination):
        project = Path(__file__).resolve().parents[3] / "analytics/dbt"
        model = load_model(run_dbt_parse(project, project, candidate / "catalog-dbt"))
        build_catalog(model, lake_root=candidate / "lake", manifests_root=candidate / "manifests",
                      output=candidate / "catalog.duckdb", view_lake_root=destination / "lake")

    return ReprocessSteps(idealista, gold, catalog)


def protected_digest(root):
    result = {}
    for directory in ("raw", "manifests", "lake"):
        base = root / directory
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if not any(relative == p or relative.startswith(p + "/") for p in OUTPUTS):
                result[relative] = digest_path(path)
    return result


def check_nonrent(previous, candidate):
    """Compara significado dos critérios independentes, não versão global ou timestamps."""
    for name in ("gold_municipality_indicator", "gold_parish_indicator", "gold_data_quality",
                 "gold_criteria_catalog", "gold_criteria_normalization", "gold_municipality_climate_monthly"):
        relative = f"lake/gold/{name}/data.parquet"
        if not (previous / relative).exists():
            continue
        left, right = (pd.read_parquet(base / relative) for base in (previous, candidate))
        for frame in (left, right):
            frame.drop(columns=["processed_at_utc", "catalog_version"], errors="ignore", inplace=True)
        if "criterion_id" in left.columns:
            left = left[~left.criterion_id.isin(["custo_aluguel_mediana", "custo_aluguel_m2"])]
            right = right[~right.criterion_id.isin(["custo_aluguel_mediana", "custo_aluguel_m2"])]
        columns = list(left.columns)
        try:
            pd.testing.assert_frame_equal(left.sort_values(columns).reset_index(drop=True),
                                          right[columns].sort_values(columns).reset_index(drop=True))
        except (AssertionError, KeyError) as exc:
            raise IdealistaError(f"critério independente mudou: {name}") from exc


def _rollback(root, work, journal, journal_path):
    for entry in reversed(journal["entries"]):
        relative = entry["path"]
        if relative not in OUTPUTS:
            raise IdealistaError("journal contém saída não permitida")
        current, backup = confined(root, relative), confined(work, "backups/" + relative)
        actual = digest_path(current)
        if actual not in (None, entry["before"], entry["after"]):
            raise IdealistaError("saída mudou fora da execução; recuperação exige inspeção")
        if backup.exists():
            if digest_path(backup) != entry["before"]:
                raise IdealistaError("backup divergiu; recuperação exige inspeção")
            if current.exists():
                remove_owned(current, root)
            current.parent.mkdir(parents=True, exist_ok=True)
            os.replace(backup, current)
        elif entry["before"] is None and actual == entry["after"]:
            remove_owned(current, root)
        elif entry["before"] is not None and actual != entry["before"]:
            raise IdealistaError("backup ausente; não apagar saída incerta")
    journal["status"] = "rolled_back"
    write_json(journal_path, journal)


def recover_reprocess(root, run_id):
    root = Path(root).resolve()
    safe_id(run_id)
    with root_lock(root):
        path = confined(root, f"reprocess/idealista/{run_id}/journal.json")
        journal = json.loads(path.read_text(encoding="utf-8"))
        if journal["status"] not in {"completed", "rolled_back"}:
            _rollback(root, confined(root, f".build/idealista-reprocess/{run_id}"), journal, path)
        return journal


def reprocess_snapshot(root, *, snapshot_month, run_id, steps=None, criteria_path=None,
                       source_run_id=None, enrichment_path=None):
    """Valida o conjunto em privado; dados e catálogo só ficam concluídos após confirmação final."""
    root = Path(root).resolve()
    validate_month(snapshot_month)
    safe_id(run_id)
    real_builders = steps is None
    if real_builders:
        from pipelines.collectors._shared.storage import LocalStorage
        manifest = latest_snapshot(LocalStorage(root), snapshot_month, source_run_id=source_run_id)
        if manifest is None:
            raise IdealistaError("snapshot de origem ausente")
        source_run_id = manifest["run_id"]
        steps = default_steps(snapshot_month, source_run_id, criteria_path, enrichment_path)
    with root_lock(root):
        for pending in (root / "reprocess/idealista").glob("*/journal.json"):
            if json.loads(pending.read_text(encoding="utf-8"))["status"] not in {"completed", "rolled_back"}:
                raise IdealistaError("journal pendente: use recuperação explícita antes de reconstruir")
        work = confined(root, f".build/idealista-reprocess/{run_id}")
        journal_path = confined(root, f"reprocess/idealista/{run_id}/journal.json")
        if work.exists() or journal_path.exists():
            raise IdealistaError("run de reprocessamento já usado")
        candidate = work / "candidate"
        candidate.mkdir(parents=True)
        journal = {"run_id": run_id, "snapshot_month": snapshot_month, "source_run_id": source_run_id,
                   "snapshot_sha256": manifest["snapshot_sha256"] if real_builders else None,
                   "status": "staging", "entries": [], "rules": rule_fingerprints(criteria_path),
                   "enrichment_sha256": digest_path(enrichment_path) if enrichment_path else None}
        write_json(journal_path, journal)
        baseline = protected_digest(root)
        try:
            for name in ("raw", "manifests", "lake"):
                source = root / name
                if source.exists():
                    for item in source.rglob("*"):
                        if item.is_symlink() or item.is_junction():
                            raise IdealistaError("insumo redirecionado não é permitido")
                    shutil.copytree(source, candidate / name)
            # Retirar saídas antigas do candidato permite identificar exatamente o que foi reconstruído.
            for relative in OUTPUTS:
                if (candidate / relative).exists():
                    remove_owned(candidate / relative, candidate)
            steps.idealista(candidate)
            steps.gold(candidate)
            if (candidate / "lake/bronze/idealista_reports/summary.json").exists():
                from pipelines.collectors.idealista.report import write_reprocess_report
                write_reprocess_report(candidate, root)
            generated = [p for p in OUTPUTS if p != "catalog.duckdb" and (candidate / p).exists()]
            if real_builders and set(generated) != set(OUTPUTS) - {"catalog.duckdb"}:
                raise IdealistaError("conjunto reconstruído incompleto")
            if not generated:
                raise IdealistaError("nenhuma saída reconstruída")
            check_nonrent(root, candidate)
            if protected_digest(candidate) != baseline:
                raise IdealistaError("build alterou insumos protegidos no candidato")
            if protected_digest(root) != baseline or rule_fingerprints(criteria_path) != journal["rules"]:
                raise IdealistaError("insumos mudaram durante o build")
            if enrichment_path and digest_path(enrichment_path) != journal["enrichment_sha256"]:
                raise IdealistaError("pacote de enriquecimento mudou durante o build")
            # Primeira passagem: catálogo vinculável e consultável só sobre o candidato.
            steps.catalog(candidate, candidate)
            os.replace(candidate / "catalog.duckdb", work / "validation-catalog.duckdb")
            journal["status"] = "validated"
            journal["protected"] = baseline
            write_json(journal_path, journal)

            def install(relative):
                staged, current = candidate / relative, confined(root, relative)
                incoming, backup = work / "incoming" / relative, work / "backups" / relative
                incoming.parent.mkdir(parents=True, exist_ok=True)
                if staged.is_dir():
                    shutil.copytree(staged, incoming)
                else:
                    shutil.copyfile(staged, incoming)
                entry = {"path": relative, "before": digest_path(current), "after": digest_path(staged)}
                journal["entries"].append(entry)
                journal["status"] = "promoting"
                write_json(journal_path, journal)
                current.parent.mkdir(parents=True, exist_ok=True)
                if current.exists():
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(current, backup)
                os.replace(incoming, current)
                write_json(journal_path, journal)

            for relative in generated:
                install(relative)
            # Segunda passagem: paths definitivos agora existem; backups ainda permitem rollback.
            steps.catalog(candidate, root)
            install("catalog.duckdb")
            with duckdb.connect(str(root / "catalog.duckdb"), read_only=True) as connection:
                expected = len(pd.read_parquet(candidate / "lake/silver/idealista_listings/data.parquet"))
                if connection.execute("select count(*) from silver.idealista_listings").fetchone()[0] != expected:
                    raise IdealistaError("catálogo final diverge do candidato")
                if real_builders:
                    for layer, name, count in connection.execute(
                            "select layer,table_name,row_count from meta.tables where row_count is not null").fetchall():
                        identifier = '"' + layer.replace('"', '""') + '"."' + name.replace('"', '""') + '"'
                        if connection.execute(f"select count(*) from {identifier}").fetchone()[0] != count:
                            raise IdealistaError("contagem de catálogo divergente após promoção")
            if protected_digest(root) != baseline:
                raise IdealistaError("dados protegidos mudaram durante a promoção")
            journal["status"] = "completed"
            write_json(journal_path, journal)
        except Exception:
            try:
                _rollback(root, work, journal, journal_path)
            except (OSError, ValueError, KeyError):
                journal["status"] = "recovery_required"
                write_json(journal_path, journal)
            raise
        if journal["status"] == "completed":
            remove_owned(work, root)
        return {**journal, "journal": str(journal_path), "promoted": generated + ["catalog.duckdb"]}
