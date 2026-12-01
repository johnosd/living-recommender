"""Interfaces públicas fixadas pelo plano 014; corpos pertencem ao sdd-execute."""

from pathlib import Path


class PackageError(ValueError):
    """Reprovação com código estável e diagnóstico sanitizado."""


def validate_document(kind: str, document: dict, *, contract_version: str = "1.0.0") -> None:
    raise NotImplementedError("014: validate_document")


def capture_inputs(root: Path, *, run_id: str) -> Path:
    raise NotImplementedError("014: capture_inputs")


def export_gold(root: Path, *, run_id: str, selection: Path) -> dict:
    raise NotImplementedError("014: export_gold")


def validate_package(package: Path) -> dict:
    raise NotImplementedError("014: validate_package")


def read_municipal(package: Path) -> dict:
    raise NotImplementedError("014: read_municipal")


def read_parishes(package: Path, dico: str) -> dict:
    raise NotImplementedError("014: read_parishes")
