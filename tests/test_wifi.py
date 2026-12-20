"""Wi-Fi popup operations. All network and browser calls stay in local test doubles."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from dbus_fast import Variant

from tigershell import wifi
from tigershell.areas import networks
from tigershell.controls import ControlError


def test_hidden_profile_is_private_and_never_autojoins():
    for password in ("", "example only"):
        data = wifi._hidden_profile("Café", password, "visitor")
        assert data["connection"]["permissions"].value == ["user:visitor:"]
        assert data["connection"]["autoconnect"].value is False
        assert data["802-11-wireless"]["ssid"].value == "Café".encode()
        assert data["802-11-wireless"]["hidden"].value
        assert ("802-11-wireless-security" in data) == bool(password)
        if password:
            assert data["802-11-wireless-security"]["psk-flags"].value == 1
    for name, password in (("🟠" * 9, ""), ("", ""), ("Name", "short"), ("a\0b", "")):
        with pytest.raises(ControlError):
            wifi._hidden_profile(name, password, "visitor")


def test_hidden_join_uses_only_a_managed_radio(monkeypatch):
    def device(kind, managed):
        return [{"DeviceType": Variant("u", kind), "Managed": Variant("b", managed)}]

    request = AsyncMock(side_effect=[[["/wired", "/off", "/wireless"]], device(1, True), device(2, False),
                                     device(2, True), ["/profile", "/active", {}]])
    monkeypatch.setattr(wifi, "_call", request)
    response = asyncio.run(wifi.hidden(None, {"name": "Test", "password": "example only"}, True))
    assert response == {"ok": True, "device": "/wireless", "active": "/active"}
    method, signature, body = request.call_args.args[-3:]
    assert method == "AddAndActivateConnection2"
    assert signature == "a{sa{sv}}ooa{sv}"
    assert body[1:3] == ["/wireless", "/"]
    assert body[3]["persist"].value == "memory"


@pytest.mark.parametrize("status,url", [(4, "http://test.invalid/"), (2, "file:///tmp/example"),
                                         (2, "http://somebody@test.invalid"), (2, "--profile")])
def test_portal_requires_current_network_and_web_url(monkeypatch, status, url):
    monkeypatch.setattr(wifi, "_call", AsyncMock(return_value=[{
        "Connectivity": Variant("u", status), "ConnectivityCheckUri": Variant("s", url)}]))
    start = Mock()
    monkeypatch.setattr(wifi, "launch", start)
    with pytest.raises(ControlError):
        asyncio.run(wifi.sign_in(None))
    start.assert_not_called()


def test_portal_notice_once_per_network_and_recheck_before_open(monkeypatch):
    async def exercise():
        host = SimpleNamespace(notice=AsyncMock(return_value="test-id"))
        monkeypatch.setattr(networks, "_host", host)
        monkeypatch.setattr(networks, "_portal_notice", None)
        monkeypatch.setattr(networks, "_snapshot", {"wifi": [{"id": "test", "active": True}]})
        props = {"Connectivity": Variant("u", 2), "ConnectivityCheckUri": Variant("s", "http://test.invalid/")}
        monkeypatch.setattr(wifi, "_call", AsyncMock(return_value=[props]))
        start = Mock(return_value=SimpleNamespace(ok=True))
        monkeypatch.setattr(wifi, "launch", start)
        await networks._check_portal()
        await networks._check_portal()
        host.notice.assert_awaited_once()
        start.assert_not_called()
        await wifi.sign_in(None)
        start.assert_called_once_with(["firefox-esr", "--new-window", "http://test.invalid/"])
        props["Connectivity"] = Variant("u", 4)
        await networks._check_portal()
        assert networks._portal_notice is None
    asyncio.run(exercise())
