"""App shortcuts and offline command examples. Never read a command's arguments."""
import asyncio
from functools import lru_cache
import os
import re
import stat
from uuid import uuid4

import yaml

from .. import paths, settings
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import launch, run
from . import front

_NAMES = {"konsole": "Terminal", "dolphin": "Files", "firefox": "Firefox", "wireshark": "Wireshark",
          "burpsuite": "Burp Suite", "kate": "Kate", "slate": "Slate", "ingle": "Ingle", "desk": "Desk"}
_ALIASES = {"firefox-esr": "firefox", "burp-startburp": "burpsuite", "burp": "burpsuite",
            "slate-desktop": "slate", "com.slate.workspace": "slate"}
_MINE = paths.STATE / "mine.yaml"
_CACHE = paths.SHARE / "tldr"
_host = None
_lock = asyncio.Lock()


def bind(host):
    global _host
    _host = host


@lru_cache(maxsize=9)
def _keys(app):
    path = paths.REGISTRY / "keys" / f"{app}.yaml"
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not 12 <= len(rows) <= 24:
        raise ValueError("Check the number of shortcuts.")
    for row in rows:
        if not isinstance(row, dict) or not all(_valid(row.get(k), 120) for k in ("title", "keys")):
            raise ValueError("Invalid shortcut.")
    return rows


@lru_cache(maxsize=1)
def _supported():
    return frozenset((paths.REGISTRY / "tldr.txt").read_text(encoding="utf-8").split())


def _word():
    path = paths.runtime() / "typing"
    try:
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size > 64 or info.st_uid != os.getuid()
                or info.st_mode & 0o077):
            return ""
        value = path.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeError):
        return ""
    # Unrecognized text stays out of the UI, process arguments and logs.
    return value if re.fullmatch(r"[a-z][a-z0-9.+-]*", value) and value in _supported() else ""


def _context():
    window = front.behind_panel()
    key = window.get("resourceClass", "").casefold().removesuffix(".desktop")
    name = _ALIASES.get(key, key.split(".")[-1])
    name = _ALIASES.get(name, name)
    app = name if name in _NAMES else "desk"
    return app, _word() if app == "konsole" else "", window.get("pid", 0)


def _valid(value, length):
    return isinstance(value, str) and 0 < len(value) <= length and value.isprintable() and value.strip() != ""


def _examples(word, source):
    rows = []
    title = ""
    for text in source.splitlines():
        if text.startswith("- "):
            title = re.sub(r"\[([a-zA-Z])\]", r"\1", text[2:].rstrip(":")).replace("`", "")
        elif title and text.startswith("`") and text.endswith("`"):
            line = re.sub(r"\{\{([^{}]+)\}\}", lambda m: m[1].split("|")[0], text[1:-1])
            # Only a single invocation of the requested program. Keep paths editable.
            if (line.split()[:1] == [word] and _valid(line, 240) and _valid(title, 240)
                    and not re.search(r"[;&|<>`$\\{}]|(?:^|\s)(?:-o|--output)(?:\s|=)", line)
                    and (word != "rfkill" or line in ("rfkill", "rfkill list"))
                    and (word != "hostname" or len(line.split()) == 1 or line.split()[1].startswith("-"))
                    and (word != "date" or not re.search(r"(?:^|\s)(?:-s|--set|\d{6})", line))):
                rows.append({"title": title, "line": line})
            title = ""
    return rows


@lru_cache(maxsize=64)
def _page(word):
    if word not in _supported():
        return []
    result = run(["tldr", "--raw", "--no-auto-update", "--language", "en", word],
                 env={"TEALDEER_CACHE_DIR": str(_CACHE), "TEALDEER_CONFIG_DIR": str(_CACHE),
                      "TEALDEER_CUSTOM_PAGES_DIR": str(_CACHE / "custom")}, timeout=3)
    if not result.ok:
        raise ControlError("Could not open the offline examples. Check tealdeer and the installed pages.", 4)
    return _examples(word, result.output)


async def state():
    try:
        app, word, pid = _context()
        rows, message = [], ""
        if word:
            try:
                rows = await asyncio.to_thread(_page, word)
            except ControlError as error:
                message = str(error)
        return {"app": app, "name": _NAMES[app], "word": word, "target": pid,
                "keys": _keys(app), "examples": rows, "message": message}
    except (ValueError, OSError, yaml.YAMLError) as error:
        raise ControlError("Check the installed shortcuts and command list.", 4) from error


