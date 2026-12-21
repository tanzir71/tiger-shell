"""Six findings per offline case. Never run a learner's input."""
from datetime import date
from functools import lru_cache
import re

import yaml

from . import evidence, paths
from .controls import ControlError

PATHS = ("passwords", "traffic", "files")
FIELDS = {"id", "title", "goal", "tool", "file", "sha256", "guided", "gaps", "help",
          "question", "answer", "hint", "result", "reason"}
PRIVATE = {"sha256", "guided", "answer", "hint", "result"}


@lru_cache(maxsize=6)
def _read(file, stamp):
    case = yaml.safe_load(file.read_text(encoding="utf-8"))
    if (not isinstance(case, dict) or set(case) != {"id", "title", "summary", "outcome", "steps"}
            or case["id"] != file.stem or not isinstance(case["steps"], list) or len(case["steps"]) != 6
            or not all(isinstance(case[k], str) and case[k].strip() for k in ("title", "summary", "outcome"))):
        raise ValueError("Invalid offline path.")
    seen = set()
    for step in case["steps"]:
        if (not isinstance(step, dict) or set(step) != FIELDS or not all(
                isinstance(s, str) and s.strip() and s.isprintable() for s in step.values())
                or not re.fullmatch("[a-z0-9-]+", step["id"]) or step["id"] in seen
                or step["gaps"].count("____") != 1
                or not re.fullmatch(re.escape(step["gaps"]).replace("____", ".+"), step["guided"])):
            raise ValueError("Invalid offline step.")
        evidence.validate(step)
        seen.add(step["id"])
    return case


def courses():
    try:
        for name in PATHS:
            file = paths.REGISTRY / "paths" / (name + ".yaml")
            yield _read(file, file.stat().st_mtime_ns)
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise ControlError(f"Check the installed {name} path.", 4) from error


def public(saved):
    return [{**case, "steps": [
        {**{k: v for k, v in step.items() if k not in PRIVATE},
         "done": case["id"] + "/" + step["id"] in saved}
        for step in case["steps"]]} for case in courses()]


def exercise(action, args, progress, save):
    step = next((s for case in courses() if case["id"] == args.get("path")
                 for s in case["steps"] if s["id"] == args.get("id")), None)
    if not step or action not in ("sample", "put", "answer", "restore"):
        raise ControlError("Choose a step in an offline path.")
    path = evidence.copy_for(step, action == "restore")
    changed = {"ok": False, "changed": True, "message": "The file is missing or has changed."}
    if path is None:
        return changed
    if action in ("sample", "restore"):
        data = evidence.contents(path, step)
        if data is None:
            return changed
        return {"ok": True, "location": str(path), "preview": data.decode("utf-8", "replace")}
    if action == "put":
        gap = args.get("gap")
        if not isinstance(gap, str) or not gap.isprintable() or len(gap) > 100:
            raise ControlError("Fill the gap with a single short value.")
        hint = evidence.feedback(step, step["gaps"].replace("____", gap.strip()))
        if hint:
            return {"ok": False, "message": hint}
        return {"command": evidence.command(step, path)}
    value = args.get("answer")
    if not isinstance(value, str) or not value.isprintable() or not value.strip() or len(value) > 120:
        raise ControlError("Write your finding in up to 120 characters.")
    if value.strip().casefold() != step["answer"].casefold():
        return {"ok": True, "correct": False, "message": step["hint"]}
    saved = progress()
    saved[args["path"] + "/" + step["id"]] = {"solved": 1, "last": date.today().isoformat()}
    save(saved)
    return {"ok": True, "correct": True, "message": step["result"]}
