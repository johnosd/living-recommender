"""Coordenação, lock, recuperação e builders reais sobre dados sintéticos."""

import json

import duckdb
import pandas as pd
import pytest

from pipelines.collectors.idealista import reprocess as module
from pipelines.collectors.idealista.reprocess import (
    ReprocessSteps,
    recover_reprocess,
    reprocess_snapshot,
)
from pipelines.collectors.idealista.transaction import root_lock
from tests.contracts.test_idealista_import_contract import (
    import_run,
    listing,
    write_file,
)
from tests.fixtures.gold.ci_seed import seed
from tests.fixtures.idealista.reprocess import MONTH, build_steps, digests, seed_outputs


def test_real_builders_and_catalog_survive_candidate_cleanup(tmp_path):
    root = tmp_path / "lake"
    seed(root)
    from pipelines.cli.build_gold import build_gold
    build_gold(root, criteria_path=root / "criteria.yml")
    source = tmp_path / "source"
    rows = [listing(str(i), Preco=900 + i, Titulo="Apartamento sintético", **{
        "Região": "Centro", "Sub-região": "Aveiro", "Município": "Águeda", "Freguesia": "010101"})
            for i in range(12)]
    write_file(source, "Águeda.json", rows)
    import_run(source, root, month=MONTH)
    result = reprocess_snapshot(root, snapshot_month=MONTH, run_id="real", source_run_id="first",
                                criteria_path=root / "criteria.yml")
    assert result["status"] == "completed"
    assert not (root / ".build/idealista-reprocess/real").exists()
    with duckdb.connect(str(root / "catalog.duckdb"), read_only=True) as connection:
        assert connection.execute("select count(*) from silver.idealista_listings").fetchone()[0] == 12
        assert connection.execute("select row_count from meta.tables where table_name='idealista_listings'").fetchone()[0] == 12
    rent = pd.read_parquet(root / "lake/gold/gold_rent_by_municipality_typology/data.parquet")
    own = rent[(rent.dico == "0101") & (rent.typology == "ALL")].iloc[0]
    assert own.reference_level == "municipio" and own.rent_median == 905.5
    assert (root / "lake/bronze/idealista_reports/reprocess.json").exists()


def test_catalog_install_error_rolls_back_tables_and_catalog(tmp_path, monkeypatch):
    root = seed_outputs(tmp_path / "lake")
    before = digests(root)
    replace = module.os.replace
    failed = []

    def fail_once(source, destination):
        if str(source).replace("\\", "/").endswith("incoming/catalog.duckdb") and not failed:
            failed.append(True)
            raise PermissionError("catalog open")
        return replace(source, destination)

    monkeypatch.setattr(module.os, "replace", fail_once)
    with pytest.raises(PermissionError):
        reprocess_snapshot(root, snapshot_month=MONTH, run_id="failure", steps=build_steps())
    assert all(digests(root)[name] == digest for name, digest in before.items())
    assert json.loads((root / "reprocess/idealista/failure/journal.json").read_text())["status"] == "rolled_back"


def test_root_lock_blocks_reentry_and_failed_recovery_is_explicit(tmp_path, monkeypatch):
    root = seed_outputs(tmp_path / "lake")
    with root_lock(root), pytest.raises(ValueError, match="execução"):
        reprocess_snapshot(root, snapshot_month=MONTH, run_id="concurrent", steps=build_steps())
    before = digests(root)
    rollback = module._rollback

    def broken(*args):
        raise OSError("interrupted rollback")

    monkeypatch.setattr(module, "_rollback", broken)
    base = build_steps()

    def late_failure(candidate, destination):
        if destination == root:
            raise OSError("final catalog interrupted")
        base.catalog(candidate, destination)

    with pytest.raises(OSError):
        reprocess_snapshot(root, snapshot_month=MONTH, run_id="recovery",
                            steps=ReprocessSteps(base.idealista, base.gold, late_failure))
    monkeypatch.setattr(module, "_rollback", rollback)
    with pytest.raises(ValueError, match="journal pendente"):
        reprocess_snapshot(root, snapshot_month=MONTH, run_id="other", steps=build_steps())
    assert recover_reprocess(root, "recovery")["status"] == "rolled_back"
    assert all(digests(root)[name] == digest for name, digest in before.items())
