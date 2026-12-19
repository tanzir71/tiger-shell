"""Read one card per file and prepare an editable, single-line preview."""
from functools import lru_cache
from pathlib import Path
import re
import shlex

import yaml

from . import paths
from .controls import ControlError

GROUPS = ("On my network", "Files and evidence", "This computer", "Websites", "Practice")
_FIELDS = {"id", "title", "group", "asks", "needs", "command", "parts",
           "touches", "changes", "time", "admin", "mine_only", "next"}
_SLOT = re.compile(r"\{([a-z]+)\}")


def _text(value):
    return isinstance(value, str) and value.isprintable() and bool(value.strip())


@lru_cache(maxsize=1)
def _load(files):
    result = {}
    for path, _ in files:
        card = yaml.safe_load(path.read_text(encoding="utf-8"))
        if (not isinstance(card, dict) or set(card) != _FIELDS or path.stem != card["id"]
                or not all(_text(card[k]) for k in ("title", "asks", "command", "touches", "changes", "time"))
                or card["group"] not in GROUPS or type(card["admin"]) is not bool
                or type(card["mine_only"]) is not bool or not isinstance(card["needs"], dict)
                or not all(_text(value) for value in card["needs"].values())
                or not isinstance(card["next"], list) or not isinstance(card["parts"], list)
                or not card["parts"] or not all(isinstance(pair, list) and len(pair) == 2 and
                                                all(map(_text, pair)) for pair in card["parts"])):
            raise ValueError(path.stem)
        fields = set(card["needs"])
        if (fields != set(_SLOT.findall(card["command"])) or len(fields) > 1
                or not fields <= {"file", "folder", "card", "interface"}
                or ("interface" in fields and not card["mine_only"])):
            raise ValueError(path.stem)
        result[card["id"]] = card
    if not all(item in result for row in result.values() for item in row["next"]):
        raise ValueError("Unknown next card.")
    return result


def cards():
    try:
        return _load(tuple((p, p.stat().st_mtime_ns) for p in sorted((paths.REGISTRY / "recipes").glob("*.yaml"))))
    except (ValueError, OSError, KeyError, TypeError, yaml.YAMLError) as error:
        raise ControlError("Check the installed recipe cards and their links.", 4) from error


def prepare(card, value, interface):
    field = next(iter(card["needs"]), "")
    if field == "interface":
        value = interface
    if field:
        if not _text(value) or len(value) > 4096:
            raise ControlError("Supply one value without line breaks or control characters.")
        if field in ("card", "interface"):
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}", value):
                raise ControlError("Check the interface name in Control centre.")
        elif not Path(value).is_absolute() or value.startswith("//"):
            raise ControlError("Use a full local path, starting with /.")
    # A path is a single shell word even if it contains spaces, quotes or punctuation.
    return _SLOT.sub(lambda match: shlex.quote(value), card["command"])
