"""Read, preview and apply the portable part of one desk. No file supplies code."""
import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import time
import tomllib
from uuid import uuid4

from . import learn, paths, settings, shortcuts, theme, tool_progress, wallpaper
from .areas import setup, tools, workspaces
from .controls import ControlError, _argument, _history

RULES = paths.CONFIG / "arrival-rules.json"
KINDS = ("a photo or PDF", "a photo", "a PDF", "a screenshot", "a file")
DEVICES = {"phone": "stick", "stick": "phone"}
CONTROLS = ("wifi", "bluetooth", "sound.mic", "sound.mute", "sound.volume",
            "screen.brightness", "screen.night", "notifications.quiet", "xray", "phone.link")
LIMIT = 65536


def _steps():
    return {course["id"] + "/" + step["id"]: step["title"]
            for course in (learn.course(), *learn.offline.courses()) for step in course["steps"]}


def _only(data, keys, prefix):
    if not isinstance(data, dict):
        raise ControlError(f"Use a table for {prefix.rstrip('.') or 'the loadout'}.")
    for name in data:
        if name not in keys:
            raise ControlError(f"Unknown setting: {prefix}{ascii(name)[:120]}.")


def _choice(name, value, options):
    if not isinstance(value, str) or value not in options:
        raise ControlError(f"Check {name}: {ascii(value)[:100]} is not an available choice.")


def validate_rules(rules):
    if not isinstance(rules, list) or len(rules) > len(KINDS) * 2:
        raise ControlError("Check arrivals.rules. Use a list of at most ten rules.")
    used = set()
    for n, rule in enumerate(rules, 1):
        prefix = f"arrivals.rules[{n}]."
        _only(rule, ("when", "lands", "do", "enabled"), prefix)
        if type(rule.get("enabled", True)) is not bool:
            raise ControlError(f"Use true or false for {prefix}enabled.")
        _choice(prefix + "when", rule.get("when"), KINDS)
        _choice(prefix + "lands", rule.get("lands"), DEVICES)
        copy = "keep a copy on the " + DEVICES[rule["lands"]]
        _choice(prefix + "do", rule.get("do"), ("ask me", "do nothing", copy))
        pair = rule["when"], rule["lands"]
        if pair in used:
            raise ControlError(f"More than one rule for {pair[0]} on the {pair[1]}.")
        used.add(pair)
    return rules


def read_rules():
    try:
        return validate_rules(json.loads(_read(RULES)))
    except FileNotFoundError:
        return []


def write_rules(rules):
    settings.write_private(RULES, json.dumps(validate_rules(rules), indent=2) + "\n")


def _read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ControlError("Choose an ordinary file.")
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ControlError("Choose a loadout under 64 KiB.")
    return raw.decode("utf-8-sig")


def _write(path, text):
    # Refuse replacement, including symlinks and other people's existing files.
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError as error:
        raise ControlError("That file already exists. Choose a new file name.") from error
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())


def _shortcut(name, value):
    if not isinstance(value, str) or not re.fullmatch(
            r"off|Print|(?:Meta|Ctrl\+Alt)\+(?:Shift\+)?(?:Space|Return|/|[A-Z0-9])", value):
        raise ControlError(f"Check keys.{name}. Choose a single desk shortcut, such as Meta+Space.")
    if value in ("Meta+L", "Meta+H"):
        raise ControlError(f"Check keys.{name}. {value} is reserved.")


