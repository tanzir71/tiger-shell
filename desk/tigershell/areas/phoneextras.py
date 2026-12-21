"""Local, per-certificate opt-ins for the paired Tiger share plugin."""
import asyncio
import base64
from contextlib import suppress
import hashlib
from html import escape
import json
from pathlib import Path
import re
import sys
from time import monotonic, time_ns

from .. import paths, phone_link, settings, shared_folder as folder
from ..controls import ControlError
from ..portal import require_unlocked
from ..stick import format_size
from . import phone, phonefiles
from ._phone_view import View

_FILE = paths.CONFIG / "phone-extras.json"
_LARGE = 10 * 1024 * 1024
_host = None
_catalogues = {}
_pending = {}
_grants = {}
_jobs = {}
_transfers = {}
_update = asyncio.Lock()
_view = View(sys.modules[__name__])


def bind(host):
    global _host
    _host = host


def _load():
    try:
        data = json.loads(_FILE.read_text(encoding="utf8"))
        if isinstance(data, dict) and all(isinstance(v, dict) for v in data.values()):
            return data
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def _save(data):
    settings.write_private(_FILE, json.dumps(data))
    phone._dirty.set()
    _host.Changed("phone")


def sharing():
    return phone_link.enabled() and any(v.get("folder") for v in _load().values())


async def choices(peer):
    prefs = _load().get(peer)
    if prefs:
        with suppress(ControlError):
            if prefs.get("pair") == list(await phonefiles._identity(peer)):
                return {k: prefs.get(k) is True for k in ("folder", "view", "always")}
    return {}


async def _allowed(peer, feature):
    if not phone_link.enabled() or not (await choices(peer)).get(feature):
        raise ControlError("Check More this phone can do in Phone settings.")
    await require_unlocked(_host.bus)
    await phone.authorized(peer, "files")
    if feature == "view":
        await phone.authorized(peer, "input")


def _clear_folder(peer=None):
    for key, job in list(_jobs.items()):
        if key[1] == "folder" and (peer is None or peer == key[0]):
            job.cancel()
    for table in (_catalogues, _pending, _grants, _transfers):
        for key in list(table):
            if peer is None or key == peer:
                del table[key]


def revoke(peer=None, forget=False):
    _view.stop(peer)
    _clear_folder(peer)
    for key, job in list(_jobs.items()):
        if key[1] == "view" and (peer is None or peer == key[0]):
            job.cancel()
    if forget:
        data = _load()
        if data.pop(peer, None):
            _save(data)


async def state():
    return {"sharing": sharing(), "view": _view.state()}


async def act(action, args):
    try:
        if action in ("stop", "visible"):
            return {"ok": await _view.local(action, args)}
        await require_unlocked(_host.bus)
        if await _view.local(action, args):
            return {"ok": True}
        if action == "notice":
            for key, (notice, item, expiry) in list(_pending.items()):
                if notice == args.get("id") and expiry > monotonic():
                    await _allowed(key, "folder")
                    _pending.pop(key, None)
                    _grants[key] = (item, args.get("action") == "send", monotonic() + 600)
                    return {"ok": True}
            raise ControlError("Ask for the folder again.")
        if action == "share" and sharing() and isinstance(args.get("path"), str):
            name = await asyncio.to_thread(folder.add, Path(args["path"]))
            return {"ok": True, "message": f"Copied {name} to Shared with phone"}
        peer = args.get("id")
        enabled, feature = args.get("enabled"), args.get("name")
        if (action != "set" or feature not in ("folder", "view", "always") or type(enabled) is not bool
                or not phone_link.enabled()):
            raise ControlError("Check the phone link and the selected setting.")
        phone._path(peer)
        async with _update:
            data = _load()
            prefs = data.get(peer, {})
            if enabled:
                await phone.authorized(peer, "files")
                pair = list(await phonefiles._identity(peer))
                if prefs.get("pair") != pair:
                    prefs = {"pair": pair}
                if feature == "folder":
                    await asyncio.to_thread(folder.ensure)
                else:
                    await phone.authorized(peer, "input")
                    if feature == "always" and not prefs.get("view"):
                        raise ControlError("Turn on Show this desk on the phone first.")
            else:
                if feature in ("view", "always"):
                    _view.stop(peer)
                    prefs.pop("restore", None)
                    prefs.pop("always", None)
                else:
                    _clear_folder(peer)
            prefs[feature] = enabled
            data[peer] = prefs
            _save(data)
            return {"ok": True, "message": "Saved"}
    except (OSError, ValueError) as error:
        raise ControlError("Check Shared with phone and the space available in Home.", 1) from error


