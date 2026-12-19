"""Install the bar, dock and keyboard shortcuts. Keep the original Plasma data for undo."""
import asyncio
import json
import logging

from dbus_fast import Message, MessageType

from .. import paths, settings, shortcuts
from ..controls import ControlError

_backup = paths.STATE / "panels.json"
_layout = paths.PLASMA / "layout/org.kde.plasma.desktop-layout.js"
_lock = asyncio.Lock()
_bus = None


def bind(host):
    global _bus
    _bus = host.bus


def state():
    return {"installed": _backup.exists()}


async def _plasma(method, script=None):
    msg = Message(destination="org.kde.plasmashell", path="/PlasmaShell",
                  interface="org.kde.PlasmaShell", member=method,
                  signature="" if script is None else "s", body=[] if script is None else [script])
    reply = await asyncio.wait_for(_bus.call(msg), 15)
    if reply.message_type == MessageType.ERROR:
        raise ControlError(reply.body[0] if reply.body else "Check that Plasma is running.", 4)
    return reply.body[0]


async def act(action, args):
    if action not in ("apply", "undo") or args:
        raise ControlError("Use desk setup or desk setup --undo.")
    async with _lock:
        try:
            if action == "apply":
                script = _layout.read_text(encoding="utf-8")
                if not _backup.exists():
                    data = bytes(await _plasma("dumpCurrentLayoutJS")).decode("utf-8")
                    # Parse only the serialized object. Never save or execute code from the dump.
                    layout, _ = json.JSONDecoder().raw_decode(data[data.index("{"):])
                    panels = layout["panels"]
                    if str(layout["serializationFormatVersion"]) != "1" or not isinstance(panels, list):
                        raise ValueError("Unknown Plasma layout")
                    settings.write_private(_backup, json.dumps(panels) + "\n")
                await _plasma("evaluateScript", script)
                pending = await shortcuts.apply(_bus)
                message = "Bar and dock installed. Use desk setup --undo to restore panels and shortcuts."
                if pending:
                    message += " Check Settings → Shortcuts after signing in again: " + ", ".join(pending) + "."
                return {"ok": True, "message": message}
            await shortcuts.restore(_bus)
            if not _backup.exists():
                return {"ok": True, "message": "Restored shortcuts. No saved panels."}
            panels = json.loads(_backup.read_text(encoding="utf-8"))
            if not isinstance(panels, list):
                raise ValueError("Invalid panel list")
            data = json.dumps({"serializationFormatVersion": "1", "desktops": [], "panels": panels},
                              allow_nan=False)
            script = ("(function(){const previous = panels();"
                      "getApiVersion(1).loadSerializedLayout(JSON.parse(" + json.dumps(data) + "));"
                      "previous.forEach(function(panel){panel.remove();});})();")
            await _plasma("evaluateScript", script)
            _backup.unlink()
            return {"ok": True, "message": "Restored your Plasma panels and shortcuts."}
        except (ValueError, KeyError, TypeError, OSError, ImportError) as error:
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
