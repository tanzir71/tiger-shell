"""Offline learning path. Compare words in notes without interpreting them as commands."""
from datetime import date
from functools import lru_cache
import json
import re
from threading import Lock

import yaml

from . import evidence, offline, paths, settings
from .controls import ControlError

PATH = paths.REGISTRY / "paths/web-apps.yaml"
PROGRESS = paths.STATE / "learned.json"
SITE = "http://127.0.0.1:42001"
_lock = Lock()
_fields = {"id", "title", "tool", "goal", "where", "guided", "gaps", "check", "next_hint"}


def _words(line):
    return re.findall(r"\w+", line.casefold())


def _text(value):
    return isinstance(value, str) and value.isprintable() and bool(value.strip())


@lru_cache(maxsize=1)
def _read(stamp):
    path = yaml.safe_load(PATH.read_text(encoding="utf-8"))
    if (not isinstance(path, dict) or set(path) != {"id", "title", "line", "steps"}
            or path["id"] != "web-apps" or not _text(path["title"]) or not _text(path["line"])
            or not isinstance(path["steps"], list) or len(path["steps"]) != 8):
        raise ValueError("Invalid path.")
    seen = set()
    for step in path["steps"]:
        command = isinstance(step, dict) and "file" in step
        if (not isinstance(step, dict) or set(step) != (_fields | {"why", "sha256", "file"} if command else _fields)
                or not all(_text(step[k]) for k in set(step) - {"check", "why"})
                or not re.fullmatch("[a-z0-9-]+", step["id"]) or step["id"] in seen or step["where"] != SITE
                or not isinstance(step["check"], list) or bool(step["check"]) == command or "____" not in step["gaps"]
                or not all(_text(s) and s.casefold() in _words(step["guided"]) for s in step["check"])):
            raise ValueError("Invalid step.")
        seen.add(step["id"])
        if command:
            evidence.validate(step)
        pattern = re.escape(step["gaps"]).replace("____", r".+?")
        if not re.fullmatch(pattern, step["guided"]):
            raise ValueError("The gaps do not match the example.")
    return path


def course():
    try:
        return _read(PATH.stat().st_mtime_ns)
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise ControlError("Check the installed Web apps path.", 4) from error


def progress():
    try:
        if PROGRESS.is_symlink() or PROGRESS.stat().st_size > 256 * 1024:
            raise ValueError("Unexpected file.")
        data = json.loads(PROGRESS.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid progress.")
        for key, record in data.items():
            field = counter(key)
            if (not re.fullmatch(r"[a-z0-9-]+/[a-z0-9-]+", key) or not isinstance(record, dict)
                    or set(record) != {field, "last"} or type(record[field]) is not int
                    or record[field] < 0 or (field == "solved" and record[field] != 1)
                    or not isinstance(record["last"], str)):
                raise ValueError("Invalid step record.")
            date.fromisoformat(record["last"])
        return data
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, RecursionError) as error:
        raise ControlError("Check learned.json. Your saved progress has been left alone.", 1) from error


def _public(path, saved):
    steps = []
    for step in path["steps"]:
        key = path["id"] + "/" + step["id"]
        record = saved.get(key, {"times_alone": 0, "last": ""})
        steps.append({**{k: v for k, v in step.items() if k not in ("check", "why", "sha256")}, **record,
                      "known": record["times_alone"] >= 2})
    return {**path, "steps": steps}


def snapshot():
    with _lock:
        saved = progress()
        return {**_public(course(), saved), "offline": offline.public(saved)}


def counter(key):
    return "solved" if key.partition("/")[0] in offline.PATHS else "times_alone"


def investigate(action, args):
    with _lock:
        return offline.exercise(action, args, progress, _save)


def _save(saved):
    try:
        settings.write_private(PROGRESS, json.dumps(saved, indent=2, sort_keys=True) + "\n")
    except OSError as error:
        raise ControlError("Could not save your progress. Check the space on this desk.", 1) from error


def import_progress(counts, dates):
    """Replace only the steps named in a loadout, preserving other course data."""
    with _lock:
        saved = progress()
        for name, count in counts.items():
            if count:
                last = date.fromisoformat(dates[name]) if name in dates else date.today()
                saved[name] = {counter(name): count, "last": last.isoformat()}
            else:
                saved.pop(name, None)
        _save(saved)


def web_step(key):
    path = course()
    step = next((s for s in path["steps"] if s["id"] == key), None)
    if not step:
        raise ControlError("Choose a step in Web apps.")
    return step


def checked_command(key, line, restore=False):
    step = web_step(key)
    if not step.get("file"):
        raise ControlError("Write this observation in your notes.")
    message = evidence.feedback(step, line)
    if message:
        raise ControlError(message)
    path = evidence.copy_for(step, restore)
    return evidence.command(step, path) if path else None


def check(key, mode, line):
    step = web_step(key)
    if mode not in ("gaps", "alone"):
        raise ControlError("Choose a step and an amount of help.")
    if not _text(line) or len(line) > 600:
        raise ControlError("Write one line of up to 600 characters.")
    if step.get("file"):
        message = evidence.feedback(step, line)
        if message:
            return {"ok": True, "correct": False, "message": message}
    else:
        words = _words(line)
        missing = next((w for w in step["check"] if w.casefold() not in words), None)
        if missing:
            return {"ok": True, "correct": False, "message": f"Include “{missing}” in your line."}
        if "____" in line or (mode == "gaps" and words != _words(step["guided"])):
            return {"ok": True, "correct": False, "message": "Fill each gap using the words from the example."}
    if mode == "gaps":
        return {"ok": True, "correct": True, "message": "All the gaps are filled. Try it on your own."}
    with _lock:
        saved = progress()
        path = course()
        name = path["id"] + "/" + key
        count = saved.get(name, {}).get("times_alone", 0) + 1
        saved[name] = {"times_alone": count, "last": date.today().isoformat()}
        _save(saved)
        return {"ok": True, "correct": True, "path": _public(path, saved),
                "message": "Known. You completed this step twice." if count >= 2
                else "Correct. Try once more on your own."}
