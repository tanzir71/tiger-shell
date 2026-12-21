"""Real read-only workers in the isolated Linux QA session, with synthetic evidence."""
import asyncio
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from test_reports import desk, TOKEN, MAC
from tigershell import notebook, recipe_run, recipe_worker, recipes as registry, reports
from tigershell.areas import notes, recipes
from tigershell.controls import ControlError
from tigershell.service import _caller

LISTEN = "what-is-listening"


@pytest.fixture(autouse=True)
def clear_job(monkeypatch):
    monkeypatch.setattr(recipes, "_job", None)


async def preview(key, **inputs):
    args = dict(id=key, token=TOKEN, **inputs)
    view = await recipes.act("preview", args)
    assert view["ok"], view
    return dict(args, line=view["line"], identity=view.get("identity", ""))


async def finish(args):
    start = await recipes.act("run", args)
    assert start["phase"] == "running"
    job = {"job": start["job"]}
    await asyncio.wait_for(recipes._job.task, timeout=6)
    return await recipes.act("poll", job)


def test_approved_templates_only(desk, tmp_path):
    cards = registry.cards()
    visible = recipes.listing(cards, {"mine": True}, True)["cards"]
    assert {c["id"] for c in visible if c["runHere"]} == set(recipe_worker.COMMANDS)
    assert len(recipe_worker.COMMANDS) == 15
    for field, change in (("command", "ss -lntup | cat"), ("admin", True), ("changes", "Writes a copy")):
        assert not recipe_worker.accepts({**cards[LISTEN], field: change})
    for verb in ("run", "poll", "stop", "copyResult", "keep"):
        assert _caller("recipes", verb) == _caller("recipes", "choices")

    async def check():
        for key in ("check-my-wifi-password", "watch-my-own-traffic", "strip-hidden-details"):
            f = tmp_path / "a.png"
            f.write_bytes(b"test")
            args = await preview(key, value=str(f))
            with pytest.raises(ControlError, match="Terminal"):
                await recipes.act("run", args)
        args = await preview(LISTEN)
        with pytest.raises(ControlError, match="line changed"):
            await recipes.act("run", dict(args, line=args["line"] + " --help"))
        assert recipes._job is None
    asyncio.run(check())


def test_literal_filename_and_file_change(desk, tmp_path):
    source = tmp_path / "one's $file; name"
    source.write_bytes(b"local evidence")

    async def check():
        args = await preview("is-this-download-genuine", value=str(source))
        result = await finish(args)
        assert result["phase"] == "done", result
        assert result["lines"][0].startswith(hashlib.sha256(source.read_bytes()).hexdigest())
        source.write_text("replacement")
        with pytest.raises(ControlError, match="file changed"):
            await recipes.act("run", args)
        await recipes.act("stop", result)
    asyncio.run(check())


def test_practice_watch_and_revoked_permissions(desk, tmp_path):
    async def check():
        for kind in ("forms", "tls", "stack", "pages"):
            args = await preview(reports.CARDS[kind], site=next(iter(reports.PRACTICE)), value="--example")
            result = await finish(args)
            assert result["phase"] == "done" and "example" in result["summary"], result
        for kind, inputs in (("inventory", {}), ("device", {"device": MAC})):
            result = await finish(await preview(reports.CARDS[kind], **inputs))
            assert "Printer" in str(result) and result["phase"] == "done", result
            assert "Printer" not in str(await recipes.state())
        await recipes.act("mark", {"token": TOKEN, "mine": False})
        assert recipes._job is None
        with pytest.raises(ControlError):
            await recipes.act("copyResult", result)
        site = "https://local.example.org"
        source = tmp_path / "site.conf"
        source.write_text("ssl_protocols TLSv1.2 TLSv1.3;")
        await recipes.act("markSite", {"url": site, "mine": True})
        args = await preview(reports.CARDS["tls"], site=site, value=str(source))
        assert (await finish(args))["phase"] == "done"
        await recipes.act("markSite", {"url": site, "mine": False})
        assert recipes._job is None
        with pytest.raises(ControlError):
            await recipes.act("run", args)
    asyncio.run(check())


def test_listeners_and_result_privacy(desk):
    sample = ('tcp LISTEN 0 5 127.0.0.1:8000 0.0.0.0:* users:(("server",pid=10,fd=4))\n'
              'udp UNCONN 0 0 [::1]:53 [::]:*\ntcp LISTEN 0 5 *:8080 *:*')
    summary, lines = recipe_run.describe(LISTEN, sample)
    assert "3 listeners" in summary and "1 uses" in summary
    assert "server" in lines[1] and "8000" in lines[1] and "this computer only" in lines[2]
    assert "network interface" in lines[3]

    async def check():
        result = await finish(await preview(LISTEN))
        assert result["phase"] == "done", result
        with pytest.raises(ControlError):
            await recipes.act("copyResult", {"job": "other"})
        assert (await recipes.act("poll", result))["unchanged"]
        recipes._job.erase()
        with pytest.raises(ControlError):
            await recipes.act("poll", result)
    asyncio.run(check())