def validate(data, controls, *, local=False):
    allowed = {"look": ("theme", "wallpaper"), "dock": ("apps",), "keys": shortcuts.PORTABLE,
               "controls": CONTROLS, "arrivals": ("rules",), "learned": _steps(), "workspaces": ("names",),
               "tools": tools.catalogue()[0] if "tools" in data else ()}
    _only(data, ("tiger_shell", *allowed), "")
    if type(data.get("tiger_shell")) is not int or data["tiger_shell"] != 1:
        raise ControlError("Start the file with tiger_shell = 1.")
    for table, names in allowed.items():
        _only(data.get(table, {}), names, table + ".")
    look = data.get("look", {})
    if look:
        available = theme.catalogue()[0]
        if "theme" in look:
            _choice("look.theme", look["theme"], available)
        if "wallpaper" in look and not (local and wallpaper.personal(look["wallpaper"])):
            _choice("look.wallpaper", look["wallpaper"], {*available, *wallpaper.recipes(), "mine"})
        for name, value in look.items():
            if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9 _-]{0,79}", value):
                raise ControlError(f"Use a local name without paths in look.{name}.")
    if "names" in data.get("workspaces", {}):
        names = data["workspaces"]["names"]
        if not isinstance(names, list) or not 1 <= len(names) <= workspaces.LIMIT:
            raise ControlError("Use a list of 1 to 20 workspace names.")
        data["workspaces"]["names"] = [workspaces.checked_name(name) for name in names]
    if "apps" in data.get("dock", {}):
        apps = data["dock"]["apps"]
        if not isinstance(apps, list) or len(apps) > len(setup.DOCK):
            raise ControlError("Use a list of supplied apps for dock.apps.")
        for app in apps:
            _choice("dock.apps", app, setup.DOCK)
        if len(set(apps)) != len(apps):
            raise ControlError("Each entry in dock.apps may appear once.")
    used = set()
    for name, value in data.get("keys", {}).items():
        _shortcut(name, value)
        if value != "off" and value in used:
            raise ControlError(f"Check keys.{name}. {value} appears twice.")
        used.add(value)
    for name, value in data.get("controls", {}).items():
        item = controls.entry(name)
        if item["admin"] or item["kind"] not in ("switch", "range") or not isinstance(value, str):
            raise ControlError(f"Check controls.{name}. Use a quoted control value.")
        try:
            _argument(item, value, restoring=True)
        except ControlError as error:
            raise ControlError(f"Check controls.{name}. {error}") from error
    if "rules" in data.get("arrivals", {}):
        validate_rules(data["arrivals"]["rules"])
    for name, count in data.get("learned", {}).items():
        if learn.counter(name) == "solved" and count not in (0, 1):
            raise ControlError(f"Check learned.{name}. Use 1 for solved or 0 for unfinished.")
        if type(count) is not int or not 0 <= count <= 1_000_000:
            raise ControlError(f"Check learned.{name}. Use a whole number from 0 to 1000000.")
    for name, record in data.get("tools", {}).items():
        if not tool_progress.valid(record):
            raise ControlError(f"Check tools.{name}. Use dates and a whole number of uses.")
    return data


def _display(table, value):
    if table == "look" and wallpaper.personal(value):
        return "Your picture"
    if table == "tools":
        return ("Question answered" if value["asked"] else "Question open") + f", used {value['used']} times"
    if table in ("dock", "workspaces"):
        return ", ".join(value) or "no pinned apps"
    if table == "arrivals":
        return "; ".join(("" if r.get("enabled", True) else "off: ") +
                         f"when {r['when']} lands on the {r['lands']}, {r['do']}" for r in value) or "no rules"
    if table == "learned":
        return f"{value} completed alone"
    return str(value)


def _summary(data):
    defaults = {entry[0].split(".")[-2]: key for key, entry in
                json.loads(shortcuts._MAP.read_text(encoding="utf-8")).items() if entry[0].endswith(".desktop")}
    changed = sum(value != defaults.get(key) for key, value in data.get("keys", {}).items())
    tools_learnt = sum(tool_progress.known(record) for record in data.get("tools", {}).values())
    dock = data.get("dock", {}).get("apps")
    return [{"label": "Theme", "after": data.get("look", {}).get("theme", "Unavailable").title()},
            {"label": "Dock", "after": f"{len(dock)} apps" if dock is not None else "Unavailable"},
            {"label": "Keys", "after": f"{changed} of your own" if "keys" in data else "Unavailable"},
            {"label": "Arrival rules", "after": str(len(data["arrivals"]["rules"])) if "arrivals" in data else "Unavailable"},
            {"label": "Learnt", "after": f"{tools_learnt} tools"}]


def _row(table, name, label, old, new):
    def brief(value):
        if table == "learned" and learn.counter(name) == "solved":
            return "Solved" if value else "Unfinished"
        if table == "look" and value in ("monsoon", "padma", "neel", "jonaki"):
            return value.title()
        if table == "keys":
            return value.replace("Meta", "Super").replace("+", " ")
        if table == "dock" and value and set(old) == set(new) and old[0] != new[0]:
            if [v for v in old if v != new[0]] == new[1:]:
                return value[0].title() + " first"
        return _display(table, value)
    if table == "keys":
        label = name.title() + " key"
    if table == "dock":
        label = "Dock"
    return {"label": label, "before": brief(old), "after": brief(new)}


