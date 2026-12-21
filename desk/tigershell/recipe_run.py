"""Private, bounded results from read-only recipes. Never execute a client-supplied line."""
import asyncio
from contextlib import suppress
from datetime import datetime
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import shlex
import signal
import stat
import sys
from time import monotonic
from uuid import uuid4

from . import recipe_worker, reports
from .controls import ControlError
from .run import isolated_worker

LIMIT = 256 * 1024
SECONDS = 30
LEASE = 5
SUMMARIES = {
    "what-starts-by-itself": "These services are enabled at startup.",
    "make-room-on-the-stick": "Space used by the folders in your home folder.",
    "what-is-inside-this-file": "The file type is shown below.",
    "is-this-download-genuine": "Compare this SHA-256 fingerprint with the publisher’s copy.",
    "what-does-this-photo-say-about-me": "These details are stored in the picture.",
    "is-my-routers-page-safe": "Check the gateway match and the dates. The issuer has not been verified.",
}
ERRORS = {
    "who-is-using-my-wifi": "Check the router export and its column names.",
    "is-my-routers-page-safe": "Check that the certificate is a readable PEM file.",
    "what-is-listening": "The system could not list listening sockets.",
    "what-starts-by-itself": "The service list is unavailable.",
    "make-room-on-the-stick": "Some folders could not be read.",
}


def stamp(path):
    info = Path(path).lstat()
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ControlError("Choose an ordinary local file or folder.")
    return ":".join(str(n) for n in (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))


def _listeners(lines):
    table = ["Who            Door    Bound to"]
    seen = set()
    outside = 0
    for line in lines:
        fields = line.split()
        if len(fields) < 6 or fields[0] not in ("tcp", "udp"):
            continue
        address, _, port = fields[4].rpartition(":")
        if not port.isdecimal():
            continue
        try:
            local = ip_address(address.strip("[]").split("%")[0]).is_loopback
        except ValueError:
            local = False
        # A bind address is not proof of reachability through a firewall.
        names = re.findall(r'\("([^"]+)",pid=', line) or ["Unknown"]
        for name in names:
            key = (name, port, fields[0], local)
            if key in seen:
                continue
            seen.add(key)
            outside += not local
            display = name if len(name) <= 14 else name[:13] + "…"
            table.append(f"{display:<15}{port:<8}{'this computer only' if local else 'network interface'}")
    n = len(seen)
    if not n:
        return "No listening sockets were reported.", []
    summary = (f"{n} {'listener' if n == 1 else 'listeners'}. "
               f"{outside} {'uses' if outside == 1 else 'use'} a network address.")
    return summary, table


def describe(key, text):
    lines = text.splitlines()
    if key == "what-is-listening":
        return _listeners(lines)
    if key == "who-is-this-computer-talking-to":
        n = max(0, len(lines) - 1)
        return f"{n} established TCP {'connection' if n == 1 else 'connections'}.", lines
    if key in reports.CARDS.values():
        return (lines[0], lines[1:]) if lines else ("No records found.", [])
    return SUMMARIES[key], lines


def _clean(text):
    return "\n".join("".join(c for c in line.expandtabs(4) if c.isprintable()) for line in text.splitlines())


class Job:
    def __init__(self, card, line, rows, token="", site="", path="", identity=""):
        if not recipe_worker.accepts(card):
            raise ControlError("This recipe needs Terminal.")
        self.key, self.line = card["id"], line
        self.token, self.site = token, site
        self.path, self.identity = path, identity
        self.id = uuid4().hex
        self.started = monotonic()
        self.last_poll = self.started
        self.phase = "running"
        self.reason = self.output = ""
        self.seconds = 0
        self.when = ""
        self.data = bytearray()
        self.task = asyncio.create_task(self._run(rows))
        self.expiry = asyncio.get_running_loop().call_later(60, self.erase)

    def erase(self):
        self.expiry.cancel()
        self.phase = "closed"
        self.task.cancel()
        self.output = self.line = ""
        self.data.clear()

    async def close(self):
        self.erase()
        with suppress(asyncio.CancelledError):
            await self.task

    def snapshot(self, known=None):
        self.last_poll = monotonic()
        if self.phase == "closed":
            raise ControlError("The result expired. Run the recipe again.")
        self.expiry.cancel()
        self.expiry = asyncio.get_running_loop().call_later(60, self.erase)
        if self.phase == "running":
            lines = _clean(self.data[-4096:].decode(errors="replace")).splitlines()
            return dict(ok=True, job=self.id, phase="running", elapsed=int(self.last_poll - self.started),
                        lines=lines[-4:])
        if known == self.phase:
            return {"ok": True, "unchanged": True}
        summary, lines = (describe(self.key, self.output) if self.phase == "done"
                          else (self.reason, self.output.splitlines()))
        return dict(ok=True, job=self.id, phase=self.phase, summary=summary, lines=lines, when=self.when,
                    seconds=self.seconds)

    async def _collect(self, process, rows):
        payload = dict(id=self.key, argv=shlex.split(self.line), rows=rows, home=str(Path.home()), parent=os.getpid())
        process.stdin.write(json.dumps(payload, ensure_ascii=False).encode())
        await process.stdin.drain()
        process.stdin.close()
        while chunk := await process.stdout.read(8192):
            if len(self.data) + len(chunk) > LIMIT:
                self.reason = "The result exceeded 256 KB. Use Terminal for the full output."
                return
            self.data.extend(chunk)
        return await process.wait()

    async def _run(self, rows):
        process = reader = None
        code = None
        try:
            if self.path and await asyncio.to_thread(stamp, self.path) != self.identity:
                raise ControlError("The file changed. Choose it again.")
            process = await isolated_worker([sys.executable, "-I", "-B", "-u", recipe_worker.__file__])
            reader = asyncio.create_task(self._collect(process, rows))
            while not reader.done():
                await asyncio.wait({reader}, timeout=.4)
                if monotonic() - self.last_poll > LEASE:
                    self.reason = "The recipe window closed."
                    break
                if monotonic() - self.started > SECONDS:
                    self.reason = "The recipe reached its 30 second limit."
                    break
            if reader.done():
                code = reader.result()
            if self.path and await asyncio.to_thread(stamp, self.path) != self.identity:
                self.data.clear()
                raise ControlError("The file changed while it was being read. Choose it again.")
        except ControlError as error:
            self.reason = str(error)
        except (ValueError, OSError, RuntimeError):
            self.data.clear()
            self.reason = "The command could not finish. Check the program and the selected files."
        finally:
            if reader and not reader.done():
                reader.cancel()
            if process and process.returncode is None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                # Drain the pipe even if the output limit or a cancellation interrupted the read.
                if reader:
                    await asyncio.gather(reader, return_exceptions=True)
                await process.stdout.read()
                await process.wait()
        if self.phase == "closed":
            return
        self.output = _clean(self.data.decode(errors="replace"))
        self.data.clear()
        self.seconds = round(monotonic() - self.started, 1)
        self.when = datetime.now().strftime("%H:%M")
        if self.reason:
            self.phase = "error"
        elif code in (-signal.SIGSYS, -signal.SIGXFSZ):
            self.phase = "denied"
            self.reason = "Run here stopped a restricted operation. It cannot change files."
        elif code == 0:
            self.phase = "done"
        else:
            self.phase = "error"
            if code == recipe_worker.UNAVAILABLE:
                self.reason = "Read-only protection is unavailable on this system. Use Terminal."
            elif code == 127:
                self.reason = "The program is missing. Check its installation in Toolbox."
            else:
                self.reason = ERRORS.get(self.key, "The program could not finish. Check its input and try again.")