def _mine():
    try:
        info = _MINE.lstat()
    except FileNotFoundError:
        return []
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077
            or info.st_size > 512 * 1024):
        raise ControlError("Keep mine.yaml private, under 512 KB and in your own account.", 1)
    rows = yaml.safe_load(_MINE.read_text(encoding="utf-8"))
    if (not isinstance(rows, list) or len(rows) > 200 or
            any(not isinstance(r, dict) or set(r) != {"id", "title", "line"} or
                not _valid(r["title"], 90) or not _valid(r["line"], 480) or
                not _valid(r["id"], 32) for r in rows) or len({r["id"] for r in rows}) != len(rows)):
        raise ValueError("Invalid personal line.")
    return rows


def _personal(action, args):
    rows = _mine()
    if action == "mine":
        return {"ok": True, "rows": rows}
    if action == "add":
        title, line = args.get("title"), args.get("line")
        if not _valid(title, 90) or not _valid(line, 480):
            raise ControlError("Give it a name and one line of printable text.")
        if len(rows) >= 200:
            raise ControlError("Remove a saved line before adding another.", 1)
        rows.insert(0, {"id": uuid4().hex, "title": title.strip(), "line": line.strip()})
    else:
        updated = [row for row in rows if row["id"] != args.get("id")]
        if len(updated) == len(rows):
            raise ControlError("That line has moved. Reopen My own.")
        rows = updated
    saved = yaml.safe_dump(rows, allow_unicode=True, sort_keys=False, width=600)
    if len(saved.encode()) > 512 * 1024:
        raise ControlError("Remove a saved line to make room.", 1)
    settings.write_private(_MINE, saved)
    return {"ok": True, "rows": rows, "message": "Saved" if action == "add" else "Removed"}


async def act(action, args):
    if action not in ("mine", "add", "remove", "manual", "put"):
        raise ControlError("Choose an action from the cheat-sheet.")
    try:
        await require_unlocked(_host.bus)
        if action in ("mine", "add", "remove"):
            async with _lock:
                return await asyncio.to_thread(_personal, action, args)
        app, word, pid = _context()
        if action == "manual":
            if not word or word != args.get("word"):
                raise ControlError("Type the name of a supported command in Terminal first.")
            result = await asyncio.to_thread(launch, ["konsole", "--new-tab", "-e", "man", "--", word])
            if not result.ok:
                raise ControlError(result.message, 4)
            return {"ok": True, "message": "Opened"}
        if "id" in args:
            async with _lock:
                rows = await asyncio.to_thread(_mine)
            row = next((r for r in rows if r["id"] == args["id"]), None)
        else:
            i = args.get("index")
            rows = await asyncio.to_thread(_page, word) if word and word == args.get("word") else []
            row = rows[i] if type(i) is int and 0 <= i < len(rows) else None
        if (not row or row["line"] != args.get("line") or args.get("target") != pid
                or (app, word, pid) != _context()):
            raise ControlError("The selection changed. Reopen the cheat-sheet and choose again.")
        from ..terminal import put
        if app == "konsole":
            await front.return_to(pid)
        # A non-terminal app gets its own new prompt, never a background tab.
        return await asyncio.to_thread(put, row["line"], pid or -1)
    except (ValueError, OSError, yaml.YAMLError) as error:
        raise ControlError("Check mine.yaml and the cheat-sheet files.", 1) from error


async def watch():
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
    directory = paths.runtime()
    loop = asyncio.get_running_loop()
    dirty = asyncio.Event()

    class Typing(FileSystemEventHandler):
        def on_any_event(self, event):
            if event.event_type in ("created", "moved", "modified", "deleted"):
                if (getattr(event, "dest_path", "") or event.src_path) == str(directory / "typing"):
                    loop.call_soon_threadsafe(dirty.set)

    observer = Observer()
    observer.schedule(Typing(), str(directory))
    await asyncio.to_thread(observer.start)
    try:
        while True:
            await dirty.wait()
            await asyncio.sleep(.08)
            dirty.clear()
            _host.Changed("cheats")
    finally:
        observer.stop()
        await asyncio.to_thread(observer.join)
