"""Local tests for the Kali session. No access to the user's prompt, clipboard or settings."""
import json
import os
from configparser import ConfigParser
from pathlib import Path
import select
import shutil
import subprocess
import sys
from time import monotonic
from types import SimpleNamespace

import pytest

from tigershell import paths, terminal
from tigershell.controls import Controls, ControlError


def test_learning_summary_requires_two_independent_answers(tmp_path, monkeypatch):
    from tigershell import learn

    monkeypatch.setattr(learn, "PROGRESS", tmp_path / "learned.json")
    steps = learn.snapshot()["steps"]
    assert len(steps) == 8
    for index, step in enumerate(steps):
        assert learn.check(step["id"], "gaps", step["guided"])["correct"]
        first = learn.check(step["id"], "alone", step["guided"])
        assert not first["path"]["steps"][index]["known"]
        second = learn.check(step["id"], "alone", step["guided"])
        assert sum(s["known"] for s in second["path"]["steps"]) == index + 1
    saved = learn.PROGRESS.read_text()
    assert all(step["known"] for step in learn.snapshot()["steps"])
    assert all(step["guided"] not in saved for step in steps)
    assert learn.PROGRESS.read_text() == saved


def test_recipe_order_and_undo():
    from tigershell import recipes

    cards = recipes.cards()
    assert len(cards) == 24
    assert all(row["undo"].strip() for row in cards.values())
    for group in recipes.GROUPS:
        order = [row["order"] for row in cards.values() if row["group"] == group]
        assert order == list(range(1, len(order) + 1))
    assert [row["id"] for row in cards.values() if row["group"] == "Practice"] == [
        "start-a-practice-site", "test-a-form-there", "stop-the-practice-site"]
    local = cards["check-my-wifi-password"]
    assert not local["needs"] and not local["mine_only"]
    assert recipes.prepare(local, "ignored", "") == 'systemd-ask-password "Wi-Fi password" | keepassxc-cli estimate'
    assert recipes.prepare(cards["strip-hidden-details"], "/tmp/a b", "") == "mat2 '/tmp/a b'"


def test_traffic_preview_uses_only_the_current_address(monkeypatch):
    import asyncio
    from tigershell import recipes as registry
    from tigershell.areas import recipes

    def props(**kwargs):
        return {k: SimpleNamespace(value=v) for k, v in kwargs.items()}

    nm = recipes.net.NM
    config = props(AddressData=[props(address="192.0.2.10")])
    objects = {
        "/active": {nm + ".Connection.Active": props(State=2, Type="802-3-ethernet", Devices=["/dev"],
                                                     Id="Test", Uuid="abc", Ip4Config="/config")},
        "/dev": {nm + ".Device": props(Interface="eth0")},
        "/config": {nm + ".IP4Config": config},
    }

    async def call(*args):
        return ("owner",) if args[4] == "GetNameOwner" else (objects,)

    async def unlocked(bus):
        pass

    monkeypatch.setattr(recipes, "_host", SimpleNamespace(bus=None, Changed=lambda area: None,
                                                         areas=SimpleNamespace(modules={})))
    monkeypatch.setattr(recipes, "_scope", dict(recipes._scope))
    monkeypatch.setattr(recipes, "_identity", None)
    monkeypatch.setattr(recipes, "_options", {})
    monkeypatch.setattr(recipes, "_selected", "")
    monkeypatch.setattr(recipes.networks, "system_bus", lambda: SimpleNamespace(connected=True))
    monkeypatch.setattr(recipes, "_call", call)
    monkeypatch.setattr(recipes, "require_unlocked", unlocked)

    async def check():
        network = (await recipes.state())["network"]
        args = {"id": "watch-my-own-traffic", "value": "192.0.2.99", "token": network["token"]}
        with pytest.raises(ControlError):
            await recipes.act("preview", args)
        await recipes.act("mark", {"token": network["token"], "mine": True})
        line = (await recipes.act("preview", args))["line"]
        assert line == "sudo tcpdump -n -c 200 -i eth0 host 192.0.2.10"
        config.update(props(AddressData=[props(address="192.0.2.11")]))
        with pytest.raises(ControlError):
            await recipes.act("put", {**args, "line": line})
        assert not (await recipes.state())["network"]["mine"]
        objects["/second"] = {nm + ".Connection.Active": props(State=2, Type="802-3-ethernet", Devices=["/dev2"],
                                                                Id="Second", Uuid="def")}
        objects["/dev2"] = {nm + ".Device": props(Interface="eth1")}
        snap = await recipes.state()
        assert not snap["network"]["token"]
        assert len(snap["network"]["options"]) == 2
        assert snap["locked"] and all("command" not in row for row in snap["locked"])
        selected = snap["network"]["options"][1]["id"]
        result = await recipes.act("select", {"id": selected})
        assert result["network"]["name"] == "Second" and not result["network"]["mine"]
        del objects["/second"]
        with pytest.raises(ControlError):
            await recipes.act("select", {"id": selected})
        card = registry.cards()[args["id"]]
        for address in ("", "invalid", "192.0.2.10 or host example", "0.0.0.0", "ff00::1"):
            with pytest.raises(ControlError):
                registry.prepare(card, "", "eth0", address)

    asyncio.run(check())


