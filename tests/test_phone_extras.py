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
