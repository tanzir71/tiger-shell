"""Device popup tests use local doubles for the bus, radios and power daemon."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from dbus_fast import Message, MessageType

from tigershell.areas import pairing, power
from tigershell.controls import ControlError

DEVICE = "/org/bluez/hci0/dev_00_11_22_33_44_55"


@pytest.fixture
def session(monkeypatch):
    for area in (pairing, power):
        monkeypatch.setattr(area, "_host", SimpleNamespace(bus=Mock()))
        monkeypatch.setattr(area, "require_unlocked", AsyncMock())
    monkeypatch.setattr(pairing, "_current", None)
    monkeypatch.setattr(power, "_cookie", None)
    monkeypatch.setattr(power, "run", Mock(return_value=SimpleNamespace(
        ok=True, output="* balanced:\n  Driver: dummy\n  other:\n  power-saver:\n")))


def test_only_offered_profiles(session):
    assert asyncio.run(power.state()) == {
        "profiles": ["power-saver", "balanced"], "selected": "balanced", "awake": False}
    with pytest.raises(ControlError):
        asyncio.run(power.act("profile", {"id": "performance"}))
    assert all(call.args[0][1] == "list" for call in power.run.call_args_list)
    asyncio.run(power.act("profile", {"id": "power-saver"}))
    power.run.assert_any_call(["powerprofilesctl", "set", "power-saver"], timeout=5)
    power.run.return_value.ok = False
    assert power._profiles() == ([], "")


def test_only_release_our_screen_inhibitor(session, monkeypatch):
    call = AsyncMock(side_effect=[[29], []])
    monkeypatch.setattr(power, "_call", call)
    for enabled in (False, True, True, False, False):
        assert asyncio.run(power.act("awake", {"enabled": enabled}))["awake"] is enabled
    assert [item.args[4] for item in call.call_args_list] == ["Inhibit", "UnInhibit"]
    assert call.call_args.args[-2:] == ("u", [29])
    with pytest.raises(ControlError):
        asyncio.run(power.act("awake", {"enabled": 1}))


def request(member, signature, *args, device=DEVICE, sender=":1.7"):
    return Message(path=pairing._AGENT, interface=pairing._INTERFACE, member=member,
                   signature=signature, body=[device, *args], sender=sender, serial=1)


def test_code_only_for_selected_device_and_caller(session):
    pair = pairing._current = pairing.Pairing(DEVICE)
    pair.owner = ":1.7"
    for message in (request("DisplayPasskey", "ouq", 42, 0, sender=":1.8"),
                    request("RequestAuthorization", "o", device=DEVICE[:-1] + "6"),
                    request("RequestConfirmation", "ou", 1000000),
                    request("DisplayPinCode", "os", "unexpected")):
        assert pair.receive(message).message_type == MessageType.ERROR
    assert pair.mode == "waiting"
    assert pair.receive(request("DisplayPasskey", "ouq", 4212, 0)).message_type == MessageType.METHOD_RETURN
    assert pairing.state() == {"busy": True}
    with pytest.raises(ControlError):
        asyncio.run(pairing.act("check", {"ticket": "unknown"}))
    result = asyncio.run(pairing.act("check", {"ticket": pair.ticket}))
    assert (result["mode"], result["code"]) == ("display", "004212")


@pytest.mark.parametrize("accept", [True, False])
def test_confirmation_requires_a_decision(session, accept):
    pair = pairing._current = pairing.Pairing(DEVICE)
    pair.owner, pair.bus = ":1.7", Mock()
    args = {"ticket": pair.ticket, "accept": accept}
    assert pair.receive(request("RequestConfirmation", "ou", 12)) is True
    assert pair.mode == "confirm" and pair.code == "000012"
    assert pair.receive(request("RequestAuthorization", "o")).message_type == MessageType.ERROR
    with pytest.raises(ControlError):
        asyncio.run(pairing.act("confirm", dict(args, accept="yes")))
    pair.bus.send.assert_not_called()
    asyncio.run(pairing.act("confirm", args))
    assert pair.bus.send.call_args.args[0].message_type == (
        MessageType.METHOD_RETURN if accept else MessageType.ERROR)
    assert not pair.code and not pair.pending
    with pytest.raises(ControlError):
        asyncio.run(pairing.act("confirm", args))


def test_close_before_pairing_starts(session, monkeypatch):
    connect = Mock()
    monkeypatch.setattr(pairing, "MessageBus", connect)

    async def close():
        with pytest.raises(ControlError):
            await pairing.act("begin", {"device": "/other"})
        job = await pairing.act("begin", {"device": DEVICE})
        await pairing.act("cancel", {"ticket": job["ticket"]})
        await asyncio.gather(pairing._current.task, return_exceptions=True)
        assert pairing.state() == {"busy": False}
        assert pairing._current.mode == "done"

    asyncio.run(close())
    connect.assert_not_called()


def test_caller_specific_agent_lifetime(session, monkeypatch):
    bus = Mock(call=AsyncMock(return_value=SimpleNamespace(message_type=MessageType.METHOD_RETURN)))
    monkeypatch.setattr(pairing, "MessageBus", Mock(return_value=SimpleNamespace(connect=AsyncMock(return_value=bus))))
    call = AsyncMock(side_effect=[[":1.7"], [], [], []])
    monkeypatch.setattr(pairing, "_call", call)
    pair = pairing.Pairing(DEVICE)
    asyncio.run(pair.run())
    assert [item.args[4] for item in call.call_args_list] == [
        "GetNameOwner", "RegisterAgent", "Connect", "UnregisterAgent"]
    message = bus.call.call_args.args[0]
    assert (message.member, message.destination, message.path) == ("Pair", ":1.7", DEVICE)
    assert pair.done and not pair.code and not pair.problem
    bus.disconnect.assert_called_once()
