"""Local clients for the storage helper. Secrets and backup bytes only travel through pipes."""
import getpass
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from time import time

from . import paths
from .controls import ControlError

HELPER = "/usr/lib/tigershell/stick-storage"
FINISHED = "Encrypted space is ready. Restart into My desk and enter your passphrase."


def format_size(count):
    """Decimal display sizes. Device confirmation still shows exact sector boundaries."""
    unit = 1
    for suffix in ("B", "KB", "MB", "GB", "TB", "PB"):
        if count < 1000 * unit or suffix == "PB":
            factor = 10 if count < 10 * unit else 1
            value = (count * factor + unit // 2) // unit / factor
            if value < 1000 or suffix == "PB":
                return f"{value:g} {suffix}"
        unit *= 1000


def space_used(used, total):
    amount, size = format_size(used), format_size(total)
    if amount.split()[-1] == size.split()[-1]:
        amount = amount.split()[0]
    return f"{amount} of {size} used"


def usage():
    """Summarise home folders without following links or counting mounted drives."""
    try:
        result = subprocess.run(["du", "-x", "-B1", "-d1", "-0", "--", str(Path.home())],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return {"folders": [], "text": "Could not finish counting home folders."}
    counts = {}
    for record in result.stdout.split(b"\0"):
        if record:
            count, path = record.split(b"\t", 1)
            folder = Path(path.decode(errors="replace"))
            if folder.parent == Path.home() and int(count):
                name = "".join(c for c in folder.name if c.isprintable())
                label = "App files" if name.startswith(".") else name
                counts[label] = counts.get(label, 0) + int(count)
    for parent in ("Videos", "Pictures"):
        folder = Path.home() / parent / "Captures"
        if parent not in counts or folder.is_symlink() or not folder.is_dir():
            continue
        try:
            count = min(counts[parent], sum(entry.stat().st_blocks * 512 for entry in folder.iterdir()
                                             if not entry.is_symlink() and entry.is_file()))
        except OSError:
            continue
        if count:
            counts[parent] -= count
            counts["Captures"] = counts.get("Captures", 0) + count
    folders = [{"name": name, "bytes": count, "size": format_size(count)}
               for name, count in sorted(counts.items(), key=lambda row: -row[1])[:6] if count >= 100_000]
    lines = [f"{row['name']}: {format_size(row['bytes'])}" for row in folders]
    if result.returncode:
        lines.append("Some folders could not be counted.")
    return {"folders": folders, "text": "\n".join(lines) or "No home folders to count yet."}


def _file_id(path):
    info = path.lstat()
    if stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1:
        return info.st_dev, info.st_ino, info.st_ctime_ns, info.st_blocks * 512


def room():
    """Review regular files only. Never select a recording or anything in the bin by default."""
    from .areas.capture import folder
    home = Path.home().resolve()
    cache = home / ".cache/thumbnails"
    trash = paths.STATE.parent / "Trash"
    files, rows = {}, []
    for key, label, directories, suffix in (
            ("cache", "Picture previews", [cache / size for size in ("normal", "large", "x-large", "xx-large")], ".png"),
            ("bin", "Files in the Bin", [trash / "files"], ""),
            ("video", "Recordings older than 30 days", [folder(True)], ".webm")):
        selected = {}
        for directory in directories:
            try:
                if not directory.is_relative_to(home) or directory.resolve() != directory:
                    continue
                for entry in directory.iterdir():
                    if suffix and entry.suffix.lower() != suffix:
                        continue
                    identity = _file_id(entry)
                    if not identity or identity[0] != home.stat().st_dev:
                        continue
                    if key == "video" and entry.stat().st_mtime >= time() - 30 * 86400:
                        continue
                    if key == "bin":
                        meta = trash / "info" / (entry.name + ".trashinfo")
                        if meta.resolve() != meta or not (record := _file_id(meta)):
                            continue
                        selected[meta] = record
                    selected[entry] = identity
            except (OSError, RuntimeError):
                continue
        files[key] = selected
        size = sum(row[-1] for row in selected.values())
        rows.append({"id": key, "name": label, "bytes": size, "size": format_size(size)})
    return rows, files


def clear_room(files, keys):
    selected = {path: stamp for key in keys for path, stamp in files[key].items()}
    if not selected:
        raise ControlError("Choose files to clear.")
    for path, stamp in selected.items():
        if path.resolve() != path or _file_id(path) != stamp:
            raise ControlError("The files changed. Review them again.")
    for path, stamp in selected.items():
        folder = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            item = os.stat(path.name, dir_fd=folder, follow_symlinks=False)
            if (item.st_dev, item.st_ino, item.st_ctime_ns) != stamp[:3]:
                raise ControlError("A file changed. Check the remaining files.")
            os.unlink(path.name, dir_fd=folder)
        finally:
            os.close(folder)
    return "Cleared the selected files."


def describe(p):
    if p["action"] == "restore":
        return (f"Put {format_size(p['size'])} of locked space back on {p['confirmation']}.\n"
                f"Partition 3 starts at sector {p['start']:,}. Existing partitions stay in place.\n"
                "Keep the original backup. You will need its passphrase at startup.")
    if p["action"] == "clone":
        return (f"Erase everything on {p['confirmation']} ({format_size(p['target']['total'])}).\n"
                f"Copy the desktop and {format_size(p['size'])} of locked space from {p['name']} ({p['disk']}).\n"
                "The copy uses the same passphrase and keeps the same filesystem size.")
    verb = "Add encrypted storage" if p["action"] == "setup" else "Copy the locked partition"
    space = "free after the image" if p["action"] == "setup" else "to copy"
    return (f"{verb} on {p['confirmation']}.\n"
            f"{p['total'] / 1e9:.2f} GB in total. {p['size'] / 1e9:.2f} GB {space}.\n"
            f"Partition 3 starts at sector {p['start']:,}. Existing partitions stay in place."
            + ("\nThis uses all available space after the image." if p["action"] == "setup" else ""))


def check_secret(secret, repeat):
    if not 12 <= len(secret) <= 256 or not all(" " <= c <= "~" for c in secret):
        raise ControlError("Use 12 to 256 characters you can type on a US keyboard at startup.")
    if repeat != secret:
        raise ControlError("The passphrases do not match.")


def targets():
    """List USB disks for review only. The privileged helper checks the actual selection."""
    result = subprocess.run(["lsblk", "--json", "-b", "-o", "PATH,MODEL,VENDOR,RM,RO,SIZE,TRAN,TYPE,MOUNTPOINTS,LABEL,FSAVAIL"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8)
    if result.returncode:
        raise ControlError("Could not list USB sticks.")

    def busy(node):
        return any(node.get("mountpoints") or []) or any(busy(child) or child["type"] != "part"
                                                         for child in node.get("children", []))

    rows = []
    for device in json.loads(result.stdout)["blockdevices"]:
        path = device["path"]
        if device["tran"] != "usb" or device["type"] != "disk" or not re.fullmatch(r"/dev/sd[a-z]+", path):
            continue
        mounts = []
        for volume in [device, *device.get("children", [])]:
            if volume["type"] not in ("disk", "part") or volume["ro"]:
                continue
            for mount in volume.get("mountpoints") or []:
                if not mount or not os.path.isabs(mount) or not os.access(mount, os.W_OK):
                    continue
                free = int(volume.get("fsavail") or 0)
                mounts.append(dict(path=path, folder=Path(mount).as_uri(), name=volume.get("label") or Path(mount).name,
                                   size=free, amount=format_size(free) + " free"))
        if mounts:
            rows.extend(mounts)
            continue
        name = " ".join((device["vendor"] or "", device["model"] or "")).strip() or "USB stick"
        size = int(device["size"])
        blocked = ("Choose a removable stick" if not device["rm"] else "Read-only" if device["ro"]
                   else "Unmount the drive first" if busy(device) else "")
        rows.append(dict(path=path, name=f"{name}, {format_size(size)}", size=size, reason=blocked))
    return rows


class Storage:
    def __init__(self, action, target=None):
        if action not in ("setup", "copy", "clone", "restore"):
            raise ControlError("Choose storage setup or a copy.")
        command = ["/usr/bin/pkexec", "--disable-internal-agent", HELPER, action]
        if action == "clone":
            if not isinstance(target, str) or not re.fullmatch(r"/dev/sd[a-z]+", target):
                raise ControlError("Choose a whole removable USB stick.")
            command.append(target)
        if action == "restore":
            if not isinstance(target, str) or not Path(target).is_absolute():
                raise ControlError("Choose an encrypted copy on another drive.")
            command.append(target)
        self.process = subprocess.Popen(command,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            self.plan = self.receive()["plan"]
            if self.plan["action"] != action or action == "clone" and self.plan["target"]["disk"] != target:
                raise ControlError("The stick returned a different operation.", 1)
        except BaseException:
            self.close()
            raise

    def send(self, line):
        self.process.stdin.write(line.encode() + b"\n")
        self.process.stdin.flush()

    def receive(self):
        line = self.process.stdout.readline(8192)
        if not line:
            raise ControlError("Approval was cancelled or expired. Review the stick again.", 3)
        reply = json.loads(line)
        if "error" in reply:
            raise ControlError(reply["error"], 1)
        return reply

    def close(self):
        try:
            self.process.stdin.close()
        except BrokenPipeError:
            pass
        self.process.stdout.close()
        self.process.wait()

    def setup(self, name, secret, repeat, step=lambda value: None):
        check_secret(secret, repeat)
        if self.plan["action"] != "setup" or name != self.plan["confirmation"]:
            raise ControlError("Type the stick name as shown.")
        self.send(json.dumps({"name": name, "secret": secret}))
        return self._finish_partition(step)

    def restore(self, name, step):
        if self.plan["action"] != "restore" or name != self.plan["confirmation"]:
            raise ControlError("Type the stick name as shown.")

        def write(report):
            self.send(json.dumps({"name": name}))

            def advance(value):
                report((value - 1) * 50)
                step(value)

            return self._finish_partition(advance)

        return self._tracked(write, lambda percent: None)

    def _finish_partition(self, step):
        data = self.receive()
        while "step" in data:
            step(data["step"])
            data = self.receive()
        if not data.get("done") or self.process.wait():
            raise ControlError("Writing stopped. Check the partition before trying again.", 1)
        if self.plan["action"] == "restore":
            return "Copy restored and checked. Restart into My desk and use the backup’s passphrase."
        return FINISHED

    def copy(self, target, progress):
        return self._tracked(lambda report: self._copy(target, report), progress)

    def clone(self, name, progress):
        if self.plan["action"] != "clone" or name != self.plan["confirmation"]:
            raise ControlError("Type the other stick’s name as shown.")

        def write(report):
            self.send(json.dumps({"name": name}))
            data = self.receive()
            while "percent" in data:
                report(data["percent"])
                data = self.receive()
            if not data.get("done") or self.process.wait():
                raise ControlError("Copy stopped. Check the other stick.", 1)
            return "The second stick is ready. Start it with the original unplugged."

        return self._tracked(write, progress)

    def _tracked(self, write, progress):
        # Both terminal and window run outside the service. Keep the lock through
        # the last fsync, without writing any file name or personal data to it.
        import fcntl
        with tempfile.NamedTemporaryFile(dir=paths.runtime(), prefix="backup-") as flag:
            fcntl.flock(flag, fcntl.LOCK_EX)

            def report(percent):
                os.pwrite(flag.fileno(), f"{percent:03d}".encode(), 0)
                progress(percent)

            return write(report)

    def _copy(self, target, progress):
        # Open the destination as the signed-in user. The helper never sees its name.
        path = Path(target)
        if self.plan["action"] != "copy" or not path.is_absolute() or not path.name:
            raise ControlError("Choose a new file on a second drive.")
        folder = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            dev = os.fstat(folder).st_dev
            node = Path("/sys/dev/block", f"{os.major(dev)}:{os.minor(dev)}")
            if not node.exists():
                raise ControlError("Choose a folder on another mounted drive.")
            disk = node.resolve()
            if (disk / "partition").exists():
                disk = disk.parent
            if (disk.name == Path(self.plan["disk"]).name or "/virtual/" in str(disk)
                    or not (disk / "device").exists()):
                raise ControlError("Choose a physical drive other than this stick.")
            space = os.fstatvfs(folder)
            size = self.plan["size"]
            if space.f_bavail * space.f_frsize < size:
                raise ControlError("There is not enough free space on that drive.")
            try:
                output = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                 0o600, dir_fd=folder)
            except FileExistsError as error:
                raise ControlError("That name is already in use. Choose a new file.") from error
            original = os.fstat(output)
            try:
                with os.fdopen(output, "wb") as out:
                    self.send(json.dumps({"name": self.plan["confirmation"]}))
                    if not self.receive().get("ready"):
                        raise ControlError("The copy could not start.", 1)
                    copied, last = 0, -1
                    while chunk := self.process.stdout.read(1024 * 1024):
                        copied += len(chunk)
                        if copied > size:
                            raise ControlError("The partition size changed. Copy stopped.", 1)
                        out.write(chunk)
                        pct = 100 * copied // size
                        if pct != last:
                            progress(pct)
                            last = pct
                    if self.process.wait() or copied != size:
                        raise ControlError("The copy stopped before all data arrived.", 1)
                    out.flush()
                    os.fsync(out.fileno())
                os.fsync(folder)
            except BaseException:
                current = os.stat(path.name, dir_fd=folder, follow_symlinks=False)
                if stat.S_ISREG(current.st_mode) and os.path.samestat(original, current):
                    os.unlink(path.name, dir_fd=folder)
                raise
        finally:
            os.close(folder)
        return f"Encrypted copy saved to {path}."


def terminal(action="setup", target=None):
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ControlError("Review the stick in a terminal or open the stick window.", 3)
    session = Storage(action, target)
    try:
        print(describe(session.plan), file=sys.stderr)
        if action == "clone":
            print(f"Type {session.plan['confirmation']} to erase it: ", end="", file=sys.stderr, flush=True)
            name = sys.stdin.readline().rstrip("\n")
            if not name:
                return {"ok": True, "message": "Cancelled. Nothing changed."}
            message = session.clone(name, lambda n: print(f"\rCopy and check: {n}%", end="", file=sys.stderr))
            print(file=sys.stderr)
            return {"ok": True, "message": message}
        if action == "restore":
            print(f"Type {session.plan['confirmation']} to put the copy back: ", end="", file=sys.stderr, flush=True)
            name = sys.stdin.readline().rstrip("\n")
            if not name:
                return {"ok": True, "message": "Cancelled. Nothing changed."}
            labels = ["", "Making the partition…", "Writing the backup…", "Checking the copy…"]
            message = session.restore(name, lambda n: print(labels[n], file=sys.stderr))
            return {"ok": True, "message": message}
        print("Use 12 to 256 characters you can type on a US keyboard at startup.", file=sys.stderr)
        secret = getpass.getpass("New passphrase: ")
        repeat = getpass.getpass("Repeat passphrase: ")
        check_secret(secret, repeat)
        print(f"Type {session.plan['confirmation']} to create it: ", end="", file=sys.stderr, flush=True)
        name = sys.stdin.readline().rstrip("\n")
        if not name:
            return {"ok": True, "message": "Cancelled. Nothing changed."}
        return {"ok": True, "message": session.setup(name, secret, repeat)}
    finally:
        session.close()
