"""Only synthetic file content, local captures and simulated desktop calls."""
import asyncio
import errno
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell.areas import capture
from tigershell.controls import ControlError
from tigershell.run import Result


@pytest.fixture
def fixture(monkeypatch, tmp_path):
    commands = {"capture.record": "spectacle -R region -b -n -i -o {file}",
                "capture.text": "tesseract {file} - -l eng+ben", "capture.area": "spectacle -b -n -i -r -o {file}"}
    def entry(key):
        return {"set": commands.get(key, ""), "title": key}
    host = SimpleNamespace(bus=object(), controls=SimpleNamespace(entry=entry), areas=SimpleNamespace(modules={}),
                           Changed=Mock(), ShowWindow=Mock(), notice=AsyncMock(return_value="one"))
    monkeypatch.setattr(capture, "_host", host)
    monkeypatch.setattr(capture, "_notices", {})
    monkeypatch.setattr(capture, "require_unlocked", AsyncMock())
    monkeypatch.setattr(capture, "_job", None)
    monkeypatch.setattr(capture, "_started", None)
    monkeypatch.setattr(capture, "_pointer", True)
    monkeypatch.setattr(capture, "_target", "area")
    monkeypatch.setattr(capture, "run", Mock(return_value=Result(0, "", "OK")))
    monkeypatch.setattr(capture, "launch", Mock(return_value=Result(0, "", "OK")))
    monkeypatch.setattr(capture, "folder", lambda video: tmp_path)
    photo = tmp_path / "picture.png"
    photo.write_bytes(b"test")
    return host, photo


def test_local_photo_copy_and_thumbnail_but_no_stale_delete(fixture):
    host, path = fixture
    asyncio.run(capture._finished(path, "window"))
    assert capture.run.call_args.kwargs["stdin"] == b"test"
    host.notification_ids = {14: "one"}
    assert asyncio.run(capture.act("preview", {"notification": 14})) == {"url": path.as_uri()}
    assert asyncio.run(capture.act("preview", {"notification": 15})) == {"url": ""}
    assert host.notice.await_args.args[2] == "In Captures, and copied"
    path.write_bytes(b"changed")
    assert asyncio.run(capture.act("preview", {"notification": 14})) == {"url": ""}
    with pytest.raises(ControlError):
        asyncio.run(capture.act("notice", {"id": "one", "action": "delete"}))
    assert path.read_bytes() == b"changed"
    capture.run.assert_called_once()


def test_delete_goes_to_bin_and_is_single_use(fixture):
    _, path = fixture
    asyncio.run(capture._finished(path, "screen"))
    args = {"id": "one", "action": "delete"}
    assert asyncio.run(capture.act("notice", args))["ok"]
    assert capture.run.call_args.args[0] == ["gio", "trash", "--", str(path)]
    with pytest.raises(ControlError):
        asyncio.run(capture.act("notice", args))


def test_clipboard_failure_does_not_lose_saved_file(fixture):
    host, path = fixture
    capture.run.return_value = Result(1, "", "not running")
    asyncio.run(capture._finished(path, "screen"))
    assert "and copied" not in host.notice.await_args.args[2]
    assert "copy" in capture._notices["one"][3] and path.exists()


def test_words_and_private_note(fixture, monkeypatch):
    host, path = fixture
    words = "Visible <text> & a link\n# not a heading"
    monkeypatch.setattr(Path, "home", lambda: path.parent)
    capture.run.return_value = Result(0, words, "OK")
    asyncio.run(capture._finished(path, "text"))
    assert host.notice.await_args.args[1] == "9 words copied"
    assert "&lt;text&gt;" in host.notice.await_args.args[2]
    assert capture.run.call_args.kwargs["stdin"] == words.encode()
    assert asyncio.run(capture.act("notice", {"id": "one", "action": "slate"}))["ok"]
    app, note = capture.launch.call_args.args[0]
    assert app == "slate" and Path(note).parent == path.parent / "Notes"
    assert Path(note).stat().st_mode & 0o777 == 0o600
    assert Path(note).read_text().endswith("    # not a heading\n")


def test_empty_selection_leaves_clipboard_untouched(fixture, monkeypatch):
    host, path = fixture
    asyncio.run(capture._finished(path, "text"))
    assert host.notice.await_args.args[1] == "No words found"
    capture.run.assert_called_once()
    retry = Mock()
    monkeypatch.setattr(capture, "start", retry)
    asyncio.run(capture.act("notice", {"id": "one", "action": "retry"}))
    retry.assert_called_once_with("text")


@pytest.mark.parametrize("target,mode", [("area", "region"), ("window", "window"), ("screen", "screen")])
def test_record_targets_and_pointer(fixture, monkeypatch, target, mode):
    host, _ = fixture
    calls = []
    async def record(argv, started):
        calls.append(argv)
        assert capture.recording() is None
        Path(argv[argv.index("-o") + 1]).write_bytes(b"webm")
        await asyncio.sleep(.33)
        assert capture.state()["bytes"] == 4 and capture.recording() == 0
        return Result(0, "", "")
    monkeypatch.setattr(capture, "interactive", record)
    async def take():
        await capture.act("record", {"target": target, "pointer": target != "screen"})
        await capture._job
    asyncio.run(take())
    assert calls[0][:3] == ["spectacle", "-R", mode]
    assert ("--pointer" in calls[0]) == (target != "screen")
    assert not capture.state()["busy"] and capture.recording() is None
    assert host.notice.await_args.args[1] == "Recording saved"


@pytest.mark.parametrize("args", [{"target": "all"}, {"pointer": "yes"}, {"mic": True}, {"device": "other"}])
def test_unsupported_options_are_rejected(fixture, args):
    with pytest.raises(ControlError):
        asyncio.run(capture.act("record", args))


def test_screen_must_match_after_switch(fixture, monkeypatch):
    call = AsyncMock(side_effect=[["A"], [], ["B"]])
    monkeypatch.setattr(capture, "_call", call)
    asyncio.run(capture._choose_screen(("B", 1)))
    assert call.await_args_list[1].args[-1] == ["Switch to Screen 1"]
    monkeypatch.setattr(capture, "_call", AsyncMock(return_value=["A"]))
    with pytest.raises(ControlError):
        asyncio.run(capture._choose_screen(("B", 1)))


def test_space_failure_and_partial_file(fixture, monkeypatch):
    host, path = fixture
    monkeypatch.setattr(capture, "_path", Mock(side_effect=OSError(errno.ENOSPC, "no space")))
    asyncio.run(capture._take("record", "", 0))
    assert host.notice.await_args.args[1] == "The recording stopped"
    assert capture._notices["one"][3] == {"room"}
    asyncio.run(capture._no_room(path, "record"))
    assert capture._notices["one"][3] == {"open", "room"}
    assert "partial recording" in host.notice.await_args.args[2]


def test_only_explicit_escape_says_escape(fixture, monkeypatch):
    host, _ = fixture
    monkeypatch.setattr(capture, "interactive", AsyncMock(return_value=Result(0, "", "")))
    asyncio.run(capture._take("area", "", 0))
    assert host.notice.await_args.args[2] == "No file was saved."
    asyncio.run(capture.act("cancelDelay", {}))
    assert host.notice.await_args.args[2] == "You pressed Escape."
