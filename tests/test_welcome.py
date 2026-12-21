"""First login must preserve other keyboards and distinguish RAM from stick space."""
import asyncio
from unittest.mock import AsyncMock

import pytest

from tigershell.areas import stick, welcome
from tigershell.controls import ControlError


def test_conflicting_keyboard_is_named_and_left_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(welcome, "_DESKTOP", str(tmp_path / "fcitx.desktop"))
    (tmp_path / "org.example.Other.desktop").write_text("[Desktop Entry]\nName=Other Keys\n")
    config = AsyncMock(return_value="/elsewhere/org.example.Other.desktop")
    monkeypatch.setattr(welcome, "_config", config)
    monkeypatch.setattr(welcome, "require_unlocked", AsyncMock())
    with pytest.raises(ControlError, match="Other Keys is active"):
        asyncio.run(welcome.act("keyboard", {"keyboard": "probhat"}))
    config.assert_awaited_once()
    assert config.await_args.args[0] == "kreadconfig6"
    config.reset_mock()
    asyncio.run(welcome.act("language", {"language": "bn"}))
    config.assert_awaited_once_with("kwriteconfig6", "plasma-localerc", "Translations", "LANGUAGE", "bn:en_US")


def test_try_keyboard_preserves_group_and_language(monkeypatch):
    config = AsyncMock(return_value="org.fcitx.Fcitx5.desktop")
    monkeypatch.setattr(welcome, "_config", config)
    monkeypatch.setattr(welcome, "require_unlocked", AsyncMock())
    before = [["keyboard-fr", "fr"], ["keyboard-us", ""]]
    after = before + [["m17n_bn_probhat", ""]]
    replies = AsyncMock(side_effect=[(True,), (after,), ("Work",), ("fr", before), (),
                                     ("fr", after), (), ("m17n_bn_probhat",)])
    monkeypatch.setattr(welcome, "_call", replies)
    result = asyncio.run(welcome.act("keyboard", {"keyboard": "probhat"}))
    assert result["keyboard"] == "probhat"
    config.assert_awaited_once()
    assert replies.await_args_list[4].args[-1] == ["Work", "fr", after]


@pytest.mark.parametrize("action, args", [("keyboard", {"keyboard": ["us"]}), ("keyboard", {}),
    ("language", {"keyboard": "us"}), ("language", {"language": "bn", "file": "x"}),
    ("keyboard", {"keyboard": "invalid"}), ("other", {"language": "bn"})])
def test_only_known_layouts_and_languages(action, args):
    with pytest.raises(ControlError):
        asyncio.run(welcome.act(action, args))


def test_welcome_uses_whole_medium_and_rounded_image_end(tmp_path, monkeypatch):
    part = tmp_path / "sdb1"
    part.mkdir()
    (tmp_path / "device").mkdir()
    (tmp_path / "device/vendor").write_text("Test\n")
    (tmp_path / "device/model").write_text("Disk   \n")
    (tmp_path / "size").write_text(str(2048 * 10000 + 128))
    (part / "partition").write_text("1")
    (part / "start").write_text("2048")
    (part / "size").write_text(str(2048 * 3000))
    monkeypatch.setattr(stick.shutil, "disk_usage", lambda path: type("Usage", (), {"total": 4000 * 1048576 + 1}))
    data = stick._medium_space(part)
    assert data["name"].startswith("Test Disk, ")
    assert data["free"] == 5999 * 1048576
    assert not data["hasStorage"]
    assert stick._medium_space(tmp_path / "missing") == {}
