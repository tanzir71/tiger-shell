"""Connection metadata on a simulated desktop bus, with no radio or real profiles."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from dbus_fast import Variant

from tigershell import connections as net
from tigershell.areas import networks
from tigershell.controls import ControlError

UID = "01234567-89ab-cdef-0123-456789abcdef"
KNOWN, NEW = "A4:2B:00:00:00:19", "E8:9F:00:00:00:C2"


def test_activation_requires_evidence(monkeypatch):
    events = []

    def log(args, timeout):
        assert "--boot" in args and "--unit=NetworkManager.service" in args
        assert UID in args[-1] and timeout == 2
        return SimpleNamespace(ok=True, output="\n".join(events))

    def event(message, micros):
        return json.dumps({"MESSAGE": message + " 'Home' (" + UID + ")", "__REALTIME_TIMESTAMP": str(micros)})

    monkeypatch.setattr(net, "run", log)
    assert net.activation(UID) is None
    assert net.activation("bad*") is None
    events.append(event("Activation: starting connection", 10_000_000))
    assert net.activation(UID)[1] is False
    events.append(event("policy: auto-activating connection", 9_800_000))
    assert net.activation(UID)[1] is True
    events[1] = event("policy: auto-activating connection", 1_000_000)
    assert net.activation(UID)[1] is False
    events[1] = "unavailable"
    assert net.activation(UID) is None


def test_reader_counts_distinct_names_and_checks_locks(monkeypatch):
    def ap(mac, name):
        return {net.NM + ".AccessPoint": {"Ssid": Variant("ay", name), "HwAddress": Variant("s", mac),
                                          "Flags": Variant("u", 0), "Strength": Variant("y", 90)}}

    objects = {"/wifi": {net.NM + ".Device.Wireless": {}}, "/profile": {net.PROFILE: {}},
               "/second": ap(NEW, b"Cafe"), "/third": ap("BB:00:00:00:00:02", b"Cafe"),
               "/hidden": ap("BB:00:00:00:00:03", b""),
               "/wired": {net.NM + ".Connection.Active": {"State": Variant("u", 2),
                          "Type": Variant("s", "802-3-ethernet"), "Uuid": Variant("s", "wired")}}}
    profile = {"connection": {"type": Variant("s", "802-11-wireless"), "uuid": Variant("s", UID)},
               "802-11-wireless": {"ssid": Variant("ay", b"Cafe")}, "802-11-wireless-security": {}}
    call = AsyncMock(side_effect=[(objects,), (profile,)])
    monkeypatch.setattr(net, "_call", call)
    overview = {}
    row, = asyncio.run(net.profiles(None, overview=overview))
    assert overview["hasWifi"] and overview["wifiCount"] == 1 and overview["wired"]["id"] == "wired"
    assert row["locked"] and row["locks"][NEW] is False
    assert [c.args[-1] for c in call.await_args_list] == ["GetManagedObjects", "GetSettings"]


def test_router_signal_remembers_only_the_approved_one():
    profile = dict(current=KNOWN, nearby={KNOWN: 67}, locked=True, active=True)
    record = {"routers": [KNOWN]}
    assert networks._comparison(profile, record, "") == {}
    profile.update(current="", nearby={NEW: 92}, locks={NEW: False}, active=False)
    assert networks._unknown(profile, record) == NEW
    assert networks._comparison(profile, record, NEW) == dict(known=KNOWN, signal="Good", newSignal="Very strong",
                                                              locked=True, newLocked=False)
    assert NEW not in str(record)
    profile["nearby"][KNOWN] = 15
    assert networks._unknown(profile, record) == ""


def test_live_times_survive_refresh_and_reset_on_disconnect(monkeypatch):
    profile = dict(id=UID, kind="wifi", name="Home", session="/a", ssid=b"Home", active=True, current=KNOWN,
                   auto=True, priority=0, nearby={KNOWN: 60}, last="Yesterday", pinned=KNOWN)
    device = dict(id="pair", name="Earbuds", kind="Headphones", active=True, powered=True, charge=0)
    monkeypatch.setattr(networks, "_load_live", AsyncMock(return_value=([profile], [device], [], True, True, {})))
    monkeypatch.setattr(networks.stick, "state", lambda: {"live": True, "saved": False})
    monkeypatch.setattr(networks, "_apply", AsyncMock())
    monkeypatch.setattr(networks, "_headphones", AsyncMock())
    monkeypatch.setattr(networks.settings, "write_private", Mock(side_effect=AssertionError))
    for name, value in dict(_prefs={"devices": {}, "wifi": {}}, _snapshot=None, _sessions={}, _previous=None,
                            _audio_ready=False, _connected=set(), _connected_at={}, _attempted=set(), _asked=set()).items():
        monkeypatch.setattr(networks, name, value)
    observed = Mock(side_effect=[None, ("17:02", True)])
    monkeypatch.setattr(net, "activation", observed)
    first = asyncio.run(networks._refresh())
    assert not first["wifi"][0]["automatic"] and first["wifi"][0]["since"] == ""
    assert first["devices"][0]["since"] == "" and first["devices"][0]["charge"] == 0
    device.update(active=False)
    asyncio.run(networks._refresh())
    observed.assert_called_once()
    device.update(active=True, charge=64)
    profile["session"] = "/b"
    after = asyncio.run(networks._refresh())
    assert after["wifi"][0]["automatic"] and after["wifi"][0]["since"] == "17:02"
    assert after["devices"][0]["charge"] == 64 and after["devices"][0]["since"]
    device.update(active=False, charge=101)
    last = asyncio.run(networks._refresh())
    assert not last["devices"][0]["since"] and last["devices"][0]["charge"] is None


@pytest.mark.parametrize("name,window", [("wifi", "connections.wifi"), ("bluetooth", "connections.bluetooth"),
                                         ("phone", "phone:pair")])
def test_menus_require_unlock_and_known_names(monkeypatch, name, window):
    host = SimpleNamespace(bus=object(), ShowWindow=Mock())
    monkeypatch.setattr(networks, "_host", host)
    unlocked = AsyncMock()
    monkeypatch.setattr(networks, "require_unlocked", unlocked)
    asyncio.run(networks.act("menu", {"name": name}))
    unlocked.assert_awaited_once_with(host.bus)
    with pytest.raises(ControlError):
        asyncio.run(networks.act("menu", {"name": "anything"}))
    host.ShowWindow.assert_called_once_with(window)


def test_router_change_during_review_is_refused(monkeypatch):
    monkeypatch.setattr(networks, "_host", SimpleNamespace(bus=None))
    monkeypatch.setattr(networks, "_prefs", {"wifi": {UID: {"ssid": "41", "routers": [KNOWN]}}})
    monkeypatch.setattr(networks, "require_unlocked", AsyncMock())
    profile = dict(id=UID, kind="wifi", ssid=b"A", current="", pinned=KNOWN, auto=True,
                   priority=0, active=False, nearby={"AB:00:00:00:00:00": 99})
    monkeypatch.setattr(networks, "_load_live", AsyncMock(return_value=([profile], [], [], True, True, {})))
    monkeypatch.setattr(net, "modify", AsyncMock())
    with pytest.raises(ControlError, match="router changed"):
        asyncio.run(networks._change("connect", {"id": UID, "router": NEW}))
    net.modify.assert_not_awaited()


def test_open_alternative_requires_an_explicit_choice_and_never_modifies_saved_profile(monkeypatch):
    host = SimpleNamespace(bus=None, ShowWindow=Mock())
    prefs = {"wifi": {UID: {"ssid": "41", "routers": [KNOWN]}}}
    monkeypatch.setattr(networks, "_host", host)
    monkeypatch.setattr(networks, "_prefs", prefs)
    monkeypatch.setattr(networks, "require_unlocked", AsyncMock())
    profile = dict(id=UID, kind="wifi", name="Cafe", ssid=b"A", current="", pinned=KNOWN, auto=True,
                   priority=0, active=False, nearby={NEW: 81}, locks={NEW: False}, locked=True,
                   locations={NEW: ("/adapter", "/access")})
    monkeypatch.setattr(networks, "_load_live", AsyncMock(return_value=([profile], [], [], True, True, {})))
    monkeypatch.setattr(net, "modify", AsyncMock())
    monkeypatch.setattr(net, "_call", AsyncMock())
    args = {"id": UID, "router": NEW}
    asyncio.run(networks._change("connect", args))
    host.ShowWindow.assert_called_once_with("connections:" + UID + "/" + NEW)
    net._call.assert_not_awaited()
    args["allowOpen"] = True
    asyncio.run(networks._change("connect", args))
    settings, device, access, options = net._call.await_args.args[-1]
    assert (device, access) == ("/adapter", "/access")
    assert options["persist"].value == "volatile"
    assert settings["connection"]["autoconnect"].value is False and settings["connection"]["permissions"].value
    assert settings["802-11-wireless"]["bssid"].value == bytes.fromhex(NEW.replace(":", ""))
    assert set(settings) == {"connection", "802-11-wireless"}
    profile["locks"][NEW] = True
    with pytest.raises(ControlError, match="lock changed"):
        asyncio.run(networks._change("connect", args))
    assert prefs["wifi"][UID]["routers"] == [KNOWN]
    net.modify.assert_not_awaited()
    net._call.assert_awaited_once()
