"""Scope recipe visibility to one active NetworkManager connection."""
import asyncio
from uuid import uuid4

from .. import connections as net, recipes
from ..cli import Request
from ..controls import ControlError
from ..portal import _call, require_unlocked
from ..run import run
from . import networks

_host = None
_lock = asyncio.Lock()
_identity = None
_options = {}
_selected = ""
_scope = {"token": "", "name": "", "interface": "", "mine": False}
_dirty = asyncio.Event()


def bind(host):
    global _host
    _host = host


def network_changed():
    _dirty.set()


def marked():
    bus = networks.system_bus()
    return bool(_scope["mine"] and not _dirty.is_set() and bus and bus.connected)


def alarm_scope():
    """A passive router alarm needs no permission to contact other devices."""
    bus = networks.system_bus()
    if not (_identity and bus and bus.connected):
        return {}
    return {**_scope, "owner": _identity[0], "active": _identity[1], "uuid": _identity[2]}


async def alarm_connection():
    async with _lock:
        await _refresh()
        return alarm_scope()


def _watch_changed():
    if "devices" in _host.areas.modules:
        _host.areas.modules["devices"].network_changed()


async def connection():
    """Give Watch a fresh connection identity. Never carry permission to a new link."""
    async with _lock:
        await _refresh()
        if not _identity or not marked():
            return {**_scope, "mine": False}
        return {**_scope, "owner": _identity[0], "active": _identity[1], "uuid": _identity[2],
                "router": _identity[3]}


async def _candidates():
    bus = networks.system_bus()
    if not bus or not bus.connected:
        return None
    owner, = await _call(bus, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                         "GetNameOwner", "s", [net.NM])
    objects, = await _call(bus, owner, "/org/freedesktop", net.MANAGER, "GetManagedObjects")
    candidates = []
    for path, obj in objects.items():
        active = net.properties(obj.get(net.NM + ".Connection.Active", {}))
        if active.get("State") != 2 or active.get("Type") not in ("802-11-wireless", "802-3-ethernet"):
            continue
        if len(active.get("Devices", [])) != 1:
            return None
        device = objects.get(active["Devices"][0], {})
        name = net.properties(device.get(net.NM + ".Device", {})).get("Interface")
        router = ""
        if active["Type"] == "802-11-wireless":
            router = net.properties(device.get(net.NM + ".Device.Wireless", {})).get("ActiveAccessPoint")
            if not router or router == "/":
                return None
        if not name or not active.get("Uuid") or not active.get("Id"):
            return None
        # A lease change also invalidates the previous preview and network permission.
        config = objects.get(active.get("Ip4Config"), {}).get(net.NM + ".IP4Config", {})
        addresses = net.properties(config).get("AddressData", [])
        local = net.properties(addresses[0]) if addresses else {}
        prefix = local.get("prefix")
        too_large = type(prefix) is int and 0 <= prefix < 24
        candidates.append((owner, path, active["Uuid"], router, name, active["Id"], local.get("address", ""), too_large))
    return candidates


async def _refresh():
    global _identity, _scope, _options, _selected
    try:
        candidates = await _candidates() or []
    except (ControlError, OSError, TimeoutError, KeyError, TypeError, ValueError):
        candidates = []
    changed = set(candidates) != set(_options.values())
    if changed:
        _options = {uuid4().hex: candidate for candidate in candidates}
        _selected = ""
    identity = candidates[0] if len(candidates) == 1 else _options.get(_selected)
    if changed or identity != _identity:
        _identity = identity
        _scope = {"token": uuid4().hex if identity else "", "mine": False,
                  "wireless": bool(identity and identity[3]), "tooLarge": bool(identity and identity[7]),
                  "name": identity[5] if identity else "", "interface": identity[4] if identity else ""}
        _host.Changed("recipes")
        _host.Changed("find")
        _watch_changed()


