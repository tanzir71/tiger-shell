"""Watch display and local history only. No device checks or network activity."""
import asyncio
import json
from unittest.mock import AsyncMock, Mock
from types import SimpleNamespace

import pytest

pytest.importorskip("dbus_fast")
from tigershell.areas import devices
from tigershell.controls import ControlError


@pytest.fixture
def home(monkeypatch, tmp_path):
    entry = {"name": "Laptop", "address": "192.0.2.3", "first": "2026-12-02T12:00:00",
             "last": "2026-12-03T12:00:00", "label": "", "maker": "Maker"}
    rows = {"00:00:00:00:00:01": entry,
            "00:00:00:00:00:02": dict(entry, introduced=True, count=3, last="2026-12-02T14:00:00")}
    monkeypatch.setattr(devices, "_records", {"home": rows, "other": {"00:00:00:00:00:01": entry.copy()}})
    monkeypatch.setattr(devices, "_scope", {"name": "Home", "uuid": "home", "mine": True, "token": "current"})
    monkeypatch.setattr(devices, "_dirty", asyncio.Event())
    monkeypatch.setattr(devices, "_host", SimpleNamespace(bus=None, Changed=Mock()), raising=False)
    monkeypatch.setattr(devices, "_FILE", tmp_path / "devices.json")
    monkeypatch.setattr(devices, "_sync", AsyncMock())
    monkeypatch.setattr(devices, "_recent", {})
    monkeypatch.setattr(devices, "require_unlocked", AsyncMock())
    monkeypatch.setattr(devices.recipes, "marked", lambda: True)
    monkeypatch.setattr(devices.networks, "_temporary", lambda: False)
    return rows


def test_newest_unknown_first_and_name_recognizes_it(home):
    new, known = asyncio.run(devices.state())["devices"]
    assert new["isNew"] and new["count"] == 3
    assert not known["isNew"] and known["count"] == 1
    asyncio.run(devices.act("save", {"token": "current", "mac": new["mac"], "label": "Kitchen"}))
    assert devices._load()["home"][new["mac"]]["label"] == "Kitchen"
    assert not any(r["isNew"] for r in asyncio.run(devices.state())["devices"])


def test_forget_requires_the_same_connection_and_only_forgets_one_entry(home):
    mac = next(iter(home))
    with pytest.raises(ControlError):
        asyncio.run(devices.act("forget", {"token": "old", "mac": mac}))
    assert mac in home
    asyncio.run(devices.act("forget", {"token": "current", "mac": mac}))
    data = json.loads(devices._FILE.read_text(encoding="utf-8"))
    assert mac not in data["home"] and len(data["home"]) == 1 and mac in data["other"]


def test_failed_forget_keeps_the_name(home, monkeypatch):
    monkeypatch.setattr(devices, "_save", Mock(side_effect=OSError()))
    mac = next(iter(home))
    with pytest.raises(ControlError):
        asyncio.run(devices.act("forget", {"token": "current", "mac": mac}))
    assert home[mac]["name"] == "Laptop"


def test_large_network_refuses_before_approval(home, monkeypatch):
    devices._scope["tooLarge"] = True
    monkeypatch.setattr(devices, "_repeat", AsyncMock())
    monkeypatch.setattr(devices, "_checks", None)
    with pytest.raises(ControlError, match="more than 256"):
        asyncio.run(devices.act("checks", {"token": "current", "enabled": True}))
    devices._repeat.assert_not_called()


def test_no_history_while_switching_networks(home):
    devices._dirty.set()
    snapshot = asyncio.run(devices.state())
    assert not snapshot["mine"] and not snapshot["devices"]
