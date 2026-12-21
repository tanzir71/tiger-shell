"""Synthetic speech and clipboard data only. The six-app check lives in type-qa.sh."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell import typing
from tigershell.areas import speech
from tigershell.controls import ControlError
from tigershell.run import Result


def test_pipewire_default_first_and_no_output_monitors(monkeypatch):
    graph = [
        {"info": {"props": {"media.class": "Audio/Sink", "node.name": "speakers", "object.serial": 2}}},
        {"info": {"props": {"media.class": "Audio/Source", "node.name": "alsa_input.pci-11", "object.serial": 3}}},
        {"info": {"props": {"media.class": "Audio/Source", "node.name": "bluez_input.22",
                            "object.serial": 41, "node.description": "Headset"}}},
        {"type": "PipeWire:Interface:Metadata",
         "metadata": [{"key": "default.audio.source", "value": {"name": "bluez_input.22"}}]}]
    monkeypatch.setattr(speech, "run", Mock(return_value=Result(0, json.dumps(graph), "")))
    assert [(row["id"], row["name"], row["icon"]) for row in speech._inputs()] == [
        ("41", "Headset", "headphones"), ("3", "This laptop", "microphone")]


def test_limit_finishes_without_losing_the_recording(monkeypatch):
    monkeypatch.setattr(speech, "_host", SimpleNamespace(Changed=Mock()))

    async def check():
        clip = object.__new__(speech.Dictation)
        clip.frames = 120 * speech._RATE - 6
        clip.levels = [0] * 16
        clip.released = asyncio.Event()
        audio = bytearray(clip.frames * 2)
        process = SimpleNamespace(stdout=SimpleNamespace(read=AsyncMock(side_effect=[bytes(4000), b""])))
        await clip.read_audio(process, audio)
        assert clip.released.is_set()
        assert clip.frames == 120 * speech._RATE
        assert len(audio) == clip.frames * 2
    asyncio.run(check())


def test_same_title_and_pid_in_another_window_never_gets_the_words(monkeypatch):
    host = SimpleNamespace(Changed=Mock(), typing=SimpleNamespace(send=AsyncMock()))
    monkeypatch.setattr(speech, "_host", host)
    target = {"window": "1", "pid": 4, "resourceClass": "kate", "title": "Untitled"}
    monkeypatch.setattr(speech.front, "state", lambda: dict(target, window="2"))
    monkeypatch.setattr(speech.front, "return_to", AsyncMock())

    async def check():
        clip = object.__new__(speech.Dictation)
        clip.target = target
        clip.words = "private"
        clip.hidden = asyncio.Event()
        clip.hidden.set()
        clip.allowed = AsyncMock()
        clip.result = AsyncMock()
        await clip.write()
        host.typing.send.assert_not_called()
        clip.result.assert_awaited_once_with("changed")
    asyncio.run(check())


def test_completed_words_only_for_current_unlocked_result(monkeypatch):
    clip = SimpleNamespace(id="a", phase="listening", peer="", source="12", sources=[], levels=[], frames=0,
                           app="Kate", words="private", task=SimpleNamespace(cancelling=lambda: False),
                           allowed=AsyncMock())
    monkeypatch.setattr(speech, "_current", clip)
    assert "private" not in json.dumps(speech.state())
    with pytest.raises(ControlError):
        asyncio.run(speech.act("result", {"id": "a"}))
    clip.phase = "changed"
    with pytest.raises(ControlError):
        asyncio.run(speech.act("result", {"id": "old"}))
    assert "private" not in json.dumps(speech.state())
    assert asyncio.run(speech.act("result", {"id": "a"}))["words"] == "private"
    clip.allowed.side_effect = ControlError("Locked")
    with pytest.raises(ControlError, match="Locked"):
        asyncio.run(speech.act("result", {"id": "a"}))


@pytest.mark.parametrize("copied", [False, True])
def test_atomic_secret_offer_and_user_copy_wins(monkeypatch, copied):
    async def check():
        client = typing.Typing(None)
        keyboard = client.keyboard
        keyboard.session = "test"
        keyboard.start = AsyncMock()
        client._snapshot = AsyncMock(return_value={"text/plain": b"earlier", "text/html": b"<b>earlier</b>"})
        attempts = []

        async def offer(formats):
            attempts.append(formats)
            keyboard._selection = formats
            keyboard.revision += 1
            keyboard.changed.set()

        async def pause(_seconds):
            if copied:
                keyboard._owner("test", {})

        keyboard.restore = offer
        keyboard.paste = AsyncMock()
        monkeypatch.setattr(typing.asyncio, "sleep", pause)
        monkeypatch.setattr(typing, "require_unlocked", AsyncMock())
        monkeypatch.setattr(typing.front, "state", lambda: {"window": "1", "pid": 42, "resourceClass": "kate"})
        await client.send("কথা", expected="1")
        keyboard.paste.assert_awaited_once_with(False)
        assert attempts[0] == {"text/plain": "কথা".encode(), "text/plain;charset=utf-8": "কথা".encode(),
                               "x-kde-passwordManagerHint": b"secret"}
        if copied:
            assert len(attempts) == 1
        else:
            assert attempts[1] == client._snapshot.return_value
    asyncio.run(check())
