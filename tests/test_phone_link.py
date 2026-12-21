"""Phone activation and lockout with disposable homes and local input records."""
import asyncio
from unittest.mock import AsyncMock, Mock
from types import SimpleNamespace

import pytest

from tigershell import activation, paths, phone_link
from tigershell.areas import phone
from tigershell.controls import ControlError


@pytest.fixture
def desk(monkeypatch, tmp_path):
    for attr in ("CONFIG", "STATE", "LIB"):
        monkeypatch.setattr(paths, attr, tmp_path / attr)
    monkeypatch.setattr(paths, "runtime", lambda: tmp_path)
    monkeypatch.setattr(phone_link, "FILE", paths.CONFIG / "phone-link")
    monkeypatch.setattr(phone_link, "INPUTS", tmp_path / "input")
    phone_link.INPUTS.write_text("N: Power Button\nH: Handlers=kbd event0\n")
    monkeypatch.setattr(phone, "_CMDLINE", tmp_path / "cmdline")
    phone._CMDLINE.write_text("boot=live")
    monkeypatch.setattr(phone, "_host", SimpleNamespace(bus=None, areas=SimpleNamespace(modules={}), ShowWindow=Mock()))
    for name in ("require_unlocked", "_first_start", "_call", "_stop", "_permission"):
        monkeypatch.setattr(phone, name, AsyncMock())
    monkeypatch.setattr(phone, "_running", AsyncMock(return_value=True))
    monkeypatch.setattr(phone, "_snapshot", AsyncMock(return_value={"devices": [
        dict(id="a", paired=True, reachable=True, permissions={"input": True})]}))
    monkeypatch.setattr(phone, "_dirty", asyncio.Event())
    monkeypatch.setattr(phone, "_lock", asyncio.Lock())
    monkeypatch.setattr(phone, "_question", {})
    monkeypatch.setattr(phone, "_pending_off", False)
    monkeypatch.setattr(phone, "_outgoing", {})
    return tmp_path


@pytest.mark.parametrize("cmdline,auto", [("boot=live", True), ("boot=live", False),
                                          ("noautomount", True), ("noautomount toram", False)])
def test_only_pair_or_explicit_enable_starts(desk, cmdline, auto):
    phone._CMDLINE.write_text(cmdline)
    marker = desk / "phone-requested"
    async def run():
        assert not (await phone.state())["link"]
        await phone.act("open", {})
        phone._running.assert_not_called()
        assert not marker.exists()
        phone_link.save(start=auto)
        phone._running.return_value = False
        await phone.act("pair", {})
        assert marker.exists() == ("noautomount" in cmdline or not auto)
        assert phone._call.await_args.args[2] == "StartServiceByName"
        phone_link.save(pairedOnce=True, savedName="Test")
        await phone.act("link", {"enabled": False})
        assert not marker.exists()
        assert phone_link.preferences() == dict(link=False, pairedOnce=True, start=auto, savedName="Test")
        phone._stop.assert_awaited_once()
        with pytest.raises(ControlError):
            await phone.act("link", {"enabled": "false"})
    asyncio.run(run())


@pytest.mark.parametrize("action", ["link", "permission"])
def test_last_input_can_cancel_or_attach_a_keyboard(desk, action):
    phone_link.save(link=True)
    args = {"enabled": False, "name": "input", "id": "a"}
    async def run():
        assert (await phone.act(action, args))["alone"]
        phone._permission.assert_not_awaited()
        assert phone_link.enabled()
        await phone.act("resume", {})
        assert not phone._question
        phone_link.INPUTS.write_text("N: USB keyboard\nH: Handlers=kbd event2")
        assert (await phone.act(action, args))["ok"]
        assert phone_link.enabled() == (action == "permission")
    asyncio.run(run())


def test_pending_transfer_and_force(desk):
    phone_link.save(link=True)
    phone._outgoing["a"] = 2
    phone._running.return_value = False
    assert asyncio.run(phone.act("link", {"enabled": False}))["busy"]
    assert phone_link.enabled() and phone._pending_off
    asyncio.run(phone.act("link", {"enabled": False, "now": True}))
    assert not phone_link.enabled() and not phone._pending_off


def test_package_gate_and_personal_override(desk):
    paths.LIB.mkdir()
    (paths.LIB / "phone-start").touch()
    activation._phone_gate(False)
    overrides = sorted(desk.rglob("org.kde.kdeconnect.*"))
    assert len(overrides) == 2 and all("phone-start" in f.read_text() for f in overrides)
    overrides[0].write_text("mine")
    activation._phone_gate(True)
    assert overrides[0].read_text() == "mine" and not overrides[1].exists()
