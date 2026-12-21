"""Real local pictures, real Tesseract and a recording substitute for the final phone call."""
import asyncio
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
import pytest

from tigershell import redaction as mask
from tigershell.areas import capture, cover, notes, phone, phonefiles
from tigershell.controls import ControlError
from tigershell.service import _caller


def sample(path):
    image = Image.new("RGBA", (690, 310), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSansMono.ttf", 27)
    for n, line in enumerate(["192.0.2.44", "02:00:00:7c:19:e2", "nadia@example.org", "tk_9fQ2rL8mW3aZ6vP4", "studio.local"]):
        draw.text((40, n * 54 + 16), line, font=font, fill="black")
    draw.point((0, 0), fill=(120, 50, 90, 0))
    info = PngImagePlugin.PngInfo()
    info.add_text("Private", "personal description")
    exif = Image.Exif()
    exif[270] = "private description"
    image.save(path, pnginfo=info, exif=exif)


def test_tesseract_on_a_real_picture(tmp_path):
    path = tmp_path / "example.png"
    sample(path)
    stamp = mask.identity(path)
    boxes, _ = mask.scan(path, stamp)
    assert {b["reason"] for b in boxes} == {"An address", "An email address", "A hardware address",
                                             "A computer name", "Long and random"}
    for word in ["tk_9fQ2rL8mW3aZ6vP4", "nadia@example.org", "02:00:00:7c:19:e2", "studio.local"]:
        assert word not in str(boxes)
    result = mask.save(path, stamp, boxes, tmp_path)
    with Image.open(result) as image:
        for b in boxes:
            rect = (b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"])
            assert image.crop(rect).getbbox() is None
        # Every black letter is inside a mask, even at the edges of a word.
        draw = ImageDraw.Draw(image)
        for b in boxes:
            draw.rectangle((b["x"], b["y"], b["x"] + b["w"] - 1, b["y"] + b["h"] - 1), fill="white")
        assert image.getextrema() == ((255, 255),) * 3


def test_uncertain_empty_and_failed_reader(tmp_path, monkeypatch):
    assert mask.classify("2001:db8::1", "")[1] == "An address"
    assert mask.classify("studio", "studio")[1] == "A computer name"
    row = "5\t1\t1\t1\t1\t1\t0\t3\t88\t14\t95\t"
    assert mask.suggestions(row + "Hello", 90, 22, "") == ([], [])
    boxes, warnings = mask.suggestions(row.replace("95", "18") + "unclear", 90, 22, "")
    assert not boxes and warnings == [mask.rectangle(0, 0, 90, 20)]
    path = tmp_path / "test.png"
    sample(path)
    monkeypatch.setattr(mask.subprocess, "run", Mock(side_effect=OSError()))
    assert mask.scan(path, mask.identity(path)) == ([], [mask.rectangle(0, 0, 690, 310)])


def test_export_coordinates_metadata_and_source(tmp_path):
    source = tmp_path / "photo.png"
    sample(source)
    before = source.read_bytes()
    stamp = mask.identity(source)
    for bad in ([], [mask.rectangle(-1, 4, 8, 10)], [mask.rectangle(685, 300, 6, 1)],
                [mask.rectangle(0, 0, True, 1)], [mask.rectangle(0, 0, 0, 2)]):
        with pytest.raises(ControlError):
            mask.save(source, stamp, bad, tmp_path)
    output = mask.save(source, stamp, [mask.rectangle(10, 5, 5, 4)], tmp_path)
    assert source.read_bytes() == before and output != source
    assert output.stat().st_mode & 0o777 == 0o600
    with Image.open(output) as image:
        assert image.format == "PNG" and image.size == (690, 310) and image.mode == "RGB"
        assert not image.info and not image.getexif()
        assert image.crop((10, 5, 15, 9)).getbbox() is None
        for xy in [(0, 0), (9, 5), (15, 8), (10, 9)]:
            assert image.getpixel(xy) == (255, 255, 255)
    source.write_bytes(b"other")
    with pytest.raises(ControlError):
        mask.save(source, stamp, [mask.rectangle(1, 1, 2, 2)], tmp_path)
    source.unlink()
    source.symlink_to(output)
    with pytest.raises(ControlError):
        mask.identity(source)


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.setattr(phone.phone_link, "FILE", tmp_path / "phone-link")
    phone.phone_link.save(link=True)
    host = SimpleNamespace(bus=None, notice=AsyncMock(return_value="saved"), Changed=Mock(), ShowWindow=Mock(),
                           areas=SimpleNamespace(modules={"phone": phone}))
    for area in (capture, phone, cover):
        monkeypatch.setattr(area, "_host", host)
        monkeypatch.setattr(area, "require_unlocked", AsyncMock())
    monkeypatch.setattr(cover, "_current", None)
    monkeypatch.setattr(cover, "_ready", {})
    monkeypatch.setattr(capture, "_notices", {})
    monkeypatch.setattr(capture, "folder", lambda video: tmp_path)
    monkeypatch.setattr(capture, "_copy", AsyncMock())
    monkeypatch.setattr(notes, "keep", AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(phone, "_totals", {})
    monkeypatch.setattr(phone, "_outgoing", {})
    monkeypatch.setattr(phone, "_call", AsyncMock())
    monkeypatch.setattr(phonefiles, "_identity", AsyncMock(return_value=("desk", "phone")))
    device = dict(id="one", name="Test phone", paired=True, reachable=True, permissions={"files": True})
    monkeypatch.setattr(phone, "_snapshot", AsyncMock(return_value=dict(main="other", devices=[device])))
    monkeypatch.setattr(mask, "scan", Mock(return_value=([dict(mask.rectangle(2, 3, 4, 5),
                                                              label="hidden", reason="An address")], [])))
    path = tmp_path / "test.png"
    sample(path)
    return host, path


async def _review():
    key = cover._current.id
    await cover._current.task
    data = await cover.act("read", {"id": key})
    assert data["url"].startswith("data:image/png;base64,") and not data["reading"]
    assert not cover.state() and _caller("cover", "read")[0] == ("io.github.tanzir71.TigerShell.UI",)
    assert data["boxes"][0]["x"] == 2
    return key


def test_capture_private_review_and_keep(desk):
    host, path = desk

    async def run():
        await capture._finished(path, "screen")
        assert "cover" in capture._notices["saved"][3]
        await capture.act("notice", {"id": "saved", "action": "cover"})
        key = await _review()
        host.ShowWindow.assert_called_with("cover:" + key)
        with pytest.raises(ControlError):
            await cover.act("save", {"id": key, "boxes": []})
        # The suggested block was switched off and replaced with a manually drawn one.
        await cover.act("save", {"id": key, "boxes": [mask.rectangle(20, 20, 40, 60)]})
        assert host.notice.await_args.args[1] == "A covered copy is ready"
        await capture.act("notice", {"id": "saved", "action": "keep"})
        with Image.open(BytesIO(notes.keep.await_args.args[0].picture)) as kept:
            assert kept.getpixel((2, 3)) == (255, 255, 255) and kept.getpixel((20, 20)) == (0, 0, 0)
        phone._call.assert_not_awaited()
    asyncio.run(run())


@pytest.mark.parametrize("choice", ["cancel", "send", "replace", "pair", "original", "offline"])
def test_phone_never_sends_on_open_or_save(desk, choice, monkeypatch):
    host, path = desk
    extra = path.with_name("report.txt")
    extra.write_text("fictional file")
    args = {"id": "one", "files": [str(path), str(extra)], "reviewed": True}

    async def run():
        assert (await phone.act("send", args))["review"]
        key = await _review()
        phone._call.assert_not_awaited()
        if choice == "cancel":
            await cover.act("cancel", {"id": key})
            with pytest.raises(ControlError):
                await cover.act("read", {"id": key})
            assert not cover._ready
            return
        if choice == "original":
            await cover.act("original", {"id": key})
        else:
            await cover.act("save", {"id": key, "boxes": [mask.rectangle(1, 2, 3, 4)]})
        phone._call.assert_not_awaited()
        ready = capture._notices["saved"][0]
        notice = {"id": "saved", "action": "send"}
        if choice in ("replace", "pair"):
            if choice == "replace":
                ready.write_bytes(b"changed")
            else:
                phonefiles._identity.return_value = ("desk", "another")
            with pytest.raises(ControlError):
                await capture.act("notice", notice)
            phone._call.assert_not_awaited()
            return
        if choice == "offline":
            host.areas.modules["phonefiles"] = phonefiles
            monkeypatch.setattr(phone, "_properties", AsyncMock(return_value={"isPaired": True, "isReachable": False}))
            monkeypatch.setattr(phonefiles, "_queue", Mock())
            await capture.act("notice", notice)
            assert phonefiles._queue.call_args.args[2][0][0] == ready != path
            phone._call.assert_not_awaited()
            return
        await capture.act("notice", notice)
        phone._call.assert_awaited_once()
        call = phone._call.await_args.args
        assert call[0].endswith("/one/share") and call[2:] == ("shareUrls", "as", [[ready.as_uri(), extra.as_uri()]])
        assert (ready == path) == (choice == "original")
        with pytest.raises(ControlError):
            await capture.act("notice", notice)
    asyncio.run(run())


def test_mixed_batch_and_renamed_png(desk):
    host, path = desk
    other = path.with_name("second.dat")
    other.write_bytes(path.read_bytes())

    async def run():
        await cover.begin([path, other], "one")
        key = await _review()
        reply = await cover.act("save", {"id": key, "boxes": [mask.rectangle(0, 0, 10, 10)]})
        assert reply["next"] == await _review() != key
        await cover.act("cancel", {"id": reply["next"]})
        assert not cover._ready
        phone._call.assert_not_awaited()
    asyncio.run(run())


def test_phone_capture_requires_review_and_renewed_permission(desk, monkeypatch):
    host, path = desk
    monkeypatch.setattr(capture, "_path", lambda mode, app: path)
    monkeypatch.setattr(capture, "_spectacle", Mock(return_value=["spectacle"]))
    monkeypatch.setattr(capture, "interactive", AsyncMock(return_value=SimpleNamespace(ok=True)))
    monkeypatch.setattr(phone, "authorized", AsyncMock())

    async def run():
        await capture._take("screen", "test", 0, "one")
        key = await _review()
        await cover.act("save", {"id": key, "boxes": [mask.rectangle(0, 0, 10, 10)]})
        phone._call.assert_not_awaited()
        phone.authorized.side_effect = ControlError("Permissions changed")
        with pytest.raises(ControlError):
            await capture.act("notice", {"id": "saved", "action": "send"})
        assert phone.authorized.await_count == 2
        phone._call.assert_not_awaited()
    asyncio.run(run())


def test_closing_while_reading_discards_late_result(desk, monkeypatch):
    host, path = desk
    running = asyncio.Event()

    async def wait_for_scan(*args):
        running.set()
        await asyncio.Future()

    async def run():
        monkeypatch.setattr(cover, "_scan", wait_for_scan)
        await cover.begin([path])
        await running.wait()
        task, key = cover._current.task, cover._current.id
        assert (await cover.act("read", {"id": key}))["reading"]
        with pytest.raises(ControlError):
            await cover.act("save", {"id": key, "boxes": [mask.rectangle(0, 0, 10, 10)]})
        await cover.act("cancel", {"id": key})
        await asyncio.sleep(0)
        assert task.cancelled() and not cover._current and not cover._ready
        phone._call.assert_not_awaited()
        host.notice.assert_not_awaited()
    asyncio.run(run())
