"""Use only local directories and a simulated KDE Connect D-Bus peer."""
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

pytest.importorskip("dbus_fast")
from dbus_fast import MessageType
from tigershell import arrivals
from tigershell.areas import phone, phonefiles as tabs, _phone_storage as storage
from tigershell.controls import ControlError


@pytest.fixture
def device(tmp_path, monkeypatch):
    root = tmp_path / "galaxy"
    root.mkdir()
    host = SimpleNamespace(bus=Mock(), Changed=Mock(), areas=SimpleNamespace(call=AsyncMock(), modules={}))
    data = {"id": "galaxy", "paired": True, "reachable": True, "permissions": {"files": True}}
    monkeypatch.setattr(tabs, "_host", host)
    monkeypatch.setattr(tabs, "_jobs", {})
    monkeypatch.setattr(tabs, "_sources", {})
    monkeypatch.setattr(tabs, "_changed", asyncio.Event())
    monkeypatch.setattr(tabs, "require_unlocked", AsyncMock())
    monkeypatch.setattr(phone, "state", AsyncMock(return_value={"main": "galaxy", "devices": [data]}))
    monkeypatch.setattr(phone, "authorized", AsyncMock(return_value=phone._path("galaxy")))
    monkeypatch.setattr(phone, "_call", AsyncMock(return_value=True))
    monkeypatch.setattr(tabs, "_identity", AsyncMock(return_value=("desk", "phone")))
    monkeypatch.setattr(arrivals, "download_folder", lambda: tmp_path / "Downloads")
    return root, host, data


def test_mount_needs_real_runtime_location(device, monkeypatch):
    root, host, data = device
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(root.parent))
    async def call(path, interface, name, *args):
        return {"mountPoint": str(root.parent), "isMounted": True, "hasPlugin": True}[name]
    monkeypatch.setattr(phone, "_call", call)
    with pytest.raises(ControlError):
        asyncio.run(storage.mount("galaxy"))


def test_hidden_files_and_symlinks_never_go_into_browse_or_keep(device):
    root, _, _ = device
    (root / "ok").write_bytes(b"abc")
    (root / "outside").symlink_to(root.parent)
    (root / ".private").touch()
    (root / "link").symlink_to(root / "ok")
    items, sources = storage.listing(root, [], False, "")
    assert storage.count(root, "") == 1
    assert [row["name"] for row in items] == ["ok"]
    for folder in ("/etc", "..", "outside", "ok", "ok/../../other", {}):
        with pytest.raises((ControlError, OSError)):
            storage.listing(root, [], False, folder)
    source, stamp = sources[items[0]["id"]]
    source.unlink()
    source.symlink_to(root / ".private")
    with pytest.raises(OSError):
        storage.read_source(root, source, stamp)


def test_only_small_previews_with_matching_original(device):
    root, _, _ = device
    pictures = root / "DCIM" / "Camera"
    pictures.mkdir(parents=True)
    thumbs = pictures.parent / ".thumbnails"
    thumbs.mkdir()
    for name in ("new.jpg", "no-preview.png", "big.jpg", "no.txt"):
        (pictures / name).write_bytes(b"original")
    (thumbs / "new.jpg").write_bytes(b"small")
    (thumbs / "big.jpg").write_bytes(b"x" * 530000)
    items, _ = storage.listing(root, [root], True, "")
    assert {i["name"]: i["preview"] for i in items} == {
        "new.jpg": (thumbs / "new.jpg").as_uri(), "no-preview.png": "", "big.jpg": ""}


def test_keep_is_exclusive_and_session_scoped(device, monkeypatch):
    root, host, data = device
    monkeypatch.setattr(storage, "mount", AsyncMock(return_value=(root, [])))
    (root / "report.pdf").write_bytes(b"document")
    async def run():
        view = await tabs.act("browse", {"id": "galaxy", "tab": "files"})
        args = {"id": "galaxy", "items": [view["items"][0]["id"]]}
        await tabs.act("keep", args)
        first = next(iter(tabs._jobs.values()))
        await tabs._run(first)
        assert first["status"] == "here" and first["local"].read_bytes() == b"document"
        first["local"].write_bytes(b"different")
        await tabs.act("keep", args)
        other = list(tabs._jobs.values())[-1]
        await tabs._run(other)
        assert other["status"] == "failed" and first["local"].read_bytes() == b"different"
        await tabs.act("leave", {"id": "galaxy"})
        assert not tabs._jobs
        with pytest.raises(ControlError):
            await tabs.act("keep", args)
    asyncio.run(run())