async def _send(peer, feature, payload):
    body = json.dumps({"v": 1, **payload}, ensure_ascii=False, separators=(",", ":")).encode()
    if len(body) > 65536:
        raise ValueError("Message is too big.")
    await _allowed(peer, feature)
    if payload.get("op") == "picture" and (not _view.visible() or payload["session"] != _view.session):
        return
    await phone.small_message(peer, f"tiger-{feature}-{time_ns() // 1000}.json", body)


async def _lan(peer):
    props = await phone._properties(phone._path(peer), phone.DEVICE)
    lan = (await phone._providers()).get("lan")
    return bool(lan and lan[2] and set(lan[:2]).intersection(props.get("activeProviderNames", [])))


async def _wait(peer, item, row):
    if row.size < _LARGE or await _lan(peer):
        return False
    now = monotonic()
    granted, send, until = _grants.get(peer, ("", False, 0))
    if granted == item and until > now:
        return not send
    if _pending.get(peer, ("", "", 0))[2] <= now:
        notice = await _host.notice("phoneextras", f"{escape(row.parts[-1])} is {format_size(row.size)}",
                                    "It waits for Wi-Fi, so it doesn’t take hours.",
                                    [{"id": "send", "title": "Send it now"}, {"id": "wait", "title": "Wait for Wi-Fi"}],
                                    tag="shared-" + peer, icon="tiger-phone", timeout=30000)
        _pending[peer] = (notice, item, now + 30)
    return True


async def _folder(peer, msg):
    item, offset, op = msg.get("id", ""), msg.get("offset", 0), msg.get("op")
    if not isinstance(item, str) or type(offset) is not int or not 0 <= offset < 2**63:
        raise ValueError()
    if op == "list" and not item and offset == 0:
        _catalogues[peer] = await asyncio.to_thread(folder.catalogue)
        _transfers.pop(peer, None)
    rows = _catalogues[peer]
    if op == "list":
        return folder.page(rows, item, offset)
    row = rows[item]
    if op == "stop":
        _transfers.pop(peer, None)
        return {"op": "stopped"}
    group = msg.get("group", item)
    if not isinstance(group, str) or row.parts[:len(rows[group].parts)] != rows[group].parts:
        raise ValueError()
    if op not in ("get", "read"):
        raise ValueError()
    if await _wait(peer, group, rows[group]):
        return {"op": "wait"}
    if op == "get":
        if not row.folder:
            _transfers[peer] = (item, group, 0, hashlib.sha256(), monotonic())
        return {"op": "ready", "size": row.size, "folder": row.folder}
    active, selected, expected, digest, last = _transfers[peer]
    if (active, selected, expected) != (item, group, offset) or monotonic() - last > 60:
        raise ValueError()
    data = await asyncio.to_thread(folder.read, row, offset)
    digest.update(data)
    end = offset + len(data)
    result = {"op": "data", "offset": offset, "data": base64.b64encode(data).decode(), "eof": end == row.size}
    if result["eof"]:
        _transfers.pop(peer)
        result["sha256"] = digest.hexdigest()
    else:
        _transfers[peer] = (item, group, end, digest, monotonic())
    return result


def moving():
    for peer, (item, _, count, _, last) in _transfers.items():
        row = _catalogues.get(peer, {}).get(item)
        if row and monotonic() - last < 60:
            return {"name": row.parts[-1], "amount": f"{format_size(count)} of {format_size(row.size)}"}
    return {}


async def _receive(peer, feature, raw):
    try:
        msg = json.loads(raw)
        if not isinstance(msg, dict) or type(msg.get("v")) is not int or msg["v"] != 1:
            return
        request = msg.get("request")
        if type(request) is not int or not 0 <= request < 2**53:
            return
        await _allowed(peer, feature)
        try:
            reply = await (_folder(peer, msg) if feature == "folder" else _view.message(peer, msg))
        except (KeyError, ValueError, OSError, OverflowError):
            reply = {"op": "refresh"}
        await _send(peer, feature, {"request": request, **reply})
    except (ControlError, ValueError, OSError, RecursionError, TimeoutError):
        return


def receive(peer, name, raw):
    match = re.fullmatch(r"tiger-(folder|view)-[0-9]{1,16}\.json", name)
    if not match:
        return False
    key = peer, match[1]
    if 0 < len(raw) <= 4096 and key not in _jobs and len(_jobs) < 16:
        job = _jobs[key] = asyncio.create_task(_receive(*key, bytes(raw)))
        job.add_done_callback(lambda _: _jobs.pop(key, None))
    return True


async def watch():
    try:
        check = 0
        while True:
            await asyncio.sleep(1)
            await _view.tick()
            if monotonic() < check:
                continue
            check = monotonic() + 15
            for peer in list(_catalogues):
                try:
                    await _allowed(peer, "folder")
                except (ControlError, OSError, TimeoutError):
                    _clear_folder(peer)
    finally:
        task = _view.task
        revoke()
        if task:
            await asyncio.gather(task, return_exceptions=True)
