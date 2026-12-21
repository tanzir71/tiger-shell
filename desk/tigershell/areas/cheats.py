"""App shortcuts and offline command examples. Never read a command's arguments."""
import asyncio
from difflib import get_close_matches
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid4, uuid5

from dbus_fast import DBusError
import yaml

from .. import paths, settings, shortcuts
from ..controls import ControlError
from ..portal import Keyboard, chords, require_unlocked
from ..run import launch, run
from . import front

_NAMES = {"dolphin": "Files", "konsole": "Terminal", "firefox": "Browser", "wireshark": "Wireshark",
          "burpsuite": "Burp Suite", "slate": "Slate", "ingle": "Ingle", "kate": "Kate", "desk": "Desk",
          "code": "VS Code", "keepassxc": "KeePassXC", "okular": "Okular", "gwenview": "Gwenview",
          "gimp": "GIMP", "ghidra": "Ghidra", "chromium": "Chromium", "spectacle": "Spectacle"}
_SIDEBAR = {"konsole", "dolphin", "firefox", "wireshark", "burpsuite", "slate", "ingle"}
_ALIASES = {"firefox-esr": "firefox", "burp-startburp": "burpsuite", "burp": "burpsuite",
            "slate-desktop": "slate", "com.slate.workspace": "slate", "code-oss": "code",
            "visual-studio-code": "code", "com.visualstudio.code": "code", "code-url-handler": "code",
            "ghidra-ghidra": "ghidra", "kali-ghidra": "ghidra", "kali-burpsuite": "burpsuite",
            "ghidra-ghidrarun": "ghidra", "gimp-3.0": "gimp", "gimp-2.10": "gimp",
            "chromium-browser": "chromium"}
_MINE = paths.STATE / "mine.yaml"
_CACHE = paths.SHARE / "tldr"
_REVIEW_MANUAL = paths.REGISTRY / "desk-review.1"
# Some packaged pages are aliases or contain only pipelines. Keep the
# replacement a single, editable invocation and attribute it to the desk.
_SIMPLE = {
    "blkid": ("blkid --help", "Show the available device information options."),
    "column": ("column -t FILE", "Align the columns in a local text file."),
    "groff": ("groff --version", "Check the document formatter version."),
    "identify": ("identify FILE", "Read an image’s format and dimensions."),
    "ncal": ("ncal", "Show this month’s calendar."),
    "python3": ("python3 --version", "Check the installed Python version."),
    "ripgrep": ("rg --version", "Check the version of ripgrep, whose command is rg."),
    "tr": ("tr --help", "Read about character translation and deletion."),
    "uniq": ("uniq FILE", "Show adjacent duplicate lines just once."),
    "unxz": ("unxz --list FILE.xz", "Show archive sizes without extracting the file."),
    "xzcat": ("xzcat --version", "Check the XZ utility version."),
}
_PASSWORD = re.compile(r"(?:^|\s)--password(?:=|\s+)\S", re.I)
_host = None
_lock = asyncio.Lock()
_keyboard = None


def bind(host):
    global _host, _keyboard
    _host = host
    _keyboard = Keyboard(host.bus)


@lru_cache(maxsize=len(_NAMES))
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
    pages = _CACHE / "tldr-pages/pages.en"
    return frozenset(p.stem for system in ("linux", "common")
                     for p in (pages / system).glob("*.md")
                     if re.fullmatch(r"[a-z0-9][a-z0-9._+-]{0,63}", p.stem) and p.is_file() and not p.is_symlink())


@lru_cache(maxsize=1)
def _tool_lines():
    from .tools import catalogue
    tools, _ = catalogue()
    entries = {key: row for key, row in tools.items() if row["first"]}
    for row in list(entries.values()):
        if not row["review"]:
            entries.setdefault(row["first"].removeprefix("sudo ").split()[0], row)
    return entries


def _review(word):
    return bool(word and _tool_lines().get(word, {}).get("review"))


def _manual(word):
    return _REVIEW_MANUAL.is_file() if _review(word) else word in _manuals()