def test_watch_not_ready_is_not_an_empty_inventory(desk):
    async def check():
        args = await preview(reports.CARDS["inventory"])
        desk.areas.modules["devices"]._dirty.set()
        with pytest.raises(ControlError, match="Watch history is unavailable"):
            await recipes.act("run", args)
        assert recipes._job is None
    asyncio.run(check())


def test_long_result_clipboard_notes_and_run_again(desk, monkeypatch, tmp_path):
    sheet = tmp_path / "Review.md"
    desk.notice = AsyncMock(return_value="private-result")
    monkeypatch.setattr(notes, "_pending", {})
    monkeypatch.setattr(notes, "_host", desk)
    monkeypatch.setattr(notes, "_workspace", AsyncMock(return_value={"id": "test"}))
    monkeypatch.setattr(notes, "require_unlocked", AsyncMock())
    monkeypatch.setattr(notes, "_undo", None)
    monkeypatch.setattr(notes, "_flash", {})
    monkeypatch.setattr(notebook, "folder", lambda: tmp_path)
    monkeypatch.setattr(notebook, "destination", lambda *args: sheet)
    clipboard = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(recipes, "run", clipboard)
    source = tmp_path / "clients.csv"
    source.write_text("MAC,Hostname\n" + "".join(f"02:12:34:56:78:{i:02x},device-{i}\n" for i in range(214))
                      + "02:12:34:56:78:ff,password=example\n")

    async def check():
        args = await preview(reports.CARDS["clients"], value=str(source))
        result = await finish(args)
        assert result["phase"] == "done" and len(result["lines"]) >= 214, result
        assert not sheet.exists()
        assert (await recipes.act("copyResult", result))["ok"]
        output = clipboard.call_args.kwargs["stdin"].decode()
        assert "device-213" in output and "device-0" in output
        assert (await recipes.act("keep", result))["ok"]
        desk.notice.assert_awaited_once()
        assert not sheet.exists()
        await notes.act("notice", {"id": "private-result", "action": "keep"})
        assert next((tmp_path / "Kept").glob("*.txt")).read_text() == output
        assert args["line"] in sheet.read_text() and "device-213" not in sheet.read_text()
        again = await finish(args)
        assert again["job"] != result["job"]
        with pytest.raises(ControlError):
            await recipes.act("stop", result)
        await recipes.act("stop", again)
    asyncio.run(check())


def test_worker_denies_writes(tmp_path):
    path = tmp_path / "untouched"
    path.write_text("original")
    code = ("import os; from tigershell.recipe_worker import restrict; "
            f"restrict(os.getppid()); open({str(path)!r},'w').write('changed')")
    child = subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": str(Path('desk').resolve())})
    assert child.returncode == -signal.SIGSYS and path.read_text() == "original"


def test_stream_stop_limits_and_lost_window(desk, monkeypatch, tmp_path):
    # Deterministic timing and output volume, with no extra commands in the production allowlist.
    worker = tmp_path / "slow.py"
    worker.write_text("import sys,time\nsys.stdin.read()\nprint('first line',flush=True)\ntime.sleep(6)\n")
    monkeypatch.setattr(recipe_worker, "__file__", str(worker))

    async def check():
        args = await preview(LISTEN)
        start = await recipes.act("run", args)
        for _ in range(50):
            await asyncio.sleep(.04)
            progress = await recipes.act("poll", start)
            if progress["lines"]:
                break
        assert progress["phase"] == "running" and progress["lines"] == ["first line"]
        job = recipes._job
        await asyncio.wait_for(recipes.act("stop", start), timeout=2)
        assert job.task.done() and job.phase == "closed" and not job.data
        with monkeypatch.context() as m:
            m.setattr(recipe_run, "LEASE", .1)
            assert "closed" in (await finish(args))["summary"]
        with monkeypatch.context() as m:
            m.setattr(recipe_run, "SECONDS", .1)
            assert "limit" in (await finish(args))["summary"]
        worker.write_text("import sys\nsys.stdin.read()\nprint('x'*500000)\n")
        assert "256 KB" in (await finish(args))["summary"]
        worker.write_text("import os,signal,sys\nsys.stdin.read()\nos.kill(os.getpid(), signal.SIGSYS)\n")
        assert (await finish(args))["phase"] == "denied"
        await recipes.act("stop", {"job": recipes._job.id})
    asyncio.run(check())
