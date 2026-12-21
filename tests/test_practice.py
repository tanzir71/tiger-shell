"""Practice sessions must never fall back to host PHP or leave a start running."""
import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell.areas import practice
from tigershell.controls import ControlError


@pytest.mark.parametrize("bad", ["PrivateNetwork", "PrivateTmp", "ProtectHome", "JoinsNamespaceOf", "Listen", ""])
def test_private_workers_and_loopback_required(monkeypatch, bad):
    def show(argv, **kwargs):
        if argv[-1].endswith(".socket"):
            return Mock(ok=True, output=("0.0.0.0" if bad == "Listen" else "127.0.0.1") + ":42001 (Stream)")
        values = dict(PrivateNetwork="yes", PrivateTmp="yes", ProtectHome="yes",
                      JoinsNamespaceOf="tiger-site-42001.service")
        if argv[-1] == "tiger-practice-php.service" and bad:
            values[bad] = "no"
        return Mock(ok=True, output="\n".join(f"{k}={v}" for k, v in values.items()))
    monkeypatch.setattr(practice, "run", show)
    if bad:
        with pytest.raises(ControlError):
            practice._isolated(42001)
    else:
        practice._isolated(42001)


@pytest.mark.parametrize("during", ["spawn", "approval", "starting"])
def test_stop_during_start_releases_pipe(monkeypatch, during):
    proc = Mock(returncode=None, wait=AsyncMock(return_value=0))
    monkeypatch.setattr(practice, "_host", Mock())
    monkeypatch.setattr(practice, "_installed", lambda key: True)
    monkeypatch.setattr(practice, "_isolated", lambda port: None)
    monkeypatch.setattr(practice, "_listening", lambda port: False)
    monkeypatch.setattr(practice, "_answers", lambda key: False)
    monkeypatch.setattr(practice, "require_unlocked", AsyncMock())
    monkeypatch.setattr(practice, "launch", Mock())

    async def check():
        entered, release = asyncio.Event(), asyncio.Event()

        async def spawn(args):
            if during == "spawn":
                entered.set()
                await release.wait()
            return proc

        async def answer():
            if during == "approval":
                entered.set()
                await release.wait()
            return b"ready\n"

        def changed(area):
            if during == "starting" and practice._phase.get("dvwa") == "starting":
                entered.set()

        proc.stdout.readline = answer
        monkeypatch.setattr(practice, "session", spawn)
        practice._host.Changed.side_effect = changed
        start = asyncio.create_task(practice.act("start", {"site": "dvwa"}))
        await asyncio.wait_for(entered.wait(), 2)
        row = practice.state()["sites"][0]
        assert row["busy"] and row["phase"] == ("starting" if during == "starting" else "approval")
        assert (await practice.act("stop", {"site": "dvwa"}))["ok"]
        release.set()
        assert (await asyncio.wait_for(start, 2))["message"] == "Stopped"
        assert not practice._sessions and not practice._busy and not practice._starting
        assert not practice.state()["sites"][0]["phase"]
        proc.stdin.close.assert_called_once()
        practice.launch.assert_not_called()

    asyncio.run(check())
