"""Explicit, local Markdown keeps. No command history or clipboard log."""
from dataclasses import dataclass
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import stat
from time import monotonic
from uuid import uuid4

from . import paths, settings
from .controls import ControlError

LIMIT = 2 * 1024 * 1024
SECRET = re.compile(
    r"(?i)(?:(?:\b|_)(?:password|passwd|passphrase|pwd|secret|token|session[_-]?id|api[_-]?key|authorization|cookie)"
    r"\b\s*(?:[:=]|\s+\S)|--(?:password|token|secret|key)\b|\bbearer\s+\S+|://[^\s/@]+:[^\s/@]+@"
    r"|(?<![a-z0-9_+/=-])(?=[a-z0-9_+/=-]*[a-z])(?=[a-z0-9_+/=-]*\d)[a-z0-9_+/=-]{24,})"
)


@dataclass(frozen=True)
class Entry:
    kind: str
    text: str = ""
    command: str = ""
    seconds: int = 0
    status: int = 0
    picture: bytes = b""

    def suspicious(self):
        private = False
        found = []
        for i, line in enumerate(self.lines(), 1):
            if re.search(r"-----BEGIN [^-]*PRIVATE KEY-----", line):
                private = True
            if private or SECRET.search(line):
                found.append(i)
            if re.search(r"-----END [^-]*PRIVATE KEY-----", line):
                private = False
        return found

    def lines(self):
        return ([self.command] if self.command else []) + self.text.split("\n")

    def covered(self):
        hidden = set(self.suspicious())
        lines = ["[covered]" if i in hidden else line for i, line in enumerate(self.lines(), 1)]
        command = lines.pop(0) if self.command else ""
        return Entry(self.kind, "\n".join(lines), command, self.seconds, self.status, self.picture)


def folder():
    root = Path.home() / "Notes"
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ControlError("Choose a private Notes folder in your home folder.")
    return root


def name(value):
    if (not isinstance(value, str) or not value.strip() or value != value.strip() or not value.isprintable()
            or value.startswith(".") or "/" in value or "\\" in value or len(value.encode()) > 128):
        raise ControlError("Use a short sheet name without slashes.")
    return value


def choices():
    file = paths.STATE / "note-sheets.json"
    if not file.exists():
        return {}
    if file.is_symlink() or file.stat().st_size > 65536:
        raise ControlError("Check your saved sheet choices.")
    data = json.loads(file.read_text(encoding="utf8"))
    if not isinstance(data, dict) or not all(name(v) for v in data.values()):
        raise ControlError("Check your saved sheet choices.")
    return data


def destination(workspace, now):
    sheet = choices().get(workspace)
    return folder() / ((sheet or now.date().isoformat()) + ".md")


def _regular(info):
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
        raise ControlError("Choose an ordinary file you own in Notes.")


def _open(path, *, create=False, write=False):
    flags = os.O_NOFOLLOW | os.O_NONBLOCK | (os.O_RDWR if write else os.O_RDONLY)
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    file = os.fdopen(os.open(path, flags, 0o600), "r+b" if write else "rb")
    try:
        info = os.fstat(file.fileno())
        _regular(info)
        if write:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if info.st_mode & 0o077:
                raise ControlError("This sheet is shared. Choose a private sheet or create a new one.")
        return file
    except BaseException:
        file.close()
        raise


def sheets(workspace):
    selected = choices().get(workspace, "")
    rows = []
    for p in folder().glob("*.md"):
        try:
            _regular(p.lstat())
            rows.append(name(p.stem))
        except (OSError, ControlError):
            continue
    return dict(selected=selected, sheets=sorted(rows, key=str.casefold))


def select(workspace, value, create=False):
    data = choices()
    if value == "" and not create:
        data.pop(workspace, None)
    else:
        path = folder() / (name(value) + ".md")
        with _open(path, create=create, write=True) as file:
            if create:
                file.write(("# " + value + "\n").encode())
        data[workspace] = value
    settings.write_private(paths.STATE / "note-sheets.json", json.dumps(data, ensure_ascii=False) + "\n")


def ensure(path, now):
    try:
        with _open(path, create=True, write=True) as stream:
            stream.write(now.strftime("# %A %-d %B\n").encode())
    except FileExistsError:
        with _open(path):
            pass


def _identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _block(text):
    length = max([2] + [len(s) for s in re.findall(r"`+", text)]) + 1
    fence = "`" * length
    return fence + "\n" + text + "\n" + fence


