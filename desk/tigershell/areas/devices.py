"""Watch the local neighbour table during one explicitly approved connection."""
import asyncio
from contextlib import suppress
import csv
from datetime import datetime
from html import escape
from ipaddress import ip_address
import json
from pathlib import Path
import re
from socket import if_nametoindex
import time

from .. import paths, settings
from ..connections import _mac
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import arguments, run, session
from . import networks, recipes
from ._alarms import Alarms

_FILE = paths.STATE / "devices.json"
_PRIVATE = "This may be a phone you know, using a private address."
_dirty = asyncio.Event()
_lock = asyncio.Lock()
_updates = asyncio.Lock()
_records = {}
_notices = {}
_vendors = None
_monitor = _checks = None
_scope = {"mine": False, "token": "", "name": "", "interface": ""}
_note = ""
_running = False
_awaiting = False
_checked = ""
_since = ""
_previous = ""
_recent = {}
_alarms = None


def bind(host):
    global _host
    _host = host


def network_changed():
    _dirty.set()


def _clean(value, limit=80):
    return "".join(c for c in str(value) if c.isprintable()).strip()[:limit]


def _manufacturers():
    for folder in ("/var/lib/ieee-data", "/usr/share/ieee-data"):
        try:
            with (Path(folder) / "oui.csv").open(encoding="utf-8-sig", errors="replace", newline="") as f:
                return {row[1].upper(): _clean(row[2]) for row in csv.reader(f) if len(row) >= 3 and len(row[1]) == 6}
        except (OSError, csv.Error):
            continue
    return {}


