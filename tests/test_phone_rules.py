"""Exercise phone decisions in an isolated home without a phone or a running desk."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call

import pytest

pytest.importorskip("dbus_fast")
pytest.importorskip("watchdog")
from tigershell import arrivals as files, loadout
from tigershell.areas import arrivals, commands, phone
from tigershell.controls import ControlError, Controls


def test_watch_approval_scope(monkeypatch):
    """No device checks. Exercise the helper's input and expiry rules with a fake clock."""
    from importlib.machinery import SourceFileLoader
    from importlib.util import module_from_spec, spec_from_loader
    from tigershell import paths

    loader = SourceFileLoader("watch_helper", str(paths.LIB / "watch/check-home-network"))
    helper = module_from_spec(spec_from_loader(loader.name, loader))
    loader.exec_module(helper)
    first = b'{"active":"home"}\n'

    def exercise(times, requests, connections):
        reader = SimpleNamespace(readline=AsyncMock(side_effect=requests), at_eof=lambda: False)
        monkeypatch.setattr(helper, "monotonic", Mock(side_effect=times))
        monkeypatch.setattr(helper, "current", AsyncMock(side_effect=connections))
        monkeypatch.setattr(helper, "check", AsyncMock(return_value=0))
        result = asyncio.run(helper.approved(reader))
        return result, helper.check.await_count

    assert exercise([0, 600, 1200, 1800], [first] * 4 + [b""], ["same"] * 4) == (0, 4)
    assert exercise([0, 599], [first] * 2, ["same"]) == (4, 1)
    assert exercise([0, 600], [first, b'{"active":"elsewhere"}\n'], ["same"]) == (4, 1)
    assert exercise([0, 600], [first] * 2, ["same", "different"]) == (4, 1)
    assert exercise([0], [first], [None]) == (4, 0)
    assert exercise([], [b""], []) == (0, 0)


def test_watch_one_session(monkeypatch):
    from tigershell.areas import devices
    scope = dict(token="home", mine=True, owner="one", active="home", uuid="profile", interface="test", router="one")
    reader = AsyncMock()
    reader.readline.side_effect = [b"ready\n"] + [b"done\n"] * 4
    stream = Mock(drain=AsyncMock())
    process = SimpleNamespace(stdin=stream, stdout=reader, wait=AsyncMock(), returncode=0)
    monkeypatch.setattr(devices, "_scope", scope)
    monkeypatch.setattr(devices, "_host", SimpleNamespace(Changed=Mock(), bus=None, controls=Controls()), raising=False)
    monkeypatch.setattr(devices, "require_unlocked", AsyncMock())
    monkeypatch.setattr(devices, "session", AsyncMock(return_value=process))
    monkeypatch.setattr(devices.recipes, "connection", AsyncMock(return_value=scope))
    monkeypatch.setattr(devices, "_valid", lambda token: token == "home" and stream.write.call_count < 4)
    monkeypatch.setattr(devices, "_checks", None)
    waits = []

    async def advance(awaitable, timeout):
        answer = await awaitable
        if timeout == 600:
            waits.append(timeout)
            raise TimeoutError
        return answer

    monkeypatch.setattr(devices, "asyncio", SimpleNamespace(wait_for=advance, timeout=asyncio.timeout))
    asyncio.run(devices._repeat("home"))
    devices.session.assert_awaited_once()
    assert stream.write.call_count == 4 and waits[:3] == [600] * 3
    assert len({call.args[0] for call in stream.write.call_args_list}) == 1
    stream.close.assert_called_once()


@pytest.fixture
def desk(monkeypatch, tmp_path):
    host = SimpleNamespace(bus=object(), Changed=Mock(), notice=AsyncMock(), controls=Controls(),
                           areas=SimpleNamespace(call=AsyncMock()), dispatch=AsyncMock())
    for module in (commands, arrivals):
        monkeypatch.setattr(module, "_host", host, raising=False)
        monkeypatch.setattr(module, "require_unlocked", AsyncMock())
    monkeypatch.setattr(phone, "_remembered", lambda: "one")
    monkeypatch.setattr(phone, "authorized", AsyncMock())
    monkeypatch.setattr(phone, "small_message", AsyncMock())
    monkeypatch.setattr(arrivals, "INDEX", tmp_path / "arrivals.json")
    monkeypatch.setattr(arrivals, "_rows", [])
    monkeypatch.setattr(arrivals, "_roots", {tmp_path})
    monkeypatch.setattr(arrivals, "_offers", {})
    monkeypatch.setattr(arrivals, "run", Mock(side_effect=AssertionError("No system actions")))
    monkeypatch.setattr(loadout, "RULES", tmp_path / "rules.json")
    return host


@pytest.fixture
def row(desk, tmp_path):
    path = tmp_path / "বাংলা.jpg"
    path.write_bytes(b"sample")
    stamp = files.identity(path)
    return arrivals._add(name=path.name, path=str(path), size=stamp[2], stamp=stamp, source="stick",
                         kind=files.kind(path.name), sha256=files.fingerprint(path, stamp))