def test_recipe_files(tmp_path, monkeypatch):
    from tigershell import recipes

    monkeypatch.setenv("HOME", str(tmp_path))
    download = tmp_path / "lease agreement.pdf"
    download.write_bytes(b"sample")
    result = recipes.file_value("~/lease agreement.pdf")
    assert result["ok"] and result["size"] == 6 and result["path"] == str(download)
    wrong = recipes.file_value("~/lease agrement.pdf")
    assert not wrong["ok"] and wrong["suggestion"] == str(download)
    with pytest.raises(ControlError, match="folder"):
        recipes.file_value(str(tmp_path))
    with pytest.raises(ControlError):
        recipes.file_value("//host/share")
    download.unlink()
    assert not recipes.file_value(result["path"])["ok"]


def test_kglobalaccel_actions():
    """KGlobalAccel 6.7 ignores NoDisplay entries in its private directory."""
    wanted = json.loads((paths.PLASMA / "config/shortcuts.json").read_text())
    files = list((paths.LIB / "apps/kglobalaccel").glob("*.desktop"))
    assert len(files) == 6
    for entry in files:
        config = ConfigParser()
        config.read(entry, encoding="utf-8")
        action = config["Desktop Entry"]
        assert not action.getboolean("NoDisplay", fallback=False)
        assert not action.getboolean("Hidden", fallback=False)
        assert wanted[action["X-KDE-Shortcuts"]] == [entry.name, "_launch"]
        assert action["Exec"] == "desk ui toggle " + entry.stem.split(".")[-1]


@pytest.mark.parametrize("session, before, after", [
    ("wayland", None, ""), ("wayland", "canberra-gtk-module", "canberra-gtk-module"),
    ("x11", None, "appmenu-gtk-module"), ("x11", "canberra-gtk-module", "canberra-gtk-module:appmenu-gtk-module"),
    ("x11", "appmenu-gtk-module", "appmenu-gtk-module"), (None, None, "")])
