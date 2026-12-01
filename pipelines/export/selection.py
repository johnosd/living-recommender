"""Seleção local recuperável (stubs do plano 014)."""

from collections.abc import Callable
from pathlib import Path


def select_version(root: Path, version: str, *, run_id: str, operation: str = "activate",
                   event: Callable[[str], None] | None = None) -> dict:
    raise NotImplementedError("014: select_version")


def recover_selection(root: Path, *, run_id: str) -> dict:
    raise NotImplementedError("014: recover_selection")
