"""Local Toolbox progress. Never keep a command, target or file name."""
from datetime import date
import json
import shlex
from threading import RLock

from . import paths, settings
from .controls import ControlError

_lock = RLock()


def valid(record):
    if not isinstance(record, dict) or set(record) != {"asked", "used", "last"}:
        return False
    try:
        for key in ("asked", "last"):
            if record[key] != "" and date.fromisoformat(record[key]).isoformat() != record[key]:
                return False
    except (TypeError, ValueError):
        return False
    count = record["used"]
    return type(count) is int and 0 <= count <= 1_000_000 and bool(record["last"]) == bool(count)


def progress():
    with _lock:
        try:
            data = json.loads((paths.STATE / "tools.json").read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not all(valid(v) for v in data.values()):
                raise ValueError
            return data
        except FileNotFoundError:
            return {}
        except (ValueError, OSError, RecursionError) as error:
            raise ControlError("Check tools.json in your data folder. Progress was left alone.", 1) from error


def restore(records, *, replace=False):
    with _lock:
        data = {} if replace else progress()
        for name, record in records.items():
            if not valid(record):
                raise ControlError("Check the saved dates and use count for this tool.")
            if record["used"] or record["asked"]:
                data[name] = record
            else:
                data.pop(name, None)
        try:
            settings.write_private(paths.STATE / "tools.json", json.dumps(data, indent=2, sort_keys=True) + "\n")
        except OSError as error:
            raise ControlError("Could not save your tool progress. Check the space on this desk.", 1) from error


def empty():
    return {"asked": "", "used": 0, "last": ""}


def known(record):
    return bool(record.get("asked")) and record.get("used", 0) >= 2


def record(name, *, answer=False):
    with _lock:
        current = progress().get(name, empty())
        before = known(current)
        today = date.today().isoformat()
        if answer:
            current["asked"] = today
        else:
            current["used"] = min(1_000_000, current["used"] + 1)
            current["last"] = today
        restore({name: current})
        return {"id": name, "record": current, "new": not before and known(current)}


def delivered(line):
    """Recognize only reviewed lines. A file slot accepts one quoted absolute path."""
    from .areas.tools import catalogue
    try:
        words = shlex.split(line)
    except ValueError:
        return None
    if not words:
        return None
    rows, _ = catalogue()
    for name, tool in rows.items():
        if not tool["first"]:
            continue
        pattern = shlex.split(tool["first"])
        if len(words) == len(pattern) and all(
                actual.startswith("/") if expected in {"FILE", "FOLDER"} else
                actual == expected or (expected == "--example" and bool(tool.get("review")) and actual.startswith("/"))
                for actual, expected in zip(words, pattern)):
            return record(name)
    return None


def learning(rows, jobs, saved):
    """Offer one next step per job before returning to a job for a second suggestion."""
    learned = [key for key, value in saved.items() if key in rows and known(value)]
    picked = []
    groups = []
    for job in jobs:
        members = [r for r in rows.values() if job["id"] in r["jobs"]]
        done = [r for r in members if r["id"] in learned]
        started = [r for r in members if r["id"] in saved]
        current = max((r["level"] for r in done), default=0)
        target = min(3, current + 1)
        available = [r for r in members if r["id"] not in learned and r["first"] and r["instead"] and r["level"]]
        available.sort(key=lambda r: (
            r["id"] not in saved, r["start"] != job["id"] if not started else False,
            abs(r["level"] - target), r["level"], r["name"].casefold()))
        groups.append(({**job, "known": len(done), "started": bool(started)}, available))
    ordered = sorted(groups, key=lambda pair: (not pair[0]["started"],
                     not any(r["start"] == pair[0]["id"] for r in pair[1])))
    while len(picked) < 6:
        previous = len(picked)
        for _, group in ordered:
            tool = next((t for t in group if t["id"] not in picked), None)
            if tool:
                picked.append(tool["id"])
                if len(picked) == 6:
                    break
        if len(picked) == previous:
            break
    return {"known": learned, "featured": picked, "jobs": [group for group, _ in groups],
            "progress": {k: v for k, v in saved.items() if k in rows}}