@pytest.mark.parametrize("change", ["stop", "forget", "edit", "pairing", "ok", "lost-response"])
def test_queued_drop_rechecks_files_and_recipient(device, change):
    root, host, data = device
    source = root.parent / "report.pdf"
    source.write_bytes(b"first")
    data["reachable"] = False
    args = {"id": "galaxy", "files": [str(source)]}
    async def run():
        assert (await tabs.act("measure", args))["size"] == "5 B"
        await tabs.act("send", args)
        task = next(iter(tabs._jobs.values()))
        host.areas.call.assert_not_awaited()
        assert task["status"] == "waiting"
        if change == "stop":
            await tabs.act("stop", {"id": "galaxy", "job": task["id"]})
        elif change == "forget":
            tabs.forget("galaxy")
        elif change == "edit":
            source.write_text("different")
        elif change == "pairing":
            tabs._identity.return_value = ("desk", "different")
        elif change == "lost-response":
            host.areas.call.side_effect = ControlError("No response")
        data["reachable"] = True
        await tabs._run(task)
        if change in ("ok", "lost-response"):
            host.areas.call.assert_awaited_once_with("phone", "send", args)
            assert task["status"] == ("handed" if change == "ok" else "uncertain")
            assert not tabs._row(task)["action"]
        else:
            host.areas.call.assert_not_awaited()
    asyncio.run(run())


def test_locked_or_offline_phone_does_not_read_private_content(device):
    _, host, data = device
    data["reachable"] = False
    state = asyncio.run(tabs.state())
    assert set(state) == {"photos", "files", "messages", "notices"}
    assert all(not result["items"] and result["why"] for result in state.values())
    data["reachable"] = True
    tabs.require_unlocked.side_effect = ControlError("Locked")
    with pytest.raises(ControlError):
        asyncio.run(tabs.act("browse", {"id": "galaxy", "tab": "messages"}))
    phone._call.assert_not_awaited()


def test_text_conversation_filters_sender_and_thread(device, monkeypatch):
    _, host, _ = device
    def row(text, thread, uid):
        return [1, text, [["+000"]], uid * 1000, 1, 0, thread, uid, 0, []]
    async def call(path, interface, name, *args, **kwargs):
        if name == "activeConversations":
            return [row("latest", 1, 4)]
        if name == "GetNameOwner":
            return ":1.12"
        assert name == "requestConversation"
        receive = host.bus.add_message_handler.call_args.args[0]
        for sender, message in [(":1.12", row("previous", 1, 1)), (":1.12", row("other", 2, 2)),
                                (":1.44", row("wrong sender", 1, 3))]:
            receive(SimpleNamespace(message_type=MessageType.SIGNAL, sender=sender, interface=interface,
                                    path=path, member="conversationUpdated", body=[message]))
    monkeypatch.setattr(phone, "_call", call)
    result = asyncio.run(tabs._messages(phone._path("galaxy"), "1"))
    assert [m["text"] for m in result["conversation"]] == ["previous", "latest"]
    host.bus.remove_message_handler.assert_called_once()


def test_notices_use_only_bounded_text_and_valid_ids(device, monkeypatch):
    _, _, _ = device
    phone._call.return_value = ["1", "../../other"]
    monkeypatch.setattr(phone, "_properties", AsyncMock(return_value={"appName": "Calendar", "text": "<b>Visit</b>"}))
    result = asyncio.run(tabs._notices(phone._path("galaxy")))
    assert result["items"] == [{"id": "1", "name": "Calendar", "text": "<b>Visit</b>", "app": ""}]
