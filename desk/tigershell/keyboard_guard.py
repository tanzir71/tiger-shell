"""Watch's local keyboard service. Hold new input nodes without reading any events.

udev waits for the root-only add request before announcing a keyboard to
the compositor. A user session can release a hold but cannot name a node.
"""
import ctypes
import fcntl
import json
import os
from pathlib import Path
import re
import select
import socket
import stat
import struct
import sys
import time
from uuid import uuid4

SOCKET = "/run/tiger-keyboard.sock"
EVIOCGRAB = 0x40044590
LEASE = 12


def exchange(verb, key=""):
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
        client.settimeout(2)
        client.connect(SOCKET)
        client.sendall((verb + " " + key).encode("ascii"))
        reply = json.loads(client.recv(32768))
        if not isinstance(reply, list):
            raise OSError("The keyboard request is no longer available.")
        return reply


def active(uid):
    # Require a user logged in on the local seat, including for lease renewal.
    library = ctypes.CDLL("libsystemd.so.0")
    return uid > 0 and library.sd_uid_is_on_seat(uid, 1, b"seat0") > 0


def keyboards():
    import pyudev
    result = {}
    for node in pyudev.Context().list_devices(subsystem="input"):
        if (not re.fullmatch("event[0-9]+", node.sys_name) or not node.device_node
                or node.properties.get("ID_INPUT_KEYBOARD") != "1"
                or node.properties.get("ID_SEAT", "seat0") != "seat0"
                or node.properties.get("LIBINPUT_IGNORE_DEVICE", "0") != "0"
                or "/virtual/" in node.sys_path):
            continue
        parent = node.find_parent("usb", "usb_device")
        try:
            device = Path(node.sys_path)
            label = (device / "device/name").read_text(errors="replace").strip()
            info = os.stat(node.device_node)
            if not stat.S_ISCHR(info.st_mode) or info.st_rdev != node.device_number:
                continue
            result[node.sys_name] = (device.stat().st_ino, parent.sys_path if parent else "", label[:60],
                                     info.st_rdev)
        except OSError:
            continue
    return result


def hold(node, device):
    fd = os.open("/dev/input/" + node, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        if not stat.S_ISCHR(info.st_mode) or info.st_rdev != device[3]:
            raise OSError("Input device changed.")
        fcntl.ioctl(fd, EVIOCGRAB, 1)
    except BaseException:
        os.close(fd)
        raise
    return fd


class Guard:
    def __init__(self):
        self.uid = self.until = 0
        self.items = {}

    def reset(self):
        for item in self.items.values():
            self.release(item)
        self.items.clear()
        self.uid = self.until = 0

    @staticmethod
    def release(item):
        if item["fd"] is not None:
            os.close(item["fd"])
            item["fd"] = None

    def refresh(self, adding=False):
        if not self.uid:
            return {}
        if self.until <= time.monotonic() or not active(self.uid):
            self.reset()
            return {}
        if not adding and not self.items:
            return {}
        devices = keyboards()
        gone = select.poll()
        for item in self.items.values():
            if item["fd"] is not None:
                gone.register(item["fd"], select.POLLHUP | select.POLLERR)
        removed = {fd for fd, _ in gone.poll(0)}
        for node, item in list(self.items.items()):
            if devices.get(node) != item["device"] or item["fd"] in removed:
                self.release(item)
                del self.items[node]
        if devices and all(self.items.get(node, {}).get("fd") is not None for node in devices):
            # Release the oldest remaining keyboard, even if it was refused.
            first = next(iter(self.items.values()))
            self.release(first)
            first["state"] = "only"
        return devices

    def request(self, uid, verb, key):
        devices = self.refresh(adding=uid == 0 and verb == "add")
        if uid == 0 and verb == "add":
            if not self.uid or key not in devices or key in self.items:
                return []
            device = devices[key]
            if not device[1]:
                return []
            another = any(other[1] != device[1] and self.items.get(node, {}).get("fd") is None
                          for node, other in devices.items())
            fd, state = None, "only"
            if another:
                try:
                    fd = hold(key, device)
                    state = "waiting"
                except OSError:
                    state = "unheld"
            self.items[key] = dict(id=uuid4().hex, fd=fd, device=device, state=state)
            return []
        if not active(uid) or self.uid not in (0, uid):
            return None
        if verb == "off":
            self.reset()
            return []
        if verb == "poll":
            self.uid, self.until = uid, time.monotonic() + LEASE
            return [dict(id=i["id"], state=i["state"], name=i["device"][2]) for i in self.items.values()
                    if i["state"] != "accepted"]
        for item in self.items.values():
            if item["id"] != key:
                continue
            if verb == "allow":
                self.release(item)
                item["state"] = "accepted"
                return []
            if verb == "block" and item["fd"] is not None:
                item["state"] = "blocked"
                return []
        return None


def serve():
    guard = Guard()
    with socket.socket(fileno=3) as server:
        server.settimeout(.5)
        try:
            while True:
                try:
                    client, _ = server.accept()
                except TimeoutError:
                    if guard.items:
                        guard.refresh()
                    continue
                with client:
                    client.settimeout(.3)
                    try:
                        _, uid, _ = struct.unpack("3i", client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                        verb, _, key = client.recv(100).decode("ascii").partition(" ")
                        reply = guard.request(uid, verb, key)
                        client.sendall(json.dumps(reply).encode())
                    except (OSError, UnicodeError, ValueError):
                        continue
        finally:
            guard.reset()


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        serve()
    elif len(sys.argv) == 3 and sys.argv[1] == "add" and re.fullmatch("event[0-9]+", sys.argv[2]):
        try:
            exchange("add", sys.argv[2])
        except (OSError, ValueError):
            pass  # A missing service must never prevent login.
