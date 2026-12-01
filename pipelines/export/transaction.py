"""Arquivos locais duráveis e lock cooperativo da exportação, sem serviço externo."""

import errno
import os
from contextlib import contextmanager
from uuid import uuid4

from pipelines.export.validation import canonical, confined, fail, safe_path


def safe_id(value):
    import re
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        fail("unsafe_path", "run_id")
    return value


def sync_directory(path):
    if os.name != "nt":
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def write_json(path, value):
    path = safe_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Resíduos de uma escrita interrompida não impedem a próxima tentativa.
    # O journal definitivo continua sendo a única fonte para recuperação.
    temporary = safe_path(path.with_name(path.name + "." + uuid4().hex + ".tmp"))
    with temporary.open("xb") as stream:
        stream.write(canonical(value))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    sync_directory(path.parent)


@contextmanager
def root_lock(root):
    path = confined(root, ".locks/gold-export.guard")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            acquire = lambda: msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            release = lambda: (stream.seek(0), msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1))
        else:
            import fcntl
            acquire = lambda: fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            release = lambda: fcntl.flock(stream, fcntl.LOCK_UN)
        try:
            acquire()
        except OSError as exc:
            if exc.errno in {errno.EACCES, errno.EAGAIN, errno.EDEADLK}:
                fail("busy")
            raise
        try:
            yield
        finally:
            release()
