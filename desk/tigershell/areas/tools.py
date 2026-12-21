"""Read the same catalogue as the website. Only reviewed examples reach the terminal."""
import asyncio
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re

from .. import paths, recipes, tool_progress
from ..controls import ControlError
from ..run import launch, run
from . import stick

_CATALOGUE = paths.DATA / "tools.json"
_EXAMPLES = paths.DATA / "tool-examples.json"
_STATUS = Path("/var/lib/dpkg/status")
_WINDOWS = {"wireshark": "wireshark", "sqlitebrowser": "sqlitebrowser", "inspectrum": "inspectrum"}
_host = None
_WORDS = {
    "sudo": "Ask for administrator approval.",
    "-l": "List the contents without unpacking anything.",
    "-r": "Include the folders inside this one.",
    "-i": "Read the disk copy named next.",
    "-o": "Write the recovered files into the next folder.",
    "found": "A new folder in the current directory. Choose an unused name.",
    "audit": "Review the settings and report possible improvements.",
    "system": "Look at this computer.",
    "dev": "List the wireless interfaces.",
    "list": "Show the switches without changing them.",
    "gui": "Open the graphical window.",
    "-v": "Show the installed version.",
    "--version": "Show the installed version.",
    "{file}": "Replace FILE with the path of a file you own.",
    "{folder}": "Replace FOLDER with the folder to check.",
    "{network}": "A sample network range. The number after / sets its size.",
}


def bind(host):
    global _host
    _host = host


def _example(tool, examples, fill):
    example = examples.get(tool["id"])
    if not example or not tool["first"] or tool["first"] != example[0]:
        return "", [], ""
    template, purpose, limit, *extra = example
    words = extra[0] if extra else {}
    if len(extra) > 1 or not isinstance(words, dict) or not all(
            token in template.split() and isinstance(value, str) and value.strip()
            for token, value in words.items()):
        raise ValueError("Check the explanations for " + tool["id"])
    parts = []
    program = 1 if template.startswith("sudo ") else 0
    for index, token in enumerate(template.split()):
        display = re.sub(r"\{(\w+)\}", lambda match: fill[match[1]], token)
        if index == program:
            explanation = purpose
        elif token in words:
            explanation = words[token]
        else:
            explanation = _WORDS[token]
        parts.append([display, explanation])
    return " ".join(part[0] for part in parts), parts, limit


@lru_cache(maxsize=1)
def _read(catalogue_stamp, example_stamp):
    data = json.loads(_CATALOGUE.read_text(encoding="utf-8"))
    examples = json.loads(_EXAMPLES.read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in data["tools"]}
    jobs = [{**job, "count": sum(job["id"] in row["jobs"] for row in by_id.values())}
            for job in data["jobs"]]
    rows = {}
    for key, tool in by_id.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", key):
            raise ValueError("Invalid package name.")
        line, parts, limit = _example(tool, examples, data["fill"])
        review = tool.get("review", {})
        if review and line != f"desk review {review['topic']} --example":
            line, parts, limit, review = "", [], "", {}
        choices = [{**option, "name": by_id[option["id"]]["name"]} for option in tool["instead"]]
        rows[key] = {
            "id": key, "name": tool["name"], "does": tool["does"], "level": tool["level"],
            "difficulty": data["levels"][str(tool["level"])] or "Supports other tools",
            "start": tool["start"], "jobs": tool["jobs"], "first": line, "parts": parts, "review": review,
            "instead": choices, "limit": limit, "home": tool.get("home", ""),
            "window": key in _WINDOWS and line == _WINDOWS[key],
            "parent": "binwalk" if key == "binwalk3" else "",
        }
    return rows, jobs, data["stopWords"], data["asks"]


def catalogue_data():
    try:
        return _read(_CATALOGUE.stat().st_mtime_ns, _EXAMPLES.stat().st_mtime_ns)
    except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
        raise ControlError("Check the installed Toolbox catalogue and examples.", 4) from error


def catalogue():
    return catalogue_data()[:2]


@lru_cache(maxsize=1)
def _installed(stamp):
    result = run(["dpkg-query", "-W", "-f=${Package}\\t${db:Status-Status}\\n"])
    if not result.ok:
        return None
    return {line.split("\t")[0] for line in result.output.splitlines() if line.endswith("\tinstalled")}


def _packages():
    try:
        return _installed(_STATUS.stat().st_mtime_ns)
    except OSError:
        return None


def _availability(row, packages):
    present = None if packages is None else row["id"] in packages
    # An example is reviewed per package. Catalogue-only entries remain informational.
    install = "sudo apt install " + row["id"] if present is False and row["first"] and not row.get("review") else ""
    return {**row, "installed": present, "install": install}