def _render(entry, now):
    lines = entry.text.split("\n")
    body = f"\n## {entry.kind} · {now:%H:%M}\n\n"
    attachment = None
    if entry.command:
        body += _block(entry.command) + "\n\n"
    if entry.picture:
        attachment = (uuid4().hex + ".png", entry.picture)
        body += f"![Kept from Capture](Kept/{attachment[0]})\n"
    else:
        body += _block("\n".join(lines[:20])) + "\n"
        if len(lines) > 20:
            attachment = (uuid4().hex + ".txt", entry.text.encode())
            body += f"\nThe first 20 of {len(lines)} lines. [All of it](Kept/{attachment[0]})\n"
    if entry.command:
        status = f"Exit {entry.status}" if entry.status else "Done"
        body += f"\n{status} in {entry.seconds} s\n"
    return body.encode(), attachment


@dataclass
class Undo:
    path: Path
    original: int
    created: bool
    identity: tuple
    attachment: tuple | None
    deadline: float

    def apply(self):
        if monotonic() >= self.deadline:
            raise ControlError("The six seconds have passed.")
        if self.path.parent != folder():
            raise ControlError("The Notes folder changed.")
        with _open(self.path, write=True) as file:
            if _identity(os.fstat(file.fileno())) != self.identity:
                raise ControlError("The sheet changed. Your edits were left alone.")
            if self.created:
                self.path.unlink()
            else:
                file.truncate(self.original)
        if self.attachment:
            asset, identity = self.attachment
            if not asset.parent.is_symlink() and asset.exists() and _identity(asset.lstat()) == identity:
                asset.unlink()


def append(path, entry, now):
    if path.parent != folder() or len(entry.text.encode()) > LIMIT or len(entry.picture) > 32 * LIMIT:
        raise ControlError("Choose a smaller result or picture.")
    body, extra = _render(entry, now)
    created = False
    try:
        stream = _open(path, write=True)
    except FileNotFoundError:
        stream = _open(path, create=True, write=True)
        created = True
        body = now.strftime("# %A %-d %B\n").encode() + body
    with stream:
        original = stream.seek(0, os.SEEK_END)
        asset = None
        try:
            if extra:
                directory = folder() / "Kept"
                directory.mkdir(mode=0o700, exist_ok=True)
                info = directory.lstat()
                if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                    raise ControlError("Check the private Kept folder inside Notes.")
                target = directory / extra[0]
                with _open(target, create=True, write=True) as out:
                    asset = target
                    out.write(extra[1])
                    out.flush()
                    os.fsync(out.fileno())
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
            saved = _identity(os.fstat(stream.fileno()))
            return Undo(path, original, created, saved, (asset, _identity(asset.lstat())) if asset else None,
                        monotonic() + 6)
        except (OSError, ControlError):
            if asset:
                asset.unlink(missing_ok=True)
            if created:
                path.unlink(missing_ok=True)
            else:
                stream.truncate(original)
            raise


def review(path):
    """Read only our literal blocks and relative attachments. Never render arbitrary Markdown as HTML."""
    if not path.exists():
        return []
    with _open(path) as file:
        data = file.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ControlError("Open this long sheet in Slate.")
    lines = iter(data.decode("utf8").splitlines())
    rows = []
    for line in lines:
        if not line.strip():
            continue
        if re.fullmatch(r"`{3,}", line):
            block = []
            for text in lines:
                if text == line:
                    break
                block.append(text)
            rows.append(dict(kind="code", text="\n".join(block)))
        elif match := re.fullmatch(r"(.*?)!?\[(All of it|Kept from Capture)\]\(Kept/([a-f0-9]{32}\.(?:png|txt))\)", line):
            asset = path.parent / "Kept" / match[3]
            if not asset.parent.is_symlink() and asset.exists():
                _regular(asset.lstat())
                rows.append(dict(kind="image" if asset.suffix == ".png" else "file",
                                 text=match[1] + match[2], url=asset.as_uri()))
        else:
            rows.append(dict(kind="heading" if line.startswith("#") else "text", text=line.lstrip("# ")))
    return _cards(rows)


def _cards(rows):
    cards = []
    rows = list(reversed(rows))
    while rows:
        row = rows.pop()
        match = re.fullmatch(r"(Terminal|Capture|Selection|SayDraft) · (\d\d:\d\d)", row["text"])
        if not match or row["kind"] != "heading" or not rows or rows[-1]["kind"] not in ("code", "image"):
            cards.append(row)
            continue
        saved = rows.pop()
        saved["time"] = match[2]
        if match[1] == "Terminal" and rows and rows[-1]["kind"] == "code":
            saved.update(command=saved["text"], text=rows.pop()["text"])
        if match[1] == "SayDraft":
            saved.update(kind="voice")
        if rows and rows[-1]["kind"] == "file":
            link = rows.pop()
            saved.update(link=link["url"], label=link["text"])
        if rows and re.fullmatch(r"(?:Done|Exit \d+) in \d+ s", rows[-1]["text"]):
            saved["result"] = rows.pop()["text"]
        cards.append(saved)
    return cards
