"""Seleção real em processos distintos, interrupções e arquivos Windows/POSIX."""

import json
import os
import shutil
import subprocess
import sys
import time

import pytest

from pipelines.export.selection import (
    inspect_selection,
    recover_selection,
    select_version,
)
from pipelines.export.validation import PackageError
from tests.integration.test_gold_static_export import rewrite
from tests.unit.test_gold_static_schema import EXAMPLE


def install_pair(tmp_path):
    root = tmp_path / "data"
    packages = []
    for number in range(2):
        candidate = tmp_path / ("candidate" + str(number))
        shutil.copytree(EXAMPLE, candidate)
        if number:
            rewrite(candidate, "municipalities/climate-monthly.json", lambda rows: rows[0].update(temp_mean=14.125))
        version = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))["data_version"]
        path = root / "published" / version
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(candidate, path)
        packages.append(version)
    return root, packages


@pytest.mark.parametrize("stage", ["before_replace", "after_replace"])
def test_killed_process_releases_os_lock_and_recovers_known_commit(tmp_path, stage):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    marker = tmp_path / "observer.marker"
    code = '''
import sys,time
from pathlib import Path
from pipelines.export.selection import select_version
def event(stage):
    if stage==sys.argv[3]:
        Path(sys.argv[4]).write_text(stage)
        while True: time.sleep(0.1)
select_version(Path(sys.argv[1]),sys.argv[2],run_id='interrupted',event=event)
'''
    worker = subprocess.Popen([sys.executable, "-c", code, str(root), second, stage, str(marker)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    try:
        deadline = time.monotonic() + 25
        while not marker.exists() and worker.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        assert marker.exists(), worker.communicate(timeout=5)
        with pytest.raises(PackageError, match="busy"):
            select_version(root, first, run_id="concurrent")
        worker.kill()
        worker.communicate(timeout=10)
        report = recover_selection(root, run_id="interrupted")
        assert report["status"] == ("aborted" if stage == "before_replace" else "committed")
        assert inspect_selection(root)["version"] == (first if stage == "before_replace" else second)
        assert recover_selection(root, run_id="interrupted") == report
        assert (root / "published" / first).is_dir() and (root / "published" / second).is_dir()
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.communicate(timeout=10)


def test_missing_history_tampering_invalid_current_and_idempotence(tmp_path):
    root, (first, second) = install_pair(tmp_path)
    with pytest.raises(PackageError, match="previous_missing"):
        select_version(root, first, run_id="no-history", operation="rollback")
    select_version(root, first, run_id="first")
    pointer = root / "published/current.json"
    before = pointer.read_bytes()
    assert select_version(root, first, run_id="same")["status"] == "unchanged"
    assert pointer.read_bytes() == before
    with pytest.raises(PackageError, match="previous_missing"):
        select_version(root, second, run_id="never-activated", operation="rollback")
    (root / "published" / second / "quality.json").write_text("{}")
    with pytest.raises(PackageError, match="integrity_failed"):
        select_version(root, second, run_id="tampered")
    assert pointer.read_bytes() == before
    pointer.write_text("broken json")
    with pytest.raises(PackageError, match="current_invalid"):
        select_version(root, first, run_id="invalid-current")
    assert pointer.read_text() == "broken json"


def test_junction_or_symlink_target_and_hardlinked_current_are_refused(tmp_path):
    root, (first, _) = install_pair(tmp_path)
    source = root / "published" / first
    outside = tmp_path / "outside"
    shutil.move(source, outside)
    if os.name == "nt":
        result = subprocess.run(["cmd.exe", "/c", "mklink", "/J", str(source), str(outside)],
                                capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
    else:
        source.symlink_to(outside, target_is_directory=True)
    with pytest.raises(PackageError, match="unsafe_path"):
        select_version(root, first, run_id="link")
    # Remover somente o link, nunca o destino nem recursivamente.
    if os.name == "nt":
        source.rmdir()
    else:
        source.unlink()
    shutil.move(outside, source)
    select_version(root, first, run_id="first")
    (tmp_path / "pointer-alias").hardlink_to(root / "published/current.json")
    with pytest.raises(PackageError, match="unsafe_path"):
        select_version(root, first, run_id="hardlink")


@pytest.mark.skipif(os.name != "nt", reason="Compartilhamento de handle específico do Windows")
def test_windows_replace_error_keeps_previous_pointer_and_versions(tmp_path):
    import ctypes
    from ctypes import wintypes

    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    path = root / "published/current.json"
    before = path.read_bytes()
    create = ctypes.windll.kernel32.CreateFileW
    create.restype = wintypes.HANDLE
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    handle = create(str(path), 0x80000000, 1, None, 3, 0, None)
    assert handle != wintypes.HANDLE(-1).value
    try:
        with pytest.raises(PackageError, match="selection_aborted"):
            select_version(root, second, run_id="sharing-error")
        assert path.read_bytes() == before
    finally:
        ctypes.windll.kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        ctypes.windll.kernel32.CloseHandle(handle)


def test_terminal_journal_conflict_requires_diagnosis(tmp_path):
    root, (first, _) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    path = root / ".exports/selection/first/journal.json"
    journal = json.loads(path.read_text(encoding="utf-8"))
    journal["status"] = "aborted"
    path.write_text(json.dumps(journal), encoding="utf-8")
    with pytest.raises(PackageError, match="recovery_required"):
        recover_selection(root, run_id="first")
