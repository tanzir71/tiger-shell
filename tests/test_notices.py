"""Notice actions use only disposable doubles, never hardware or user data."""
import asyncio
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from dbus_fast import Message, MessageType
from dbus_fast.aio import MessageBus

from tigershell.areas import arrivals, networks, phone, power, stick
from tigershell.cli import BUS, INTERFACE, OBJECT
from tigershell.controls import ControlError
from tigershell.run import Result
from tigershell.service import Desk


def test_capture_preview_is_only_in_plasma():
    async def check():
        desk = Desk(Mock())
        desk.notifications = Mock(call_notify=AsyncMock(return_value=3))
        await desk.notice("capture", "2 words copied", "Private words")
        assert desk.notifications.call_notify.await_args.args[4] == "Private words"
        sent = desk.bus.send.call_args.args[0]
        assert sent.destination == BUS + ".UI"
        assert json.loads(sent.body[0])["text"] == ""
        await desk.close()
    asyncio.run(check())


def test_watch_badge_refreshes_without_broadcasting_notice(monkeypatch):
    from tigershell.areas import setup

    async def check():
        desk = Desk(Mock())
        desk.notifications = Mock(call_notify=AsyncMock(return_value=17))
        monkeypatch.setattr(setup, "_host", desk)
        events = []
        monkeypatch.setattr(desk, "Changed", lambda area: events.append((area, setup.state()["watchNotice"])))
        await desk.notice("devices", "New device", "Private", [{"id": "name", "title": "I know it"}])
        desk._closed(17, 2)
        assert events == [("setup", True), ("setup", False)]
        await desk.close()
    asyncio.run(check())


def test_only_current_owners_receive_or_answer_on_private_bus(monkeypatch):
    monkeypatch.delenv("TIGER_STATES", raising=False)

    async def check(address):
        clients = [await MessageBus(bus_address=address).connect() for _ in range(4)]
        service, ui, plasma, other = clients
        desk = Desk(service)
        desk.areas.call = AsyncMock(return_value={"ok": True})
        desk.notifications = Mock(call_notify=AsyncMock(return_value=3))
        service.export(OBJECT, desk)
        await service.request_name(BUS)
        await ui.request_name(BUS + ".UI")
        await plasma.request_name("org.freedesktop.Notifications")
        received = []

        def listener(client):
            def receive(message):
                if message.member == "Notice":
                    received.append((client, json.loads(message.body[0])["id"]))
            return receive

        for client in (ui, plasma, other):
            client.add_message_handler(listener(client))
            match = await client.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                                              interface="org.freedesktop.DBus", member="AddMatch", signature="s",
                                              body=[f"type='signal',interface='{INTERFACE}',member='Notice'"]))
            assert match.message_type == MessageType.METHOD_RETURN

        async def answer(client, key, area="notice", action=None):
            data = json.dumps({"action": "skip", "id": key})
            return await client.call(Message(destination=BUS, path=OBJECT, interface=INTERFACE, member="Act",
                                             signature="sss", body=[area, action or key, data]))

        async def issue():
            return await desk.notice("networks", "Compare", "Check", [{"id": "skip", "title": "Skip"}])

        try:
            first = await issue()
            assert (await answer(other, first)).error_name == BUS + ".Error.Failed"
            assert (await answer(other, first, "networks", "notice")).message_type == MessageType.ERROR
            desk.areas.call.assert_not_awaited()
            assert (await answer(ui, first)).message_type == MessageType.METHOD_RETURN
            assert (await answer(plasma, first)).message_type == MessageType.ERROR
            assert received == [(ui, first)]
            desk.areas.call.assert_awaited_once_with("networks", "notice", {"id": first, "action": "skip"})
            await ui.release_name(BUS + ".UI")
            second = await issue()
            assert (await answer(ui, second)).message_type == MessageType.ERROR
            assert (await answer(plasma, second)).message_type == MessageType.METHOD_RETURN
            await plasma.release_name("org.freedesktop.Notifications")
            third = await issue()
            assert (await answer(plasma, third)).message_type == MessageType.ERROR
            assert (await answer(other, third)).message_type == MessageType.ERROR
            assert received == [(ui, first)]
            assert desk.areas.call.await_count == 2
            await plasma.request_name("org.kde.plasmashell")
            assert (await answer(other, first, "clips", "shelf")).message_type == MessageType.ERROR
            assert (await answer(plasma, first, "clips", "shelf")).message_type == MessageType.METHOD_RETURN
            await plasma.release_name("org.kde.plasmashell")
            assert (await answer(plasma, first, "clips", "shelf")).message_type == MessageType.ERROR
            assert desk.areas.call.await_count == 3
            await ui.request_name(BUS + ".UI")
            for action in ("alarm", "decide", "review"):
                assert (await answer(other, first, "devices", action)).message_type == MessageType.ERROR
                assert (await answer(ui, first, "devices", action)).message_type == MessageType.METHOD_RETURN
            assert desk.areas.call.await_count == 6
        finally:
            await desk.close()
            for client in clients:
                client.disconnect()

    with subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address=1"],
                          stdout=subprocess.PIPE, text=True) as daemon:
        try:
            address = daemon.stdout.readline().strip()
            assert address
            asyncio.run(asyncio.wait_for(check(address), 10))
        finally:
            daemon.terminate()


