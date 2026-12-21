"""Run only installed, read-only exercises on synthetic evidence in an isolated session."""
import asyncio
from pathlib import Path
import shlex
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tigershell import evidence, learn, paths
from tigershell.areas import learn as area
from tigershell.controls import ControlError


@pytest.fixture
def session(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "runtime", lambda: tmp_path)
    monkeypatch.setattr(learn, "PROGRESS", tmp_path / "learned.json")
    host = SimpleNamespace(bus=None, dispatch=AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(area, "_host", host)
    monkeypatch.setattr(area, "require_unlocked", AsyncMock())
    return host


def act(action, **args):
    return asyncio.run(area.act(action, args))


def test_web_evidence_with_real_tools(session):
    expected = ["runtime=PHP", "/help", "2:request-27", "public E42", "W12,open", "surname"]
    for step, finding in zip(learn.snapshot()["steps"][1:-1], expected, strict=True):
        assert learn.check(step["id"], "gaps", step["guided"])["correct"]
        act("put", id=step["id"], line=step["guided"])
        request = session.dispatch.call_args.args[0]
        assert request.method == "Put"
        args = shlex.split(request.args[0])
        assert Path(args[-1]).name == step["file"]
        output = subprocess.check_output(args, text=True, timeout=5)
        assert finding in output and "private" not in output


def test_five_wrong_lines_and_quoted_values(session):
    key = "name-the-technology"
    mistakes = ["cat deployment.txt", "grep runtime= deployment.txt", "grep -F wrong deployment.txt",
                "grep -F runtime= other.txt", "grep -F runtime= deployment.txt && true"]
    messages = set()
    for line in mistakes:
        verdict = learn.check(key, "alone", line)
        assert not verdict["correct"]
        messages.add(verdict["message"])
        with pytest.raises(ControlError):
            act("put", id=key, line=line)
    assert len(messages) == 5
    assert not learn.PROGRESS.exists()
    session.dispatch.assert_not_awaited()
    line = "grep -F 'runtime=' deployment.txt"
    act("put", id=key, line=line)
    command = session.dispatch.call_args.args[0].args[0]
    assert "'runtime='" not in command
    path = Path(shlex.split(command)[-1])
    path.write_text("changed")
    assert act("put", id=key, line=line)["changed"]
    assert session.dispatch.await_count == 1
    act("restore", id=key, line=line)
    assert path.read_bytes() == (evidence.SAMPLES / path.name).read_bytes()
