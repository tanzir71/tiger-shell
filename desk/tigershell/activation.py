"""Start a packaged desk from a stock Plasma session. Undo only changes we made."""
import asyncio
import json
import os
from pathlib import Path
import stat
from tempfile import NamedTemporaryFile

from . import paths, settings
from .controls import ControlError
from .run import run

_FILE = paths.STATE / "activation.json"
_UNITS = ("app-io.github.tanzir71.tigershell.service", "app-io.github.tanzir71.tigershell.ui.service",
          "saydraft.socket")
_SCRIPTS = ("io.github.tanzir71.tigershell.frontEnabled", "io.github.tanzir71.tigershell.arrangeEnabled")
_HOOK = b"\n# Tiger Shell: editable terminal lines\n[[ -r /etc/zsh/zshrc.d/tiger.zsh ]] && source /etc/zsh/zshrc.d/tiger.zsh\n"
_GLOBAL_RC = Path("/etc/zsh/zshrc")


def _change(*command):
    result = run(command, timeout=35)
    if not result.ok:
        raise ControlError(result.message, 4)
    return result.output


def _system(*args):
    return _change("systemctl", "--user", *args)


def _read(key):
    return _change("kreadconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", key,
                   "--default", "absent")


def _prepare():
    _system("daemon-reload")
    if _FILE.exists():
        saved = json.loads(_FILE.read_text(encoding="utf-8"))
        if (not isinstance(saved, dict) or not isinstance(saved.get("units"), dict)
                or not isinstance(saved.get("scripts"), dict) or set(saved["scripts"]) != set(_SCRIPTS)
                or not all(k in _UNITS and isinstance(v, list) and len(v) == 2 and all(type(b) is bool for b in v)
                           for k, v in saved["units"].items())
                or any(v not in ("true", "false", "absent") for v in saved["scripts"].values())):
            raise ControlError("Check activation.json before changing your Plasma session.")
    else:
        saved = {"units": {}, "scripts": {key: _read(key) for key in _SCRIPTS}}
        if any(value not in ("true", "false", "absent") for value in saved["scripts"].values()):
            raise ControlError("Check the Tiger Shell scripts in Window Management first.")
    for unit in _UNITS:
        if unit not in saved["units"] and Path("/usr/lib/systemd/user", unit).is_file():
            saved["units"][unit] = [run(["systemctl", "--user", cmd, unit]).ok
                                    for cmd in ("is-enabled", "is-active")]
    settings.write_private(_FILE, json.dumps(saved) + "\n")
    return saved


def _scripts(saved, undo):
    for key, before in saved["scripts"].items():
        if undo and _read(key) != "true":
            continue
        value = before if undo else "true"
        _change("kwriteconfig6", "--file", "kwinrc", "--group", "Plugins", "--key", key,
                "--delete" if value == "absent" else value)
    _change("qdbus6", "org.kde.KWin", "/KWin", "reconfigure")


def _shell(undo):
    path = Path.home() / ".zshrc"
    marker = paths.STATE / "terminal-hook"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1
                                                or not os.access(path, os.W_OK))):
        return
    if undo:
        if not marker.is_file() or not path.exists():
            return
        contents = path.read_bytes()
        if contents.count(_HOOK) == 1:
            remaining = contents.replace(_HOOK, b"", 1)
            if not remaining and marker.read_bytes() == b"created\n":
                path.unlink()
            else:
                # Keep the permissions and any edits on either side of our block.
                mode = stat.S_IMODE(path.stat().st_mode)
                temp = NamedTemporaryFile(dir=path.parent, prefix=".zshrc.", delete=False)
                try:
                    with temp:
                        temp.write(remaining)
                        temp.flush()
                        os.fsync(temp.fileno())
                    os.chmod(temp.name, mode)
                    os.replace(temp.name, path)
                finally:
                    Path(temp.name).unlink(missing_ok=True)
        marker.unlink(missing_ok=True)
        return
    if _GLOBAL_RC.is_file() and any(b"zshrc.d/" in line and not line.lstrip().startswith(b"#")
                                    for line in _GLOBAL_RC.read_bytes().splitlines()):
        return
    if not path.exists():
        with path.open("xb") as f:
            settings.write_private(marker, "created\n")
            f.write(_HOOK)
        return
    with path.open("r+b") as f:
        contents = f.read()
        if b"/etc/zsh/zshrc.d/tiger.zsh" not in contents:
            settings.write_private(marker, "appended\n")
            f.write(_HOOK)


def _phone_gate(undo):
    gate = paths.LIB / "phone-start"
    if not undo and not gate.is_file():
        return
    marker = "# Tiger Shell phone activation\n"
    for directory, filename, header in (
        (paths.CONFIG.parent / "autostart", "org.kde.kdeconnect.daemon.desktop",
         "[Desktop Entry]\nType=Application\nName=KDE Connect"),
        (paths.STATE.parent / "dbus-1/services", "org.kde.kdeconnect.service",
         "[D-BUS Service]\nName=org.kde.kdeconnect"),
    ):
        path = directory / filename
        if path.is_symlink() or (path.exists() and not path.read_bytes().startswith(marker.encode())):
            continue
        if undo:
            path.unlink(missing_ok=True)
        else:
            settings.write_private(path, f"{marker}{header}\nExec={gate}\n")


def _restore(saved):
    _phone_gate(True)
    _shell(True)
    _scripts(saved, True)
    for unit, (enabled, active) in reversed(list(saved["units"].items())):
        if not Path("/usr/lib/systemd/user", unit).is_file():
            continue
        if not enabled:
            _system("disable", unit)
        if not active:
            _system("stop", unit)
    _FILE.unlink(missing_ok=True)


async def setup(request, invoke):
    if paths.CHECKOUT or (paths.LIB / ".checkout-install").is_file():
        return await invoke(request)
    if not os.getenv("DBUS_SESSION_BUS_ADDRESS") or not os.getenv("KDE_FULL_SESSION"):
        raise ControlError("Sign in to Plasma and run desk setup in Terminal.", 4)
    undo = request.args[1] == "undo"
    if undo and not _FILE.exists():
        return {"ok": True, "message": "This account already uses its own Plasma layout."}
    saved = await asyncio.to_thread(_prepare)
    if not undo:
        await asyncio.to_thread(_scripts, saved, False)
    if not saved["units"]:
        raise ControlError("Install the Tiger Shell user services before running setup.", 4)
    await asyncio.to_thread(_system, "start", *[u for u in saved["units"] if not undo or u == _UNITS[0]])
    result = await invoke(request)
    if result.get("ok"):
        if undo:
            await asyncio.to_thread(_restore, saved)
        else:
            await asyncio.to_thread(_system, "enable", *saved["units"])
            await asyncio.to_thread(_shell, False)
            await asyncio.to_thread(_phone_gate, False)
    return result
