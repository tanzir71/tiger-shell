import json
import struct

import pytest

from tigershell import cli, reviews
from tigershell.areas import tools


def test_pin_and_open_tool(tmp_path, monkeypatch):
    import asyncio
    from unittest.mock import Mock
    from tigershell.areas import setup
    from tigershell.controls import ControlError

    pins = ["applications:other.desktop"]

    async def dock(new=None, tool="", keep=False):
        if tool and keep and tool not in pins:
            pins.append(tool)
        elif tool and not keep:
            pins.remove(tool)
        return pins

    host = Mock()
    monkeypatch.setattr(setup, "_dock_pins", dock)
    monkeypatch.setattr(tools, "_host", host)
    monkeypatch.setattr(setup.paths, "STATE", tmp_path / "tigershell")
    with pytest.raises(ControlError):
        asyncio.run(tools.act("pin", {"name": "../oops", "keep": True}))
    for _ in range(2):
        assert asyncio.run(tools.act("pin", {"name": "ffuf", "keep": True}))["pinned"] == ["ffuf"]
    entry, = (tmp_path / "applications").glob("*.desktop")
    assert "Exec=desk app tool-ffuf\n" in entry.read_text()
    assert asyncio.run(tools.act("visit", {"name": "ffuf"}))["ok"]
    host.ShowWindow.assert_called_once_with("tool:ffuf")
    assert asyncio.run(tools.act("pin", {"name": "ffuf", "keep": False}))["pinned"] == []
    assert not entry.exists() and pins == ["applications:other.desktop"]


def test_each_job_and_line():
    rows, jobs = tools.catalogue()
    lines = [row for row in rows.values() if row["first"]]
    assert len(lines) == 94
    assert sorted(row["start"] for row in lines if row["start"]) == sorted(j["id"] for j in jobs)
    for row in lines:
        assert [word for word, _ in row["parts"]] == row["first"].split()
        assert all(note.strip() for _, note in row["parts"])
        assert row["limit"]
    topics = set()
    for row in lines:
        if row["review"]:
            assert not tools._availability(row, set())["install"]
            topic = row["review"]["topic"]
            assert row["first"] == f"desk review {topic} --example"
            assert reviews.review(topic, "--example")["lines"]
            topics.add(topic)
    assert len(topics) == 47


def test_review_cli(tmp_path, capsys):
    (tmp_path / "index.html").write_text('<a href="news.html">news</a>')
    (tmp_path / "news.html").touch()
    (tmp_path / "draft.html").touch()
    (tmp_path / "alias.html").symlink_to(tmp_path / "draft.html")
    assert cli.main(["review", "page-links", str(tmp_path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert not data["example"]
    assert "draft.html" in str(data["lines"])
    assert "news.html" not in str(data["lines"])
    assert "alias.html" not in str(data["lines"])


def test_private_counts(tmp_path):
    export = tmp_path / "policy.csv"
    export.write_text("person,Protection\nPRIVATE,approved\nPRIVATE,PRIVATE\n")
    lines = str(reviews.review("wifi-policy", str(export))["lines"])
    assert "PRIVATE" not in lines and "unclassified" in lines and "2 records" in lines
    link = tmp_path / "link"
    link.symlink_to(export)
    with pytest.raises(OSError):
        reviews.review("wifi-policy", str(link))
    for invalid in ("protection,Protection\na,b", "protection\n", "protection\na,b"):
        export.write_text(invalid)
        with pytest.raises(ValueError):
            reviews.review("wifi-policy", str(export))


def test_review_progress_accepts_one_path(monkeypatch):
    from tigershell import tool_progress
    import shlex

    monkeypatch.setattr(tool_progress, "record", lambda name: name)
    line = "desk review page-links "
    path = shlex.quote("/tmp/site's first copy")
    assert tool_progress.delivered(line + path) == "ffuf"
    assert tool_progress.delivered(line + "--example") == "ffuf"
    assert tool_progress.delivered(line + path + " another") is None
    assert tool_progress.delivered(line + "relative") is None


def test_truncated_capture(tmp_path):
    capture = tmp_path / "partial.pcap"
    capture.write_bytes(struct.pack(">IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 512, 1) + b"x")
    with pytest.raises(ValueError, match="incomplete"):
        reviews.review("capture-summary", str(capture))
