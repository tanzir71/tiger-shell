"""Local device, storage and connection names for the control centre."""
import asyncio
from types import SimpleNamespace

import pytest

from tigershell.areas import panel, stick
from tigershell.controls import ControlError
from tigershell.stick import format_size, space_used


def test_decimal_sizes_and_warnings():
    assert format_size(0) == "0 B"
    assert format_size(999_999) == "1 MB"
    assert format_size(12_500_000) == "13 MB"
    assert space_used(71_800_000_000, 1_081_100_000_000) == "72 GB of 1.1 TB used"
    assert space_used(56_900_000_000, 60_000_000_000) == "57 of 60 GB used"
    for total, free, expected in [(60, 3.1, True), (100, 5, False), (1000, 49, True), (1000, 50, False)]:
        data = stick._space(SimpleNamespace(total=total * 10**9, free=int(free * 1e9),
                                            used=int((total - free) * 1e9)))
        assert data["low"] == expected
        assert data["freeLabel"] == f"{free} GB left"


def test_show_locked_only_for_encrypted_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(stick, "_blocks", tmp_path)
    mount = "/run/live/persistence/test"
    mounts = [f"10 1 7:1 / {mount} rw - ext4 /dev/test rw", "11 1 7:2 / /other rw - ext4 /dev/other rw"]
    upper = ("", mount + "/upper")
    for device in ("7:2", "7:1"):
        path = tmp_path / device / "dm/uuid"
        path.parent.mkdir(parents=True)
        path.write_text("CRYPT-test")
        assert stick._encrypted(mounts, upper) == (device == "7:1")


def test_card_names_preserve_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "_sys", tmp_path)
    usb = tmp_path / "devices/usb1/adapter"
    usb.mkdir(parents=True)
    card = tmp_path / "net/test1"
    card.mkdir(parents=True)
    (card / "device").symlink_to(usb, target_is_directory=True)
    assert panel.cards("Interface test0\n type managed\n ssid Home\n"
                       "Interface test1\n type managed\nInterface ../test\nInterface ..") == [
        {"name": "test0", "label": "Built in", "listening": False, "text": "Online"},
        {"name": "test1", "label": "USB adapter", "listening": False, "text": "Not connected"}]


def test_rfkill_and_active_names(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "_sys", tmp_path)
    for index, kind in enumerate(("wlan", "bluetooth", "wlan")):
        radio = tmp_path / "rfkill" / f"rfkill{index}"
        radio.mkdir(parents=True)
        (radio / "type").write_text(kind)
        (radio / ("hard" if index == 0 else "soft")).write_text("1")
    present, blocked = panel._hardware()
    assert blocked == {"wifi": "hard", "bluetooth": "soft"}
    values = {key: {"title": key, "value": "on"} for key in panel._TILES}
    networks = {key: [{"active": False, "name": "Old"}, {"active": True, "name": name}]
                for key, name in (("wifi", "Home"), ("devices", "Phone"), ("vpns", "Work"))}
    assert [tile["subtitle"] for tile in panel._tiles(values, present, {}, networks)] == [
        "Home", "Phone", "Work", "On"]
    assert panel._tiles(values, present, {}, {})[0]["subtitle"] == "Not connected"


def test_wired_without_radios_or_brightness(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, "_sys", tmp_path)
    port = tmp_path / "net/test"
    (port / "device").mkdir(parents=True)
    (port / "type").write_text("1")
    (port / "carrier").write_text("1")

    def read(key):
        if key in ("wifi", "bluetooth"):
            pytest.fail("Do not wait on a radio command without a radio")
        if key in ("sound.mic", "screen.brightness", "wifi.cards"):
            raise ControlError("No device")
        return {"value": "off" if key == "vpn" else "41"}

    async def area(name, *args):
        if name == "networks":
            raise ControlError("Offline")
        return {"value": "on"}

    host = SimpleNamespace(controls=SimpleNamespace(get=read, why=lambda key: {}, entry=lambda key: {"title": key}),
                           areas=SimpleNamespace(modules={"xray"}, call=area))
    monkeypatch.setattr(panel, "_host", host)
    monkeypatch.setattr(stick, "state", lambda: {"live": False, "saved": True})
    result = asyncio.run(panel.state())
    assert [(row["title"], row["subtitle"]) for row in result["tiles"]] == [
        ("Wired", "Connected"), ("vpn", "Off")]
    assert result["sliders"] == ["sound.volume"]
    assert not result["cards"] and result["xray"]
