"""Passive local changes in Watch. Decisions refer to live objects, never caller-supplied targets."""
import asyncio
from contextlib import suppress
from dataclasses import dataclass, field
from html import escape
from ipaddress import IPv4Address
import json
from pathlib import Path
import re
import sys
import time
from uuid import uuid4

from .. import connections, keyboard_guard, listeners, paths, settings
from ..controls import ControlError
from ..portal import _call, require_unlocked
from . import networks, recipes

DEFAULTS = {"join": True, "router": True, "listener": True, "keyboard": False}
TTL = 30 * 86400
TITLES = {"join": "Something new joins", "router": "The router changed",
          "listener": "A program opens a door", "keyboard": "A new keyboard"}
ICONS = {"join": "plus", "router": "network", "listener": "terminal", "keyboard": "keyboard"}
ACTIONS = {"look": "Look closer", "leave": "Leave network", "trust": "It is my router",
           "watch": "Keep watching", "approve": "It was me", "close": "Close it", "dismiss": "Dismiss",
           "block": "Keep it off", "allow": "Let it type", "mine": "It is mine"}


def clean(text):
    return "".join(c for c in text if c.isprintable()).strip()[:64]


def gateway(interface, folder=Path("/proc/net")):
    """Only a completed ARP entry for the lowest-metric default route on this interface."""
    routes = []
    for line in (folder / "route").read_text().splitlines()[1:]:
        fields = line.split()
        if (len(fields) >= 8 and fields[0] == interface and fields[1] == fields[7] == "00000000"
                and int(fields[3], 16) & 3 == 3):
            routes.append((int(fields[6]), str(IPv4Address(int(fields[2], 16).to_bytes(4, sys.byteorder)))))
    if not routes:
        return None
    address = min(routes)[1]
    for line in (folder / "arp").read_text().splitlines()[1:]:
        fields = line.split()
        if len(fields) == 6 and fields[0] == address and fields[-1] == interface and int(fields[2], 16) & 2:
            mac = connections._mac(fields[3])
            if mac and mac != "00:00:00:00:00:00" and not int(mac[:2], 16) & 1:
                return address, mac
    return None


@dataclass
class Event:
    kind: str
    target: tuple
    title: str
    detail: str
    facts: list
    choices: list
    key: str = ""
    notice: str = ""
    at: int = field(default_factory=lambda: int(time.time()))