def _load():
    if networks._temporary() or not _FILE.is_file():
        return {}
    data = json.loads(_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError
    for rows in data.values():
        if not isinstance(rows, dict):
            raise ValueError
        for mac, row in rows.items():
            if not _mac(mac) or not isinstance(row, dict) or not all(isinstance(row.get(field), str)
                    for field in ("address", "maker", "name", "first", "last", "label")):
                raise ValueError
            if type(row.get("count", 1)) is not int or row.get("count", 1) < 1:
                raise ValueError
    return data


def _save():
    if not networks._temporary():
        settings.write_private(_FILE, json.dumps(_records, ensure_ascii=False, indent=2) + "\n")
    _host.Changed("devices")


def _valid(token):
    return bool(token and token == _scope["token"] and _scope["mine"] and recipes.marked() and not _dirty.is_set())


def _parse(line, interface, check=False):
    words = line.split()
    if not words or words[0] == "Deleted" or set(words) & {"FAILED", "INCOMPLETE", "NOARP", "PERMANENT"}:
        return None
    try:
        address = ip_address(words[0])
        if address.is_multicast or address.is_unspecified or address.is_loopback:
            return None
        if "dev" in words and words[words.index("dev") + 1] != interface:
            return None
        mac = _mac(words[1] if check else words[words.index("lladdr") + 1])
        if not mac or mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            return None
        return mac, str(address)
    except (IndexError, ValueError):
        return None


async def _name(address, interface):
    # Ask Avahi only on this interface, using multicast DNS. Never use an internet resolver.
    try:
        family = 1 if ":" in address else 0
        result = await asyncio.wait_for(_call(networks.system_bus(), "org.freedesktop.Avahi", "/",
            "org.freedesktop.Avahi.Server", "ResolveAddress", "iisu",
            [if_nametoindex(interface), family, address, 2]), 1.5)
        return _clean(result[3]).removesuffix(".local")
    except (ControlError, TimeoutError, OSError, ValueError, IndexError, AttributeError):
        return ""


def _rows():
    return _records.setdefault(_scope["uuid"], {})


async def _seen(token, line, check=False, baseline=False):
    # The monitor and the optional check can report the same new address together.
    async with _updates:
        await _update(token, line, check, baseline)


async def _update(token, line, check, baseline):
    found = _parse(line, _scope["interface"], check)
    if not found or not _valid(token):
        return
    mac, address = found
    now = time.monotonic()
    if now - _recent.get((mac, address), -60) < 30 and not check:
        return
    _recent[mac, address] = now
    if len(_recent) > 1024:
        del _recent[next(iter(_recent))]
    current = _rows().get(mac)
    new = current is None
    private = bool(int(mac[:2], 16) & 2)
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    if new:
        if len(_rows()) >= 1024:
            return
        maker = "" if private else _vendors.get(mac.replace(":", "")[:6], "")
        current = {"first": stamp, "maker": maker, "name": "", "label": "", "introduced": not baseline}
    name = current["name"]
    if not name and not baseline:
        name = await _name(address, _scope["interface"])
    if not _valid(token):
        return
    current.update(address=address, last=stamp, name=name, count=1 if new else current.get("count", 1) + 1)
    _rows()[mac] = current
    if not baseline:
        _save()
    if not new or baseline or (_alarms and not _alarms.switches["join"]):
        return
    if _alarms:
        _alarms.record("join", "Something new joins")
    label = current["name"] or current["maker"]
    line = (f"Calls itself {label}." if current["name"] else f"{label or address}.")
    line += f" First seen {stamp[11:16]}."
    buttons = [{"id": "name", "title": "I know it"}, {"id": "look", "title": "Look closer"}]
    key = await _host.notice("devices", "A new device joined " + _clean(_scope["name"]),
                             escape(line + (" " + _PRIVATE if private else "")), buttons)
    while len(_notices) >= 128:
        del _notices[next(iter(_notices))]
    _notices[key] = (token, mac)


def _command(name, **context):
    item = _host.controls.entry("watch." + name)
    return arguments(item["set"], context)


async def _stop(process):
    if process.stdin:
        process.stdin.close()
    if process.returncode is None:
        with suppress(ProcessLookupError, PermissionError):
            process.terminate()
    with suppress(TimeoutError):
        await asyncio.wait_for(process.wait(), 3)


async def _listen(token):
    global _note, _checked
    interface = _scope["interface"]
    process = None
    try:
        process = await session(_command("monitor", card=interface))
        initial = await asyncio.to_thread(run, _command("neighbours", card=interface))
        if initial.ok and _valid(token):
            for line in initial.output.splitlines():
                await _seen(token, line, baseline=True)
            _checked = datetime.now().astimezone().isoformat(timespec="seconds")
            _save()
        while line := await process.stdout.readline():
            if _valid(token):
                await _seen(token, line.decode("utf-8", "replace"))
        raise OSError
    except (OSError, ValueError, ControlError):
        if _valid(token):
            _note = "Could not read the local address records. Check the connection and iproute2."
            _host.Changed("devices")
    finally:
        if process:
            await _stop(process)


async def _check(token, process):
    global _running, _checked
    _running = True
    _host.Changed("devices")
    try:
        current = await recipes.connection()
        await require_unlocked(_host.bus)
        if not _valid(token) or current != _scope:
            raise ControlError("The connection changed. The check stopped.", 1)
        fields = {k: current[k] for k in ("owner", "active", "uuid", "interface", "router")}
        process.stdin.write((json.dumps(fields) + "\n").encode())
        await process.stdin.drain()
        async with asyncio.timeout(25):
            output = []
            while True:
                line = await process.stdout.readline()
                if line == b"done\n":
                    break
                if not line or len(line) > 64 or len(output) >= 512:
                    raise ControlError("Use one private home connection with at most 256 addresses.", 4)
                output.append(line.decode("ascii").rstrip())
        if _valid(token) and await recipes.connection() == _scope:
            for line in output:
                await _seen(token, line, check=True)
            _checked = datetime.now().astimezone().isoformat(timespec="seconds")
    finally:
        _running = False
        _host.Changed("devices")


async def _repeat(token):
    global _checks, _note, _awaiting
    process = None
    try:
        await require_unlocked(_host.bus)
        if not _valid(token):
            return
        process = await session(_command("check"))
        if await asyncio.wait_for(process.stdout.readline(), 90) != b"ready\n":
            raise ControlError("Administrator approval was cancelled or unavailable.", 3)
        _awaiting = False
        while _valid(token):
            await _check(token, process)
            try:
                await asyncio.wait_for(process.wait(), 600)
            except TimeoutError:
                continue
            raise ControlError("The Watch approval ended. Turn checks on again to continue.", 3)
    except (OSError, TimeoutError, ValueError, ControlError) as error:
        _note = str(error) if isinstance(error, ControlError) else "Could not finish the home network check."
    finally:
        if process:
            await _stop(process)
        _awaiting = False
        _checks = None
        _host.Changed("devices")


async def _sync():
    global _scope, _monitor, _checks, _note, _vendors, _previous, _since, _checked, _awaiting
    async with _lock:
        scope = await recipes.connection()
        if scope == _scope:
            return
        for task in (_monitor, _checks):
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        _monitor = _checks = None
        _recent.clear()
        _notices.clear()
        if _scope["mine"] and scope["token"] != _scope["token"]:
            _previous = _clean(_scope["name"])
        if scope["mine"] or scope["name"] == _previous:
            _previous = ""
        _since = datetime.now().astimezone().isoformat(timespec="seconds") if scope["mine"] else ""
        _checked = ""
        _awaiting = False
        _scope = scope
        _note = ""
        if scope["mine"] and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,14}", scope["interface"]):
            if _vendors is None:
                _vendors = await asyncio.to_thread(_manufacturers)
            _monitor = asyncio.create_task(_listen(scope["token"]))
        _host.Changed("devices")


