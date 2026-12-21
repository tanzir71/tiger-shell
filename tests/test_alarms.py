"""Passive evidence fixtures and disposable local processes. No connections or key events."""
import asyncio
from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

pytest.importorskip("dbus_fast")
from tigershell import keyboard_guard as guard, listeners, paths
from tigershell.areas import _alarms as alarms
from tigershell.controls import ControlError

SCOPE = dict(token="first", uuid="home", interface="test0", name="Home", active="/Active/1", owner=":1.77")
BEFORE = ("192.0.2.1", "A4:2B:00:00:00:19")
AFTER = ("192.0.2.1", "5C:E9:00:00:00:07")


@pytest.fixture
def watch(tmp_path, monkeypatch):
    host = SimpleNamespace(bus=object(), notice=AsyncMock(side_effect=lambda *a, **kw: uuid4().hex),
                           dismiss=AsyncMock(), Changed=Mock(), ShowWindow=Mock())
    monkeypatch.setattr(paths, "STATE", tmp_path)
    monkeypatch.setattr(alarms, "require_unlocked", AsyncMock())
    monkeypatch.setattr(alarms, "_call", AsyncMock())
    monkeypatch.setattr(alarms.recipes, "alarm_connection", AsyncMock(return_value=SCOPE))
    monkeypatch.setattr(alarms, "gateway", lambda interface: AFTER)
    return alarms.Alarms(host)


def run(fn, *args):
    return asyncio.run(fn(*args))


def respond(watch, choice):
    key, event = next(iter(watch.pending.items()))
    run(watch.act, "notice", {"id": event.notice, "action": choice})
    return key


def test_gateway_from_local_records_only(tmp_path):
    (tmp_path / "route").write_text("Iface Destination Gateway Flags RefCnt Use Metric Mask\n"
                                    "test1 00000000 020200C0 0003 0 0 1 00000000\n"
                                    "test0 00000000 010200C0 0003 0 0 2 00000000\n")
    for entry in (BEFORE, AFTER):
        (tmp_path / "arp").write_text("IP address HW type Flags HW address Mask Device\n"
                                     f"192.0.2.1 0x1 0x2 {entry[1]} * test0\n")
        assert alarms.gateway("test0", tmp_path) == entry
        assert not alarms.gateway("test1", tmp_path)
    (tmp_path / "arp").write_text("header\n192.0.2.1 0x1 0x0 00:00:00:00:00:00 * test0\n")
    assert not alarms.gateway("test0", tmp_path)


@pytest.mark.parametrize("choice", ["leave", "trust", "watch"])
def test_changed_router(watch, choice):
    for pair in (BEFORE, BEFORE, AFTER, AFTER):
        run(watch.router, SCOPE, pair)
    watch.host.notice.assert_awaited_once()
    call = watch.host.notice.await_args
    assert call.kwargs["timeout"] == 0 and call.kwargs["resident"]
    assert [b["id"] for b in call.args[3]] == ["look", "leave"]
    assert watch.state()["alarmEvents"][0]["facts"][0][1] == BEFORE[1]
    key = respond(watch, "look")
    watch.host.ShowWindow.assert_called_once_with("watch:alarm:" + key)
    run(watch.act, "decide", {"id": key, "action": choice})
    with pytest.raises(ControlError):
        run(watch.act, "decide", {"id": key, "action": "leave"})
    if choice == "leave":
        assert alarms._call.await_args.args[-3:] == ("DeactivateConnection", "o", [SCOPE["active"]])
        assert alarms._call.await_args.args[1] == SCOPE["owner"]
    else:
        alarms._call.assert_not_awaited()
    assert len(watch.state()["decisions"]) == 1
    if choice == "trust":
        watch = alarms.Alarms(watch.host)
        run(watch.router, SCOPE, AFTER)
        assert not watch.pending
        run(watch.act, "review", {"id": key})
        run(watch.router, SCOPE, AFTER)
        assert len(watch.pending) == 1
    elif choice == "watch":
        run(watch.router, SCOPE, AFTER)
        assert not watch.pending
        run(watch.router, SCOPE, BEFORE)
        run(watch.router, SCOPE, AFTER)
        assert len(watch.pending) == 1


