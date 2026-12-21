"""Read one card per file and prepare an editable, single-line preview."""
from difflib import get_close_matches
from functools import lru_cache
from ipaddress import IPv4Address
from itertools import islice
import os
from pathlib import Path
import re
import shlex
from urllib.parse import urlsplit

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
                or fields not in (set(), {"file"}, {"folder"}, {"card"}, {"interface"}, {"interface", "me"},
                                  {"network"}, {"network", "device"}, {"network", "file"}, {"router", "file"},
                                  {"site", "folder"}, {"site", "file"})
                or (fields & {"interface", "network", "router"} and not card["mine_only"])):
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


def file_value(value, folder=False):
    """Check only the selected local path. Never silently replace a missing file."""
    if not _text(value) or len(value) > 4096 or not value.startswith(("/", "~/")) or value.startswith("//"):
        raise ControlError("Choose a local path starting with / or ~/.")
    path = Path(value).expanduser()
    try:
        stat = path.stat()
        if not folder and path.is_dir():
            raise ControlError("That is a folder. Choose one file inside it.")
        if not (path.is_dir() if folder else path.is_file()):
            raise ControlError("Choose a folder." if folder else "Choose a regular file.")
        if not os.access(path, os.R_OK):
            raise ControlError("You do not have permission to read this path.")
        return {"ok": True, "path": str(path), "size": stat.st_size}
    except FileNotFoundError:
        error = {"ok": False, "message": "No folder there." if folder else "No file there."}
        try:
            with os.scandir(path.parent) as items:
                names = [item.name for item in islice(items, 256)
                         if _text(item.name) and not item.name.startswith(".")
                         and (item.is_dir(follow_symlinks=False) if folder else item.is_file(follow_symlinks=False))]
            near = get_close_matches(path.name, names, n=1, cutoff=.72)
            if near:
                error.update(suggestion=str(path.with_name(near[0])))
                error["message"] += " The nearest name is " + near[0] + "."
        except OSError:
            pass
        return error
    except OSError:
        raise ControlError("Cannot read this path. Choose another one.") from None


def origin(value):
    """A site is a single origin. Never keep credentials, paths or query strings."""
    try:
        if not _text(value) or len(value) > 300 or not value.isascii():
            raise ValueError
        url = urlsplit(value)
        host = url.hostname or ""
        if (url.scheme not in ("http", "https") or url.path not in ("", "/")
                or any(c in value for c in "@?#\\ ") or url.netloc.endswith(":") or url.port == 0
                or len(host) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                               for label in host.split("."))):
            raise ValueError
        default = 443 if url.scheme == "https" else 80
        port = f":{url.port}" if url.port and url.port != default else ""
        return f"{url.scheme}://{host}{port}"
    except ValueError:
        raise ControlError("Use an HTTP or HTTPS site address without a page, query or sign-in details.") from None


def prepare(card, value, interface, me="", *, network="", device="", router="", site=""):
    supplied = {"interface": interface, "me": me, "network": network, "device": device, "router": router, "site": site}
    words = {}
    for field in card["needs"]:
        word = supplied.get(field, value)
        if field in ("me", "router"):
            try:
                if not isinstance(word, str):
                    raise ValueError
                address = IPv4Address(word)
                if address.is_multicast or address.is_unspecified or address.is_reserved:
                    raise ValueError
            except (ValueError, TypeError):
                raise ControlError("No IPv4 gateway on this connection." if field == "router"
                                   else "This connection has no usable IPv4 address.") from None
            word = str(address)
        if not _text(word) or len(word) > 4096:
            raise ControlError("Supply one value without line breaks or control characters.")
        if field in ("card", "interface"):
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14}", word):
                raise ControlError("Check the interface name in Control centre.")
        elif field == "site":
            word = origin(word)
        elif field == "network" and not re.fullmatch(r"[a-f0-9]{32}", word):
            raise ControlError("Choose the current connection in Watch.")
        elif field == "device" and not re.fullmatch(r"(?:[a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}", word):
            raise ControlError("Choose a device in Watch.")
        elif field in ("file", "folder") and word == "--example" and "site" in card["needs"]:
            from .reports import PRACTICE
            if site not in PRACTICE:
                raise ControlError("Use a local file for this site.")
        elif field in ("file", "folder") and (not Path(word).is_absolute() or word.startswith("//")):
            raise ControlError("Use a full local path, starting with /.")
        words[field] = shlex.quote(word)
    return _SLOT.sub(lambda match: words[match[1]], card["command"])
