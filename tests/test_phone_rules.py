"""Exercise phone decisions in an isolated home without a phone or a running desk."""
import asyncio
import json
from pathlib import Path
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
    monkeypatch.setattr(phone.phone_link, "FILE", tmp_path / "phone-link")
    phone.phone_link.save(link=True)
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
    monkeypatch.setattr(arrivals, "_pending", {})
    monkeypatch.setattr(arrivals, "_scans", {})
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


def test_waiting_copy_stays_with_the_chosen_phone(desk, row, monkeypatch):
    transfers = SimpleNamespace(queued=lambda job: "waiting" if job == "job" else "",
                                queue_arrival=AsyncMock(return_value="job"))
    desk.areas.modules = {"phonefiles": transfers}
    monkeypatch.setattr(phone, "_properties", AsyncMock(return_value={"isPaired": True, "isReachable": False}))
    args = {"id": row["id"]}
    for _ in range(2):
        assert asyncio.run(arrivals.act("send", args))["ok"]
    transfers.queue_arrival.assert_awaited_once_with("one", Path(row["path"]), row["stamp"])
    assert arrivals._public(row, "one")["status"] == "waiting"
    monkeypatch.setattr(phone, "_remembered", lambda: "two")
    with pytest.raises(ControlError, match="another phone"):
        asyncio.run(arrivals.act("send", args))
    asyncio.run(arrivals.act("stop", args))
    desk.areas.call.assert_awaited_once_with("phonefiles", "stop", {"id": "one", "job": "job"})
    assert arrivals._public(row, "two")["status"] == ""


def test_only_finished_captures_join_once_without_a_second_notice(desk, tmp_path, monkeypatch):
    folder = tmp_path / "Captures"
    folder.mkdir()
    monkeypatch.setattr(arrivals.capture, "folder", lambda video: folder)
    monkeypatch.setattr(arrivals, "_captures", {})
    path = folder / "screen.png"
    arrivals.captured(path)
    assert not arrivals._captures
    path.write_bytes(b"image")
    arrivals.captured(path)
    for _ in range(2):
        asyncio.run(arrivals._finished(path, "", arrivals._captures[path], "Capture"))
    item, = arrivals._rows
    assert item["kind"] == "screenshot" and arrivals._public(item, "one")["stick"]
    desk.notice.assert_not_called()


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


def test_disabled_rules_survive_and_do_not_match(desk, row):
    first = {"when": "a photo", "lands": "stick", "do": "do nothing", "enabled": False}
    other = {"when": "a file", "lands": "stick", "do": "keep a copy on the phone"}
    loadout.write_rules([first, other])
    assert loadout.read_rules() == [first, other]
    assert files.decision(loadout.read_rules(), row) == other["do"]
    with pytest.raises(ControlError):
        loadout.validate_rules([first | {"enabled": "false"}])
    with pytest.raises(ControlError):
        loadout.validate_rules([first] * 11)


def test_changed_copy_gets_no_removal_and_keeps_both_fingerprints(desk, row):
    row["receipt"] = "one"
    path = Path(row["path"])
    path.write_bytes(b"changed")
    asyncio.run(arrivals._finished(path, "", files.identity(path)))
    public = asyncio.run(arrivals.state())["items"][0]
    assert public["other"] == row["sha256"] != public["sha256"]
    assert public["status"] == "changed" and not public["canRemove"]
    assert "path" not in public and not public["confirmed"]
    with pytest.raises(ControlError, match="fingerprint"):
        asyncio.run(arrivals.act("remove", {"id": public["id"], "confirmed": True}))
    assert path.read_bytes() == b"changed"
    arrivals.run.assert_not_called()


def test_gone_row_lasts_a_day(desk, row):
    Path(row["path"]).unlink()
    arrivals._expire(100)
    assert arrivals._public(row, "one")["status"] == "gone"
    arrivals._expire(86499)
    assert row in arrivals._rows
    arrivals._expire(86500)
    assert not arrivals._rows


def test_never_run_an_arriving_program(desk, row, monkeypatch):
    path = Path(row["path"])
    path.write_bytes(b"#!/bin/sh\n")
    row["stamp"] = files.identity(path)
    row["sha256"] = files.fingerprint(path, row["stamp"])
    opener = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(arrivals, "launch", opener)
    with pytest.raises(ControlError, match="Kate"):
        asyncio.run(arrivals.act("open", {"id": row["id"]}))
    opener.assert_not_called()
    asyncio.run(arrivals.act("read", {"id": row["id"]}))
    opener.assert_called_once_with(["kate", "--", str(path)])


