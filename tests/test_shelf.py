"""The island holds file references in the desk session, separately from Klipper."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell.areas import clips, workspaces
from tigershell.controls import ControlError


@pytest.fixture
def places(monkeypatch, tmp_path):
    rows = [{"id": "a", "name": "Home", "current": True}, {"id": "b", "name": "Reading", "current": False}]
    host = SimpleNamespace(bus=None, Changed=Mock(), areas=SimpleNamespace(call=AsyncMock(return_value={"ok": True})))
    monkeypatch.setattr(clips, "_host", host)
    monkeypatch.setattr(clips, "_shelf", {})
    monkeypatch.setattr(clips, "_meta", {})
    monkeypatch.setattr(clips, "_processed", 0)
    monkeypatch.setattr(clips, "_FILE", tmp_path / "clips.json")
    monkeypatch.setattr(clips, "require_unlocked", AsyncMock())
    monkeypatch.setattr(clips, "public_types", AsyncMock(side_effect=ControlError("Private")))
    monkeypatch.setattr(clips, "_call", AsyncMock())
    monkeypatch.setattr(workspaces, "desktops", AsyncMock(return_value=rows))
    return rows


def shelf(action, **args):
    return asyncio.run(clips.act("shelf", {"action": action, **args}))


def test_three_files_in_another_workspace(places, tmp_path):
    folder = tmp_path / "Downloads"
    folder.mkdir()
    paths = [folder / name for name in ("One.txt", "Two # 25%.txt", "তিন.txt")]
    for path in paths:
        path.write_bytes(b"example")
    urls = [p.as_uri() for p in paths]
    shelf("add", urls=urls)
    shelf("add", urls=urls[:1])
    data = asyncio.run(clips.state())
    assert [row["name"] for row in data["shelf"]] == [p.name for p in paths]
    assert all(row["from"] == "Downloads" and row["size"] == 7 and row["there"] for row in data["shelf"])
    assert str(tmp_path) not in json.dumps(data)
    assert not clips._FILE.exists() and not data["clips"]
    clips._call.assert_not_awaited()
    ids = [row["id"] for row in data["shelf"]]
    places[0]["current"], places[1]["current"] = False, True
    assert not asyncio.run(clips.state())["shelf"] and shelf("list")["otherShelves"]
    with pytest.raises(ControlError):
        shelf("drag", ids=ids)
    assert shelf("list", every=True)["shelf"] == data["shelf"]
    assert shelf("drag", every=True, ids=ids)["urls"] == urls
    assert shelf("drag", every=True, ids=ids[1:2])["urls"] == urls[1:2]
    asyncio.run(clips.move_workspace("a", places[1]))
    assert all(row["workspace"] == "Reading" for row in shelf("list")["shelf"])
    assert shelf("send", ids=ids, phone="paired")["ok"]
    clips._host.areas.call.assert_awaited_once_with("phone", "send", {"id": "paired", "files": list(map(str, paths))})
    shelf("remove", ids=ids[1:])
    assert len(shelf("list")["shelf"]) == 1
    clips.bind(clips._host)
    assert not shelf("list", every=True)["shelf"]
    assert all(p.read_bytes() == b"example" for p in paths)


def test_moved_replaced_or_locked_files(places, tmp_path, monkeypatch):
    path = tmp_path / "notes.txt"
    path.write_text("old")
    shelf("add", urls=[path.as_uri()])
    key = shelf("list")["shelf"][0]["id"]
    path.write_text("more")
    assert shelf("list")["shelf"][0]["size"] == 4
    launch = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(clips, "launch", launch)
    shelf("open", ids=[key])
    launch.assert_called_once_with(["xdg-open", path.as_uri()])
    path.rename(tmp_path / "moved.txt")
    assert not shelf("list")["shelf"][0]["there"]
    path.write_text("different")
    assert not shelf("list")["shelf"][0]["there"]
    for action in ("open", "send", "drag"):
        with pytest.raises(ControlError, match="no longer there"):
            shelf(action, ids=[key])
    clips._host.areas.call.assert_not_awaited()
    assert launch.call_count == 1
    shelf("add", urls=[path.as_uri()])
    assert len(shelf("list")["shelf"]) == 1
    new = shelf("list")["shelf"][0]
    assert new["id"] != key and new["there"]
    clips.require_unlocked.side_effect = ControlError("Locked")
    for action in ("add", "list", "open", "drag", "send", "remove"):
        with pytest.raises(ControlError, match="Locked"):
            shelf(action, ids=[new["id"]], urls=[path.as_uri()])


def test_only_ordinary_local_files_and_no_launchers(places, tmp_path, monkeypatch):
    path = tmp_path / "example.desktop"
    path.write_bytes(b"example")
    link = tmp_path / "link"
    link.symlink_to(path)
    for bad in (link.as_uri(), tmp_path.as_uri(), "file://other/name", "https://example.org",
                "file:relative", "file:///tmp/%00", "file:///tmp/%ff", "file:///missing", 1):
        with pytest.raises(ControlError):
            shelf("add", urls=[path.as_uri(), bad])
        assert not shelf("list")["shelf"]
    shelf("add", urls=[path.as_uri()])
    monkeypatch.setattr(clips, "launch", Mock())
    with pytest.raises(ControlError, match="Files"):
        shelf("open", ids=[shelf("list")["shelf"][0]["id"]])
    disguised = tmp_path / "notes.txt"
    disguised.write_bytes(b"#!/bin/sh")
    shelf("add", urls=[disguised.as_uri()])
    with pytest.raises(ControlError, match="Files"):
        shelf("open", ids=[shelf("list")["shelf"][-1]["id"]])
    clips.launch.assert_not_called()
