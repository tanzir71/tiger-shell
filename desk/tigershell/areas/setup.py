"""Install the bar, dock and keyboard shortcuts. Keep the original Plasma data for undo."""
import asyncio
import json
import logging
import os
from pathlib import Path
from shutil import which
from time import monotonic

from dbus_fast import Message, MessageType

from .. import appearance, crash, paths, settings, shortcuts
from ..controls import ControlError

_backup = paths.STATE / "panels.json"
_layout = paths.PLASMA / "layout/org.kde.plasma.desktop-layout.js"
_lock = asyncio.Lock()
_bus = None
_host = None
_failure = ("", 0)
DOCK = {
    "files": "org.kde.dolphin", "browser": "firefox-esr", "terminal": "org.kde.konsole",
    "wireshark": "org.wireshark.Wireshark", "burpsuite": "kali-burpsuite",
    **{name: "io.github.tanzir71.tigershell." + name
       for name in ("toolbox", "watch", "ingle", "slate", "vault", "phone")},
}


def bind(host):
    global _bus, _host
    _host = host
    _bus = host.bus


def missing_apps():
    roots = [paths.STATE.parent]
    fallback = (paths.PLASMA / "fallback").resolve()
    roots.extend(Path(p) for p in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
                 if p.startswith("/") and Path(p).resolve() != fallback)
    commands = {"vault": "keepassxc", "ingle": "ingle", "slate": "slate"}
    return [app for name, app in DOCK.items()
            if (name in commands and not which(commands[name]))
            or not any((root / "applications" / (app + ".desktop")).is_file() for root in roots)]


def state():
    name, until = _failure
    return {"installed": _backup.exists(), "missing": missing_apps(),
            "watchNotice": bool(_host and any(area == "devices" for area, _ in _host.notice_actions.values())),
            "failed": name if until > monotonic() else ""}


async def _plasma(method, script=None, *, timeout=15):
    msg = Message(destination="org.kde.plasmashell", path="/PlasmaShell",
                  interface="org.kde.PlasmaShell", member=method,
                  signature="" if script is None else "s", body=[] if script is None else [script])
    reply = await asyncio.wait_for(_bus.call(msg), timeout)
    if reply.message_type == MessageType.ERROR:
        raise ControlError(reply.body[0] if reply.body else "Check that Plasma is running.", 4)
    return reply.body[0]


_TOOL_PREFIX = "applications:io.github.tanzir71.tigershell.tool-"


async def _dock_pins(new=None, tool="", keep=False):
    script = """(function (next, prefix, tool, keep) {
        const docks = [];
        panels().forEach(function (panel) {
            if (panel.location !== "bottom") return;
            panel.widgets().forEach(function (widget) {
                if (widget.type === "org.kde.plasma.icontasks") docks.push(widget);
            });
        });
        if (docks.length !== 1) throw new Error("Expected one dock.");
        const dock = docks[0];
        dock.currentConfigGroup = ["General"];
        function read() {
            const pins = dock.readConfig("launchers", []);
            return typeof pins === "string" ? (pins ? pins.split(",") : []) : pins;
        }
        const old = read();
        if (next !== null) {
            dock.writeConfig("launchers", next.concat(old.filter(p => p.startsWith(prefix))));
        } else if (tool && old.includes(tool) !== keep) {
            dock.writeConfig("launchers", keep ? old.concat([tool]) : old.filter(p => p !== tool));
        }
        print(JSON.stringify(read()));
    })(""" + ", ".join(map(json.dumps, (new, _TOOL_PREFIX, tool, keep))) + ");"
    value = await _plasma("evaluateScript", script)
    try:
        pins = json.loads(value)
        if not isinstance(pins, list) or not all(isinstance(p, str) for p in pins) or len(set(pins)) != len(pins):
            raise ValueError
        return pins
    except (TypeError, ValueError) as error:
        raise ControlError("Could not read the Plasma dock.") from error


async def dock(apps=None):
    """Loadouts manage the fixed launcher list. Tool shortcuts stay personal."""
    launchers = {"applications:" + value + ".desktop": key for key, value in DOCK.items()}
    new = None if apps is None else ["applications:" + DOCK[key] + ".desktop" for key in apps]
    pins = [p for p in await _dock_pins(new) if not p.startswith(_TOOL_PREFIX)]
    try:
        if new is not None and pins != new:
            raise ControlError("Plasma did not save the dock.", 1)
        return [launchers[pin] for pin in pins]
    except (KeyError, TypeError, ValueError) as error:
        raise ControlError("Use one bottom dock with only the supplied apps before changing dock.apps.") from error


