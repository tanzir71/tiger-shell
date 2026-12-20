"""Dock art, launchers and file counters. The desktop itself is exercised by states/R3.sh."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from xml.etree import ElementTree

import pytest

from tigershell import dock, paths
from tigershell.areas import phone, setup
from tigershell.controls import ControlError
from tigershell.run import Result


def test_marks_share_a_slot_and_come_from_the_theme():
    for theme in ("monsoon", "padma", "jonaki", "neel"):
        path = paths.THEMES / "out" / theme / "plasma" / ("Tiger" + theme.title()) / "widgets/tasks.svg"
        svg = ElementTree.parse(path).getroot()
        by_id = {item.get("id"): item for item in svg.iter() if item.get("id")}
        for state in ("normal", "focus", "attention", "minimized", "progress", "hover", "multiple", "keyboard", "failed"):
            assert state + "-center" in by_id and state + "-bottom" in by_id
        assert len(by_id["multiple-bottom"]) == 3  # transparent frame and two dots
        assert by_id["normal-bottom"][1].get("width") == "4"
        assert by_id["focus-bottom"][1].get("width") == "12"
        assert by_id["progress-bottom"][1].get("height") == "2"


def test_missing_desktop_ids_are_still_resolvable(tmp_path, monkeypatch):
    fallback = paths.PLASMA / "fallback"
    monkeypatch.setattr(paths, "STATE", tmp_path / "data/tigershell")
    monkeypatch.setenv("XDG_DATA_DIRS", f"{tmp_path}:{fallback}")
    monkeypatch.setattr(setup, "which", lambda app: app)
    assert set(setup.missing_apps()) == set(setup.DOCK.values())
    real = tmp_path / "applications"
    real.mkdir()
    for name, key in setup.DOCK.items():
        filename = key + ".desktop"
        text = (fallback / "applications" / filename).read_text()
        assert f"Exec=desk app missing-{name}\n" in text and "NoDisplay=true" in text
        (real / filename).touch()
    assert not setup.missing_apps()
    monkeypatch.setattr(setup, "which", lambda app: None if app == "keepassxc" else app)
    assert setup.missing_apps() == [setup.DOCK["vault"]]


def test_software_search_only_after_confirmation(monkeypatch):
    monkeypatch.setattr(dock, "which", lambda name: "/usr/bin/plasma-discover")
    monkeypatch.setattr(dock, "run", Mock(return_value=Result(1, "", "")))
    monkeypatch.setattr(dock, "launch", Mock(return_value=Result(0, "", "")))
    dock.open_app("missing-vault")
    dock.launch.assert_not_called()
    dock.run.return_value = Result(0, "", "")
    dock.open_app("missing-vault")
    dock.launch.assert_called_once_with(["/usr/bin/plasma-discover", "--search", "Vault"])


def test_launch_failure_is_short_lived_and_uses_pinned_names(monkeypatch):
    host = SimpleNamespace(notice=AsyncMock(), notice_actions={})
    monkeypatch.setattr(setup, "_host", host)
    monkeypatch.setattr(setup, "_failure", ("", 0))
    monkeypatch.setattr(setup, "missing_apps", lambda: [])
    monkeypatch.setattr(setup, "monotonic", lambda: 5)
    with pytest.raises(ControlError):
        asyncio.run(setup.act("failed", {"name": "not a pin"}))
    host.notice.assert_not_awaited()
    asyncio.run(setup.act("failed", {"name": "slate"}))
    host.notice.assert_awaited_once()
    assert setup.state()["failed"] == setup.DOCK["slate"]
    monkeypatch.setattr(setup, "monotonic", lambda: 15)
    assert not setup.state()["failed"]


def test_phone_progress_uses_the_actual_file_count(monkeypatch):
    monkeypatch.setattr(phone, "_outgoing", {"link": ("Phone", 25)})
    monkeypatch.setattr(phone, "_totals", {"link": 25})
    monkeypatch.setattr(phone, "_call", AsyncMock(side_effect=[9, ControlError("Offline"), 0]))
    asyncio.run(phone._progress())
    assert phone.transfer_status() == {"files": 25, "remaining": 9, "percent": 64}
    asyncio.run(phone._progress())
    assert phone.transfer_status() == {"unknown": True}
    asyncio.run(phone._progress())
    assert phone.transfer_status() == {} and not phone._totals