@lru_cache(maxsize=1)
def _manuals():
    # Index filenames once. Never pass an unknown word to a process or a path lookup.
    return frozenset(p.name.rsplit("." + section, 1)[0]
                     for base in ("/usr/share/man", "/usr/local/share/man")
                     for section in ("1", "8")
                     for p in (Path(base) / ("man" + section)).glob("*." + section + "*"))


def _typed():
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
    return value if re.fullmatch(r"[a-z0-9][a-z0-9._+-]*", value) else ""


def _match(value):
    if not value or value == "git" or value in _supported() or value in _tool_lines() or value in _manuals():
        return value, False, ""
    choices = _supported() | _tool_lines().keys() | {"git"}
    guesses = get_close_matches(value, sorted(choices), n=1, cutoff=.65) if len(value) >= 2 else []
    return "", True, guesses[0] if guesses else ""


def _app_id(key):
    name = _ALIASES.get(key, key.split(".")[-1])
    name = _ALIASES.get(name, name)
    return name if name in _NAMES else key


def _selection():
    window = front.behind_panel()
    key = _app_id(window.get("resourceClass", "").casefold().removesuffix(".desktop"))
    app = key if key in _NAMES or key and key != "line" and key in shortcuts.preferences() else "desk"
    word, unknown, guess = _match(_typed() if app == "konsole" and not _private(window) else "")
    return app, word, window.get("pid", 0), unknown, guess


def _context():
    return _selection()[:3]


def _valid(value, length):
    return isinstance(value, str) and 0 < len(value) <= length and value.isprintable() and value.strip() != ""


def _private(window):
    name = window.get("resourceClass", "").casefold()
    title = window.get("title", "").casefold()
    return (any(part in name for part in ("polkit", "kwallet", "ksshaskpass", "pinentry", "kscreenlocker"))
            or ("keepassxc" in name and (window.get("modal") or title.strip() in ("", "keepassxc")
                or any(t in title for t in ("unlock", "locked", "password", "open database", "credentials")))))


def _rows(app, data):
    custom = data.get(app, {})
    if not isinstance(custom, dict):
        raise ControlError("Check the app in Shortcut settings.")
    source = custom.get("keys", _keys(app) if app in _NAMES else [])
    if not isinstance(source, list) or len(source) > 100:
        raise ControlError("Check the list in Shortcut settings.")
    rows = []
    for row in source:
        field = _validate(row)
        identity = uuid5(NAMESPACE_URL, json.dumps([app, field, row[field], row["title"]])).hex
        rows.append({**row, "id": identity, "app": app})
    return rows


def _validate(row):
    if not isinstance(row, dict) or not _valid(row.get("title"), 120):
        raise ControlError("Give the shortcut a short name.")
    fields = set(row) & {"keys", "text", "open"}
    if len(fields) != 1 or set(row) - fields - {"title", "more"} or type(row.get("more", False)) is not bool:
        raise ControlError("Choose one thing for the shortcut to do.")
    field = fields.pop()
    if not _valid(row[field], 120 if field == "keys" else 2048):
        raise ControlError("Check the shortcut value.")
    if field == "keys":
        chords(row[field])
    elif field == "open":
        url = urlsplit(row[field])
        if not (url.scheme in ("https", "http") and url.hostname or Path(row[field]).is_absolute()):
            raise ControlError("Choose a file or enter a full web address.")
    return field


def _names(data):
    return {**_NAMES, **{app: value.get("name", app) for app, value in data.items()
                         if app != "line" and app not in _NAMES and isinstance(value, dict)}}


def _lists(data):
    names = _names(data)
    return [{"app": key, "name": names[key], "enabled": data.get(key, {}).get("enabled", True),
             "pinned": key in _SIDEBAR or key in data, "keys": _rows(key, data)} for key in names]