def observations(token, *, require_current=False):
    """Read already collected records. Never acquire the recipes lock from a recipe."""
    rows = []
    current = _valid(token)
    if require_current and not current:
        raise ControlError("Watch history is unavailable for this connection.")
    if current:
        now = time.monotonic()
        for mac, row in _rows().items():
            private = bool(int(mac[:2], 16) & 2)
            rows.append({**row, "mac": mac, "private": private, "hint": _PRIVATE if private else "",
                         "isNew": row.get("introduced") is True and not row["label"],
                         "count": row.get("count", 1),
                         "here": now - _recent.get((mac, row["address"]), -600) < 600,
                         "title": row["label"] or row["name"] or row["maker"] or "Device"})
    rows.sort(key=lambda r: r["last"], reverse=True)
    rows.sort(key=lambda r: not r["isNew"])
    return rows


async def state():
    await _sync()
    allowed = _valid(_scope["token"])
    rows = observations(_scope["token"])
    text = "\n".join(f"{r['title']} · {r['address']} · {r['mac']} · {r['last']}" for r in rows)
    return {**(_alarms.state() if _alarms else {}),
            "network": _clean(_scope["name"]), "token": _scope["token"], "mine": allowed,
            "wireless": _scope.get("wireless", False), "tooLarge": _scope.get("tooLarge", False),
            "options": recipes.watch_choices(), "awaiting": _awaiting, "checked": _checked if allowed else "",
            "previous": _previous, "since": _since if allowed else "",
            "devices": rows, "checks": bool(_checks), "checking": _running, "note": _note,
            "text": text or ("No devices seen yet." if allowed else "Choose your own network in Watch first.")}


async def act(action, args):
    global _checks, _note, _awaiting
    if _alarms and (action in ("alarm", "decide", "review") or
                    (action == "notice" and isinstance(args.get("id"), str) and args["id"] not in _notices)):
        return await _alarms.act(action, args)
    await require_unlocked(_host.bus)
    await _sync()
    key = args.get("id")
    token, mac = args.get("token"), args.get("mac")
    if action == "notice":
        token, mac = _notices.pop(key, ("", "")) if isinstance(key, str) else ("", "")
        action = args.get("action")
        if action == "skip":
            return {"ok": True, "message": "Dismissed"}
        if action not in ("name", "look"):
            raise ControlError("Choose a Watch notice.")
    if action == "mark":
        await _host.areas.call("recipes", "mark", {"token": token, "mine": args.get("mine")})
        await _sync()
        return {"ok": True, "message": "Saved"}
    if not _valid(token):
        raise ControlError("Check the connection and mark the network as yours first.")
    if action == "checks" and type(args.get("enabled")) is bool:
        _note = ""
        if args["enabled"] and not _checks:
            if _scope.get("tooLarge"):
                raise ControlError("This network has more than 256 addresses.")
            _awaiting = True
            _checks = asyncio.create_task(_repeat(token))
            _host.Changed("devices")
        elif not args["enabled"] and _checks:
            _checks.cancel()
            await asyncio.gather(_checks, return_exceptions=True)
            _checks = None
            _awaiting = False
            _host.Changed("devices")
        return {"ok": True, "message": "Saved"}
    if not isinstance(mac, str) or mac not in _rows():
        raise ControlError("Choose a device on the current network.")
    if action == "look":
        return await _host.areas.call("recipes", "open", {"id": "see-what-a-device-offers", "token": token,
                                                         "device": mac})
    if action == "name":
        _host.ShowWindow("watch:" + token + ":" + mac)
        return {"ok": True, "message": "Choose a name"}
    if action == "forget":
        previous = _rows().pop(mac)
        try:
            _save()
        except OSError as error:
            _rows()[mac] = previous
            raise ControlError("Could not forget that device. Check your storage.", 1) from error
        return {"ok": True, "message": "Forgotten"}
    label = args.get("label")
    if action != "save" or not isinstance(label, str) or not label.strip() or label != _clean(label, 60):
        raise ControlError("Use a name of 1 to 60 characters.")
    previous = _rows()[mac]["label"]
    _rows()[mac]["label"] = label
    try:
        _save()
    except OSError as error:
        _rows()[mac]["label"] = previous
        raise ControlError("Could not save that name. Check your storage.", 1) from error
    return {"ok": True, "message": "Saved"}


async def watch():
    global _records, _alarms
    _records = _load()
    _alarms = Alarms(_host, networks._temporary(), lambda: _vendors if _vendors is not None else _manufacturers())
    alarms_task = asyncio.create_task(_alarms.watch())
    network_changed()
    try:
        while True:
            _dirty.clear()
            await _sync()
            with suppress(TimeoutError):
                await asyncio.wait_for(_dirty.wait(), 10)
    finally:
        for task in (_monitor, _checks, alarms_task):
            if task:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        _notices.clear()
        _alarms = None
