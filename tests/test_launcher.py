"""Launcher checks use a private index and never change a control or open an app."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
import yaml

from tigershell import find, paths
from tigershell.areas import cheats, tools
from tigershell.areas import find as service
from tigershell.calculator import calculate
from tigershell.controls import ControlError


@pytest.fixture
def index(tmp_path, monkeypatch):
    phrases = yaml.safe_load((paths.REGISTRY / "intents.yaml").read_text(encoding="utf-8"))
    apps = {p["to"] for p in phrases if p["to"].startswith("app:")}
    monkeypatch.setattr(find, "_desktop_files", lambda: [find.Entry(k, "App", k, "", "") for k in apps])
    monkeypatch.setattr(find, "_notes", lambda: [])
    monkeypatch.setattr(tools, "_packages", lambda: set())
    monkeypatch.setattr(cheats, "_MINE", tmp_path / "mine.yaml")
    return find.Index()


def test_intents_and_spellings(index):
    phrases = yaml.safe_load((paths.REGISTRY / "intents.yaml").read_text(encoding="utf-8"))
    assert len(phrases) == 60 and sum("bn" in row for row in phrases) == 10
    for row in phrases:
        key = row["to"] + (":" + row["value"] if "value" in row else "")
        for lang in ("say", "bn"):
            if lang in row:
                assert index.search(row[lang], mine=True)[0]["id"] == key
    assert index.near("firmwear")["word"] == "firmware"


def test_catalogue_questions(index):
    rows, jobs, _, questions = tools.catalogue_data()
    for job in jobs:
        assert sum(any(job["id"] in rows[k]["jobs"] for k in q["tools"]) for q in questions) >= 2
    for q in questions:
        result = index.search(q["say"].replace("'", "’") + "?", mine=False)
        assert [r["id"][5:] for r in result if r["id"].startswith("tool:")][:len(q["tools"])] == q["tools"], q


def test_prefixes_and_personal_lines(index):
    assert index.search("list open ports")[0]["preview"]["command"] == "ss -l"
    for query, kind in (("> ls -a", "Command"), ("? files", "Cheat-sheet"), ("= 1/2", "Sum"),
                        ("$blue", "Setting"), ("@", "Phone")):
        rows = index.search(query)
        assert rows and {r["kind"] for r in rows} == {kind}
    assert index.search("$blue")[0]["switch"]
    assert index.search("@")[0]["id"] == "phone:pair"
    assert index.search("=1 / 2")[0]["title"] == "0.5"
    assert index.search("> ls -a")[0]["preview"]["explain"][0][0] == "-a"
    cheats._personal("add", {"title": "Files shortcuts", "line": "pwd"})
    cheats._personal("add", {"title": "Sensitive sample", "line": "sample --password placeholder"})
    fresh = find.Index()
    assert not fresh.search("? sensitive sample")
    matches = fresh.search("?files shortcuts")
    assert matches[0]["id"].startswith("mine:") and matches[1]["id"] == "sheet:dolphin"
    assert matches[0]["preview"]["command"] == "pwd"


def test_revalidate_saved_lines_and_recent_items(index, monkeypatch):
    cheats._personal("add", {"title": "Home folder", "line": "pwd"})
    host = SimpleNamespace(areas=SimpleNamespace(modules={}), Changed=Mock())
    monkeypatch.setattr(service, "_host", host)
    monkeypatch.setattr(service, "_recent", {})
    monkeypatch.setattr(service, "_index", find.Index())
    opened = AsyncMock(return_value={"ok": True})
    monkeypatch.setattr(service, "_open", opened)
    key = service._index.search("?Home folder")[0]["id"]
    cheats._personal("remove", {"id": key.partition(":")[2]})
    with pytest.raises(ControlError, match="changed"):
        asyncio.run(service.act("open", {"id": key, "action": "put"}))
    opened.assert_not_called()
    for app in ("dolphin", "kate", "konsole", "kate"):
        asyncio.run(service.act("open", {"id": "sheet:" + app, "action": "window"}))
    assert [r["id"] for r in asyncio.run(service.act("recent", {}))["rows"]] == ["sheet:kate", "sheet:konsole"]
    service.bind(host)
    assert not asyncio.run(service.act("recent", {}))["rows"]


def test_phone_permissions_and_stale_selection(index, monkeypatch):
    phone = dict(id="one", paired=True, reachable=True, name="My phone", permissions={"ring": True})
    data = {"main": "one", "devices": [phone]}
    assert [r["id"] for r in find.phone_rows(data, "")] == ["phone:ring"]
    phone["permissions"] = {"files": True}
    assert [r["id"] for r in find.phone_rows(data, "")] == ["phone:send", "phone:clip"]
    calls = AsyncMock(return_value=data)
    monkeypatch.setattr(service, "_host", SimpleNamespace(areas=SimpleNamespace(modules={}, call=calls)))
    monkeypatch.setattr(service, "_index", index)
    with pytest.raises(ControlError, match="changed"):
        asyncio.run(service.act("phone", {"id": "phone:ring", "phone": "one"}))
    calls.assert_awaited_once_with("phone")


def test_hidden_pages_stays_local(index, monkeypatch):
    rows = index.search("find hidden pages")
    assert rows[0]["id"] == "tool:ffuf"
    row = rows[0]
    assert row["review"] and row["installed"] is False
    assert row["preview"]["command"] == "desk review page-links --example"
    assert row["preview"]["reads"] == "Built-in example"
    assert [a["id"] for a in row["actions"]] == ["put", "visit", "copy"]
    assert index.search("> " + row["preview"]["command"])[0]["preview"]["explain"] == row["preview"]["explain"]
    assert not index.search("> desk review page-links --example extra")[0]["preview"]["explain"]
    with pytest.raises(ControlError):
        index.resolve(row["id"], "install")
    item = index.resolve(row["id"], "visit")
    areas = SimpleNamespace(call=AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(service, "_host", SimpleNamespace(areas=areas))
    assert asyncio.run(service._open(item, "visit"))["ok"]
    areas.call.assert_awaited_once_with("tools", "visit", {"name": "ffuf"})


def test_unavailable_tool_actions(index):
    result = index.search("exifprobe")[0]
    assert result["installed"] is False and result["actions"][0]["id"] == "install"
    assert result["preview"]["command"] == "sudo apt install exifprobe"
    with pytest.raises(ControlError):
        index.resolve(result["id"], "put")


@pytest.mark.parametrize("query, expected", [
    ("3 - 4 * (6/3)", "-5"), ("1/(-.5)", "-2"), ("0.1 + 0.2", "0.3"),
    ("2 GiB in MiB", "2048 MiB"), ("3 km - 25 m to m", "2975 m"),
    ("1 h / 30 min", "2"), ("2 * (3 min + 30 s) in s", "420 s"),
    ("192.0.2.0/26", "62 addresses"), ("192.0.2.1/32", "1 address"),
])
def test_work_it_out(query, expected):
    assert calculate(query)[0] == expected


@pytest.mark.parametrize("query", [
    "1/0", "", "1 +", "1e100", "2 ** 3", "abs(-1)", "1;2", "1 h in m", "1 m * 1 m",
    "2 m + 2", "1 h to", "("*100 + "1" + ")"*100, "1"*301, "192.0.2.0/33",
])
def test_reject_invalid_input(query):
    with pytest.raises(ControlError):
        calculate(query)