def test_gtk_menus_stay_in_windows_on_wayland(session, before, after):
    """KWin cannot receive GTK menus on Wayland. The module would hide the menu bar anyway."""
    env = {"PATH": os.environ["PATH"]}
    for key, value in (("XDG_SESSION_TYPE", session), ("GTK_MODULES", before)):
        if value is not None:
            env[key] = value
    result = subprocess.run(["sh", "-c", '. "$1"; printf %s "${GTK_MODULES:-}"', "sh",
                             str(paths.PLASMA / "config/tiger-shell.sh")], env=env, capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout == after


@pytest.mark.parametrize("original", [None, b"", b"export LANG=C", b"export LANG=C\n",
                                      b"source /etc/zsh/zshrc.d/tiger.zsh\n"])
def test_uninstall_shell_preserves_user_config(tmp_path, monkeypatch, original):
    from tigershell import activation
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    monkeypatch.setattr(activation, "_GLOBAL_RC", tmp_path / "global")
    path = tmp_path / ".zshrc"
    if original is not None:
        path.write_bytes(original)
        mode = path.stat().st_mode
    activation._shell(False)
    activation._shell(False)
    assert path.read_bytes().count(b"source /etc/zsh/zshrc.d/tiger.zsh") == 1
    activation._shell(True)
    activation._shell(True)
    if original is None:
        assert not path.exists()
    else:
        assert path.read_bytes() == original
        assert path.stat().st_mode == mode


def test_shell_hook_keeps_later_edits(tmp_path, monkeypatch):
    from tigershell import activation
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    monkeypatch.setattr(activation, "_GLOBAL_RC", tmp_path / "global")
    path = tmp_path / ".zshrc"
    path.write_bytes(activation._HOOK)
    activation._shell(False)
    activation._shell(True)
    assert path.read_bytes() == activation._HOOK
    path.write_bytes(b"original\n")
    activation._shell(False)
    with path.open("ab") as out:
        out.write(b"more\n")
    activation._shell(True)
    assert path.read_bytes() == b"original\nmore\n"


@pytest.mark.parametrize("line", ["", " ", "one\ntwo", "one\rtwo", "a\u2028b", "a\u2029b",
                                  "a\0b", "a\033b", "a\tb", "a\ud800b", "ls \u202e#gpj.txt",
                                  "echo \u2066safe\u2069", "a\u200fb", "a\u061cb", "x" * 4097])
def test_terminal_rejects_controls(line):
    with pytest.raises(ControlError, match="one line"):
        terminal.put(line)


def test_terminal_keeps_bangla_joiners():
    """Bangla needs the zero-width joiner and non-joiner to write some conjuncts."""
    assert not {"\u200c", "\u200d"} & terminal.BIDI


def test_session_client_without_service():
    pytest.importorskip("dbus_fast")
    if not shutil.which("dbus-run-session"):
        pytest.skip("Needs an isolated D-Bus session")
    result = subprocess.run(["dbus-run-session", "--", sys.executable, "-Es", "-m", "tigershell.cli",
                             "list", "sound", "--json"], cwd=paths.LIB, capture_output=True,
                            text=True, timeout=10, check=True)
    assert "sound.volume" in {row["id"] for row in json.loads(result.stdout)}


def test_control_descriptions():
    controls = Controls()
    for entry in controls.list():
        info = controls.why(entry["id"])
        assert info["command"] and info["touches"] and info["explain"]
        assert info["admin"] is entry["admin"]


def read_until(fd, marker):
    output = b""
    deadline = monotonic() + 5
    while marker not in output:
        assert select.select([fd], [], [], max(0, deadline - monotonic()))[0], output
        chunk = os.read(fd, 4096)
        assert chunk
        output += chunk
    return output


@pytest.mark.skipif(sys.platform != "linux" or not shutil.which("zsh"), reason="Zsh prompt on Linux")
def test_editable_prompt(tmp_path, monkeypatch):
    """A real interactive shell on a private pseudo-terminal, without Konsole."""
    import pty
    import signal
    pytest.importorskip("watchdog")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(terminal, "launch", lambda _: pytest.fail("Unexpected external window"))
    # Ctrl+G reports the buffer and clears it without accepting a line.
    (tmp_path / ".zshrc").write_text(
        'PS1="TEST> "\nsource "$HOOK"\n'
        'inspect_buffer() { print -r -- "BUFFER=[$BUFFER]"; BUFFER=""; zle redisplay }\n'
        'zle -N inspect_buffer\nbindkey "^G" inspect_buffer\n', encoding="utf-8")
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(tmp_path)
        os.execve(shutil.which("zsh"), ["zsh", "-i"], {
            "HOME": str(tmp_path), "XDG_RUNTIME_DIR": str(tmp_path), "ZDOTDIR": str(tmp_path),
            "HOOK": str(paths.LIB / "shell/tiger.zsh"), "LC_ALL": "C.UTF-8", "TERM": "xterm",
            "PATH": "/usr/bin:/bin",
        })
    try:
        read_until(fd, b"\033[?1004h")
        os.write(fd, b"echo unfinished")
        read_until(fd, b"unfinished")
        with pytest.raises(ControlError, match="half-typed line in Terminal"):
            terminal.put("echo replacement", os.getpid())
        assert not (paths.runtime() / "line.answer").exists()
        os.write(fd, b"\033[O\x07")
        read_until(fd, b"BUFFER=[echo unfinished]")
        with pytest.raises(ControlError, match="half-typed line in Terminal"):
            terminal.put("echo replacement", -1)
        os.write(fd, b"\033[I\x07")
        read_until(fd, b"BUFFER=[]")
        from tigershell import tool_progress
        from tigershell.areas import tools
        monkeypatch.setattr(paths, "STATE", tmp_path / "progress")
        first = tools._snapshot()["featured"][0]
        tool_progress.record(first, answer=True)
        row = tools.catalogue()[0][first]
        command = row["first"].replace("FILE", "'/tmp/private name'").replace("FOLDER", "'/tmp/private folder'")
        for count in (1, 2):
            result = terminal.put(command, os.getpid())
            assert result["ok"] and result["progress"]["new"] == (count == 2)
            with pytest.raises(ControlError, match="half-typed"):
                terminal.put(command, os.getpid())
            os.write(fd, b"\x07")
            read_until(fd, f"BUFFER=[{command}]".encode())
        reopened = tools._snapshot()
        assert first in reopened["known"] and first not in reopened["featured"]
        assert reopened["progress"][first]["used"] == 2
        assert "private" not in (paths.STATE / "tools.json").read_text()
        line = "echo 'hello বাংলা' > was-executed"
        assert terminal.put(line, os.getpid())["ok"]
        os.write(fd, b"\x07")
        read_until(fd, f"BUFFER=[{line}]".encode())
        assert not (tmp_path / "was-executed").exists()
        assert not (paths.runtime() / "line").exists()
        assert not (paths.runtime() / "line.target").exists()
        os.write(fd, b"\033[O\x07")
        read_until(fd, b"BUFFER=[]")
        with pytest.raises(ControlError, match="empty terminal prompt"):
            terminal.put("pwd", os.getpid())
    finally:
        os.close(fd)
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)


