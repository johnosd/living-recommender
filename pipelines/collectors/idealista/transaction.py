"""Guard e journal recuperável de arquivos/diretórios locais, confinados à raiz do projeto."""

import errno
import hashlib
import json
import os
import re
import shutil
from contextlib import contextmanager
from pathlib import Path

from pipelines.collectors.idealista.snapshot import IdealistaError


def safe_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise IdealistaError("identidade de execução inválida")
    return value


def confined(root, relative):
    base = Path(root).resolve()
    path = base / relative
    if not path.resolve().is_relative_to(base) or any(p.is_symlink() or p.is_junction()
                                                   for p in (path, *path.parents) if p != base.parent):
        raise IdealistaError("caminho de execução fora da raiz ou redirecionado")
    return path


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


@contextmanager
def root_lock(root):
    path = confined(root, ".locks/idealista-reprocess.guard")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            acquire = lambda: msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            release = lambda: msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            acquire = lambda: fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            release = lambda: fcntl.flock(stream, fcntl.LOCK_UN)
        try:
            acquire()
        except OSError as exc:
            if exc.errno not in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}:
                raise
            raise IdealistaError("reconstrução já está em execução nesta raiz") from exc
        try:
            yield
        finally:
            release()


def digest_path(path):
    path = Path(path)
    if not path.exists():
        return None
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    result = {}
    for file in files:
        if file.is_symlink() or file.is_junction():
            raise IdealistaError("symlink em dado protegido")
        key = file.name if path.is_file() else file.relative_to(path).as_posix()
        digest = hashlib.sha256()
        with file.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        result[key] = digest.hexdigest()
    return result


def remove_owned(path, owner):
    path = Path(path)
    if not path.resolve().is_relative_to(Path(owner).resolve()) or path.resolve() == Path(owner).resolve():
        raise IdealistaError("limpeza fora da área pertencente à execução")
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