class Alarms:
    def __init__(self, host, temporary=False, manufacturers=None):
        self.host = host
        self.manufacturers = manufacturers
        self.vendors = None
        self.file = None if temporary else paths.STATE / "watch-alarms.json"
        self.switches = DEFAULTS.copy()
        self.history = []
        self.pending = {}
        self.route = None
        self.sockets = None
        self.keys = {}
        self.present = []
        self.errors = {}
        self.lock = asyncio.Lock()
        self.guard_lock = asyncio.Lock()
        self.load()

    def load(self):
        if not self.file or not self.file.exists():
            return
        try:
            if self.file.is_symlink() or self.file.stat().st_size > 1048576:
                raise ValueError
            data = json.loads(self.file.read_text(encoding="utf-8"))
            switches, history = data["switches"], data["history"]
            if (not isinstance(switches, dict) or set(switches) != set(DEFAULTS)
                    or any(type(v) is not bool for v in switches.values()) or not isinstance(history, list)):
                raise ValueError
            for r in history:
                if (not isinstance(r, dict) or r["kind"] not in DEFAULTS or not re.fullmatch("[a-f0-9]{32}", r["id"])
                        or type(r["at"]) is not int or not all(isinstance(r[k], str) for k in
                            ("title", "detail", "decision", "key", "before"))):
                    raise ValueError
            self.switches, self.history = switches, history
            self.prune()
        except (KeyError, ValueError, OSError, TypeError, RecursionError):
            self.errors["storage"] = "Check watch-alarms.json. Your file was left alone."
            self.file = None

    def save(self):
        if self.file:
            try:
                settings.write_private(self.file, json.dumps(dict(switches=self.switches, history=self.history),
                                                            ensure_ascii=False) + "\n")
                self.errors.pop("storage", None)
            except OSError:
                self.errors["storage"] = "Could not save alarm settings. Changes apply to this session only."
        self.host.Changed("devices")

    def prune(self):
        now = time.time()
        kept = [r for r in self.history if now - TTL < r["at"] <= now]
        if len(kept) != len(self.history):
            self.history = kept
            self.save()

    def record(self, kind, title, detail="", decision="", key="", before=""):
        item_id = uuid4().hex
        self.history.insert(0, dict(id=item_id, kind=kind, title=title, detail=detail, decision=decision,
                                    key=key, before=before, at=int(time.time())))
        del self.history[512:]
        self.save()
        return item_id

    def state(self):
        self.prune()
        history = []
        for row in self.history:
            if not row["decision"]:
                continue
            review = ""
            if row["decision"] in ("approve", "trust") and row["key"]:
                review = "Ask again"
            if row["decision"] == "block" and self.keys.get(row["key"]) == "blocked":
                review = "Let it type"
            history.append({k: row[k] for k in ("id", "kind", "title", "detail", "at")} | {"review": review})
        return {"alarms": [dict(id=k, title=TITLES[k], icon=ICONS[k], enabled=v, error=self.errors.get(k, ""),
                                count=sum(r["kind"] == k for r in self.history),
                                waiting=sum(e.kind == k for e in self.pending.values()))
                           for k, v in self.switches.items()],
                "alarmEvents": [dict(id=k, kind=e.kind, title=e.title, detail=e.detail, facts=e.facts, at=e.at,
                                     actions=[dict(id=a, title=ACTIONS[a]) for a in e.choices])
                                for k, e in self.pending.items()],
                "decisions": history, "alarmNote": self.errors.get("storage", ""), "volatile": not self.file}

    async def drop(self, key):
        self.pending.pop(key, None)
        self.host.Changed("devices")
        await self.host.dismiss("watch:" + key)

    async def send(self, event, buttons):
        key = self.record(event.kind, event.title)
        self.pending[key] = event
        persistent = event.kind == "router" or "block" in event.choices
        event.notice = await self.host.notice(
            "devices", event.title, escape(event.detail), [dict(id=a, title=ACTIONS[a]) for a in buttons],
            tag="watch:" + key, icon="tiger-" + ICONS[event.kind], timeout=0 if persistent else 10000,
            urgent=persistent, resident=persistent)

    async def router(self, scope, current):
        token = scope.get("token")
        if not self.switches["router"]:
            return
        previous = self.route
        if not token or not previous or previous[0] != token or (current and previous[1] != current[0]):
            self.route = previous = None
            for key, event in list(self.pending.items()):
                if event.kind == "router":
                    await self.drop(key)
        if not token or not current:
            return
        address, mac = current
        if previous and previous[3] == mac:
            return
        network = scope["uuid"] + "/" + address
        trust = next((r for r in self.history if r["decision"] == "trust" and r["key"].startswith(network + "/")), None)
        before = previous[2] if previous else trust["key"].split("/")[-1] if trust else mac
        self.route = token, address, before, mac
        for key, event in list(self.pending.items()):
            if event.kind == "router":
                await self.drop(key)
        if before == mac:
            return
        if self.vendors is None and self.manufacturers:
            self.vendors = await asyncio.to_thread(self.manufacturers)

        def hardware(value):
            vendor = (self.vendors or {}).get(value.replace(":", "")[:6])
            if not vendor or int(value[:2], 16) & 2:
                return value
            return value[:5] + ":…:" + value[-2:] + ", " + vendor

        event = Event("router", (token, address, before, mac), "Another device answers as your router",
                      clean(scope["name"]) + ". Same address, other hardware.",
                      [["Before", hardware(before)], ["Now", hardware(mac)], ["Address", address]],
                      ["leave", "trust", "watch"], network + "/" + mac)
        await self.send(event, ["look", "leave"])

    async def listen(self, current, network):
        if not self.switches["listener"]:
            return
        for key, event in list(self.pending.items()):
            if event.kind == "listener" and event.target[0] not in current:
                await self.drop(key)
        new = current - self.sockets if self.sockets is not None else set()
        self.sockets = current
        for sock in new:
            if len(self.pending) >= 64:
                self.errors["listener"] = "Many ports opened at once. Review the waiting alerts first."
                self.sockets.discard(sock)
                continue
            owner = await asyncio.to_thread(listeners.owner, sock)
            key = f"{owner.executable}/{sock.address}/{sock.port}" if owner else ""
            if key and any(r["decision"] == "approve" and r["key"] == key for r in self.history):
                continue
            name = clean(owner.name) if owner else "A program"
            detail = f"Port {sock.port}. Other devices on {clean(network) or 'a connected network'} may reach it."
            choices = ["approve", "close"] if owner else ["dismiss"]
            event = Event("listener", (sock, owner), name + " opened a door", detail,
                          [["Program", name if owner else "Owner unknown"], ["Address", sock.address],
                           ["TCP port", str(sock.port)]], choices, key)
            await self.send(event, choices if owner else ["look"])

    async def keyboards(self, devices):
        if not self.switches["keyboard"]:
            return
        current = {r["id"]: r["state"] for r in devices}
        for key, e in list(self.pending.items()):
            if e.kind == "keyboard" and current.get(e.key) != e.target[1]:
                await self.drop(key)
        for item in devices:
            uid, state = item["id"], item["state"]
            if self.keys.get(uid) == state or state == "blocked":
                continue
            held = state == "waiting"
            title = "A new keyboard is waiting" if held else "A new keyboard"
            name = clean(item["name"]) or "USB Keyboard"
            detail = (f"“{name}”. It can’t type until you say yes." if held else
                      "It is the only one here, so it works. Not yours? Pull it out." if state == "only" else
                      "Could not hold this keyboard. Unplug it if you did not connect it.")
            choices = ["block", "allow"] if held else ["mine"]
            await self.send(Event("keyboard", (uid, state), title, detail, [["Name", name]], choices, uid), choices)
        if self.keys != current:
            self.keys = current
            self.host.Changed("devices")

    async def switch(self, kind, enabled):
        if not isinstance(kind, str) or kind not in DEFAULTS or type(enabled) is not bool:
            raise ControlError("Choose an alarm and turn it on or off.")
        if self.switches[kind] == enabled:
            return
        if kind == "keyboard":
            try:
                async with self.guard_lock:
                    await asyncio.to_thread(keyboard_guard.exchange, "poll" if enabled else "off")
            except (OSError, ValueError) as error:
                if enabled:
                    raise ControlError("The keyboard guard is unavailable. Check tiger-keyboard.socket.", 4) from error
            self.keys.clear()
            self.present = []
        if kind == "router":
            self.route = None
        if kind == "listener":
            self.sockets = None
        self.switches[kind] = enabled
        self.errors.pop(kind, None)
        if not enabled:
            for key, e in list(self.pending.items()):
                if e.kind == kind:
                    await self.drop(key)
        self.save()

    async def keyboard_choice(self, key, choice):
        async with self.guard_lock:
            await asyncio.to_thread(keyboard_guard.exchange, choice, key)
            self.present = [d for d in self.present if d["id"] != key]
            if choice == "block":
                self.present.append({"id": key, "state": "blocked"})
                self.keys[key] = "blocked"
            else:
                self.keys.pop(key, None)

    async def review(self, key):
        row = next((r for r in self.history if r["id"] == key), None)
        if not row or not row["key"]:
            raise ControlError("That decision is no longer available.")
        if row["decision"] == "block" and self.keys.get(row["key"]) == "blocked":
            await self.keyboard_choice(row["key"], "allow")
            row.update(decision="allow", detail="You let the keyboard type.", key="")
        elif row["decision"] in ("approve", "trust"):
            if row["decision"] == "trust" and self.route:
                token, address, _, mac = self.route
                scope = await recipes.alarm_connection()
                if token == scope.get("token") and row["key"] == scope["uuid"] + "/" + address + "/" + mac:
                    self.route = token, address, row["before"], ""
            row.update(decision="again", detail="Watch will ask again.", key="")
        else:
            raise ControlError("That decision is no longer available.")
        self.save()

    async def decide(self, key, choice):
        event = self.pending.get(key)
        if not event or not self.switches[event.kind]:
            raise ControlError("That alert has expired.")
        if choice == "look":
            self.host.ShowWindow("watch:alarm:" + key)
            event.notice = ""
            await self.host.dismiss("watch:" + key)
            return
        if choice not in event.choices:
            raise ControlError("Choose an action on this alert.")
        remember = before = ""
        if event.kind == "router":
            token, address, before, mac = event.target
            scope = await recipes.alarm_connection()
            if (not token or scope.get("token") != token or self.route != event.target
                    or gateway(scope["interface"]) != (address, mac)):
                await self.drop(key)
                self.route = None
                raise ControlError("This network or its router changed. Check the current connection.")
            name = clean(scope["name"])
            if choice == "leave":
                await _call(networks.system_bus(), scope["owner"], "/org/freedesktop/NetworkManager",
                            connections.NM, "DeactivateConnection", "o", [scope["active"]])
                detail = "You left " + name
            elif choice == "trust":
                self.route = token, address, mac, mac
                remember = event.key
                for row in self.history:
                    if row["decision"] == "trust" and row["key"].startswith(scope["uuid"] + "/" + address + "/"):
                        row["key"] = ""
                detail = "You recognised the router on " + name
            else:
                detail = "You kept watching " + name
        elif event.kind == "listener":
            sock, owner = event.target
            if sock not in await asyncio.to_thread(listeners.listeners):
                await self.drop(key)
                raise ControlError("The program is no longer listening there.")
            if choice == "close":
                await asyncio.to_thread(listeners.close, sock, owner)
                detail = f"You asked the program on port {sock.port} to stop."
            elif choice == "approve":
                if not owner or owner != await asyncio.to_thread(listeners.owner, sock):
                    raise ControlError("The program changed. Check it again.")
                remember = event.key
                detail = f"You approved this program on port {sock.port}."
            else:
                detail = f"You dismissed the alert for port {sock.port}."
        else:
            await self.keyboard_choice(event.key, "block" if choice == "block" else "allow")
            if choice == "block":
                remember = event.key
                detail = "Kept off until unplugged or it is the only keyboard."
            else:
                detail = "You recognised the keyboard."
        for row in self.history:
            if row["id"] == key:
                row.update(decision=choice, detail=detail, key=remember, before=before, at=int(time.time()))
                break
        self.save()
        await self.drop(key)

    async def act(self, action, args):
        async with self.lock:
            await require_unlocked(self.host.bus)
            self.prune()
            key = args.get("id")
            if not isinstance(key, str):
                raise ControlError("Choose an alarm in Watch.")
            try:
                if action == "alarm":
                    await self.switch(key, args.get("enabled"))
                elif action == "review":
                    await self.review(key)
                elif action == "decide":
                    await self.decide(key, args.get("action"))
                elif action == "notice":
                    live = next((k for k, e in self.pending.items() if e.notice and e.notice == key), None)
                    await self.decide(live, args.get("action"))
                else:
                    raise ControlError("Choose an alarm action.")
            except (OSError, ValueError) as error:
                raise ControlError("The device or program changed. Check Watch again.", 1) from error
            return {"ok": True}

    async def poll(self):
        async with self.lock:
            self.prune()
            scope = recipes.alarm_scope()
            errors = self.errors.copy()
            if self.switches["keyboard"]:
                await self.keyboards(self.present)
            for kind in ("router", "listener"):
                if not self.switches[kind]:
                    continue
                try:
                    self.errors.pop(kind, None)
                    if kind == "router":
                        value = await asyncio.to_thread(gateway, scope["interface"]) if scope.get("token") else None
                        await self.router(scope, value)
                    else:
                        await self.listen(await asyncio.to_thread(listeners.listeners), scope.get("name", ""))
                except (OSError, ValueError, ControlError):
                    self.errors[kind] = "Could not read the local network records."
            if errors != self.errors:
                self.host.Changed("devices")

    async def guard(self):
        # Renew separately, even while Plasma is slow to display another alert.
        try:
            while True:
                if self.switches["keyboard"]:
                    try:
                        async with self.guard_lock:
                            if not self.switches["keyboard"]:
                                continue
                            self.present = await asyncio.to_thread(keyboard_guard.exchange, "poll")
                        if self.errors.pop("keyboard", None):
                            self.host.Changed("devices")
                    except (OSError, ValueError, ControlError):
                        self.present = []
                        if "keyboard" not in self.errors:
                            self.errors["keyboard"] = "Keyboard guard unavailable. New keyboards may type."
                            self.host.Changed("devices")
                await asyncio.sleep(1)
        finally:
            if self.switches["keyboard"]:
                with suppress(OSError, ValueError):
                    await asyncio.to_thread(keyboard_guard.exchange, "off")

    async def watch(self):
        guard = asyncio.create_task(self.guard())
        try:
            while True:
                await self.poll()
                await asyncio.sleep(1.5)
        finally:
            guard.cancel()
            await asyncio.gather(guard, return_exceptions=True)
