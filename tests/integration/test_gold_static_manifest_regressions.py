"""Regressões C-002: JSON válido com raiz incompatível produz erro público."""

import json

import pytest

from pipelines.export.package import (
    PackageError,
    read_municipal,
    read_parishes,
    validate_package,
)
from pipelines.export.selection import select_version
from tests.integration.test_gold_static_cli import cli
from tests.integration.test_gold_static_selection import install_pair

INVALID_ROOTS = [[], None, 3, "PRIVATE_PAYLOAD_DO_NOT_ECHO", True]


@pytest.mark.parametrize("value", INVALID_ROOTS)
def test_non_object_manifest_is_rejected_by_all_public_readers(tmp_path, value):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    pointer = (root / "published/current.json").read_bytes()
    package = root / "published" / second
    (package / "manifest.json").write_text(json.dumps(value), encoding="utf-8")
    for reader in (validate_package, read_municipal, lambda path: read_parishes(path, "0101")):
        with pytest.raises(PackageError, match="schema_invalid") as error:
            reader(package)
        assert "PRIVATE_PAYLOAD" not in str(error.value)
    with pytest.raises(PackageError, match="schema_invalid"):
        select_version(root, second, run_id="invalid")
    assert (root / "published/current.json").read_bytes() == pointer


@pytest.mark.parametrize("value", INVALID_ROOTS)
def test_non_object_manifest_has_json_diagnostic_in_cli(tmp_path, value):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    pointer = (root / "published/current.json").read_bytes()
    package = root / "published" / second
    (package / "manifest.json").write_text(json.dumps(value), encoding="utf-8")
    commands = [("validate", "--package", package),
                ("demo", "--package", package, "--dico", "0101"),
                ("activate", "--root", root, "--version", second, "--run-id", "invalid")]
    for command in commands:
        result, diagnostic = cli(*command)
        assert result.returncode == 1 and not result.stdout
        assert "schema_invalid" in diagnostic["diagnostic"]
        assert "Traceback" not in result.stderr and "PRIVATE_PAYLOAD" not in result.stderr
    assert (root / "published/current.json").read_bytes() == pointer


def test_unknown_contract_version_keeps_its_specific_diagnostic(tmp_path):
    root, (first, _) = install_pair(tmp_path)
    package = root / "published" / first
    (package / "manifest.json").write_text('{"contract_version":"2.0.0"}', encoding="utf-8")
    with pytest.raises(PackageError, match="contract_version"):
        validate_package(package)


def test_invalid_manifest_of_current_is_reported_as_current_invalid(tmp_path):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    pointer = (root / "published/current.json").read_bytes()
    (root / "published" / first / "manifest.json").write_text("null", encoding="utf-8")
    result, diagnostic = cli("activate", "--root", root, "--version", second, "--run-id", "invalid-current")
    assert result.returncode == 1 and "current_invalid" in diagnostic["diagnostic"]
    assert (root / "published/current.json").read_bytes() == pointer