@pytest.mark.parametrize("bad", [{"name": "../sample"}, {"name": "one\nline"}, {"name": "tiger-1.json"},
                                 {"size": True}, {"size": -1}, {"size": 2**63}, {"kept": 1},
                                 {"sha256": "123"}, {"v": True}])
def test_invalid_receipts(bad):
    packet = dict(v=1, name="photo.jpg", size=10, sha256="e" * 64, kept=True)
    assert files.parse("tiger-receipt-1.json", json.dumps(packet | bad).encode()) is None


def test_file_offer_is_one_use(desk, row):
    packet = ("want", {"sha256": row["sha256"]})
    asyncio.run(arrivals._incoming("one", packet))
    desk.areas.call.assert_not_called()
    asyncio.run(arrivals.act("offer", {"id": row["id"]}))
    asyncio.run(arrivals._incoming("two", packet))
    desk.areas.call.assert_not_called()
    for _ in range(2):
        asyncio.run(arrivals._incoming("one", packet))
    desk.areas.call.assert_awaited_once_with("phone", "send", {"id": "one", "files": [row["path"]]})
    arrivals._offers["one", row["sha256"]] = (row["id"], 0)
    asyncio.run(arrivals._incoming("one", packet))
    assert desk.areas.call.await_count == 1


def test_removal_requires_current_file_and_receipt(desk, row, tmp_path):
    def receipt(peer="one", **overrides):
        packet = dict(v=1, name=row["name"], size=row["size"], sha256=row["sha256"], kept=True)
        parsed = files.parse("tiger-receipt-3.json", json.dumps(packet | overrides).encode())
        asyncio.run(arrivals._incoming(peer, parsed))

    args = {"id": row["id"], "confirmed": True}
    receipt()
    assert not row["receipt"]
    arrivals.sent("one", [row["path"]])
    receipt("two")
    receipt(size=1)
    receipt(name="another.jpg")
    receipt(sha256="e" * 64)
    with pytest.raises(ControlError, match="fingerprint"):
        asyncio.run(arrivals.act("remove", args))
    receipt()
    assert arrivals._public(row, "one")["canRemove"]
    assert not arrivals._public(row, "two")["canRemove"]
    with pytest.raises(ControlError, match="Confirm"):
        asyncio.run(arrivals.act("remove", {"id": row["id"]}))
    receipt(kept=False)
    assert not arrivals._public(row, "one")["canRemove"]
    receipt()
    (tmp_path / row["name"]).write_bytes(b"changed")
    with pytest.raises(ControlError, match="changed"):
        asyncio.run(arrivals.act("remove", args))
    assert (tmp_path / row["name"]).read_bytes() == b"changed"
    assert arrivals.INDEX.stat().st_mode & 0o777 == 0o600
    arrivals.run.assert_not_called()


def test_first_matching_rule_wins(desk, row):
    rules = [{"when": "a photo", "lands": "stick", "do": "do nothing"},
             {"when": "a file", "lands": "stick", "do": "keep a copy on the phone"}]
    loadout.write_rules(rules)
    asyncio.run(arrivals._announce(row))
    desk.areas.call.assert_not_called()
    desk.notice.assert_not_called()
    loadout.write_rules(rules[::-1])
    asyncio.run(arrivals._announce(row))
    desk.areas.call.assert_awaited_once_with("phone", "send", {"id": "one", "files": [row["path"]]})
    arrivals.run.assert_not_called()


def test_away_phone_keeps_its_own_last_report(monkeypatch):
    monkeypatch.setattr(phone, "_last_seen", {})
    monkeypatch.setattr(phone, "time", lambda: 700)
    live = {"id": "a", "reachable": True, "links": ["lan"], "battery": 9, "charging": False}
    phone._remember_status(live)
    away = {"id": "a", "reachable": False}
    other = {"id": "b", "reachable": False}
    phone._remember_status(away)
    phone._remember_status(other)
    assert away["lastSeen"] == {"time": 700, "links": ["lan"], "battery": 9, "charging": False}
    assert other["lastSeen"] == {}


def test_reject_changed_code(desk, monkeypatch):
    data = {"main": "", "devices": [dict(id="one", request="incoming", paired=False, reachable=True, code="new")]}
    monkeypatch.setattr(phone, "_call", AsyncMock())
    with pytest.raises(ControlError, match="changed"):
        asyncio.run(phone._pairing("accept", data, {"id": "one", "code": "old"}))
    phone._call.assert_not_called()


