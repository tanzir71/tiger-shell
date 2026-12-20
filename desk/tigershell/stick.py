"""Local clients for the storage helper. Secrets and backup bytes only travel through pipes."""
import getpass
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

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
    folders = []
    for record in result.stdout.split(b"\0"):
        if record:
            count, path = record.split(b"\t", 1)
            folder = Path(path.decode(errors="replace"))
            if folder.parent == Path.home() and int(count):
                name = "".join(c for c in folder.name if c.isprintable())
                folders.append({"name": name, "bytes": int(count)})
    folders = sorted(folders, key=lambda row: row["bytes"], reverse=True)[:6]
    lines = [f"{row['name']}: {format_size(row['bytes'])}" for row in folders]
    if result.returncode:
        lines.append("Some folders could not be counted.")
    return {"folders": folders, "text": "\n".join(lines) or "No home folders to count yet."}


def describe(p):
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


class Storage:
    def __init__(self, action):
        if action not in ("setup", "copy"):
            raise ControlError("Choose storage setup or a copy.")
        self.process = subprocess.Popen(["/usr/bin/pkexec", "--disable-internal-agent", HELPER, action],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            self.plan = self.receive()["plan"]
            if self.plan["action"] != action:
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

    def setup(self, name, secret, repeat):
        check_secret(secret, repeat)
        if self.plan["action"] != "setup" or name != self.plan["confirmation"]:
            raise ControlError("Type the stick name as shown.")
        self.send(json.dumps({"name": name, "secret": secret}))
        if not self.receive().get("done") or self.process.wait():
            raise ControlError("Setup stopped. Check the partition before trying again.", 1)
        return FINISHED

    def copy(self, target, progress):
        # Both terminal and window run outside the service. Keep the lock through
        # the last fsync, without writing any file name or personal data to it.
        import fcntl
        with tempfile.NamedTemporaryFile(dir=paths.runtime(), prefix="backup-") as flag:
            fcntl.flock(flag, fcntl.LOCK_EX)

            def report(percent):
                os.pwrite(flag.fileno(), f"{percent:03d}".encode(), 0)
                progress(percent)

            return self._copy(target, report)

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


def terminal():
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise ControlError("Review the stick in a terminal or open the stick window.", 3)
    session = Storage("setup")
    try:
        print(describe(session.plan), file=sys.stderr)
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