def _apps(recent):
    from ..find import _desktop_files
    choices = {}
    for w in recent:
        if not w.get("panel") and not w.get("desktop") and not _private(w):
            key = w["resourceClass"].casefold().removesuffix(".desktop")
            if key and key not in ("tiger shell", "io.github.tanzir71.tigershell.ui", "plasmashell"):
                choices[key] = key.split(".")[-1].capitalize()
    running = set(choices)
    for entry in sorted(_desktop_files(), key=lambda e: e.title.casefold()):
        key = entry.id[4:].casefold()
        if key.startswith("io.github.tanzir71.tigershell.") and _app_id(key) not in _NAMES:
            continue
        choices[key] = entry.title
    result = []
    seen = {"line"}
    for key, title in choices.items():
        app = _app_id(key)
        if app not in seen and re.fullmatch(r"[a-z0-9_][a-z0-9_.-]{0,126}", app):
            seen.add(app)
            result.append(dict(app=app, name=_NAMES.get(app, title), running=key in running,
                               count=len(_keys(app)) if app in _NAMES else 0))
    return result


def _check(target):
    window = front.state()
    if _private(window):
        raise ControlError("Not while a password is being typed.", 3)
    if not target or window.get("window") != target or window.get("panel"):
        raise ControlError("That window is no longer in front. Nothing was pressed.", 1)


async def _press(args):
    target = args.get("target")

    async def check():
        await require_unlocked(_host.bus)
        _check(target)

    async with _lock:
        await check()
        data = shortcuts.preferences()
        if data.get("line", {}).get("press") is not True:
            raise ControlError("Allow Shortcut to press keys first.", 3)
        app, _, _ = _context()
        if data.get(app, {}).get("enabled") is False:
            raise ControlError("Shortcut is off for this app.")
        row = next((r for key in {app, "desk"} for r in _rows(key, data)
                    if r["id"] == args.get("id")), None)
        if not row:
            raise ControlError("Choose a shortcut in the current list.")
        if data.get(row["app"], {}).get("enabled") is False:
            raise ControlError("Shortcut is off for this list.")
        if "text" in row:
            await _host.typing.send(row["text"], app == "konsole", expected=target)
        elif "open" in row:
            value = row["open"]
            if Path(value).is_absolute():
                file = Path(value)
                if not file.is_file() or file.suffix.casefold() == ".desktop" or os.access(file, os.X_OK):
                    raise ControlError("Choose a document that still exists.")
                value = file.as_uri()
            await check()
            result = await asyncio.to_thread(launch, ["xdg-open", value])
            if not result.ok:
                raise ControlError(result.message, result.code)
        else:
            async with _host.typing.lock:
                await check()
                keyboard = _host.typing.keyboard if _host.typing.keyboard.session else _keyboard
                await keyboard.start(keyboard_only=True)
                await check()
                await keyboard.press(row["keys"], check)
        # Some combinations (such as New window) intentionally change focus.
        return {"ok": True, "message": "Pressed", "title": row["title"], "keys": row.get("keys", ""),
                "changed": front.state().get("window") != target}


