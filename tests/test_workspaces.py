"""Workspace IDs, clipboard ownership and reversible portable names. No live desktop required."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tigershell import loadout
from tigershell.areas import clips, workspaces
from tigershell.controls import ControlError, Controls


@pytest.fixture
def places(monkeypatch):
    rows = [{"id": "a", "name": "Home", "current": True}, {"id": "b", "name": "Reading", "current": False}]
    monkeypatch.setattr(workspaces, "_host", SimpleNamespace(bus=None), raising=False)
    monkeypatch.setattr(workspaces, "desktops", AsyncMock(side_effect=lambda bus: rows.copy()))
    return rows


@pytest.mark.parametrize("name", ["", "   ", "a" * 25, "line\nbreak", "a\u202eb", ["Home"], 2])
def test_refuse_invalid_workspace_names(name):
    with pytest.raises(ControlError):
        workspaces.checked_name(name)


def test_rename_only_current_and_keep_one(places, monkeypatch):
    rename = AsyncMock()
    monkeypatch.setattr(workspaces, "_rename", rename)
    asyncio.run(workspaces.act("name", {"id": "a", "name": "  Client: Delta "}))
    rename.assert_awaited_once_with("a", "Client: Delta")
    with pytest.raises(ControlError):
        asyncio.run(workspaces.act("name", {"id": "b", "name": "Work"}))
    places.pop()
    with pytest.raises(ControlError, match="at least one"):
        asyncio.run(workspaces.act("remove", {"id": "a"}))


def test_loadout_keeps_other_desktops_and_rejects_replacement_on_undo(places, monkeypatch, tmp_path):
    engine = loadout.Loadout(SimpleNamespace(controls=Controls()))
    monkeypatch.setattr(engine, "bus", asyncio.run)
    file = tmp_path / "study.toml"
    file.write_text('tiger_shell=1\n[workspaces]\nnames=["Study"]\n')
    _, before, after, _, changes = engine.preview(file)
    assert before["workspaces"]["names"] == ["Home", "Reading"]
    assert after["workspaces"]["names"] == ["Study", "Reading"]
    assert changes == ["Workspace names: Home, Reading → Study, Reading"]
    with pytest.raises(ControlError, match="list changed"):
        asyncio.run(workspaces.apply_names(["Home"], ["other-id"]))
    with pytest.raises(ControlError):
        loadout.validate({"tiger_shell": 1, "workspaces": {"names": []}}, engine.controls)


def test_restored_history_keeps_ids_on_login_and_does_not_store_text(places, monkeypatch, tmp_path):
    file = tmp_path / "clips.json"
    first, second = (clips._identity(v) for v in ("early", "later"))
    host = SimpleNamespace(bus=None, typing=SimpleNamespace(lock=asyncio.Lock()))
    monkeypatch.setattr(clips, "_host", host)
    monkeypatch.setattr(clips, "_FILE", file)
    monkeypatch.setattr(clips, "_meta", None)
    monkeypatch.setattr(clips, "_last", None)
    monkeypatch.setattr(clips, "_sequence", 1)
    monkeypatch.setattr(clips, "_processed", 0)
    monkeypatch.setattr(clips, "public_types", AsyncMock(return_value=["text/plain"]))
    menu = AsyncMock(return_value=[[]])
    monkeypatch.setattr(clips, "_call", menu)
    asyncio.run(clips._save({first: {"desktop": "a", "name": "Home", "pinned": True},
                             second: {"desktop": "b", "name": "Reading", "pinned": False}}))
    clips._meta = None
    assert not asyncio.run(clips.state())["clips"]
    menu.return_value = [["later", "early"]]
    clips._sequence += 1
    assert [c["id"] for c in asyncio.run(clips.state())["clips"]] == [first]
    assert [c["here"] for c in asyncio.run(clips.state(every=True))["clips"]] == [True, False]
    places[0]["current"], places[1]["current"] = False, True
    assert [c["id"] for c in asyncio.run(clips.state())["clips"]] == [second]
    asyncio.run(clips.move_workspace("a", places[1]))
    assert asyncio.run(clips.counts()) == {"b": 2}
    assert asyncio.run(clips.state())["clips"][0]["pinned"]
    assert "early" not in file.read_text() and "later" not in file.read_text()
    menu.reset_mock()
    monkeypatch.setattr(clips, "public_types", AsyncMock(side_effect=ControlError("Private")))
    assert not asyncio.run(clips.state(every=True))["clips"]
    menu.assert_not_awaited()
