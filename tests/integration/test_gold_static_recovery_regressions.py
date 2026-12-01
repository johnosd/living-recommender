"""Regressões C-001: resíduos e interrupção na própria escrita do journal."""

import json
import os
import subprocess
import sys
import time

import pytest

from pipelines.export.selection import package_digest, recover_selection, select_version
from tests.integration.test_gold_static_selection import install_pair


def interrupt(stage):
    def event(actual):
        if actual == stage:
            raise KeyboardInterrupt("interrupção controlada")
    return event


@pytest.mark.parametrize("stage,status", [("before_replace", "aborted"), ("after_replace", "committed")])
def test_recovery_preserves_and_ignores_legacy_temporary_files(tmp_path, stage, status):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    with pytest.raises(KeyboardInterrupt):
        select_version(root, second, run_id="interrupted", event=interrupt(stage))
    directory = root / ".exports/selection/interrupted"
    leftovers = {directory / "journal.json.tmp": b'{"partial":',
                 directory / "journal.json.old.tmp": b"uncommitted residue"}
    for path, content in leftovers.items():
        path.write_bytes(content)
    versions_before = {v: package_digest(root / "published" / v) for v in (first, second)}
    result = recover_selection(root, run_id="interrupted")
    assert result["status"] == status
    assert result["version"] == (first if status == "aborted" else second)
    assert recover_selection(root, run_id="interrupted") == result
    assert all(path.read_bytes() == content for path, content in leftovers.items())
    assert versions_before == {v: package_digest(root / "published" / v) for v in (first, second)}
    assert select_version(root, first, run_id="next")["version"] == first


WORKER = r'''
import json,sys,time
from contextlib import contextmanager
from pathlib import Path
from pipelines.export import transaction
from pipelines.export.selection import recover_selection,select_version

root,second,action,point,marker=Path(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4],Path(sys.argv[5])
directory=root/'.exports/selection/interrupted'
original_open=Path.open
original_replace=transaction.os.replace

def pause():
    marker.write_text(point)
    while True: time.sleep(0.05)

class PartialWriter:
    def __init__(self,stream): self.stream=stream
    def __getattr__(self,name): return getattr(self.stream,name)
    def write(self,data):
        if b'"status":"committed"' in data:
            self.stream.write(data[:13])
            self.stream.flush()
            pause()
        return self.stream.write(data)

@contextmanager
def partial_open(path,*args,**kwargs):
    with original_open(path,*args,**kwargs) as stream:
        yield PartialWriter(stream)

def opened(path,*args,**kwargs):
    if point=='write' and path.parent==directory and path.name.endswith('.tmp') and args and args[0]=='xb':
        return partial_open(path,*args,**kwargs)
    return original_open(path,*args,**kwargs)

def replaced(source,destination):
    if point=='replace' and Path(destination)==directory/'journal.json':
        if json.loads(Path(source).read_text())['status']=='committed': pause()
    return original_replace(source,destination)

Path.open=opened
transaction.os.replace=replaced
if action=='select': select_version(root,second,run_id='interrupted')
else: recover_selection(root,run_id='interrupted')
'''


@pytest.mark.parametrize("action", ["select", "recover"])
@pytest.mark.parametrize("point", ["write", "replace"])
def test_kill_during_journal_write_or_replace_can_be_recovered(tmp_path, action, point):
    root, (first, second) = install_pair(tmp_path)
    select_version(root, first, run_id="first")
    versions_before = {v: package_digest(root / "published" / v) for v in (first, second)}
    if action == "recover":
        with pytest.raises(KeyboardInterrupt):
            select_version(root, second, run_id="interrupted", event=interrupt("after_replace"))
    marker = tmp_path / "journal.marker"
    worker = subprocess.Popen([sys.executable, "-c", WORKER, str(root), second, action, point, str(marker)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    try:
        deadline = time.monotonic() + 25
        while not marker.exists() and worker.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        assert marker.exists(), worker.communicate(timeout=5)
        worker.kill()
        worker.communicate(timeout=10)
        directory = root / ".exports/selection/interrupted"
        assert json.loads((directory / "journal.json").read_text())["status"] == "prepared"
        leftovers = {p: p.read_bytes() for p in directory.glob("*.tmp")}
        assert leftovers
        pointer = (root / "published/current.json").read_bytes()
        assert json.loads(pointer)["data_version"] == second
        report = recover_selection(root, run_id="interrupted")
        assert report["status"] == "committed" and report["version"] == second
        assert recover_selection(root, run_id="interrupted") == report
        assert (root / "published/current.json").read_bytes() == pointer
        assert all(path.read_bytes() == content for path, content in leftovers.items())
        assert versions_before == {v: package_digest(root / "published" / v) for v in (first, second)}
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.communicate(timeout=10)