def test_replace_retires_previous_actions_and_close_forgets_id():
    async def check():
        desk = Desk(Mock())
        desk.notifications = Mock(call_notify=AsyncMock(return_value=19), call_close_notification=AsyncMock())
        desk.areas.call = AsyncMock(return_value={"ok": True})
        actions = [{"id": "skip", "title": "Not now"}]
        first = await desk.notice("networks", "Compare", "Check", actions, tag="one", timeout=0,
                                  urgent=True, resident=True)
        second = await desk.notice("networks", "Changed", "Again", actions, tag="one")
        calls = [c.args for c in desk.notifications.call_notify.call_args_list]
        assert [c[1] for c in calls] == [0, 19]
        assert calls[0][6]["urgency"].value == 2 and calls[0][7] == 0
        assert calls[0][6]["resident"].value
        assert first != second
        with pytest.raises(ControlError):
            await desk.act("notice", first, {"action": "skip"})
        desk._clicked(19, "skip")
        desk._clicked(19, "skip")
        await asyncio.gather(*desk.pending)
        desk.areas.call.assert_awaited_once_with("networks", "notice", {"id": second, "action": "skip"})
        await desk.notice("networks", "Done", "Result", tag="one", timeout=4000)
        assert desk.notifications.call_notify.call_args.args[1] == 19
        await desk.dismiss("one")
        desk.notifications.call_close_notification.assert_awaited_once_with(19)
        assert not desk.notice_actions and not desk.notification_ids and not desk.notice_tags

    asyncio.run(check())


@pytest.fixture
def host(monkeypatch):
    host = SimpleNamespace(bus=Mock(), notice=AsyncMock(return_value="issued"), ShowWindow=Mock())
    for area in (phone, power, arrivals, stick, networks):
        monkeypatch.setattr(area, "_host", host, raising=False)
    monkeypatch.setattr(phone, "_input_requests", {"one": ":1.3"})
    monkeypatch.setattr(phone, "_input_notices", {})
    monkeypatch.setattr(phone, "require_unlocked", AsyncMock())
    monkeypatch.setattr(phone, "_permission", AsyncMock(return_value="Saved"))
    return host


@pytest.mark.parametrize("owner,paired,enabled", [(False, True, False), (True, False, False), (True, True, True),
                                                (True, True, False)])
def test_trackpad_prompt_only_for_a_live_disabled_plugin(host, monkeypatch, owner, paired, enabled):
    data = {"devices": [{"name": "Test phone", "id": "one", "paired": paired, "reachable": True,
                         "permissions": {"input": enabled}}]}
    monkeypatch.setattr(phone, "from_daemon", AsyncMock(return_value=owner))
    monkeypatch.setattr(phone, "_snapshot", AsyncMock(return_value=data))
    asyncio.run(phone._input_prompts(data))
    phone._permission.assert_not_awaited()
    if not (owner and paired and not enabled):
        host.notice.assert_not_awaited()
        return
    assert [b["title"] for b in host.notice.call_args.args[3]] == ["Not now", "Allow"]
    request = {"id": "issued", "action": "allow"}
    asyncio.run(phone.act("notice", request))
    phone.require_unlocked.assert_awaited_once_with(host.bus)
    phone._permission.assert_awaited_once_with(data, {"id": "one", "name": "input", "enabled": True})
    with pytest.raises(ControlError):
        asyncio.run(phone.act("notice", request))