def _preference(action, args):
    data = shortcuts.preferences()
    if action == "allow":
        _check(args.get("target"))
        data.setdefault("line", {})["press"] = True
    elif action == "place":
        if args.get("value") not in ("left", "middle", "right"):
            raise ControlError("Choose where the line goes.")
        data.setdefault("line", {})["place"] = args["value"]
    elif action == "line":
        key, value = args.get("key"), args.get("value")
        allowed = {"place": ("left", "middle", "right"), "opens": ("point", "key"),
                   "wait": ("short", "normal", "long"), "show": (True, False), "press": (True, False)}
        if not isinstance(key, str) or key not in allowed or value not in allowed[key] or type(value) != type(allowed[key][0]):
            raise ControlError("Choose a line setting.")
        data.setdefault("line", {})[key] = value
    else:
        app = args.get("app")
        if not isinstance(app, str) or app == "line" or not re.fullmatch(r"[a-z0-9_][a-z0-9_.-]{0,126}", app):
            raise ControlError("Choose an app from Shortcut.")
        rows = _rows(app, data)
        chosen = next((r for r in rows if r["id"] == args.get("id")), None)
        if action == "restore":
            data.pop(app, None)
        elif action == "enable" and type(args.get("value")) is bool:
            data.setdefault(app, {})["enabled"] = args["value"]
        else:
            if not chosen and (action != "saveKey" or args.get("id")):
                raise ControlError("That shortcut has changed. Choose again.")
            if action == "saveKey":
                row = args.get("row")
                _validate(row)
                index = rows.index(chosen) if chosen else 0
                if chosen:
                    rows.remove(chosen)
                rows.insert(index, row)
                if app not in _NAMES:
                    if not _valid(args.get("name"), 90):
                        raise ControlError("Choose an app to add.")
                    data.setdefault(app, {})["name"] = args["name"]
            else:
                rows.remove(chosen)
                if action == "move":
                    rows.insert(0 if chosen.get("more") else len(rows), {**chosen, "more": not chosen.get("more")})
                elif action == "order":
                    index = args.get("index")
                    if type(index) is not int or not 0 <= index <= len(rows):
                        raise ControlError("Choose a position in this list.")
                    rows.insert(index, {**chosen, "more": False})
                elif action != "deleteKey":
                    raise ControlError("Choose a shortcut to change.")
            data.setdefault(app, {})["keys"] = [{k: v for k, v in row.items() if k not in ("app", "id")} for row in rows]
            keys = _rows(app, data)
            if len({k["id"] for k in keys}) != len(keys):
                raise ControlError("This shortcut is already in the list.")
    if len(json.dumps(data, ensure_ascii=False, indent=2).encode()) >= 1024 * 1024:
        raise ControlError("Remove a shortcut before adding another.")
    settings.write_private(shortcuts.PREFERENCES, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return {"ok": True, "message": "Saved"}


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
                    and not re.search(r"[;&|<>`$\\{}]", line)
                    and (word != "rfkill" or line in ("rfkill", "rfkill list"))
                    and (word != "hostname" or len(line.split()) == 1 or line.split()[1].startswith("-"))
                    and (word != "date" or not re.search(r"(?:^|\s)(?:-s|--set|\d{6})", line))):
                rows.append({"title": title, "line": line})
            title = ""
    return rows


def _fallback(word):
    tool = _tool_lines().get(word)
    if tool:
        title = "Local review · " + tool["parts"][2][1] if tool["review"] else tool["does"]
        return [{"line": tool["first"], "title": title, "parts": tool["parts"]}]
    if word == "git":
        return [{"line": "git status", "title": "Show changes in the current repository."},
                {"line": "git diff", "title": "Read unstaged changes."}]
    if word in _SIMPLE:
        line, title = _SIMPLE[word]
        return [{"line": line, "title": title, "local": True}]
    return []


@lru_cache(maxsize=64)
def _page(word):
    if _review(word) or word not in _supported():
        return _fallback(word)
    result = run(["tldr", "--raw", "--no-auto-update", "--language", "en", word],
                 env={"TEALDEER_CACHE_DIR": str(_CACHE), "TEALDEER_CONFIG_DIR": str(_CACHE),
                      "TEALDEER_CUSTOM_PAGES_DIR": str(_CACHE / "custom")}, timeout=3)
    if not result.ok and not _fallback(word):
        raise ControlError("Could not open the offline examples. Check tealdeer and the installed pages.", 4)
    return (_examples(word, result.output) if result.ok else []) or _fallback(word)


async def state():
    try:
        app, word, pid, missing, guess = await asyncio.to_thread(_selection)
        window = front.state()
        if window.get("panel"):
            window = front.behind_panel()
        data = shortcuts.preferences()
        raw = window.get("resourceClass", "").split(".")[-1][:40]
        unknown = app == "desk" and raw.casefold() not in ("", "plasmashell", "desktop", "ui", "tiger shell")
        rows, message = [], ""
        if word:
            try:
                rows = await asyncio.to_thread(_page, word)
            except ControlError as error:
                message = str(error)
        return {"app": app, "name": _names(data).get(app, app), "word": word, "target": pid,
                "unknownCommand": missing, "suggestion": guess,
                "known": bool(word), "review": _review(word or guess), "manual": _manual(word or guess),
                "enabled": data.get(app, {}).get("enabled", True),
                "className": window.get("resourceClass", "").casefold().removesuffix(".desktop"),
                "keys": _rows(app, data), "examples": rows, "message": message,
                "deskKeys": _rows("desk", data), "line": data.get("line", {}),
                "window": window.get("window", ""), "private": _private(window),
                "unknown": raw[:1].upper() + raw[1:] if unknown else "",
                "fullScreen": bool(window.get("fullScreen"))}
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
                not _valid(r["title"], 90) or not _valid(r["line"], 600) or
                not _valid(r["id"], 32) for r in rows) or len({r["id"] for r in rows}) != len(rows)):
        raise ValueError("Invalid personal line.")
    return rows


