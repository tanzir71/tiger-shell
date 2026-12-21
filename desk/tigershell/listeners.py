"""Local TCP listen sockets only. Never connect to a port."""
from dataclasses import dataclass
import hashlib
from ipaddress import ip_address
import os
from pathlib import Path
import signal
import sys

from .controls import ControlError

PROC = Path("/proc")


@dataclass(frozen=True)
class Listener:
    address: str
    port: int
    uid: int
    inode: int


@dataclass(frozen=True)
class Owner:
    pid: int
    start: str
    name: str
    executable: str


def listeners():
    result = set()
    for name in ("tcp", "tcp6"):
        try:
            rows = (PROC / "net" / name).read_text().splitlines()[1:]
        except FileNotFoundError:
            if name == "tcp6":
                continue
            raise
        for row in rows:
            fields = row.split()
            if len(fields) < 10 or fields[3] != "0A":
                continue
            raw, port = fields[1].split(":")
            packed = b"".join(int(raw[i:i + 8], 16).to_bytes(4, sys.byteorder) for i in range(0, len(raw), 8))
            addr = ip_address(packed)
            if addr.is_loopback or getattr(addr, "ipv4_mapped", None) and addr.ipv4_mapped.is_loopback:
                continue
            if fields[9] != "0":
                result.add(Listener(str(addr), int(port, 16), int(fields[7]), int(fields[9])))
    return result


def _owner(proc, listener):
    try:
        if proc.stat().st_uid != os.getuid():
            return None
        start = (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
        exe = proc / "exe"
        info = exe.stat()
        name = exe.readlink().name
        key = hashlib.sha256(f"{info.st_dev}/{info.st_ino}/{info.st_ctime_ns}".encode()).hexdigest()
        for fd in (proc / "fd").iterdir():
            try:
                if os.readlink(fd) == f"socket:[{listener.inode}]":
                    return Owner(int(proc.name), start, name, key)
            except OSError:
                continue
    except (OSError, UnicodeError, IndexError, ValueError):
        pass
    return None


def owner(listener):
    if listener.uid != os.getuid():
        return None
    found = None
    for proc in PROC.iterdir():
        if not proc.name.isdecimal() or int(proc.name) in (1, os.getpid()):
            continue
        candidate = _owner(proc, listener)
        if candidate:
            if found:
                return None  # Shared socket. No single program to close.
            found = candidate
    return found


def close(listener, expected):
    if expected is None or expected.pid in (1, os.getpid()):
        raise ControlError("Only a program you own can be closed here.")
    try:
        handle = os.pidfd_open(expected.pid)
        try:
            if listener not in listeners() or owner(listener) != expected:
                raise ControlError("That program or its port has changed.")
            signal.pidfd_send_signal(handle, signal.SIGTERM)
        finally:
            os.close(handle)
    except (OSError, AttributeError) as error:
        raise ControlError("Could not stop that program. Check it in System Monitor.") from error
