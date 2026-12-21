"""Run only installed, read-only exercises on synthetic evidence in an isolated session."""
import asyncio
import json
import re
from pathlib import Path
import shlex
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tigershell import evidence, learn, offline, paths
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


def test_all_findings_offline(session):
    cases = asyncio.run(area.state())["offline"]
    assert [c["id"] for c in cases] == list(offline.PATHS)
    for public, case in zip(cases, offline.courses(), strict=True):
        for shown, s in zip(public["steps"], case["steps"], strict=True):
            assert not offline.PRIVATE.intersection(shown) and not shown["done"]
            step = dict(path=case["id"], id=s["id"])
            preview = act("sample", **step)
            assert preview["preview"] == (evidence.SAMPLES / s["file"]).read_text()
            gap = re.fullmatch(re.escape(s["gaps"]).replace("____", "(.+)"), s["guided"])[1]
            assert not act("put", **step, gap=gap + " ; echo bad")["ok"]
            assert act("put", **step, gap=gap)["ok"]
            req = session.dispatch.await_args.args[0]
            assert req.method == "Put"
            argv = shlex.split(req.args[0])
            assert argv == [*shlex.split(s["guided"])[:-1], preview["location"]]
            output = subprocess.check_output(argv, timeout=5, text=True)
            assert s["answer"].casefold() in output.casefold()
            wrong = act("answer", **step, answer="wrong")
            assert not wrong["correct"] and wrong["message"] == s["hint"]
            assert s["answer"].casefold() not in wrong["message"].casefold()
            correct = act("answer", **step, answer=" " + s["answer"].swapcase())
            assert correct["correct"] and correct["message"] == s["result"]
    assert session.dispatch.await_count == 18
    assert all(s["done"] for c in asyncio.run(area.state())["offline"] for s in c["steps"])
    data = json.loads(learn.PROGRESS.read_text())
    assert len(data) == 18 and all(set(r) == {"solved", "last"} for r in data.values())


@pytest.mark.parametrize("damage", ["missing", "edit", "link", "hardlink"])
def test_restore_only_lesson_copy(session, tmp_path, damage):
    step = dict(path="passwords", id="failures", answer="3", gap="-c")
    sample = act("sample", **step)
    file = Path(sample["location"])
    other = tmp_path / "other"
    other.write_text("private")
    file.unlink()
    if damage == "link":
        file.symlink_to(other)
    elif damage == "hardlink":
        file.hardlink_to(other)
    elif damage == "edit":
        file.write_text("changed")
    for action in ("sample", "answer", "put"):
        assert act(action, **step)["changed"]
    assert not learn.PROGRESS.exists()
    session.dispatch.assert_not_awaited()
    assert act("restore", **step) == sample
    assert other.read_text() == "private" and not file.is_symlink()
    assert act("answer", **step)["correct"]


def test_unknown_and_damaged_install(session, tmp_path, monkeypatch):
    with pytest.raises(ControlError):
        act("sample", path="../etc", id="failures")
    monkeypatch.setattr(evidence, "SAMPLES", tmp_path)
    (tmp_path / "sign-ins.log").write_text("damaged")
    with pytest.raises(ControlError, match="installed sample changed"):
        act("restore", path="passwords", id="failures")