def test_stale_input_choice_cannot_enable_trackpad(host, monkeypatch):
    phone._input_notices["expired"] = ("one", 0)
    with pytest.raises(ControlError):
        asyncio.run(phone.act("notice", {"id": "expired", "action": "allow"}))
    phone._permission.assert_not_awaited()


def test_drive_insertion_never_mounts_or_opens(host, monkeypatch):
    monkeypatch.setattr(stick, "_media", {})
    monkeypatch.setattr(stick, "_drive", lambda device: ("/dev/test", "9", "uuid", "ext4", "Demo", 32000000000))
    monkeypatch.setattr(stick, "_mounted", lambda node: None)
    monkeypatch.setattr(stick, "state", lambda: {"mode": "Touch nothing"})
    monkeypatch.setattr(stick, "run", Mock(side_effect=AssertionError("must not mount")))
    monkeypatch.setattr(stick, "launch", Mock(side_effect=AssertionError("must not open")))
    asyncio.run(stick._plugged(None))
    _, title, text, buttons = host.notice.call_args.args
    assert (title, text) == ("Demo, 32 GB", "Found, not opened.")
    assert [b["id"] for b in buttons] == ["read"]


def test_readonly_drive_refuses_reuse_and_writable_mount(host, monkeypatch):
    import pyudev
    drive = ("/dev/test", "9", "uuid", "ext4", "Demo", 32000000000)
    monkeypatch.setattr(pyudev.Devices, "from_device_file", Mock(return_value=None))
    monkeypatch.setattr(stick, "_drive", lambda device: None)
    monkeypatch.setattr(stick, "run", Mock(return_value=Result(0, "", "")))
    monkeypatch.setattr(stick, "launch", Mock(return_value=Result(0, "", "")))
    with pytest.raises(ControlError):
        stick._open_drive(drive, True)
    stick.run.assert_not_called()
    monkeypatch.setattr(stick, "_drive", lambda device: drive)
    monkeypatch.setattr(stick, "_mounted", Mock(side_effect=[None, {"options": "rw,nosuid"}]))
    with pytest.raises(ControlError):
        stick._open_drive(drive, True)
    assert stick.run.call_args.args[0][-1] == "ro,nosuid,nodev,noexec,noload"
    stick.launch.assert_not_called()


def test_storage_warning_and_make_room(host, monkeypatch):
    monkeypatch.setattr(stick, "state", lambda: {"live": True})
    monkeypatch.setattr(arrivals, "require_unlocked", AsyncMock())
    monkeypatch.setattr(arrivals, "_space_notice", None)
    asyncio.run(arrivals._no_space("document.pdf", 18000000))
    assert host.notice.call_args.args[1:3] == ("The stick is full", "document.pdf was not saved. It needs 18 MB.")
    assert host.notice.call_args.kwargs["urgent"]
    asyncio.run(arrivals.act("notice", {"id": "issued", "action": "room"}))
    host.ShowWindow.assert_called_once_with("stick")


def test_headphone_route_and_battery_are_observed(host, monkeypatch):
    monkeypatch.setattr(networks, "run", Mock(return_value=Result(0, "bluez_output.00_11_22_33_44_55", "")))
    asyncio.run(networks._headphones({"name": "Earbuds", "id": "local/00:11:22:33:44:55", "charge": 64}))
    assert host.notice.call_args.args[2] == "64%. Sound goes there now."
    assert host.notice.call_args.kwargs["timeout"] == 3000
    asyncio.run(networks._headphones({"name": "Headphones", "id": "local/other"}))
    assert host.notice.call_args.args[2] == "Choose them in Sound."
    asyncio.run(power.act("low", {"percent": 12, "minutes": 25}))
    assert host.notice.call_args.args[2] == "About 25 minutes left. Plug in or save your work."
    assert host.notice.call_args.kwargs["urgent"]