def watch_choices():
    """Only expose names and the same short-lived choices as the network picker."""
    return [{"id": key, "name": row[5], "wireless": bool(row[3])} for key, row in _options.items()]


def _visible(card):
    return not card["mine_only"] or _scope["mine"]


async def _snapshot():
    cards = await asyncio.to_thread(recipes.cards)
    options = [{"id": key, "name": row[5], "interface": row[4]} for key, row in _options.items()]
    return listing(cards, {**_scope, "options": options}, "practice" in _host.areas.modules)


def listing(cards, network, practice):
    allowed = {k for k, c in cards.items() if not c["mine_only"] or network.get("mine")}
    return {"network": network, "groups": list(recipes.GROUPS), "practice": practice,
            "locked": [{k: c[k] for k in ("id", "title", "group", "asks", "order", "time", "mine_only")}
                       for key, c in cards.items() if key not in allowed],
            "cards": [{**c, "next": [k for k in c["next"] if k in allowed]}
                      for key, c in cards.items() if key in allowed]}


async def state():
    async with _lock:
        await _refresh()
        return await _snapshot()


async def act(action, args):
    global _selected
    async with _lock:
        if action in ("mark", "put", "copy", "select", "preview"):
            await require_unlocked(_host.bus)
        await _refresh()
        if action == "select":
            key = args.get("id")
            if not isinstance(key, str) or key not in _options or len(_options) < 2:
                raise ControlError("The connections changed. Choose a network again.")
            _selected = key
            await _refresh()
            return {"ok": True, **await _snapshot()}
        if action == "mark":
            if not _scope["token"] or args.get("token") != _scope["token"] or type(args.get("mine")) is not bool:
                raise ControlError("The connection changed. Check its name before marking it.")
            _scope["mine"] = args["mine"]
            _host.Changed("find")
            _host.Changed("recipes")
            _watch_changed()
            return {"ok": True, "message": "Saved", **await _snapshot()}
        key = args.get("id")
        cards = await asyncio.to_thread(recipes.cards)
        card = cards.get(key) if isinstance(key, str) else None
        if not card or not _visible(card):
            raise ControlError("This card is unavailable. Check your current network in Toolbox.")
        if action == "open":
            if "token" in args and args["token"] != _scope["token"]:
                raise ControlError("The connection changed. Check the current network first.")
            _host.ShowWindow("recipe:" + key)
            return {"ok": True, "message": "Opened in Toolbox"}
        if action not in ("preview", "put", "copy"):
            raise ControlError("Choose a preview, Copy or Put in Terminal.")
        if card["mine_only"] and args.get("token") != _scope["token"]:
            raise ControlError("The connection changed. Review the network first.")
        if card["group"] == "Practice" and "practice" not in _host.areas.modules:
            raise ControlError("Install the local practice service before using these cards.", 4)
        value = args.get("value", "")
        info = {}
        if {"file", "folder"}.intersection(card["needs"]):
            info = await asyncio.to_thread(recipes.file_value, value, "folder" in card["needs"])
            if not info["ok"]:
                return info
            value = info["path"]
        line = recipes.prepare(card, value, _scope["interface"], _identity[6] if _identity else "")
        if action == "preview":
            return {"ok": True, "line": line, **info}
        if args.get("line") != line:
            raise ControlError("The line changed. Read the preview again.")
        if card["mine_only"] and _dirty.is_set():
            await _refresh()
            if args.get("token") != _scope["token"] or not _scope["mine"]:
                raise ControlError("The connection changed. Review the network first.")
        if action == "copy":
            result = await asyncio.to_thread(run, ["wl-copy"], stdin=line.encode(), forks=True)
            if not result.ok:
                raise ControlError("Could not copy the line. Check the clipboard.", 1)
            return {"ok": True, "message": "Copied"}
        return await _host.dispatch(Request("Put", (line, "recipe"), 2))


async def watch():
    _dirty.set()
    while True:
        await _dirty.wait()
        async with _lock:
            _dirty.clear()
            await _refresh()
