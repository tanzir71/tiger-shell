"""The one deliberately shared directory. A remote ID never becomes a path."""
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import stat
from contextlib import contextmanager
from dataclasses import dataclass


ROOT = Path.home() / "Shared with phone"
CHUNK = 36 * 1024
DIR = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
READ = os.O_NOFOLLOW | os.O_NONBLOCK | os.O_RDONLY


@contextmanager
def opened(parent, name, flags):
    fd = os.open(name, flags, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def ensure():
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with opened(None, ROOT, DIR) as fd:
        if os.fstat(fd).st_uid != os.getuid():
            raise ValueError("Choose a folder you own.")


def _name(name):
    return name.isprintable() and not name.startswith(".") and "\\" not in name and len(name.encode()) <= 255


def _stamp(s):
    return (s.st_dev, s.st_ino, s.st_ctime_ns, s.st_mtime_ns, s.st_size)


def _regular(s):
    return stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == os.getuid()


def add(source):
    """Publish a complete independent copy with no overwrite, even on concurrent adds."""
    if not source.is_absolute() or not _name(source.name):
        raise ValueError("Choose an ordinary file.")
    temp = "." + secrets.token_hex(16)
    with opened(None, ROOT, DIR) as dest, opened(None, source, READ) as src:
        before = os.fstat(src)
        if not _regular(before):
            raise ValueError("Choose an ordinary file.")
        out = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=dest)
        try:
            with os.fdopen(out, "wb") as target, os.fdopen(os.dup(src), "rb") as stream:
                shutil.copyfileobj(stream, target)
            if _stamp(before) != _stamp(os.fstat(src)):
                raise ValueError("The file changed.")
            for n in range(1000):
                name = source.name if not n else f"{source.stem} ({n}){source.suffix}"
                try:
                    os.link(temp, name, src_dir_fd=dest, dst_dir_fd=dest)
                    return name
                except FileExistsError:
                    continue
            raise ValueError("Choose a different file name.")
        finally:
            os.unlink(temp, dir_fd=dest)


@dataclass
class Entry:
    parts: tuple
    stamp: tuple
    folder: bool
    size: int
    parent: str
    count: int = 0


def catalogue():
    entries = {}
    seen = 0

    def visit(fd, parts, parent):
        nonlocal seen
        total = count = 0
        with os.scandir(fd) as listing:
            for child in listing:
                seen += 1
                if seen > 10000 or len(parts) > 24:
                    raise ValueError("Too many shared items.")
                if not _name(child.name):
                    continue
                s = child.stat(follow_symlinks=False)
                directory = stat.S_ISDIR(s.st_mode)
                if not (_regular(s) or directory and s.st_uid == os.getuid()) or s.st_dev != device:
                    continue
                names = (*parts, child.name)
                stamp = _stamp(s)
                key = hashlib.sha256(repr((names, stamp)).encode()).hexdigest()[:32]
                row = entries[key] = Entry(names, stamp, directory, s.st_size, parent)
                if directory:
                    with opened(fd, child.name, DIR) as sub:
                        row.size, row.count = visit(sub, names, key)
                total += row.size
                count += 1
        return total, count

    with opened(None, ROOT, DIR) as base:
        device = os.fstat(base).st_dev
        visit(base, (), "")
    return entries


def page(entries, parent, offset):
    if parent and not entries[parent].folder:
        raise ValueError("Choose a folder.")
    items = sorted(((key, row) for key, row in entries.items() if row.parent == parent),
                   key=lambda item: item[1].parts[-1])
    result = [{"id": key, "name": row.parts[-1], "folder": row.folder, "size": row.size, "count": row.count}
              for key, row in items[offset:offset+64]]
    end = offset + len(result)
    return {"op": "list", "items": result, "next": end if end < len(items) else None}


def read(row, offset):
    if row.folder or not 0 <= offset <= row.size:
        raise ValueError("Choose a file and an offset.")
    fd = os.open(ROOT, DIR)
    try:
        for name in row.parts[:-1]:
            sub = os.open(name, DIR, dir_fd=fd)
            os.close(fd)
            fd = sub
        with opened(fd, row.parts[-1], READ) as stream:
            before = os.fstat(stream)
            if not _regular(before) or row.stamp != _stamp(before):
                raise ValueError("The file changed.")
            data = os.pread(stream, CHUNK, offset)
            if row.stamp != _stamp(os.fstat(stream)) or not data and offset != row.size:
                raise ValueError("The file changed.")
            return data
    finally:
        os.close(fd)
