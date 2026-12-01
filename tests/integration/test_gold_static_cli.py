"""CLI em processo separado: saída JSON e seleção explícita."""

import json
import os
import subprocess
import sys
from pathlib import Path

from tests.fixtures.gold.export_static import seed_gold

PROJECT = Path(__file__).resolve().parents[2]


def cli(*args, cwd=PROJECT):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT)
    result = subprocess.run([sys.executable, "-m", "pipelines.cli.export_gold", *map(str, args)],
                            cwd=cwd, env=env, capture_output=True, text=True, check=False)
    return result, json.loads(result.stdout if result.returncode == 0 else result.stderr)


def test_capture_generate_validate_demo_are_offline_and_do_not_activate(tmp_path):
    root = seed_gold(tmp_path / "data")
    result, capture = cli("capture", "--root", root, "--run-id", "cli-inputs", cwd=tmp_path)
    assert result.returncode == 0 and capture["status"] == "approved"
    selection = tmp_path / capture["selection"]
    result, generated = cli("generate", "--root", root, "--run-id", "cli-export", "--selection", selection, cwd=tmp_path)
    assert result.returncode == 0 and generated["status"] == "approved"
    package = tmp_path / generated["package"]
    result, report = cli("validate", "--package", package)
    assert result.returncode == 0 and report["version"] == generated["version"]
    result, demo = cli("demo", "--package", package, "--dico", "0101")
    assert result.returncode == 0 and demo["territory"]["dico"] == "0101"
    assert demo["criteria"] and demo["normalization"] and demo["quality"]
    assert not (root / "published/current.json").exists()
    result, failed = cli("capture", "--root", root, "--run-id", "cli-inputs")
    assert result.returncode == 1 and "run_exists" in failed["diagnostic"]
    result, failed = cli("validate", "--package", tmp_path / "not-found")
    assert result.returncode == 1 and "integrity_failed" in failed["diagnostic"]


def test_invalid_cli_syntax_has_exit_two():
    result = subprocess.run([sys.executable, "-m", "pipelines.cli.export_gold", "generate"],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 2 and not result.stdout


def test_activation_rollback_inspect_and_recover_are_explicit(tmp_path):
    from tests.integration.test_gold_static_selection import install_pair

    root, (first, second) = install_pair(tmp_path)
    result, report = cli("inspect", "--root", root)
    assert result.returncode == 0 and report["status"] == "no_current"
    for operation, version, run in [("activate", first, "first"), ("activate", second, "second"),
                                    ("rollback", first, "return")]:
        result, report = cli(operation, "--root", root, "--version", version, "--run-id", run)
        assert result.returncode == 0 and report["version"] == version
    result, report = cli("inspect", "--root", root)
    assert result.returncode == 0 and report["version"] == first
    result, report = cli("recover", "--root", root, "--run-id", "return")
    assert result.returncode == 0 and report["status"] == "committed"


def test_unicode_survives_windows_console_encoding_in_both_consumers(tmp_path):
    import shutil

    from tests.integration.test_gold_static_export import rewrite
    from tests.unit.test_gold_static_schema import EXAMPLE

    package = tmp_path / "unicode-package"
    shutil.copytree(EXAMPLE, package)
    text = "Metodologia: −1, 中文 e população"
    rewrite(package, "criteria.json", lambda rows: rows[0].update(methodology_pt=text))
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "cp1252"
    commands = [[sys.executable, "-m", "pipelines.cli.export_gold", "demo", "--package", str(package), "--dico", "0101"],
                [sys.executable, "packages/contracts/examples/gold-v1/read_example.py", "--package", str(package), "--dico", "0101"]]
    for command in commands:
        result = subprocess.run(command, cwd=PROJECT, env=env, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["criteria"][0]["methodology_pt"] == text