@pytest.fixture
def engine(tmp_path, monkeypatch):
    pytest.importorskip("dbus_fast")
    from tigershell import loadout
    monkeypatch.setattr(paths, "STATE", tmp_path)
    monkeypatch.setattr(paths, "HISTORY", tmp_path / "history.json")
    monkeypatch.setattr(loadout, "RULES", tmp_path / "rules.json")
    host = SimpleNamespace(controls=Controls())
    obj = loadout.Loadout(host)
    host.controls.restore_loadout = obj.restore
    return obj


@pytest.mark.skipif(sys.platform != "linux", reason="Linux file flags")
def test_review_and_grouped_undo(tmp_path, engine):
    path = tmp_path / "desk.toml"
    path.write_text('tiger_shell=1\n[arrivals]\nrules=[{when="a photo",lands="phone",do="ask me"}]\n')
    token = engine.check(path)["review"]
    path.write_text(path.read_text().replace("ask me", "do nothing"))
    with pytest.raises(ControlError, match="changed"):
        engine.use(path, token)
    assert not paths.HISTORY.exists()
    with pytest.raises(ControlError, match="Review"):
        engine.use(path, token)
    fresh = engine.check(path)["review"]
    assert engine.use(path, fresh)["ok"]
    assert json.loads((tmp_path / "rules.json").read_text())[0]["do"] == "do nothing"
    with pytest.raises(ControlError, match="Review"):
        engine.use(path, fresh)
    assert engine.controls.undo()["loadout"]
    assert json.loads((tmp_path / "rules.json").read_text()) == []