@pytest.mark.parametrize("stale", ["token", "mac", "disabled"])
def test_stale_router_action_cannot_leave(watch, monkeypatch, stale):
    run(watch.router, SCOPE, BEFORE)
    run(watch.router, SCOPE, AFTER)
    old = next(iter(watch.pending.values())).notice
    if stale == "token":
        alarms.recipes.alarm_connection.return_value = dict(SCOPE, token="other")
    elif stale == "mac":
        monkeypatch.setattr(alarms, "gateway", lambda interface: BEFORE)
    else:
        run(watch.act, "alarm", dict(id="router", enabled=False))
    with pytest.raises(ControlError):
        run(watch.act, "notice", dict(id=old, action="leave"))
    alarms._call.assert_not_awaited()


@contextmanager
def listening(address, port=0):
    # Bind only in a disposable namespace with no external interfaces.
    if not Path("/.dockerenv").exists() or socket.if_nameindex() != [(1, "lo")]:
        pytest.skip("Run in the offline test container with --network none")
    script = ("import socket,sys; s=socket.socket(); s.bind((sys.argv[1],int(sys.argv[2]))); "
              "s.listen(); print(s.getsockname()[1],flush=True); sys.stdin.read()")
    with subprocess.Popen([sys.executable, "-I", "-c", script, address, str(port)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        try:
            yield proc, int(proc.stdout.readline())
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=3)


def sample(watch):
    run(watch.listen, listeners.listeners(), "Home")


def test_loopback_baseline_real_listener_and_safe_close(watch):
    with listening("0.0.0.0"):
        sample(watch)
        with listening("127.0.0.1"), listening("127.0.0.2"):
            sample(watch)
            assert not watch.pending
            with listening("0.0.0.0") as (process, port):
                sample(watch)
                event, = watch.pending.values()
                sock, owner = event.target
                assert owner.pid == process.pid and sock.port == port
                with pytest.raises(ControlError):
                    listeners.close(sock, replace(owner, start="wrong"))
                assert process.poll() is None
                respond(watch, "close")
                assert process.wait(timeout=3) == -15
            sample(watch)
            assert not watch.pending


def test_approval_ask_again_and_closed_listener(watch):
    sample(watch)
    with listening("0.0.0.0") as (_, port):
        sample(watch)
        key = respond(watch, "approve")
    watch = alarms.Alarms(watch.host)
    sample(watch)
    with listening("0.0.0.0", port):
        sample(watch)
        assert not watch.pending
    run(watch.act, "review", {"id": key})
    sample(watch)
    with listening("0.0.0.0", port):
        sample(watch)
        assert len(watch.pending) == 1
    with pytest.raises(ControlError, match="no longer listening"):
        respond(watch, "close")


def test_unknown_owner_has_no_close(watch):
    fake = listeners.Listener("0.0.0.0", 8000, os.getuid() + 1, 10)
    run(watch.listen, set(), "")
    run(watch.listen, {fake}, "")
    event, = watch.pending.values()
    assert event.choices == ["dismiss"]
    with pytest.raises(ControlError):
        respond(watch, "close")


@pytest.fixture
def devices(monkeypatch):
    manager = guard.Guard()
    live = {"event1": (1, "", "Built in", 1)}
    monkeypatch.setattr(guard, "active", lambda uid: uid == 1000)
    monkeypatch.setattr(guard, "keyboards", lambda: live)
    monkeypatch.setattr(guard, "hold", lambda key, info: os.open(os.devnull, os.O_RDONLY))

    def exchange(verb, key=""):
        result = manager.request(1000, verb, key)
        if result is None:
            raise OSError
        return result

    monkeypatch.setattr(guard, "exchange", exchange)
    yield manager, live
    manager.reset()


def plug(manager, live):
    live["event2"] = (2, "usb2", "USB Keyboard", 2)
    manager.request(0, "add", "event2")


def test_keyboard_approval_refusal_and_review(watch, devices):
    manager, live = devices
    assert not watch.switches["keyboard"]
    run(watch.act, "alarm", {"id": "keyboard", "enabled": True})
    for choice in ("allow", "block"):
        plug(manager, live)
        assert manager.items["event2"]["fd"] is not None
        run(watch.keyboards, guard.exchange("poll"))
        event, = watch.pending.values()
        assert event.choices == ["block", "allow"]
        key = respond(watch, choice)
        if choice == "block":
            assert manager.items["event2"]["fd"] is not None
            assert watch.state()["decisions"][0]["review"] == "Let it type"
            run(watch.act, "review", {"id": key})
        assert manager.items["event2"]["fd"] is None
        del live["event2"]
        run(watch.keyboards, guard.exchange("poll"))
        assert not watch.pending


def test_keyboard_only_fallback_unplug_and_expiry(watch, devices):
    manager, live = devices
    run(watch.switch, "keyboard", True)
    plug(manager, live)
    run(watch.keyboards, guard.exchange("poll"))
    old = next(iter(watch.pending.values())).notice
    del live["event1"]
    run(watch.keyboards, guard.exchange("poll"))
    assert manager.items["event2"]["fd"] is None
    assert next(iter(watch.pending.values())).choices == ["mine"]
    with pytest.raises(ControlError):
        run(watch.act, "notice", {"id": old, "action": "block"})
    live.clear()
    run(watch.keyboards, guard.exchange("poll"))
    assert not watch.pending
    plug(manager, live)
    assert manager.items["event2"]["state"] == "only"
    live["event1"] = (9, "usb1", "Extra", 6)
    manager.request(0, "add", "event1")
    assert manager.items["event1"]["fd"] is not None
    assert manager.request(1001, "poll", "") is None
    assert manager.request(1000, "add", "event2") is None
    manager.until = 0
    manager.refresh()
    assert not manager.items and not manager.uid


def test_unplug_revokes_review_and_reused_node_is_a_fresh_decision(watch, devices):
    manager, live = devices
    run(watch.switch, "keyboard", True)
    plug(manager, live)
    watch.present = guard.exchange("poll")
    run(watch.keyboards, watch.present)
    key = respond(watch, "block")
    run(watch.keyboards, watch.present)
    assert not watch.pending and watch.state()["decisions"][0]["review"]
    del live["event2"]
    run(watch.keyboards, guard.exchange("poll"))
    assert not watch.state()["decisions"][0]["review"]
    plug(manager, live)
    run(watch.keyboards, guard.exchange("poll"))
    with pytest.raises(ControlError):
        run(watch.act, "review", {"id": key})
    assert manager.items["event2"]["fd"] is not None
    respond(watch, "allow")
    assert manager.items["event2"]["fd"] is None


def test_disable_and_expire(watch, devices):
    manager, live = devices
    run(watch.switch, "keyboard", True)
    plug(manager, live)
    for kind in alarms.DEFAULTS:
        run(watch.act, "alarm", {"id": kind, "enabled": False})
    assert not manager.items
    run(watch.poll)
    run(watch.router, SCOPE, BEFORE)
    run(watch.router, SCOPE, AFTER)
    run(watch.keyboards, [dict(id="x", state="waiting", name="sample")])
    watch.host.notice.assert_not_awaited()
    watch.record("listener", "test", "test", "approve", "key")
    watch.history[0]["at"] -= alarms.TTL + 1
    watch.save()
    reloaded = alarms.Alarms(watch.host)
    assert not any(reloaded.switches.values())
    assert not reloaded.history and not json.loads(watch.file.read_text())["history"]
    assert watch.file.stat().st_mode & 0o777 == 0o600
    assert alarms.Alarms(watch.host, True).file is None