def _snapshot():
    rows, jobs, stop, asks = catalogue_data()
    packages = _packages()
    try:
        cards = recipes.cards()
    except ControlError:
        cards = {}
    counts = Counter(card["command"].removeprefix("sudo ").split()[0] for card in cards.values())

    def count(row):
        if row["review"]:
            return 0
        program = row["first"].removeprefix("sudo ").partition(" ")[0] or row["id"]
        return counts[program] + (counts["photorec"] if row["id"] == "testdisk" else 0)

    manual = paths.DATA.parent / "manual/find-a-tool/index.html"
    # Read the existing connectivity assessment. Do not start an internet check.
    network = run(["nmcli", "-g", "CONNECTIVITY", "general"], timeout=2)
    offline = network.ok and network.output.strip().lower() in {"none", "limited", "portal"}
    try:
        temporary = stick.state()["mode"] == "Leave no trace"
    except ControlError:
        temporary = False
    try:
        saved = tool_progress.progress()
        warning = ""
    except ControlError as error:
        saved = {}
        warning = str(error)
    return {**tool_progress.learning(rows, jobs, saved), "progressWarning": warning,
            "stopWords": stop, "asks": asks, "recipeCount": len(cards),
            "offline": offline, "temporary": temporary,
            "manual": manual.as_uri() if manual.is_file() else "",
            "tools": [{**_availability(row, packages), "recipes": count(row)} for row in rows.values()]}


async def state():
    from . import setup
    data = await asyncio.to_thread(_snapshot)
    try:
        data["pinned"] = await setup.tool_pins() if setup._bus else []
    except (ControlError, TimeoutError, OSError):
        data["pinned"] = []
    return data


def show(name):
    if not isinstance(name, str) or not name.strip():
        raise ControlError("Give a tool name or a Kali package name.")
    rows, _ = catalogue()
    key = name.strip().casefold()
    row = rows.get(key) or next((r for r in rows.values() if r["name"].casefold() == key), None)
    if row is None:
        raise ControlError("No tool with that name. Try desk find followed by a few words.", 1)
    result = _availability(row, _packages())
    lines = [result["name"] + ": " + result["does"], result["difficulty"]]
    if result["review"]:
        lines.append("Local review in Tiger Shell. Runs without the package.")
    elif result["installed"] is False:
        lines.append("Missing from this system.")
        if result["install"]:
            lines.append(result["install"])
    if result["first"]:
        lines.append(result["first"])
        lines.extend(f"  {word}: {why}" for word, why in result["parts"])
        lines.append(result["limit"])
    lines.extend(f"{other['name']}: {other['why']}" for other in result["instead"])
    return {**result, "text": "\n".join(lines)}


async def act(action, args):
    if action in ("pin", "visit"):
        from . import setup
        name = args.get("name")
        rows, _ = catalogue()
        if not isinstance(name, str) or name not in rows:
            raise ControlError("Choose a tool from the catalogue.")
        if action == "visit":
            _host.ShowWindow("tool:" + name)
            return {"ok": True, "message": "Opened in Toolbox"}
        if not isinstance(args.get("keep"), bool):
            raise ControlError("Choose whether to keep this shortcut.")
        try:
            return {"ok": True, "pinned": await setup.tool_pins(rows[name], args["keep"])}
        except (TimeoutError, OSError, UnicodeError) as error:
            raise ControlError("Could not change the shortcut. Check the Plasma dock.") from error
    if action == "answer":
        name = args.get("name")
        rows, _ = await asyncio.to_thread(catalogue)
        if not isinstance(name, str) or name not in rows or not rows[name]["instead"]:
            raise ControlError("Choose a tool with a question.")
        return {"ok": True, "progress": await asyncio.to_thread(tool_progress.record, name, answer=True)}
    if action == "reset":
        if args != {"confirmed": True}:
            raise ControlError("Confirm before starting over.")
        await asyncio.to_thread(tool_progress.restore, {}, replace=True)
        return {"ok": True}
    if action == "open":
        name = args.get("name")
        if not isinstance(name, str) or name not in _WINDOWS:
            raise ControlError("Choose an application with its own window.")
        result = await asyncio.to_thread(launch, [_WINDOWS[name]])
        if not result.ok:
            raise ControlError(result.message, result.code)
        try:
            progress = await asyncio.to_thread(tool_progress.record, name)
        except ControlError as error:
            return {"ok": True, "warning": str(error)}
        return {"ok": True, "progress": progress}
    if action == "show":
        return await asyncio.to_thread(show, args.get("name"))
    raise ControlError("Give the name of a tool to look up.")


async def watch():
    # dpkg replaces the status file. Watch its directory so a rename cannot lose the watch.
    if not _STATUS.parent.is_dir():
        await asyncio.Future()
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer
    loop = asyncio.get_running_loop()
    changed = asyncio.Event()

    class Changes(FileSystemEventHandler):
        def on_any_event(self, event):
            if event.event_type in {"created", "moved", "modified", "deleted"} and str(_STATUS) in (
                    event.src_path, getattr(event, "dest_path", "")):
                loop.call_soon_threadsafe(changed.set)

    observer = Observer()
    observer.schedule(Changes(), str(_STATUS.parent))
    await asyncio.to_thread(observer.start)
    try:
        while True:
            await changed.wait()
            await asyncio.sleep(.25)
            changed.clear()
            _installed.cache_clear()
            _host.Changed("tools")
    finally:
        observer.stop()
        await asyncio.to_thread(observer.join)