class Loadout:
    """Runs in a control worker. Only the existing session loop touches D-Bus."""
    def __init__(self, host):
        self.host = host
        self.controls = host.controls
        self.reviews = {}

    def bus(self, coroutine):
        return asyncio.run_coroutine_threadsafe(coroutine, self.host.loop).result()

    def snapshot(self, wanted=None, *, reviewing=False):
        whole = wanted is None
        wanted = wanted or {}
        data = {"tiger_shell": 1}
        skipped = []
        dates = {}

        def add(table, name, get):
            if not whole and name not in wanted.get(table, {}):
                return
            try:
                value = get()
                validate({"tiger_shell": 1, table: {name: value}}, self.controls, local=not whole)
            except (ControlError, TimeoutError, OSError, ValueError) as error:
                if not whole and not (reviewing and table == "controls" and name == "screen.brightness"):
                    raise ControlError(f"Cannot read {table}.{name}. {error}", 4) from error
                skipped.append(f"{table}.{name}")
            else:
                data.setdefault(table, {})[name] = value

        if whole or wanted.get("look"):
            look = theme.state()
            for key in ("theme", "wallpaper"):
                add("look", key, lambda: look[key])
        add("dock", "apps", lambda: self.bus(setup.dock()))
        add("workspaces", "names", lambda: self.bus(workspaces.names()))
        for key in shortcuts.PORTABLE:
            add("keys", key, lambda: self.bus(shortcuts.portable(
                self.host.bus, key, wanted.get("keys", {}).get(key), check=True)))
        for key in CONTROLS:
            add("controls", key, lambda: self.controls.get(key)["value"])
        add("arrivals", "rules", read_rules)
        if whole or wanted.get("learned"):
            saved = learn.progress()
            for key in _steps():
                if whole and key not in saved:
                    continue
                add("learned", key, lambda: saved.get(key, {}).get(learn.counter(key), 0))
                if key in saved and key in data.get("learned", {}):
                    dates[key] = saved[key]["last"]
        if whole or wanted.get("tools"):
            records = tool_progress.progress()
            for key in records if whole else wanted["tools"]:
                add("tools", key, lambda: records.get(key, tool_progress.empty()))
        return validate(data, self.controls, local=not whole), dates, skipped

    def export(self, path=None):
        import tomlkit
        data, _, skipped = self.snapshot()
        text = tomlkit.dumps(data)
        if skipped:
            text += "\n# Unavailable on this desk: " + ", ".join(skipped) + "\n"
        validate(tomllib.loads(text), self.controls)
        if path is not None:
            _write(path, text)
        return {"ok": True, "text": text if path is None else "Saved", "skipped": skipped, "rows": _summary(data)}

    def preview(self, path, rows=None):
        raw = _read(path)
        try:
            desired = validate(tomllib.loads(raw), self.controls)
        except (tomllib.TOMLDecodeError, ControlError) as error:
            # Only quote a short theme name, never arbitrary content from an invalid file.
            for number, line in enumerate(raw.splitlines(), 1):
                match = re.fullmatch(r"""\s*theme\s*=\s*["']?([a-zA-Z0-9_-]{1,40})["']?\s*""", line)
                if match and match[1] not in theme.catalogue()[0]:
                    raise ControlError(f'Line {number}: “theme = {match[1]}”. The themes are monsoon, padma, jonaki and neel.') from error
            if isinstance(error, ControlError):
                raise
            raise ControlError(f"Check the TOML in this loadout: {ascii(str(error))[:220]}") from error
        # Applying a theme normally selects its wallpaper. Make that visible and reversible.
        look = desired.get("look", {})
        implied = "theme" in look and "wallpaper" not in look
        if implied:
            look["wallpaper"] = look["theme"]
        old, dates, skipped = self.snapshot(desired, reviewing=True)
        if "names" in desired.get("workspaces", {}):
            # A shorter portable list renames the first desktops and keeps any others.
            names = desired["workspaces"]["names"]
            names.extend(old["workspaces"]["names"][len(names):])
        if implied and (old["look"]["theme"] == look["theme"] or old["look"]["wallpaper"] == "mine"):
            look["wallpaper"] = old["look"]["wallpaper"]
        theme_changed = "theme" in look and old["look"]["theme"] != look["theme"]
        before, after = {"tiger_shell": 1}, {"tiger_shell": 1}
        lines = []
        labels = {"look": {"theme": "Theme", "wallpaper": "Wallpaper"}, "dock": {"apps": "Dock order"},
                  "arrivals": {"rules": "Arrival rules"}, "learned": _steps(),
                  "workspaces": {"names": "Workspace names"},
                  "controls": {key: self.controls.entry(key)["title"] for key in CONTROLS}}
        if "tools" in desired:
            labels["tools"] = {name: row["name"] for name, row in tools.catalogue()[0].items()}
        for table in ("look", "dock", "keys", "controls", "arrivals", "learned", "tools", "workspaces"):
            for name, previous in old.get(table, {}).items():
                value = desired[table][name]
                if value == previous and not (theme_changed and name == "wallpaper"):
                    continue
                before.setdefault(table, {})[name] = previous
                after.setdefault(table, {})[name] = value
                label = labels.get(table, {}).get(name, f"Shortcut for {name}")
                if previous != value:
                    lines.append(f"{label}: {_display(table, previous)} → {_display(table, value)}")
                    if rows is not None:
                        rows.append(_row(table, name, label, previous, value))
                elif value == "mine":
                    lines.append("Weave the picture again in the new colours.")
                    if rows is not None:
                        rows.append({"label": "Wallpaper", "before": "Your pattern", "after": "New colours"})
        if rows is not None and "controls.screen.brightness" in skipped:
            rows.append({"label": "Brightness", "before": "No screen control here", "after": "left out", "skipped": True})
        return raw, before, after, dates, lines

    def check(self, path):
        rows = []
        plan = self.preview(path, rows)
        token = uuid4().hex
        while len(self.reviews) >= 16:
            self.reviews.pop(next(iter(self.reviews)))
        self.reviews[token] = (time.monotonic(), path, plan)
        lines = plan[-1] + [f"{r['label']} left out. {r['before']}." for r in rows if r.get("skipped")]
        return {"ok": True, "review": token, "changes": plan[-1], "rows": rows,
                "text": "\n".join(lines) or "No settings would change."}

    def _set(self, table, values, dates, added):
        if table == "look":
            for name in ("theme", "wallpaper"):
                if name in values:
                    if name == "wallpaper" and theme.state()["wallpaper"] == values[name]:
                        continue
                    result = theme.change(name, {"id": values[name]})
                    if not result["ok"]:
                        raise ControlError(result["message"], 1)
        elif table == "dock":
            self.bus(setup.dock(values["apps"]))
        elif table == "keys":
            for name, value in values.items():
                self.bus(shortcuts.portable(self.host.bus, name, value))
        elif table == "controls":
            for name, value in values.items():
                if self.controls.get(name)["value"] != value:
                    item = self.controls.entry(name)
                    self.controls._execute(item, "set", {"value": _argument(item, value, restoring=True)})
        elif table == "arrivals":
            write_rules(values["rules"])
        elif table == "learned":
            learn.import_progress(values, dates)
        elif table == "tools":
            tool_progress.restore(values)
        elif table == "workspaces":
            self.bus(workspaces.apply_names(values["names"], added))

    def _apply(self, after, dates, touched, added):
        for table in ("look", "dock", "keys", "controls", "arrivals", "learned", "tools", "workspaces"):
            if after.get(table):
                touched.append(table)
                self._set(table, after[table], dates, added)

    def _rollback(self, before, dates, touched, added):
        failed = []
        for table in reversed(touched):
            try:
                self._set(table, before[table], dates, added)
            except Exception:
                failed.append(table)
        if failed:
            raise ControlError("Some settings could not be restored. Check " + ", ".join(failed) + ".", 1)

    def use(self, path, token):
        review = self.reviews.pop(token, None) if isinstance(token, str) else None
        if not review or time.monotonic() - review[0] > 300 or path != review[1]:
            raise ControlError("Review the loadout again before applying it.")
        touched = []
        added = []
        try:
            with _history() as history:
                plan = self.preview(path)
                if review[2] != plan:
                    raise ControlError("The file or your settings changed. Review the loadout again.")
                _, before, after, dates, changes = plan
                if not changes:
                    return {"ok": True, "message": "No settings would change."}
                self._apply(after, {}, touched, added)
                history.append({"what": "loadout", "from": before, "to": after, "dates": dates,
                                "addedWorkspaces": added,
                                "when": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        except Exception:
            if touched:
                self._rollback(before, dates, touched, added)
            raise
        return {"ok": True, "message": "Applied. Use desk undo to restore your settings."}

    def restore(self, row):
        before = validate(row.get("from"), self.controls, local=True)
        current, dates, _ = self.snapshot(before)
        if "workspaces" in before and current["workspaces"] != row["to"].get("workspaces"):
            raise ControlError("The workspace list changed. Check the names before undoing this loadout.", 1)
        touched = []
        added = list(row.get("addedWorkspaces", []))
        try:
            self._apply(before, row.get("dates", {}), touched, added)
        except Exception:
            self._rollback(current, dates, touched, added)
            raise