def test_finish_pairing_only_applies_supported_choices_after_done(desk, monkeypatch):
    device = dict(id="one", paired=True, reachable=True, permissions={
        "input": True, "microphone": False, "clipboard": True, "ring": True,
    })
    monkeypatch.setattr(phone, "_host", desk)
    monkeypatch.setattr(phone, "require_unlocked", AsyncMock())
    monkeypatch.setattr(phone, "_snapshot", AsyncMock(return_value={"devices": [device]}))
    monkeypatch.setattr(phone, "_call", AsyncMock(side_effect=[None, False, None, True]))
    args = {"id": "one", "permissions": {"input": False, "microphone": True, "clipboard": True}}
    assert asyncio.run(phone.act("finish", args))["ok"]
    path = phone._path("one")
    assert phone._call.await_args_list == [
        call(path, phone.DEVICE, "setPluginEnabled", "sb", ["kdeconnect_mousepad", False]),
        call(path, phone.DEVICE, "isPluginEnabled", "s", ["kdeconnect_mousepad"]),
        call(path, phone.DEVICE, "setPluginEnabled", "sb", ["kdeconnect_tigervoice", True]),
        call(path, phone.DEVICE, "isPluginEnabled", "s", ["kdeconnect_tigervoice"]),
    ]


@pytest.mark.parametrize("choices", [{}, {"input": 1}, {"input": True, "ring": False}, {"other": True}])
def test_finish_rechecks_permissions_and_live_device(choices, monkeypatch):
    device = dict(id="one", paired=True, reachable=True, permissions={"input": False})
    monkeypatch.setattr(phone, "_call", AsyncMock())
    data = {"devices": [device]}
    with pytest.raises(ControlError, match="switches"):
        asyncio.run(phone._finish(data, {"id": "one", "permissions": choices}))
    device["reachable"] = False
    with pytest.raises(ControlError, match="offline"):
        asyncio.run(phone._finish(data, {"id": "one", "permissions": {"input": True}}))
    phone._call.assert_not_called()


def test_outgoing_match_waits_for_peer_and_mismatch_cancels(monkeypatch):
    data = {"main": "", "devices": [
        dict(id="one", paired=False, reachable=True, request="outgoing", code="4F2A91C7")]}
    monkeypatch.setattr(phone, "_call", AsyncMock())
    args = {"id": "one", "code": "4F2A91C7"}
    assert "on your phone" in asyncio.run(phone._pairing("accept", data, args))
    phone._call.assert_not_called()
    asyncio.run(phone._pairing("reject", data, args))
    phone._call.assert_awaited_once_with(phone._path("one"), phone.DEVICE, "cancelPairing")


def test_notice_switch_turns_off_both_supported_directions(monkeypatch):
    monkeypatch.setattr(phone, "_properties", AsyncMock(return_value={
        "type": "phone", "isPaired": True,
        "supportedPlugins": ["kdeconnect_sendnotifications", "kdeconnect_notifications"]}))
    monkeypatch.setattr(phone, "_call", AsyncMock(side_effect=[False, True, None, False, None, False]))
    device = asyncio.run(phone._device("one", {}))
    assert device["permissions"]["notices"] is True
    assert device["noticeDirections"] == ["send", "receive"]
    asyncio.run(phone._permission({"devices": [device]}, {"id": "one", "name": "notices", "enabled": False}))
    assert [c.args[-1] for c in phone._call.await_args_list if c.args[2] == "setPluginEnabled"] == [
        ["kdeconnect_sendnotifications", False], ["kdeconnect_notifications", False]]


def test_rename_checks_what_kde_connect_can_announce(monkeypatch):
    monkeypatch.setattr(phone, "_call", AsyncMock())
    for invalid in ("", "a" * 33, "one\ntwo", "desk,pc"):
        with pytest.raises(ControlError):
            asyncio.run(phone._rename(invalid))
    asyncio.run(phone._rename("  Home desk  "))
    phone._call.assert_awaited_once_with(phone.ROOT, phone.DAEMON, "setAnnouncedName", "s", ["Home desk"])


def test_quick_commands_exclude_admin_and_unknown_keys(desk):
    desk.controls.entries["power.lock"]["admin"] = True
    assert "lock" not in commands._menu()
    for key in ("lock", "power.off", "unknown"):
        asyncio.run(commands._run("one", key))
    phone.authorized.assert_not_called()
    desk.dispatch.assert_not_called()


@pytest.mark.parametrize("decision", ["reject", "locked", "revoked", "allow"])
def test_capture_approval_and_recheck(desk, monkeypatch, decision):
    monkeypatch.setattr(commands, "interactive", AsyncMock(return_value=SimpleNamespace(ok=decision != "reject")))
    monkeypatch.setattr(commands.capture, "start", Mock())
    if decision == "locked":
        commands.require_unlocked.side_effect = [None, ControlError("locked")]
    if decision == "revoked":
        phone.authorized.side_effect = [None, None, None, ControlError("revoked")]
    if decision in ("locked", "revoked"):
        with pytest.raises(ControlError, match=decision):
            asyncio.run(commands._run("one", "capture"))
    else:
        asyncio.run(commands._run("one", "capture"))
    commands.interactive.assert_awaited_once()
    if decision == "allow":
        assert phone.authorized.await_args_list == [call("one", "commands"), call("one", "files")] * 2
        commands.capture.start.assert_called_once_with("screen", "one")
    else:
        commands.capture.start.assert_not_called()
