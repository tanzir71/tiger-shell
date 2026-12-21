"""Local keeps only, using temporary notes and a simulated user session."""
import asyncio
from datetime import datetime
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell import keep_terminal, notebook, paths
from tigershell.areas import capture, notes, speech
from tigershell.controls import ControlError
from tigershell.run import Result

NOW = datetime(2026, 12, 21, 17, 44)


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    host = SimpleNamespace(bus=None, Changed=Mock(), ShowWindow=Mock(), notice=AsyncMock(return_value="notice"))
    monkeypatch.setattr(notes, "_host", host)
    monkeypatch.setattr(notes, "_pending", {})
    monkeypatch.setattr(notes, "_flash", {})
    monkeypatch.setattr(notes, "_undo", None)
    monkeypatch.setattr(notes, "require_unlocked", AsyncMock())
    monkeypatch.setattr(notes, "_workspace", AsyncMock(return_value={"id": "lab", "name": "Home lab"}))
    return host


def act(verb, **args):
    return asyncio.run(notes.act(verb, args))


def test_result_and_exact_undo(home):
    assert keep_terminal.extract("cat devices.txt", "~ cat devices.txt\none\ntwo\n~ ", "one", 0, 3) == (
        notebook.Entry("Selection", "one"))
    entry = keep_terminal.extract("cat devices.txt", "~ cat devices.txt\none\ntwo\n~ ", "", 0, 3)
    path = notebook.destination("lab", NOW)
    output = notebook.append(path, entry, NOW)
    assert path.stat().st_mode & 0o777 == 0o600
    card = notebook.review(path)[1]
    assert card == dict(kind="code", command="cat devices.txt", text="one\ntwo", result="Done in 3 s", time="17:44")
    output.apply()
    assert not path.exists()
    with pytest.raises(ControlError):
        keep_terminal.extract("cat other.txt", "one\ntwo\n~ ", "", 0, 3)


def test_full_selection_and_undo(home):
    words = "\n".join(f"event {n}" for n in range(812))
    entry = keep_terminal.extract("cat review.log", "event 810\nevent 811\n~", words, 1, 42)
    path = notebook.destination("lab", NOW)
    path.write_text("My own words\n")
    path.chmod(0o600)
    undo = notebook.append(path, entry, NOW)
    assert "event 19" in path.read_text() and "event 20" not in path.read_text()
    card = notebook.review(path)[1]
    assert "812" in card["label"] and card["result"] == "Exit 1 in 42 s"
    extra, = list((path.parent / "Kept").glob("*.txt"))
    assert extra.read_text() == words
    undo.apply()
    assert path.read_text() == "My own words\n" and not extra.exists()


def test_cover_multiline_and_failed_prompt():
    words = "APP_TOKEN=example\n-----BEGIN PRIVATE KEY-----\nexample\n-----END PRIVATE KEY-----\nend"
    assert notebook.Entry("Selection", words).covered().text == "[covered]\n" * 4 + "end"
    screen = "~ false\n1 Super / shows commands with a name like this\n\n~ "
    assert keep_terminal.extract("false", screen, "", 1, 0).text == ""


@pytest.mark.parametrize("choice", ["keep", "discard", "cover"])
def test_secret_decision_before_write_and_no_public_text(home, choice):
    entry = notebook.Entry("Selection", "line one\nline two\nline three\npassword=made-up-example\nlast")
    asyncio.run(notes.keep(entry))
    assert not list(notebook.folder().iterdir())
    assert "Line 4" in home.notice.await_args.args[1]
    assert "made-up" not in str(home.notice.await_args) + json.dumps(notes.state())
    act("notice", id="notice", action=choice)
    files = list(notebook.folder().glob("*.md"))
    if choice == "discard":
        assert not files
    else:
        assert ("made-up" in files[0].read_text()) == (choice == "keep")
        assert ("[covered]" in files[0].read_text()) == (choice == "cover")
    with pytest.raises(ControlError):
        act("notice", id="notice", action="keep")


def test_choose_midnight_launch_and_guard_edits(home, monkeypatch):
    act("choose", workspace="lab", name="Report", create=True)
    assert act("menu")["selected"] == "Report"
    assert notebook.destination("lab", NOW).name == "Report.md"
    assert notebook.destination("work", NOW).name == "2026-12-21.md"
    assert notebook.destination("work", NOW.replace(day=22)).name == "2026-12-22.md"
    path = notebook.destination("lab", NOW)
    change = notebook.append(path, notebook.Entry("Selection", "example"), NOW)
    path.write_text("Newer text")
    with pytest.raises(ControlError, match="edits"):
        change.apply()
    change = notebook.append(path, notebook.Entry("Selection", "another"), NOW)
    change.deadline -= 6
    with pytest.raises(ControlError, match="seconds"):
        change.apply()
    monkeypatch.setattr(notes, "launch", Mock(return_value=Result(0, "", "Done")))
    act("open")
    notes.launch.assert_called_once_with(["slate", str(path)])
    with pytest.raises(ControlError):
        act("choose", workspace="work", name="Other", create=True)


def test_links_and_untrusted_markdown(home, tmp_path):
    path = notebook.destination("lab", NOW)
    other = tmp_path / "other"
    other.write_text("private")
    path.symlink_to(other)
    with pytest.raises(OSError):
        notebook.append(path, notebook.Entry("Selection", "hello"), NOW)
    assert other.read_text() == "private"
    path.unlink()
    value = "```\n![test](https://example.invalid/)\n```"
    notebook.append(path, notebook.Entry("Selection", value), NOW)
    assert notebook.review(path)[1] == {"kind": "code", "time": "17:44", "text": value}
    with pytest.raises(ControlError):
        act("choose", workspace="lab", name="../elsewhere", create=True)


def test_capture_then_dictation(home, tmp_path, monkeypatch):
    picture = tmp_path / "sample.png"
    picture.write_bytes(b"synthetic")
    monkeypatch.setattr(capture, "_host", home)
    monkeypatch.setattr(capture, "require_unlocked", AsyncMock())
    monkeypatch.setattr(capture, "_notices", {"n": (picture, "screen", capture._identity(picture), {"keep"})})
    asyncio.run(capture.act("notice", {"id": "n", "action": "keep"}))
    row = act("read")["rows"][1]
    assert row["kind"] == "image" and row["url"].endswith(".png")
    capture._notices["other"] = (picture, "screen", capture._identity(picture), {"keep"})
    picture.write_bytes(b"replaced picture")
    with pytest.raises(ControlError):
        asyncio.run(capture.act("notice", {"id": "other", "action": "keep"}))
    key = notes.state()["undo"]
    act("undo", id=key)
    assert picture.exists() and not list((notebook.folder() / "Kept").iterdir())
    clip = SimpleNamespace(id="a", phase="written", task=SimpleNamespace(cancelling=lambda: False),
                           allowed=AsyncMock(), words="Fictional review", cancel=Mock())
    monkeypatch.setattr(speech, "_current", clip)
    with pytest.raises(ControlError):
        asyncio.run(speech.act("keep", {"id": "expired"}))
    asyncio.run(speech.act("keep", {"id": "a"}))
    assert act("read")["rows"][1]["kind"] == "voice"
    clip.cancel.assert_called_once()


def test_selection_never_reads_a_private_offer(monkeypatch):
    monkeypatch.setattr(keep_terminal, "run", Mock(return_value=Result(0, "text/plain\nx-kde-passwordManagerHint", "")))
    assert not keep_terminal.selection()
    keep_terminal.run.assert_called_once()
