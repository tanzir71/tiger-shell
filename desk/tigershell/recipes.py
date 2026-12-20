"""Read one card per file and prepare an editable, single-line preview."""
from functools import lru_cache
from ipaddress import IPv4Address
from pathlib import Path
import re
import shlex

import yaml

from . import paths
from .controls import ControlError

GROUPS = ("On my network", "Files and evidence", "This computer", "Websites", "Practice")
_FIELDS = {"id", "title", "group", "asks", "needs", "command", "parts",
           "touches", "changes", "undo", "order", "time", "admin", "mine_only", "next"}
_SLOT = re.compile(r"\{([a-z]+)\}")


def _text(value):
    return isinstance(value, str) and value.isprintable() and bool(value.strip())


@lru_cache(maxsize=1)
def _load(files):
    result = {}
    for path, _ in files:
        card = yaml.safe_load(path.read_text(encoding="utf-8"))
        if (not isinstance(card, dict) or set(card) != _FIELDS or path.stem != card["id"]
                or not all(_text(card[k]) for k in ("title", "asks", "command", "touches", "changes", "undo", "time"))
                or type(card["order"]) is not int or card["order"] < 1
                or card["group"] not in GROUPS or type(card["admin"]) is not bool
                or type(card["mine_only"]) is not bool or not isinstance(card["needs"], dict)
                or not all(_text(value) for value in card["needs"].values())
                or not isinstance(card["next"], list) or not isinstance(card["parts"], list)
                or not card["parts"] or not all(isinstance(pair, list) and len(pair) == 2 and
                                                all(map(_text, pair)) for pair in card["parts"])):
            raise ValueError(path.stem)
        fields = set(card["needs"])
        if (fields != set(_SLOT.findall(card["command"]))
                or fields not in (set(), {"file"}, {"folder"}, {"card"}, {"interface"}, {"interface", "me"})
                or ("interface" in fields and not card["mine_only"])):
            raise ValueError(path.stem)
        result[card["id"]] = card
    if not all(item in result for row in result.values() for item in row["next"]):
        raise ValueError("Unknown next card.")
    positions = [(row["group"], row["order"]) for row in result.values()]
    if len(set(positions)) != len(positions):
        raise ValueError("Repeated position in a recipe group.")
    return dict(sorted(result.items(), key=lambda item: (GROUPS.index(item[1]["group"]), item[1]["order"])))


def cards():
    try:
        return _load(tuple((p, p.stat().st_mtime_ns) for p in sorted((paths.REGISTRY / "recipes").glob("*.yaml"))))
    except (ValueError, OSError, KeyError, TypeError, yaml.YAMLError) as error:
        raise ControlError("Check the installed recipe cards and their links.", 4) from error


def prepare(card, value, interface, me=""):
    supplied = {"interface": interface, "me": me}
    words = {}
    for field in card["needs"]:
        word = supplied.get(field, value)
        if field == "me":
            try:
                if not isinstance(word, str):
                    raise ValueError
                address = IPv4Address(word)
                if address.is_multicast or address.is_unspecified or address.is_reserved:
                    raise ValueError
            except (ValueError, TypeError):
                raise ControlError("This connection has no usable IPv4 address.") from None
            word = str(address)
        if not _text(word) or len(word) > 4096:
            raise ControlError("Supply one value without line breaks or control characters.")
        if field in ("card", "interface"):
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}", word):
                raise ControlError("Check the interface name in Control centre.")
        elif field in ("file", "folder") and (not Path(word).is_absolute() or word.startswith("//")):
            raise ControlError("Use a full local path, starting with /.")
        words[field] = shlex.quote(word)
    return _SLOT.sub(lambda match: words[match[1]], card["command"])