@pytest.mark.skipif(sys.platform != "linux", reason="Linux file flags")
def test_loadout_tool_progress(tmp_path, engine):
    from tigershell import tool_progress
    tool_progress.record("testdisk", answer=True)
    path = tmp_path / "tools.toml"
    path.write_text('tiger_shell=1\n[tools.rfkill]\nasked="2026-12-20"\nused=2\nlast="2026-12-20"\n')
    assert engine.use(path, engine.check(path)["review"])["ok"]
    assert tool_progress.known(tool_progress.progress()["rfkill"])
    assert engine.controls.undo()["loadout"]
    assert list(tool_progress.progress()) == ["testdisk"]
    assert tool_progress.delivered("unknown command") is None
    assert tool_progress.delivered("exiftool '/tmp/a b'")["record"]["used"] == 1
    assert tool_progress.delivered("exiftool '/tmp/a b' extra") is None
    assert "/tmp" not in (paths.STATE / "tools.json").read_text()
    assert (paths.STATE / "tools.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("bad", [
    {"exec": "unknown"}, {"controls": {"power.off": "on"}}, {"keys": {"launcher": "Meta+L"}},
    {"dock": {"apps": ["files", "files"]}}, {"controls": {"sound.volume": "-50"}},
    {"arrivals": {"rules": [{"when": "a file", "lands": "phone", "do": "delete"}]}},
    {"arrivals": {"rules": [{"when": "a file", "lands": "phone", "do": "ask me"}] * 2}},
    {"look": {"theme": "../../etc/passwd"}}, {"look": {"wallpaper": "/home/someone/picture.png"}},
    {"learned": {"../../progress": 1}}, {"keys": {"launcher": "Meta+Space; rm -rf ~"}},
    {"tools": {"rfkill": {"asked": "", "last": "", "used": True}}},
    {"tools": {"rfkill": {"asked": "bad date", "last": "", "used": 0}}},
    {"tools": {"unknown-package-here": {"asked": "", "last": "", "used": 0}}},
    {"controls": {"wifi": True}}, {"dock": {"apps": "files"}}, {"tiger_shell": True}, {"tiger_shell": 2},
])
def test_loadout_boundaries(engine, bad):
    from tigershell.loadout import validate
    with pytest.raises(ControlError):
        validate({"tiger_shell": 1, **bad}, engine.controls)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux file flags")
def test_loadout_files(tmp_path, engine):
    """A loadout from someone else is read only if it is a small ordinary file, and saving never replaces one."""
    from tigershell import loadout
    good = tmp_path / "good.toml"
    good.write_text("tiger_shell = 1\n")
    link = tmp_path / "link.toml"
    link.symlink_to(good)
    with pytest.raises(OSError):
        loadout._read(link)
    pipe = tmp_path / "pipe.toml"
    os.mkfifo(pipe)
    with pytest.raises(ControlError, match="ordinary file"):
        loadout._read(pipe)
    big = tmp_path / "big.toml"
    big.write_text("tiger_shell = 1\n" + "#" * loadout.LIMIT)
    with pytest.raises(ControlError, match="64 KiB"):
        loadout._read(big)
    with pytest.raises(ControlError, match="already exists"):
        loadout._write(good, "tiger_shell = 1\n")
    with pytest.raises(ControlError, match="already exists"):
        loadout._write(link, "tiger_shell = 1\n")
    assert good.read_text() == "tiger_shell = 1\n"
    fresh = tmp_path / "fresh.toml"
    loadout._write(fresh, "tiger_shell = 1\n")
    assert fresh.stat().st_mode & 0o777 == 0o600


def test_pictured_states(tmp_path):
    """tests/states files: the longest key wins, shared answers fill in, and a change edits records by id."""
    from tigershell.states import States, merge
    sheet = tmp_path / "R0.json"
    sheet.write_text(json.dumps({
        "shared": {"theme": "padma", "answers": {"State phone": {"devices": []}, "Act phone": {"ok": True}}},
        "R0.1": {"answers": {"Act phone pair": {"ok": False}}},
        "R0.2": {"theme": "neel", "answers": {"State phone": None}}}), encoding="utf-8")
    states = States(sheet)
    assert states.current == "R0.1" and states.entry()["theme"] == "padma"
    assert states.lookup("Act", ("phone", "pair", '{"id": "a"}')) == (True, {"ok": False})
    assert states.lookup("Act", ("phone", "ring", "{}")) == (True, {"ok": True})
    assert states.lookup("State", ("stick",)) == (False, None)
    assert states.answer("State", ("stick",)) == {"ok": False, "message": "The desk service is unavailable."}
    assert states.use("R0.2") == ["phone"]
    assert states.entry()["theme"] == "neel" and states.answer("State", ("phone",)) is None
    with pytest.raises(KeyError):
        states.use("R0.9")
    with pytest.raises(ValueError):
        States.local("State", ("phone",), {"from": "desk"})
    tools = [{"id": "nmap", "installed": False}, {"id": "ffuf", "installed": False}]
    changed = merge({"tools": tools, "jobs": [1]}, {"tools": {"*": {"installed": True}, "ffuf": {"installed": None}}})
    assert changed == {"tools": [{"id": "nmap", "installed": True}, {"id": "ffuf", "installed": None}], "jobs": [1]}
    assert tools[0]["installed"] is False
