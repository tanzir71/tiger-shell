"""Validate the desktop registry, translate control values and keep a private undo history."""
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import threading

import yaml

from . import paths, settings
from .run import Result, arguments, launch, run


class ControlError(Exception):
    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.code = code


_ID = re.compile(r"[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)*")
_SLOT = re.compile(r"\{([a-z]+)\}")
_CONTEXT = {"network", "vpn", "card"}
_CAPTURES = {"capture.area", "capture.window", "capture.screen", "capture.record", "capture.text"}
_ARRIVALS = {"arrivals.scan", "arrivals.open", "arrivals.trash"}
_WATCH = {"watch.neighbours", "watch.monitor", "watch.check"}
_COMMON = {"id", "title", "words", "kind", "set", "undo", "explain", "touches", "admin"}
_KINDS = {
    "switch": {"get", "values", "on_value"},
    "choice": {"get", "options"},
    "range": {"get", "min", "max", "step", "unit"},
    "action": set(),
}
_LOCK = threading.RLock()


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\0" not in value


def load(path: Path | None = None) -> dict[str, dict]:
    path = path or paths.REGISTRY / "controls.yaml"
    try:
        rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"{path.name}: {error}") from error
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{path.name}: expected a list of controls.")
    controls = {}
    for n, item in enumerate(rows, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Control {n}: expected a mapping.")
        key = item.get("id")

        def check(valid, field, reason="missing or invalid"):
            if not valid:
                raise ValueError(f"Control {key or n}, field {field}: {reason}.")

        check(_text(key) and _ID.fullmatch(key), "id")
        check(key not in controls, "id", "already used")
        kind = item.get("kind")
        check(_text(kind) and kind in _KINDS, "kind")
        for field in item.keys() - (_COMMON | _KINDS[kind]):
            check(False, field, f"not used by a {kind}")
        for field in ("title", "explain", "touches"):
            check(_text(item.get(field)), field)
        check(isinstance(item.get("words"), list) and all(map(_text, item["words"])), "words")
        check(type(item.get("admin")) is bool, "admin")
        for field in ("get", "set", "undo"):
            if (field == "get" and kind == "action") or (field == "undo" and field not in item and kind == "action"):
                continue
            line = item.get(field)
            check(_text(line) and "\n" not in line, field)
            slots = set(_SLOT.findall(line))
            check(not re.search(r"[{}]", _SLOT.sub("", line)), field, "invalid placeholder")
            expected = {"get": set(), "set": {"value"}, "undo": {"before"}}[field]
            if key in _CAPTURES | _ARRIVALS and field == "set":
                check(slots == {"file"}, field, "expected a desk-selected file")
            else:
                check(slots <= _CONTEXT | expected, field, "unknown placeholder")
            if kind != "action":
                check(expected <= slots, field, "missing value placeholder")
            try:
                parts = arguments(line, dict.fromkeys(slots, "example"))
            except ValueError as error:
                check(False, field, str(error))
            if parts[0] in ("sudo", "pkexec"):
                check(item["admin"] and len(parts) > 1 and field != "get", field, "invalid admin command")
                check("{" not in shlex.split(line)[1], field, "program must be fixed")
        if kind == "switch":
            check(_text(item.get("on_value")) and item["on_value"] != "!", "on_value")
            values = item.get("values")
            check(isinstance(values, dict) and set(values) == {"on", "off"}
                  and all(map(_text, values.values())), "values", 'quote "on" and "off"')
        elif kind == "range":
            for field in ("min", "max", "step"):
                check(type(item.get(field)) is int, field)
            check(item["min"] < item["max"], "max", "must exceed min")
            check(0 < item["step"] <= item["max"] - item["min"], "step")
            check(isinstance(item.get("unit"), str), "unit")
        elif kind == "choice":
            options = item.get("options")
            check(isinstance(options, list) and options, "options")
            used = set()
            for index, option in enumerate(options):
                name = f"options[{index}]"
                check(isinstance(option, dict) and _text(option.get("id")), name + ".id")
                check(option["id"] not in used, name + ".id", "already used")
                check(_text(option.get("title")), name + ".title")
                used.add(option["id"])
        controls[key] = item
    return controls


def _value(item: dict, text: str) -> str:
    """Translate program output into the public value, including inverted switches."""
    if item["kind"] == "switch":
        marker = item["on_value"]
        found = marker.removeprefix("!") in text
        return "on" if found != marker.startswith("!") else "off"
    if item["kind"] == "range":
        if item["id"] == "sound.volume":
            match = re.search(r"Volume:\s*([\d.]+)", text)
            if match:
                return str(round(float(match[1]) * 100))
        match = re.search(r"(\d+)%", text)
        if match:
            return match[1]
        if text.strip().isdigit():
            return text.strip()
        raise ControlError(f"Could not read {item['title']}. Check the device.", 1)
    if item["kind"] == "choice":
        for option in item["options"]:
            if text.strip().casefold() in (option["id"].casefold(), option["title"].casefold()):
                return option["id"]
        raise ControlError(f"Unknown choice for {item['title']}. Check its settings.", 1)
    return text


def _argument(item: dict, value: str, restoring=False) -> str:
    if item["kind"] == "switch":
        if value not in item["values"]:
            raise ControlError("Choose on or off.")
        return item["values"][value]
    if item["kind"] == "choice":
        choices = [option["id"] for option in item["options"]]
        if value not in choices:
            raise ControlError(f"Choose one of: {', '.join(choices)}.")
    if item["kind"] == "range":
        lo, hi, step = item["min"], item["max"], item["step"]
        if not re.fullmatch(r"-?\d{1,6}", value) or not lo <= int(value) <= hi:
            raise ControlError(f"Choose a number from {lo} to {hi}.")
        if not restoring and (int(value) - lo) % step:
            raise ControlError(f"Use steps of {step}, starting at {lo}.")
    return value


def _context(values: Mapping) -> dict[str, str]:
    result = {}
    if not isinstance(values, Mapping):
        raise ControlError("Supply the selected device by name.")
    for name, value in values.items():
        if name not in _CONTEXT or not _text(value) or value.startswith("-") or not value.isprintable():
            raise ControlError(f"Check the selected {name}.")
        if name == "card" and not re.fullmatch(r"[A-Za-z0-9_.:-]{1,15}", value):
            raise ControlError("Select a valid Wi-Fi card.")
        result[name] = value
    return result


@contextmanager
def _history():
    """Serialize changes from both the session service and standalone desk processes."""
    with _LOCK:
        paths.STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (paths.STATE / ".history.lock").open("a") as lock:
            if os.name == "posix":
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                history = json.loads(paths.HISTORY.read_text(encoding="utf-8"))
            except FileNotFoundError:
                history = []
            except json.JSONDecodeError as error:
                raise ControlError("History is unreadable. Check history.json before changing settings.", 1) from error
            if not isinstance(history, list) or not all(isinstance(h, dict) for h in history):
                raise ControlError("Check the entries in history.json.", 1)
            before = history.copy()
            yield history
            if history != before:
                settings.write_private(paths.HISTORY, json.dumps(history[-50:], ensure_ascii=False, indent=2) + "\n")


class Controls:
    def __init__(self, internal: Callable[[list[str]], Result] | None = None):
        self.entries = load()
        self.internal = internal
        self.restore_loadout = None

    def entry(self, key: str) -> dict:
        if key == "wifi.listen":
            raise ControlError("This radio operation is unavailable here.", 4)
        if key not in self.entries:
            raise ControlError(f"Unknown control: {key}. Try desk list.")
        item = self.entries[key]
        if key == "look.theme" and (paths.STATE / "themes").is_dir():
            from .theme import catalogue
            options = list(item["options"])
            bundled = {option["id"] for option in options}
            options.extend({"id": k, "title": k} for k in catalogue()[0] if k not in bundled)
            return {**item, "options": options}
        return item

    def list(self, words="") -> list[dict]:
        terms = words.casefold().split()
        def matches(item):
            text = " ".join([item["id"], item["title"], item["explain"], *item["words"]]).casefold()
            return all(term in text for term in terms)
        return [self.entry(k) for k, i in self.entries.items() if k != "wifi.listen" and matches(i)]

    def why(self, key: str) -> dict:
        item = self.entry(key)
        return {"command": item["set"], "explain": item["explain"], "touches": item["touches"],
                "undo": item.get("undo", ""), "admin": item["admin"]}

    def _execute(self, item, field, params) -> str:
        try:
            argv = arguments(item[field], params)
        except ValueError as error:
            raise ControlError(str(error)) from error
        if item["id"] in ("desk.settings", "desk.help"):
            result = launch(argv)
        elif argv[0] == "desk":
            if self.internal is None:
                raise ControlError("This control needs the desktop service. Sign in to Plasma.", 4)
            result = self.internal(argv[1:])
        else:
            if item["admin"] and field != "get":
                if argv[0] in ("sudo", "pkexec"):
                    argv = argv[1:]
                program = shutil.which(argv[0], path="/usr/sbin:/usr/bin:/sbin:/bin")
                if not program:
                    raise ControlError(f"{argv[0]} is not available here. Check the installed packages.", 4)
                argv = ["/usr/bin/pkexec", program, *argv[1:]]
            result = run(argv, env={"LC_ALL": "C"})
        if not result.ok:
            code = result.code if result.code in (3, 4) else 1
            raise ControlError(result.message, code)
        return result.output

    def get(self, key: str, **context) -> dict:
        item = self.entry(key)
        if item["kind"] == "action":
            if key not in ("power.battery", "stick.space", "wifi.cards"):
                raise ControlError("This is an action. Use desk why to see what it does.")
            text = self._execute(item, "set", {})
            if key == "power.battery":
                match = re.search(r"percentage:\s*([\d.]+)%", text)
                if not match:
                    raise ControlError("Battery information is not available here.", 4)
                return {"value": match[1], "text": text}
            return {"value": text, "text": text}
        text = self._execute(item, "get", _context(context))
        value = _value(item, text)
        return {"value": value, "text": value + item.get("unit", "")}

    def set(self, key: str, value="", **context) -> dict:
        item = self.entry(key)
        if key in ("power.sleep", "power.off", "power.logout"):
            raise ControlError("Sign in to Plasma to check for unfinished work before leaving.", 4)
        if key in _ARRIVALS:
            raise ControlError("Choose a file in Arrivals first.")
        if key in _WATCH:
            raise ControlError("Choose a network you own in Watch first.")
        if key in _CAPTURES:
            if value or context:
                raise ControlError("Capture chooses a filename for you.")
            if not self.internal:
                raise ControlError("Start the desk service before capturing.", 4)
            result = self.internal(["capture", key.split(".")[1]])
            if not result.ok:
                raise ControlError(result.message, result.code)
            return {"ok": True, "message": result.output, "undo": ""}
        if isinstance(value, str) and value.lstrip().startswith("{"):
            try:
                data = json.loads(value)
            except json.JSONDecodeError as error:
                raise ControlError("Check the device name and value in the JSON object.") from error
            value = data.pop("value", "")
            context.update(data)
        value = str(value)
        action = item["kind"] == "action"
        slots = set(_SLOT.findall(item["set"])) & _CONTEXT
        if action and value and len(slots) == 1:
            context.setdefault(next(iter(slots)), value)
        if key == "vpn" and "vpn" not in context and self.internal:
            status = self.internal(["networks", "--vpn", "--json"])
            if not status.ok:
                raise ControlError(status.message, status.code)
            try:
                vpn = json.loads(status.output)
                context["vpn"] = vpn.get("uuid") or vpn["name"]
            except (ValueError, KeyError, AttributeError) as error:
                raise ControlError("Choose a saved VPN in Connections first.", 4) from error
        context = _context(context)
        if set(context) != slots:
            raise ControlError("Select " + (", ".join(sorted(slots)) or "only the requested setting") + ".")
        if key in ("power.battery", "stick.space", "wifi.cards"):
            return {"ok": True, "message": self.get(key)["text"], "undo": ""}
        if key == "wifi.normal":
            from .areas.panel import cards
            adapters = cards(self.get("wifi.cards")["text"])
            if not any(a["name"] == context["card"] and a["listening"] for a in adapters):
                raise ControlError("Select a Wi-Fi card that is currently listening.")
        if key in ("desk.settings", "desk.help"):
            if key == "desk.help" and not (paths.SHARE / "docs/manual/index.html").is_file():
                raise ControlError("Install the Tiger Shell core package to read the offline manual.", 4)
            self._execute(item, "set", {})
            return {"ok": True, "message": "Opened " + item["title"], "undo": ""}
        converted = _argument(item, value)
        with _history() as history:
            if action:
                before = ""
                if key == "look.wallpaper" and self.internal:
                    current = self.internal(["wallpaper"])
                    if not current.ok:
                        raise ControlError(current.message, current.code)
                    before = current.output
            else:
                before = self.get(key, **context)["value"]
                if before == value:
                    return {"ok": True, "message": "Already set", "undo": ""}
            output = self._execute(item, "set", {**context, "value": converted})
            undo = item.get("undo", "")
            if "{before}" in undo and not before:
                undo = ""
            record = {"what": key, "from": before, "to": value if not action else "done",
                      "when": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if context:
                record["context"] = context
            history.append(record)
        return {"ok": True, "message": output if action and output else "Saved",
                "undo": "desk undo" if undo else ""}

    def undo(self, *, loadout_only=False) -> dict:
        with _history() as history:
            for index in range(len(history) - 1, -1, -1):
                row = history[index]
                key = row.get("what")
                if key == "loadout":
                    if not self.restore_loadout:
                        raise ControlError("Sign in to Tiger Shell to undo the loadout.", 4)
                    self.restore_loadout(row)
                    del history[index]
                    return {"ok": True, "message": "Restored the previous loadout.", "loadout": True}
                if not isinstance(key, str) or key not in self.entries or key == "wifi.listen":
                    continue
                item = self.entry(key)
                if "undo" not in item:
                    continue
                if loadout_only:
                    raise ControlError("The latest change was a setting. Use desk undo for that change first.")
                before = row.get("from")
                if not isinstance(before, str) or ("{before}" in item["undo"] and not before):
                    continue
                context = _context(row.get("context", {}))
                if item["kind"] != "action" and self.get(item["id"], **context)["value"] == before:
                    message = "Already restored"
                else:
                    prior = _argument(item, before, restoring=True)
                    self._execute(item, "undo", {**context, "before": prior})
                    message = f"Restored {item['title']}"
                del history[index]
                return {"ok": True, "message": message}
        raise ControlError("There are no changes to undo.", 1)
