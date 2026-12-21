"""An unlocked desktop, two identities and a recording paired transport."""
import asyncio
import base64
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock

import pytest

from tigershell import paths, phone_link, shared_folder as folder
from tigershell.areas import phoneextras as extras, phone, phonefiles
from tigershell.controls import ControlError
from tigershell.service import _caller


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    monkeypatch.setattr(folder, "ROOT", tmp_path / "Shared with phone")
    monkeypatch.setattr(phone_link, "FILE", tmp_path / "phone-link")
    monkeypatch.setattr(extras, "_FILE", tmp_path / "extras")
    monkeypatch.setattr(extras, "_host", SimpleNamespace(bus=None, Changed=Mock(), notice=AsyncMock(return_value="n")))
    monkeypatch.setattr(extras, "require_unlocked", AsyncMock())
    monkeypatch.setattr(extras, "_lan", AsyncMock(return_value=True))
    monkeypatch.setattr(phonefiles, "_identity", AsyncMock(return_value=("desk", "phone")))
    monkeypatch.setattr(phone, "_dirty", asyncio.Event())
    monkeypatch.setattr(phone, "authorized", AsyncMock())
    monkeypatch.setattr(phone, "small_message", AsyncMock())
    phone_link.save(link=True)
    yield tmp_path
    extras.revoke()


async def enable(feature="folder"):
    await extras.act("set", {"name": feature, "enabled": True, "id": "a"})


async def request(op, **kwargs):
    phone.small_message.reset_mock()
    raw = json.dumps(dict(v=1, op=op, request=7, **kwargs)).encode()
    assert extras.receive("a", "tiger-folder-123.json", raw)
    await asyncio.gather(*extras._jobs.values())
    if phone.small_message.called:
        peer, name, raw = phone.small_message.await_args.args
        assert peer == "a" and name.startswith("tiger-folder-") and len(raw) <= 65536
        result = json.loads(raw)
        assert result["request"] == 7
        return result


def test_explicit_share_and_verified_copy(desk):
    async def run():
        source = desk / "report.txt"
        content = b"sample" * 8000
        source.write_bytes(content)
        assert not extras.sharing() and not folder.ROOT.exists()
        assert await request("list") is None
        await enable()
        assert extras.sharing()
        assert _caller("phoneextras", "set")
        for _ in range(2):
            await extras.act("share", {"path": str(source)})
        rows = (await request("list"))["items"]
        assert [r["name"] for r in rows] == ["report (1).txt", "report.txt"]
        assert "data" not in rows[0] and "sha256" not in rows[0]
        key = rows[0]["id"]
        assert (await request("read", id=key))["op"] == "refresh"
        assert (await request("get", id=key))["op"] == "ready"
        assert (await request("stop", id=key))["op"] == "stopped"
        assert not extras.moving()
        assert (await request("get", id=key))["op"] == "ready"
        assert (await request("read", id=key, offset=-1))["op"] == "refresh"
        data = b""
        while len(data) < len(content):
            part = await request("read", id=key, offset=len(data))
            data += base64.b64decode(part["data"])
            assert bool(extras.moving()) == (not part["eof"])
        assert data == content and part["sha256"] == hashlib.sha256(content).hexdigest()
        assert (await request("read", id=key))["op"] == "refresh"
        phone._file_actions(True, True)
        menu = desk / "kio/servicemenus/tiger-phone.desktop"
        assert "Share with phone" in menu.read_text()
        phone._file_actions(True, False)
        assert "Share with phone" not in menu.read_text()
        phone._file_actions(False)
        assert not menu.exists()
    asyncio.run(run())