@pytest.mark.parametrize("code,expected", [(0, "clear"), (1, "flagged"), (2, "failed")])
def test_check_results_are_bound_to_the_row(desk, row, monkeypatch, code, expected):
    proc = SimpleNamespace(returncode=code, communicate=AsyncMock(return_value=(b"example: Test.Name FOUND\n", b"")))
    monkeypatch.setattr(arrivals, "session", AsyncMock(return_value=proc))
    monkeypatch.setattr(arrivals, "which", lambda name: name)
    async def run():
        await arrivals.act("check", {"id": row["id"]})
        assert arrivals._public(row, "one")["status"] == "checking"
        await arrivals._scans[row["id"]]
        assert row["scan"] == expected
        if code == 1:
            assert row["detail"] == "Test.Name"
            with pytest.raises(ControlError, match="closed"):
                await arrivals.act("open", {"id": row["id"]})
    asyncio.run(run())


def test_cancel_only_the_active_scan(desk, row, monkeypatch):
    started = asyncio.Event()
    async def waiting():
        started.set()
        await asyncio.Event().wait()
    proc = SimpleNamespace(returncode=None, communicate=waiting, kill=Mock(), wait=AsyncMock())
    monkeypatch.setattr(arrivals, "session", AsyncMock(return_value=proc))
    monkeypatch.setattr(arrivals, "which", lambda name: name)
    async def run():
        await arrivals.act("check", {"id": row["id"]})
        task = arrivals._scans[row["id"]]
        await started.wait()
        await arrivals.act("stop", {"id": row["id"]})
        await task
        proc.kill.assert_called_once()
        assert not arrivals._scans and "scan" not in row
    asyncio.run(run())


def test_strip_writes_a_separate_copy_and_never_replaces_it(desk, row, monkeypatch):
    def clean(argv, timeout):
        assert argv[0] == "mat2"
        path = Path(argv[1])
        path.with_suffix(".cleaned.jpg").write_bytes(b"clean")
        return SimpleNamespace(ok=True)
    monkeypatch.setattr(arrivals, "run", clean)
    monkeypatch.setattr(arrivals, "which", lambda name: name)
    asyncio.run(arrivals.act("strip", {"id": row["id"]}))
    path = Path(row["path"])
    target = path.with_suffix(".cleaned.jpg")
    assert path.read_bytes() == b"sample" and target.read_bytes() == b"clean"
    target.write_bytes(b"another copy")
    with pytest.raises(ControlError, match="already"):
        asyncio.run(arrivals.act("strip", {"id": row["id"]}))
    assert target.read_bytes() == b"another copy"


def test_passive_phone_reads_do_not_start_the_daemon(desk, monkeypatch):
    bus = SimpleNamespace(call=AsyncMock(return_value=SimpleNamespace(
        body=[False], message_type=phone.MessageType.METHOD_RETURN)))
    monkeypatch.setattr(phone, "_host", SimpleNamespace(bus=bus))
    assert asyncio.run(phone.state())["devices"] == []
    assert [c.args[0].member for c in bus.call.await_args_list] == ["NameHasOwner"]
    asyncio.run(phone._call(phone.ROOT, phone.DAEMON, "linkProviders"))
    assert bus.call.await_args.args[0].flags & phone.MessageFlag.NO_AUTOSTART
    asyncio.run(phone._call("/org/freedesktop/FileManager1", "org.freedesktop.FileManager1",
                            "ShowItems", destination="org.freedesktop.FileManager1"))
    assert bus.call.await_args.args[0].flags == phone.MessageFlag.NONE


@pytest.mark.parametrize("options", ["boot=live noautomount noswap", "boot=live", "boot=live persistence"])
def test_open_phone_waits_for_unlock_and_preserves_later_bluetooth_choice(desk, monkeypatch, tmp_path, options):
    cmdline = tmp_path / "cmdline"
    cmdline.write_text(options)
    monkeypatch.setattr(phone, "_CMDLINE", cmdline)
    monkeypatch.setattr(phone, "_BLUETOOTH", tmp_path / "configured")
    monkeypatch.setattr(phone.paths, "runtime", lambda: tmp_path)
    monkeypatch.setattr(phone, "_host", desk)
    monkeypatch.setattr(phone, "require_unlocked", AsyncMock(side_effect=[ControlError("locked"), None, None]))
    monkeypatch.setattr(phone, "_dirty", asyncio.Event())
    monkeypatch.setattr(phone, "_call", AsyncMock(side_effect=[
        False, 1, ["Bluetooth|bluetooth|disabled"], None, ["Bluetooth|bluetooth|enabled"], True]))
    marker = tmp_path / "phone-requested"
    with pytest.raises(ControlError, match="locked"):
        asyncio.run(phone.act("open", {}))
    assert not marker.exists() and not phone._BLUETOOTH.exists()
    phone._call.assert_not_called()
    for _ in range(2):
        assert asyncio.run(phone.act("open", {}))["ok"]
    assert marker.exists() == ("noautomount" in options)
    assert phone._BLUETOOTH.exists()
    assert [c.args[2] for c in phone._call.await_args_list] == [
        "NameHasOwner", "StartServiceByName", "linkProviders", "setLinkProviderState", "linkProviders", "NameHasOwner"]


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