def _public_lines(rows):
    return [dict(row, line="", password=True) if _PASSWORD.search(row["line"]) else row for row in rows]


def _personal(action, args):
    rows = _mine()
    if action == "mine":
        return {"ok": True, "rows": _public_lines(rows)}
    if action == "add":
        title, line = args.get("title"), args.get("line")
        if not _valid(title, 90) or not _valid(line, 600):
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
    return {"ok": True, "rows": _public_lines(rows), "message": "Saved" if action == "add" else "Removed"}


async def act(action, args):
    edits = ("allow", "place", "move", "deleteKey", "saveKey", "order", "enable", "restore", "line", "mouse")
    if action not in (*edits, "mine", "add", "remove", "manual", "put", "press", "show", "lists", "apps"):
        raise ControlError("Choose an action from Shortcut.")
    try:
        if action == "press":
            return await _press(args)
        await require_unlocked(_host.bus)
        if action == "lists":
            data = shortcuts.preferences()
            return {"ok": True, "lists": _lists(data), "line": data.get("line", {})}
        if action == "apps":
            return {"ok": True, "apps": await asyncio.to_thread(_apps, front.state()["recent"])}
        if action in edits:
            async with _lock:
                if action == "mouse":
                    return await shortcuts.mouse(_host.bus, args.get("key"), args.get("value"))
                return _preference(action, args)
        if action == "show":
            key = args.get("target")
            if not key or not any(w.get("window") == key and not _private(w) for w in front.state()["recent"]):
                raise ControlError("Choose the app in the dock.")
            await front.focus(_host.bus, key)
            return {"ok": True, "message": "Shown"}
        if action in ("mine", "add", "remove"):
            async with _lock:
                rows = await asyncio.to_thread(_personal, action, args)
            if action != "mine" and "find" in _host.areas.modules:
                _host.areas.modules["find"].invalidate()
            return rows
        app, word, pid, missing, guess = await asyncio.to_thread(_selection)
        if action == "manual":
            name = word or guess
            if not name or name != args.get("word") or not _manual(name):
                raise ControlError("Type a command with a local manual in Terminal first.")
            if _review(name):
                page = ["-l", str(_REVIEW_MANUAL)]
            else:
                check = await asyncio.to_thread(run, ["man", "-w", "--", name], timeout=3)
                if not check.ok or not check.output.strip():
                    raise ControlError("There is no local manual for that command.")
                page = ["--", name]
            if (app, word, pid, missing, guess) != _selection():
                raise ControlError("The command changed. Reopen Shortcut.")
            result = await asyncio.to_thread(launch, ["konsole", "--new-tab", "-e", "man", *page])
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
        if (not row or _public_lines([row])[0]["line"] != args.get("line") or args.get("target") != pid
                or (app, word, pid) != _context()):
            raise ControlError("The selection changed. Reopen Shortcut and choose again.")
        from ..terminal import put
        if app == "konsole":
            await front.return_to(pid)
        # A non-terminal app gets its own new prompt, never a background tab.
        return await asyncio.to_thread(put, row["line"], pid or -1, complete=word if "id" not in args else "")
    except (DBusError, TimeoutError) as error:
        raise ControlError("Check keyboard access in Plasma and try again.", 4) from error
    except (ValueError, OSError, yaml.YAMLError) as error:
        raise ControlError("Check mine.yaml and the Shortcut files.", 1) from error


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
        if _keyboard:
            await _keyboard.close()
