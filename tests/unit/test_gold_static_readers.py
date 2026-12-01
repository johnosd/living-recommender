"""Leitores de pacote não dependem de lake ou partições nacionais de freguesia."""

import shutil

import pytest

from pipelines.export.package import PackageError, read_municipal, read_parishes
from tests.unit.test_gold_static_schema import EXAMPLE


def test_municipal_read_is_independent_of_every_parish_file(tmp_path):
    package = tmp_path / "package"
    shutil.copytree(EXAMPLE, package)
    expected = read_municipal(package)
    shutil.move(package / "parishes", tmp_path / "held")
    assert read_municipal(package) == expected
    assert {r["dico"] for r in expected["territories"]} == {"0101", "0102", "1106", "3101"}


def test_selected_partition_integrity_and_territory_code_are_checked(tmp_path):
    package = tmp_path / "package"
    shutil.copytree(EXAMPLE, package)
    assert {r["dicofre"] for r in read_parishes(package, "0101")["territories"]} == {"010101", "010102"}
    for bad in [101, "101", "../0101", "9999"]:
        with pytest.raises(PackageError):
            read_parishes(package, bad)
    (package / "parishes/0101/indicators.json").write_text("{}")
    with pytest.raises(PackageError, match="integrity_failed"):
        read_parishes(package, "0101")