def test_nested_changed_and_hidden(desk):
    async def run():
        await enable()
        root = folder.ROOT
        sub = root / "lab"
        sub.mkdir()
        (sub / "report").write_bytes(b"one")
        (root / ".secret").touch()
        other = desk / "other"
        other.write_bytes(b"private")
        (root / "shortcut").symlink_to(other)
        (root / "second").hardlink_to(other)
        group, = (await request("list"))["items"]
        assert group["size"] == 3 and group["count"] == 1
        row, = (await request("list", id=group["id"]))["items"]
        assert (await request("get", id="../other"))["op"] == "refresh"
        assert (await request("get", id=row["id"]))["op"] == "ready"
        (sub / "report").write_bytes(b"replaced")
        assert (await request("read", id=row["id"]))["op"] == "refresh"
        sub.rename(desk / "renamed")
        sub.symlink_to(desk / "renamed")
        assert (await request("read", id=row["id"]))["op"] == "refresh"
        assert (await request("list"))["items"] == []
    asyncio.run(run())


def test_wait_wifi_or_send_now(desk):
    async def run():
        await enable()
        extras._lan.return_value = False
        sub = folder.ROOT / "Lab"
        sub.mkdir()
        with (sub / "big").open("wb") as f:
            f.truncate(12 * 1024**2)
        row, = (await request("list"))["items"]
        assert (await request("get", id=row["id"]))["op"] == "wait"
        assert extras._host.notice.await_count == 1
        await extras.act("notice", {"id": "n", "action": "wait"})
        assert (await request("get", id=row["id"]))["op"] == "wait"
        extras._lan.return_value = True
        assert (await request("get", id=row["id"]))["op"] == "ready"
        extras._lan.return_value = False
        extras._grants.clear()
        assert (await request("get", id=row["id"]))["op"] == "wait"
        await extras.act("notice", {"id": "n", "action": "send"})
        assert (await request("get", id=row["id"]))["op"] == "ready"
        with pytest.raises(ControlError):
            await extras.act("notice", {"id": "n", "action": "send"})
    asyncio.run(run())


def test_revoke_and_new_identity(desk):
    async def run():
        await enable()
        assert await extras.choices("b") == {}
        phonefiles._identity.return_value = ("desk", "new")
        assert await request("list") is None
        await enable()
        extras.require_unlocked.side_effect = ControlError("locked")
        assert await request("list") is None
        extras.require_unlocked.side_effect = None
        phone.authorized.side_effect = ControlError("files")
        assert await request("list") is None
        phone.authorized.side_effect = None
        extras.revoke("a", forget=True)
        assert not extras.sharing() and await request("list") is None
    asyncio.run(run())


@pytest.fixture
def view(desk, monkeypatch):
    from tigershell.areas import _phone_view as view_module
    v = view_module.View(extras)
    monkeypatch.setattr(extras, "_view", v)
    monkeypatch.setattr(phone, "_properties", AsyncMock(return_value={"name": "Sample"}))
    source = Mock(closed=False, start=AsyncMock(return_value="permission"), close=AsyncMock(),
                  click=AsyncMock(), picture=AsyncMock(return_value=((320, 200), b"one picture")))
    monkeypatch.setattr(view_module, "Screen", lambda: source)
    return v, source


async def ask_view(op, **kwargs):
    phone.small_message.reset_mock()
    msg = json.dumps(dict(v=1, request=44, op=op, **kwargs)).encode()
    extras.receive("a", "tiger-view-2345.json", msg)
    await asyncio.gather(*extras._jobs.values())
    if phone.small_message.called:
        _, name, raw = phone.small_message.await_args.args
        assert name.startswith("tiger-view-") and len(raw) <= 65536
        return json.loads(raw)


async def begin(v, always=False):
    await enable("view")
    if always:
        await enable("always")
    result = await ask_view("open")
    assert result["op"] == "pending"
    if not always:
        await extras.act("notice", {"id": "n", "action": "show"})
    await asyncio.sleep(0)
    assert v.state()["name"] == "Sample"
    return result["session"]


def test_unanswered_is_no(view):
    v, source = view
    async def run():
        assert await ask_view("open") is None
        await enable("view")
        for deny in (True, False):
            reply = await ask_view("open")
            if deny:
                await extras.act("notice", {"id": "n", "action": "deny"})
            else:
                v.until = 0
                await v.tick()
            assert (await ask_view("next", session=reply["session"]))["op"] == "stopped"
        source.start.assert_not_awaited()
        source.picture.assert_not_awaited()
        assert _caller("phoneextras", "visible") and _caller("phoneextras", "stop")
    asyncio.run(run())