async def tool_pins(row=None, keep=False):
    name = _TOOL_PREFIX + row["id"] + ".desktop" if row else ""
    if row:
        entry = paths.STATE.parent / "applications" / name.removeprefix("applications:")
        content = ("[Desktop Entry]\nType=Application\nNoDisplay=true\nIcon=utilities-terminal\n"
                   f"Name={row['name']} · Toolbox\nExec=desk app tool-{row['id']}\n")
        if keep:
            entry.parent.mkdir(parents=True, exist_ok=True)
            try:
                with entry.open("x", encoding="utf-8") as stream:
                    stream.write(content)
            except FileExistsError:
                if entry.is_symlink() or not entry.is_file() or entry.read_text(encoding="utf-8") != content:
                    raise ControlError("A different shortcut already uses this name.")
    pins = await _dock_pins(tool=name, keep=keep)
    if row and (name in pins) != keep:
        raise ControlError("Plasma did not save the shortcut.")
    if row and not keep and entry.is_file() and not entry.is_symlink() and entry.read_text(encoding="utf-8") == content:
        entry.unlink(missing_ok=True)
    return [pin[len(_TOOL_PREFIX):-8] for pin in pins if pin.startswith(_TOOL_PREFIX) and pin.endswith(".desktop")]


async def act(action, args):
    global _failure
    if action == "failed":
        name = args.get("name")
        if not isinstance(name, str) or name not in DOCK:
            raise ControlError("Choose a pinned app.")
        _failure = (DOCK[name], monotonic() + 10)
        await _host.notice("setup", "Could not start " + name.title(), "Check that the app is installed and try again.")
        return {"ok": True}
    if action not in ("apply", "undo") or args:
        raise ControlError("Use desk setup or desk setup --undo.")
    async with _lock:
        try:
            if action == "apply":
                script = _layout.read_text(encoding="utf-8")
                script = script.replace("plasma-org.kde.plasma.desktop-appletsrc", appearance.APPLETS)
                if not _backup.exists():
                    data = bytes(await _plasma("dumpCurrentLayoutJS", timeout=60)).decode("utf-8")
                    # Parse only the serialized object. Never save or execute code from the dump.
                    layout, _ = json.JSONDecoder().raw_decode(data[data.index("{"):])
                    panels = layout["panels"]
                    if str(layout["serializationFormatVersion"]) != "1" or not isinstance(panels, list):
                        raise ValueError("Unknown Plasma layout")
                    settings.write_private(_backup, json.dumps(panels) + "\n")
                before = await asyncio.to_thread(appearance.snapshot)
                try:
                    await _plasma("evaluateScript", script, timeout=90)
                finally:
                    await asyncio.to_thread(appearance.remember, before)
                await asyncio.to_thread(crash.configure, True)
                pending = await shortcuts.apply(_bus)
                message = "Bar and dock installed. Use desk setup --undo to restore panels and shortcuts."
                if pending:
                    message += " Check Settings → Shortcuts after signing in again: " + ", ".join(pending) + "."
                return {"ok": True, "message": message}
            await shortcuts.restore(_bus)
            await asyncio.to_thread(crash.configure, False)
            message = "Restored shortcuts and appearance. No saved panels."
            if _backup.exists():
                panels = json.loads(_backup.read_text(encoding="utf-8"))
                if not isinstance(panels, list):
                    raise ValueError("Invalid panel list")
                data = json.dumps({"serializationFormatVersion": "1", "desktops": [], "panels": panels},
                                  allow_nan=False)
                script = ("(function(){const previous = panels();"
                          "getApiVersion(1).loadSerializedLayout(JSON.parse(" + json.dumps(data) + "));"
                          "previous.forEach(function(panel){panel.remove();});})();")
                await _plasma("evaluateScript", script, timeout=90)
                _backup.unlink()
                message = "Restored your Plasma panels, shortcuts and appearance."
            # Remove the generated launcher after the pairing watcher stops updating it.
            phone = _host.areas.modules.get("phone")
            if phone:  # The core package can be installed without the phone package.
                await asyncio.to_thread(phone._dock_actions, False)
            failed = await asyncio.to_thread(appearance.restore)
            if failed:
                raise ControlError("Restored panels and shortcuts. Could not put back: " + ", ".join(failed)
                                   + ". Run desk setup --undo again.", 1)
            return {"ok": True, "message": message + " Sign out and back in to see every change."}
        except TimeoutError as error:
            logging.warning("Timed out waiting for Plasma during setup %s", action)
            raise ControlError("Plasma is still busy. Wait for the panels to settle, then run desk setup --undo "
                               "to restore your saved layout.", 1) from error
        except (ValueError, KeyError, TypeError, OSError, ImportError) as error:
            logging.warning("Setup %s failed: %s", action, type(error).__name__)
            raise ControlError("Could not change the panels or shortcuts. Check your Plasma session and backups.", 1) from error


async def watch():
    if shortcuts.FIRST.exists():
        async with _lock:
            try:
                pending = await shortcuts.apply(_bus)
                if pending:
                    logging.warning("Check global shortcuts after signing in: %s", ", ".join(pending))
            except (ControlError, OSError, ValueError, ImportError):
                logging.warning("Could not set up keyboard shortcuts. Run desk setup after signing in.")