@pytest.mark.parametrize("lan,interval", [(True, 1), (False, 4)])
def test_frame_clicks_and_visibility(view, lan, interval):
    v, source = view
    async def run():
        extras._lan.return_value = lan
        session = await begin(v)
        assert (await ask_view("next", session=session))["op"] == "pending"
        source.picture.assert_not_called()
        assert (await extras.act("visible", {"id": session}))["ok"]
        for button in ("left", "right"):
            v.last_sent = 0
            picture = await ask_view("next", session=session)
            assert picture["seconds"] == interval
            assert base64.b64decode(picture["jpeg"]) == b"one picture"
            assert (await ask_view("next", session=session))["op"] == "pending"
            args = dict(frame=picture["frame"], button=button, session=session)
            assert (await ask_view("press", x=-1, y=.2, **args))["op"] == "stale"
            assert (await ask_view("press", x=.3, y=.2, **args))["op"] == "pressed"
            source.click.assert_awaited_with(.3, .2, button == "right")
            assert (await ask_view("press", x=.3, y=.2, **args))["op"] == "stale"
        v.last_sent = 0
        args["frame"] = (await ask_view("next", session=session))["frame"]
        v.last_sent -= 8
        assert (await ask_view("press", x=.3, y=.2, **args))["op"] == "stale"
        assert source.click.await_count == 2
        task = v.task
        assert (await extras.act("stop", {"id": session}))["ok"]
        await asyncio.gather(task, return_exceptions=True)
        source.close.assert_awaited_once()
        assert not v.state()
        assert (await ask_view("next", session=session))["op"] == "stopped"
    asyncio.run(run())


@pytest.mark.parametrize("why", ["idle", "locked", "offline", "permission", "hidden", "portal", "off", "phone"])
def test_screen_stops(view, why):
    v, source = view
    async def run():
        session = await begin(v, True)
        source.start.assert_awaited_once_with(True, "")
        extras._host.notice.assert_not_called()
        assert (await extras.choices("a"))["always"]
        assert not (await extras.choices("b"))
        task = v.task
        await extras.act("visible", {"id": session})
        if why == "idle":
            v.last_press -= 601
        elif why == "locked":
            extras.require_unlocked.side_effect = ControlError("locked")
        elif why == "offline":
            v.contact -= 21
        elif why == "permission":
            phone.authorized.side_effect = ControlError("no input")
        elif why == "hidden":
            v.shown -= 5
        elif why == "portal":
            source.closed = True
        elif why == "off":
            await extras.act("set", {"id": "a", "name": "view", "enabled": False})
            assert not extras._load()["a"].get("restore")
        else:
            assert (await ask_view("done", session=session))["op"] == "stopped"
        await v.tick()
        assert not v.state()
        await asyncio.gather(task, return_exceptions=True)
        source.close.assert_awaited_once()
        if why == "idle":
            assert extras._host.notice.await_args.args[2] == "Nothing was pressed for 10 minutes."
            await extras.act("notice", {"id": "n", "action": "again"})
            assert v.session and session != v.session
            await asyncio.sleep(0)
            source.start.assert_awaited_with(True, "permission")
            v.stop()
    asyncio.run(run())


def test_portal_coordinates_and_frame_size(monkeypatch):
    from tigershell import portal, phone_screen
    from PIL import Image
    from io import BytesIO
    import os
    for slow in (True, False):
        size, jpg = phone_screen.encode(os.urandom(1200 * 720 * 3), (1200, 720), slow)
        assert len(jpg) <= 46 * 1024 and Image.open(BytesIO(jpg)).size == size
    source = phone_screen.Screen()
    source.width, source.height, source.node = 800, 480, 17
    monkeypatch.setattr(portal, "_call", AsyncMock())
    asyncio.run(source.click(.25, .75, True))
    move, down, up = portal._call.await_args_list
    assert move.args[-1][-3:] == [17, 200, 360]
    assert down.args[-1][-2:] == [273, 1] and up.args[-1][-2:] == [273, 0]
