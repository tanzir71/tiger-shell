"""Local tests for the Kali session. No access to the user's prompt, clipboard or settings."""
import asyncio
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
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell import paths, terminal
from tigershell.controls import Controls, ControlError


def test_bar_keeps_the_app_behind_an_overlay_without_retargeting_keys(monkeypatch):
    from collections import deque
    from tigershell.areas import front

    monkeypatch.setattr(front, "_recent", deque())
    assert front.bar_window()["name"] == "Desk"
    front.act("changed", dict(resourceClass="org.kde.dolphin", title="/test", pid=1, window="files"))
    overlay = dict(resourceClass="io.github.tanzir71.tigershell.ui", pid=2)
    for label in ("Launcher", "Capture", "X-ray"):
        front.act("changed", dict(overlay, title=label, window=label))
        assert front.state()["bar"]["name"] == "Files"
        assert front.state()["pid"] == 2
    front.act("changed", dict(overlay, title="Toolbox", window="tools"))
    assert front.state()["bar"]["own"] and front.state()["bar"]["name"] == "Toolbox"
    front.act("changed", dict(resourceClass="plasmashell", title="", desktop=True, panel=True, pid=3, window="wall"))
    assert front.state()["bar"] == {"name": "Desk", "desktop": True}


def test_bar_remembers_removed_live_device(tmp_path, monkeypatch):
    from tigershell.areas import stick

    monkeypatch.setattr(stick, "_blocks", tmp_path)
    monkeypatch.setattr(stick, "_medium", None)
    assert stick._media_status([]) == (False, False)
    medium = tmp_path / "8:1"
    medium.touch()
    mounted = ["1 1 8:1 / /run/live/medium ro - iso9660 /dev/sda1 ro"]
    assert stick._media_status(mounted) == (True, False)
    medium.unlink()
    assert stick._media_status(mounted) == (True, True)
    assert stick._media_status([]) == (True, True)


@pytest.mark.parametrize("finished", [False, True])
def test_stop_recording_only_activates_its_own_live_tray_item(monkeypatch, finished):
    from tigershell.areas import capture

    process = SimpleNamespace(pid=218, returncode=None)
    monkeypatch.setattr(capture, "_recorder", process)
    monkeypatch.setattr(capture, "recording", lambda: 42)
    monkeypatch.setattr(capture, "_host", SimpleNamespace(bus=object()))
    monkeypatch.setattr(capture, "require_unlocked", AsyncMock())
    activated = []

    async def call(bus, destination, path, iface, method, signature, args):
        if method == "Get":
            return [SimpleNamespace(value=["other/StatusNotifierItem", "rec/Tray"])]
        if method == "GetNameOwner":
            return [":1.1" if args[0] == "other" else ":1.2"]
        if method == "GetConnectionUnixProcessID":
            if args[0] == ":1.1":
                return [109]
            if finished:
                process.returncode = 0
            return [218]
        assert method == "Activate"
        activated.append((destination, path))

    monkeypatch.setattr(capture, "_call", call)
    if finished:
        with pytest.raises(ControlError):
            asyncio.run(capture.act("stop", {}))
        assert not activated
    else:
        assert asyncio.run(capture.act("stop", {}))["ok"]
        assert activated == [(":1.2", "/Tray")]


@pytest.fixture
def leaving(tmp_path, monkeypatch):
    from tigershell.areas import leave, phone

    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(leave, "_SUPPLIES", tmp_path)
    monkeypatch.setattr(leave, "_request", {})
    monkeypatch.setattr(leave, "_warned", False)
    monkeypatch.setattr(leave, "_host", None)
    monkeypatch.setattr(leave, "monotonic", lambda: clock.now)
    monkeypatch.setattr(leave, "_perform", AsyncMock())
    monkeypatch.setattr(leave.front, "focus", AsyncMock())
    monkeypatch.setattr(leave, "require_unlocked", AsyncMock())
    monkeypatch.setattr(leave.front, "state", lambda: {"recent": []})
    monkeypatch.setattr(phone, "_outgoing", {})
    monkeypatch.setattr(paths, "runtime", lambda: tmp_path)
    leave.bind(Mock(areas=SimpleNamespace(modules={"phone": phone})))
    return leave, clock


def test_wait_rechecks_and_cannot_be_replayed(leaving, monkeypatch):
    leave, _ = leaving
    tasks = [{"id": "record"}]
    monkeypatch.setattr(leave, "_busy", lambda: tasks)
    for action in ("off", "logout", "sleep", "eject"):
        assert asyncio.run(leave.act(action, {}))["mode"] == "busy"
        token = leave.state()["token"]
        with pytest.raises(ControlError):
            asyncio.run(leave.act(action, {"anyway": True}))
        asyncio.run(leave.act("wait", {"token": token}))
        with pytest.raises(ControlError):
            asyncio.run(leave.act(action, {"anyway": True, "token": token}))
        tasks[:] = [{"id": "phone"}]
        asyncio.run(leave._tick())
        assert leave.state()["mode"] == "wait"
        asyncio.run(leave.act("stay", {"token": leave.state()["token"]}))
        asyncio.run(leave._tick())
    leave._perform.assert_not_awaited()
    asyncio.run(leave.act("logout", {}))
    asyncio.run(leave.act("wait", {"token": leave.state()["token"]}))
    tasks.clear()
    asyncio.run(leave._tick())
    asyncio.run(leave._tick())
    leave._perform.assert_awaited_once_with("logout")


def test_record_copy_and_transfer_lifetimes(leaving, tmp_path, monkeypatch):
    from tigershell.areas import phone
    from tigershell.stick import Storage

    leave, _ = leaving
    monkeypatch.setattr(leave.capture, "recording", lambda: 252)
    phone._outgoing["test"] = ("Phone", 3)
    monkeypatch.setattr(phone, "_call", AsyncMock(side_effect=[2, 0]))
    (tmp_path / "backup-old").write_text("030")

    def copy(self, target, progress):
        progress(84)
        rows = leave.state()["busy"]
        assert [row["id"] for row in rows] == ["record", "copy", "phone"]
        assert rows[0]["text"].startswith("4:12")
        assert rows[1]["progress"] == 84
        raise OSError("stopped")

    monkeypatch.setattr(Storage, "_copy", copy)
    with pytest.raises(OSError):
        Storage.copy(Storage.__new__(Storage), "unused", lambda pct: None)
    assert list(leave._copies()) == []
    asyncio.run(phone._progress())
    assert phone.sending() == [("Phone", 2)]
    del leave._host.areas.modules["phone"]
    assert [row["id"] for row in leave.state()["busy"]] == ["record"]
    asyncio.run(phone._progress())
    assert phone.sending() == []


def test_critical_battery_auto_cancel_and_single_request(leaving, tmp_path):
    leave, clock = leaving
    battery = tmp_path / "BAT0"
    battery.mkdir()
    for key, value in {"type": "Battery", "scope": "Device", "capacity": "3", "status": "Discharging"}.items():
        (battery / key).write_text(value)
    assert leave._critical() is None
    (battery / "scope").write_text("System")
    asyncio.run(leave._tick())
    assert leave.state()["remaining"] == 60
    clock.now = 12
    asyncio.run(leave._tick())
    assert leave.state()["remaining"] == 48
    with pytest.raises(ControlError):
        asyncio.run(leave.act("stay", {"token": leave.state()["token"]}))
    (battery / "status").write_text("Charging")
    clock.now = 61
    asyncio.run(leave._tick())
    assert leave.state()["mode"] == "choose"
    leave._perform.assert_not_awaited()
    (battery / "status").write_text("Discharging")
    asyncio.run(leave._tick())
    for clock.now in (120, 121, 182, 183):
        asyncio.run(leave._tick())
    leave._perform.assert_awaited_once_with("off")


def test_session_objections_expire_without_forcing(leaving, monkeypatch):
    leave, clock = leaving
    recent = [dict(window="one", resourceClass="org.kde.kate", title="notes.md [modified] — Kate", pid=10)]
    monkeypatch.setattr(leave.front, "state", lambda: {"recent": recent})
    asyncio.run(leave.act("off", {}))
    assert leave.state()["app"] == "Kate"
    assert leave.state()["text"] == "notes.md has changes that are not saved."
    clock.now = 60
    asyncio.run(leave._tick())
    assert leave.state()["mode"] == "choose"
    recent[0].update(resourceClass="konsole", title="Terminal")
    monkeypatch.setattr(leave, "_drive", lambda pid: "Backup")
    asyncio.run(leave.act("eject", {}))
    assert leave.state()["drive"] == "Backup"
    asyncio.run(leave.act("show", {"token": leave.state()["token"]}))
    leave.front.focus.assert_awaited_once_with(leave._host.bus, "one")
    leave._perform.assert_not_awaited()
    asyncio.run(leave.act("logout", {}))
    recent[0].update(modal=True)
    asyncio.run(leave._tick())
    assert leave.state()["mode"] == "app"
    clock.now += 61
    asyncio.run(leave._tick())
    leave._perform.assert_awaited_once_with("logout")


def test_power_controls_need_session():
    for action in ("sleep", "logout", "off"):
        with pytest.raises(ControlError, match="Plasma"):
            Controls().set("power." + action)


def test_power_routing_and_fresh_work(leaving, monkeypatch):
    from tigershell.cli import Request
    from tigershell.service import Desk

    leave, _ = leaving
    service = SimpleNamespace(states=None, areas=SimpleNamespace(call=AsyncMock()))
    for key, action in (("off", "eject"), ("logout", "logout"), ("sleep", "sleep")):
        asyncio.run(Desk.dispatch(service, Request("Set", ("power." + key, ""), 10)))
        service.areas.call.assert_awaited_with("leave", action, {})
    jobs = [{"id": "record"}]
    monkeypatch.setattr(leave, "_busy", lambda: jobs)
    asyncio.run(leave.act("sleep", {}))
    old = leave.state()["token"]
    jobs.append({"id": "phone"})
    asyncio.run(leave.act("sleep", {"token": old, "anyway": True}))
    leave._perform.assert_not_awaited()
    assert old != leave.state()["token"]
    asyncio.run(leave.act("sleep", {"token": leave.state()["token"], "anyway": True}))
    leave._perform.assert_awaited_once_with("sleep")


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
    assert len(files) == 8
    for entry in files:
        config = ConfigParser()
        config.read(entry, encoding="utf-8")
        action = config["Desktop Entry"]
        assert not action.getboolean("NoDisplay", fallback=False)
        assert not action.getboolean("Hidden", fallback=False)
        for key in action["X-KDE-Shortcuts"].split(";"):
            assert wanted[key] == [entry.name, "_launch"]
        name = entry.stem.split(".")[-1]
        if name == "nexttheme":
            assert action["Exec"] == "desk theme --next"
        else:
            assert action["Exec"] == "desk ui toggle " + ("shortcut" if name == "cheats" else name)


def test_admin_action_prompts():
    from xml.etree import ElementTree

    expected = {"practice": ("practice-session", "tiger-toolbox", {"dvwa", "juice-shop"}),
                "watch": ("check-home-network", "tiger-watch", {None}),
                "login": ("set-login-theme", "tiger-shell", {"monsoon", "jonaki", "padma", "neel"}),
                "stick": ("stick-storage", "drive-removable-media-usb", {"setup", "copy", "clone", "restore"})}
    ids = set()
    for name, (program, icon, choices) in expected.items():
        prefix = "io.github.tanzir71.tigershell." + name
        tree = ElementTree.parse(paths.LIB / "polkit" / (prefix + ".policy"))
        for action in tree.findall("action"):
            assert action.get("id") not in ids
            ids.add(action.get("id"))
            assert action.findtext("icon_name") == icon
            message = action.findtext("message")
            assert message.startswith(action.findtext("description") + ". ")
            assert action.findtext("defaults/allow_active") == "auth_admin"
            assert action.findtext("defaults/allow_inactive") == action.findtext("defaults/allow_any") == "no"
            values = {row.get("key").split(".")[-1]: row.text for row in action.findall("annotate")}
            assert values["path"] == "/usr/lib/tigershell/" + program
            choices.remove(values.get("argv1"))
            if name == "login":
                assert values["argv1"].title() in message
        assert not choices and prefix in ids


def test_shortcut_migration(monkeypatch, tmp_path):
    from tigershell import shortcuts

    monkeypatch.setattr(shortcuts, "SAVED", tmp_path / "plasma-shortcuts.json")
    monkeypatch.setattr(shortcuts, "PREFERENCES", tmp_path / "shortcuts.json")
    original = [{"action": ["app", "test", "app", "Test"], "key": 42, "had": True}]
    shortcuts.PREFERENCES.write_text(json.dumps(original))
    assert shortcuts.preferences() == {}
    shortcuts.PREFERENCES.write_text('{"line":{"place":"right"}}')
    assert shortcuts._saved() == original
    assert shortcuts.preferences()["line"]["place"] == "right"


def test_key_order_and_release(monkeypatch):
    from tigershell import portal
    from tigershell.areas import cheats

    for app in cheats._NAMES:
        for row in cheats._keys(app):
            assert portal.chords(row["keys"])
    with pytest.raises(ControlError):
        portal.chords("Ctrl+A, unknown")
    keys = portal.Keyboard(None)
    keys.session = "test"
    sent = []

    async def capture(*args):
        sent.append(tuple(args[-1][-2:]))

    monkeypatch.setattr(portal, "_call", capture)
    asyncio.run(keys.press("Ctrl+Shift+T, F2"))
    assert sent == [(0xffe3, 1), (0xffe1, 1), (116, 1), (116, 0), (0xffe1, 0), (0xffe3, 0),
                    (0xffbf, 1), (0xffbf, 0)]
    sent.clear()
    with pytest.raises(ControlError):
        asyncio.run(keys.press("Ctrl+T", AsyncMock(side_effect=[None, ControlError("Changed")])))
    assert sent == [(0xffe3, 1), (0xffe3, 0)]


def test_shortcut_permission_and_target(monkeypatch, tmp_path):
    from tigershell.areas import cheats, front
    from tigershell import shortcuts

    monkeypatch.setattr(shortcuts, "PREFERENCES", tmp_path / "shortcuts.json")
    current = dict(resourceClass="org.kde.dolphin", window="one", title="Folder", pid=77)
    monkeypatch.setattr(front, "state", lambda: current)
    monkeypatch.setattr(front, "behind_panel", lambda: current)
    keyboard = SimpleNamespace(session="test", start=AsyncMock(), press=AsyncMock())
    monkeypatch.setattr(cheats, "_host", SimpleNamespace(bus=None, typing=SimpleNamespace(
        lock=asyncio.Lock(), keyboard=keyboard)))
    monkeypatch.setattr(cheats, "require_unlocked", AsyncMock())
    row = next(row for row in asyncio.run(cheats.state())["keys"] if row["keys"] == "Ctrl+T")
    args = {"id": row["id"], "target": "one"}
    with pytest.raises(ControlError, match="Allow"):
        asyncio.run(cheats.act("press", args))
    asyncio.run(cheats.act("allow", {"target": "one"}))
    for name in ("polkit-kde-authentication-agent-1", "kwalletd6", "ksshaskpass", "pinentry-qt", "keepassxc"):
        current.update(resourceClass=name, title="Unlock database")
        with pytest.raises(ControlError, match="password"):
            asyncio.run(cheats.act("press", args))
    current.update(resourceClass="org.kde.dolphin", window="two")
    with pytest.raises(ControlError, match="in front"):
        asyncio.run(cheats.act("press", args))
    current.update(window="one")
    cheats.require_unlocked.side_effect = ControlError("Locked")
    with pytest.raises(ControlError, match="Locked"):
        asyncio.run(cheats.act("press", args))
    cheats.require_unlocked.side_effect = None
    with pytest.raises(ControlError):
        asyncio.run(cheats.act("press", dict(args, id="Ctrl+T")))
    keyboard.press.assert_not_awaited()
    asyncio.run(cheats.act("press", args))
    assert keyboard.press.await_args.args[0] == "Ctrl+T"
    keyboard.press.assert_awaited_once()


def test_shortcut_settings_and_pictured_actions(monkeypatch, tmp_path):
    from tigershell import shortcuts
    from tigershell.states import States

    monkeypatch.setattr(shortcuts, "PREFERENCES", tmp_path / "shortcuts.json")
    for invalid in ('{"line":null}', '{"line":{"press":"yes"}}', '{"kate":[]}', '{'):
        shortcuts.PREFERENCES.write_text(invalid)
        with pytest.raises(ControlError):
            shortcuts.preferences()
    for action in ("press", "allow", "saveKey", "show"):
        with pytest.raises(ValueError):
            States.local("Act", ["cheats", action, "{}"], {"from": "desk"})
    assert States.local("Act", ["cheats", "lists", "{}"], {"from": "desk"}) == "cheats"


def test_sheet_known_words_and_manual(monkeypatch, tmp_path):
    from tigershell.areas import cheats

    monkeypatch.setattr(cheats, "_supported", lambda: {"ls", "git"})
    monkeypatch.setattr(cheats, "_manuals", lambda: {"printf", "git"})
    monkeypatch.setattr(cheats, "_host", SimpleNamespace(bus=None))
    monkeypatch.setattr(cheats, "require_unlocked", AsyncMock())
    monkeypatch.setattr(cheats.shortcuts, "preferences", lambda: {})
    monkeypatch.setattr(paths, "runtime", lambda: tmp_path)
    window = dict(resourceClass="org.kde.konsole", pid=17, window="example")
    monkeypatch.setattr(cheats.front, "behind_panel", lambda: window)
    monkeypatch.setattr(cheats.front, "state", lambda: dict(panel=True))
    p = tmp_path / "typing"
    p.write_text("gti")
    p.chmod(0o600)
    state = asyncio.run(cheats.state())
    assert state["unknownCommand"] and state["suggestion"] == "git"
    assert not state["word"] and "gti" not in json.dumps(state)
    assert state["window"] == "example"
    p.write_text("printf")
    check = Mock(return_value=SimpleNamespace(ok=True, output="/usr/share/man/man1/printf.1.gz"))
    launch = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(cheats, "run", check)
    monkeypatch.setattr(cheats, "launch", launch)
    assert asyncio.run(cheats.state())["manual"]
    with pytest.raises(ControlError):
        asyncio.run(cheats.act("manual", {"word": "git"}))
    check.assert_not_called()
    assert asyncio.run(cheats.act("manual", {"word": "printf"}))["ok"]
    check.assert_called_once_with(["man", "-w", "--", "printf"], timeout=3)
    launch.assert_called_once_with(["konsole", "--new-tab", "-e", "man", "--", "printf"])
    p.write_text("exifprobe")
    row = asyncio.run(cheats.state())["examples"][0]
    assert row["line"] == "exifprobe FILE" and len(row["parts"]) == 2
    p.write_text("git extra")
    assert not cheats._typed()
    p.write_text("git")
    p.chmod(0o644)
    assert not cheats._typed()


def test_review_sheet(tmp_path, monkeypatch):
    from tigershell.areas import cheats, tools
    monkeypatch.setattr(cheats, "_supported", lambda: set())
    monkeypatch.setattr(cheats, "_manuals", lambda: set())
    monkeypatch.setattr(cheats, "_host", SimpleNamespace(bus=None))
    monkeypatch.setattr(cheats, "require_unlocked", AsyncMock())
    monkeypatch.setattr(cheats, "run", lambda *args, **kwargs: pytest.fail("Offline review called a process"))
    monkeypatch.setattr(cheats, "_selection", lambda: ("konsole", "nmap", 17, False, ""))
    launch = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(cheats, "launch", launch)
    cheats._page.cache_clear()
    try:
        for word, tool in tools.catalogue()[0].items():
            if tool["first"]:
                assert cheats._match(word)[0] == word
                assert cheats._page(word)[0]["line"] == tool["first"]
        for word in ("nmap", "ffuf", "hydra", "tcpdump"):
            assert cheats._page(word)[0]["line"].startswith("desk review ")
        assert cheats._page("git")[0]["line"] == "git status"
        assert cheats._page("ewfinfo")[0]["parts"]
        assert asyncio.run(cheats.act("manual", {"word": "nmap"}))["ok"]
        launch.assert_called_once_with(["konsole", "--new-tab", "-e", "man", "-l", str(cheats._REVIEW_MANUAL)])
    finally:
        cheats._page.cache_clear()


def test_installed_page_index(tmp_path, monkeypatch):
    from tigershell.areas import cheats
    monkeypatch.setattr(cheats, "_CACHE", tmp_path)
    files = tmp_path / "tldr-pages/pages.en/linux"
    files.mkdir(parents=True)
    (files / "localviewer.md").touch()
    (files / "ignore.md").symlink_to(files / "localviewer.md")
    cheats._supported.cache_clear()
    try:
        assert cheats._supported() == {"localviewer"}
        page = "- Write a report:\n`localviewer -o {{FILE}}`\n- Chain:\n`localviewer | cat`"
        assert cheats._examples("localviewer", page) == [{"line": "localviewer -o FILE", "title": "Write a report"}]
    finally:
        cheats._supported.cache_clear()


def test_personal_sheet_private_lines(monkeypatch, tmp_path):
    from tigershell.areas import cheats

    monkeypatch.setattr(cheats, "_MINE", tmp_path / "mine.yaml")
    record = {"line": "a" * 600, "title": "Long line"}
    assert cheats._personal("add", record)["rows"][0]["line"] == record["line"]
    with pytest.raises(ControlError):
        cheats._personal("add", dict(record, line="a" * 601))
    row = cheats._personal("add", {"title": "Sample", "line": "sample --password placeholder"})["rows"][0]
    assert row["password"] and row["line"] == ""
    assert "placeholder" not in json.dumps(cheats._personal("mine", {}))
    assert not cheats._MINE.stat().st_mode & 0o077
    assert len(cheats._personal("remove", {"id": row["id"]})["rows"]) == 1


def test_extra_shortcuts_and_open_app_order(monkeypatch):
    from tigershell import find, portal
    from tigershell.areas import cheats

    for name in ("code", "keepassxc", "okular", "gwenview", "gimp", "ghidra", "chromium", "spectacle"):
        items = cheats._rows(name, {})
        assert len({row["keys"] for row in items}) == 12
    assert portal.chords("Ctrl+,") == [[0xffe3, ord(",")]]
    assert len(portal.chords("Ctrl+K, Ctrl+S")) == 2
    monkeypatch.setattr(find, "_desktop_files", lambda: [
        SimpleNamespace(id="app:gimp", title="GIMP"), SimpleNamespace(id="app:code", title="VS Code"),
        SimpleNamespace(id="app:org.kde.okular", title="Okular")])
    choices = cheats._apps([dict(resourceClass=key) for key in
                            ("code-oss", "pinentry", "org.kde.okular", "gimp-3.0", "org.kde.okular")])
    assert [row["app"] for row in choices] == ["code", "okular", "gimp"]
    assert all(row["running"] and row["count"] == 12 for row in choices)
    assert cheats._apps([dict(resourceClass="custom")])[0]["app"] == "custom"


def test_shortcut_changes_restore_and_personal_actions(monkeypatch, tmp_path):
    from tigershell import shortcuts
    from tigershell.areas import cheats, front

    monkeypatch.setattr(shortcuts, "PREFERENCES", tmp_path / "shortcuts.json")
    target = dict(resourceClass="org.example.office", window="w", pid=99)
    monkeypatch.setattr(front, "state", lambda: target)
    monkeypatch.setattr(front, "behind_panel", lambda: target)
    monkeypatch.setattr(cheats, "require_unlocked", AsyncMock())
    send = AsyncMock()
    monkeypatch.setattr(cheats, "_host", SimpleNamespace(bus=None, typing=SimpleNamespace(send=send)))
    launch = Mock(return_value=SimpleNamespace(ok=True))
    monkeypatch.setattr(cheats, "launch", launch)

    def act(action, **args):
        return asyncio.run(cheats.act(action, dict(args, app="org.example.office", name="Writer")))

    def rows():
        return asyncio.run(cheats.state())["keys"]

    act("saveKey", row={"title": "Greeting", "text": "Hello world"})
    act("saveKey", row={"title": "Start page", "open": "https://example.org/"})
    act("saveKey", row={"title": "Search", "keys": "Ctrl+F"})
    act("line", key="place", value="right")
    act("allow", target="w")
    assert shortcuts.PREFERENCES.stat().st_mode & 0o777 == 0o600
    key, web, words = rows()
    act("order", id=words["id"], index=0)
    assert rows()[0]["title"] == "Greeting"
    act("press", id=words["id"], target="w")
    send.assert_awaited_once_with("Hello world", False, expected="w")
    act("press", id=web["id"], target="w")
    launch.assert_called_once_with(["xdg-open", "https://example.org/"])
    act("deleteKey", id=key["id"])
    with pytest.raises(ControlError):
        act("press", id=key["id"], target="w")
    document = tmp_path / "Two words.txt"
    document.write_text("A note.")
    act("saveKey", id=web["id"], row={"title": "Note", "open": str(document)})
    act("press", id=rows()[1]["id"], target="w")
    launch.assert_called_with(["xdg-open", document.as_uri()])
    document.chmod(0o700)
    with pytest.raises(ControlError):
        act("press", id=rows()[1]["id"], target="w")
    for invalid in ({"text":"abc", "keys":"F1"}, {"open":"file:///tmp/bad"}, {"open":"relative"},
                    {"text":"an accidental return\n"}, {"keys":"Ctrl+"}):
        with pytest.raises(ControlError):
            act("saveKey", row=dict(invalid, title="Bad"))
    act("restore")
    assert shortcuts.preferences() == {"line": {"place": "right", "press": True}}


def test_mouse_shortcuts_conflict_and_restore(monkeypatch, tmp_path):
    from tigershell import shortcuts
    from tigershell.run import Result

    monkeypatch.setattr(shortcuts, "PREFERENCES", tmp_path / "shortcuts.json")
    config = {"BackButton": "Key,Alt+Left"}
    pointer = AsyncMock(return_value=True)
    monkeypatch.setattr(shortcuts, "_pointer", pointer)

    def call(argv):
        key = argv[argv.index("--key") + 1]
        if argv[0] == "kwriteconfig6":
            assert "--notify" in argv
            if argv[-1] == "--delete":
                config.pop(key)
            else:
                config[key] = argv[-1]
        return Result(0, config.get(key, ""), "")

    monkeypatch.setattr(shortcuts, "run", call)
    asyncio.run(shortcuts.mouse(None, "enabled", True))
    with pytest.raises(ControlError, match="already"):
        asyncio.run(shortcuts.mouse(None, "back", True))
    assert config == {"BackButton":"Key,Alt+Left"}
    pointer.assert_not_awaited()
    config.clear()
    asyncio.run(shortcuts.mouse(None, "back", True))
    assert config["ExtraButton1"] == "Key,Meta+Ctrl+/"
    pointer.assert_awaited_once_with(None, True)
    config["ExtraButton1"] = "Key,Alt+Left"
    asyncio.run(shortcuts.mouse(None, "enabled", False))
    assert config == {"ExtraButton1":"Key,Alt+Left"}
    pointer.assert_awaited_with(None, False)
    config.clear()
    with monkeypatch.context() as failed:
        failed.setattr(shortcuts.settings, "write_private", Mock(side_effect=OSError()))
        with pytest.raises(OSError):
            asyncio.run(shortcuts.mouse(None, "enabled", True))
    assert not config
    assert not shortcuts.preferences()["line"]["mouse"]["enabled"]
    pointer.assert_awaited_with(None, False)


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
        'inspect_buffer() { print -r -- "HINT=[$POSTDISPLAY] BUFFER=[$BUFFER]"; BUFFER=""; zle redisplay }\n'
        'inspect_word() { print -r -- "WORD=[$_tiger_word]"; zle redisplay }\n'
        'zle -N inspect_word\nbindkey "^T" inspect_word\n'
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
        os.write(fd, b"git\x14")
        read_until(fd, b"WORD=[git]")
        assert (paths.runtime() / "typing").read_text() == "git"
        assert terminal.put("git --help", os.getpid(), complete="git")["ok"]
        os.write(fd, b"\x07")
        read_until(fd, b"BUFFER=[git --help]")
        os.write(fd, b"ffuf\x14")
        read_until(fd, b"WORD=[ffuf]")
        with pytest.raises(ControlError, match="command in front"):
            terminal.put("desk review other --example", os.getpid(), complete="ffuf")
        assert terminal.put("desk review page-links --example", os.getpid(), complete="ffuf")["ok"]
        os.write(fd, b"\x07")
        read_until(fd, b"BUFFER=[desk review page-links --example]")
        assert terminal.put("pwd", os.getpid(), recipe=True)["ok"]
        read_until(fd, b"Enter runs it")
        os.write(fd, b"\x02\x07")  # Move left. The hint goes away without changing the line.
        read_until(fd, b"HINT=[] BUFFER=[pwd]")
        os.write(fd, b"echo unfinished\x14")
        read_until(fd, b"WORD=[echo]")
        assert (paths.runtime() / "typing").read_text() == "echo"
        with pytest.raises(ControlError, match="half-typed"):
            terminal.put("echo replacement", os.getpid(), complete="echo")
        with pytest.raises(ControlError, match="half-typed line in Terminal"):
            terminal.put("echo replacement", os.getpid())
        with pytest.raises(ControlError, match="half-typed line in Terminal"):
            terminal.put("echo replacement", os.getpid(), recipe=True)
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
def test_loadout_findings(tmp_path, engine, monkeypatch):
    from tigershell import learn

    monkeypatch.setattr(learn, "PROGRESS", tmp_path / "learned.json")
    path = tmp_path / "findings.toml"
    name = "passwords/failures"
    path.write_text(f'tiger_shell=1\n[learned]\n"{name}"=1\n')
    assert engine.use(path, engine.check(path)["review"])["ok"]
    assert learn.snapshot()["offline"][0]["steps"][0]["done"]
    assert engine.snapshot({"learned": {name: 1}})[0]["learned"][name] == 1
    assert engine.controls.undo()["loadout"]
    assert not learn.progress()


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


def test_loadout_preview_skips_only_unavailable_screen_and_rechecks(tmp_path, engine, monkeypatch):
    file = tmp_path / "brightness.toml"
    file.write_text('tiger_shell = 1\n[controls]\n"screen.brightness" = "75"\n'
                    '[arrivals]\nrules = [{when="a file", lands="phone", do="ask me"}]\n')
    monkeypatch.setattr(engine.controls, "get", Mock(side_effect=ControlError("No backlight", 4)))
    preview = engine.check(file)
    assert len(preview["changes"]) == 1
    assert preview["rows"][-1] == {"label": "Brightness", "before": "No screen control here",
                                    "after": "left out", "skipped": True}
    monkeypatch.setattr(engine.controls, "get", Mock(return_value={"value": "40"}))
    with pytest.raises(ControlError, match="changed"):
        engine.use(file, preview["review"])
    assert not paths.HISTORY.exists()
    again = engine.check(file)
    assert len(again["changes"]) == 2
    assert again["rows"][0] == {"label": "Brightness", "before": "40", "after": "75"}


def test_loadout_invalid_theme_points_at_its_line(engine, tmp_path):
    path = tmp_path / "unknown.toml"
    for value in ('"purple"', 'purple'):
        path.write_text('tiger_shell = 1\n\n[look]\ntheme = ' + value + '\n')
        with pytest.raises(ControlError, match="Line 4: .*theme = purple"):
            engine.check(path)
    assert not engine.reviews


def test_loadout_local_picture_does_not_travel(engine, tmp_path, monkeypatch):
    from tigershell import loadout, wallpaper
    monkeypatch.setattr(wallpaper, "_CACHE", tmp_path / "private")
    image = paths.WALLPAPERS / "sundar.jpg"
    key = wallpaper.import_picture(str(image))
    assert wallpaper.personal(key)
    assert wallpaper.picture(key, "monsoon").read_bytes() == image.read_bytes()
    data = {"tiger_shell": 1, "look": {"wallpaper": key}}
    assert loadout.validate(data, engine.controls, local=True) == data
    with pytest.raises(ControlError):
        loadout.validate(data, engine.controls)
    fake = tmp_path / "test.jpg"
    fake.write_bytes(b"not a picture")
    with pytest.raises(ControlError, match="readable"):
        wallpaper.import_picture(str(fake))
    link = tmp_path / "link.png"
    link.symlink_to(image)
    with pytest.raises(OSError):
        wallpaper.import_picture(str(link))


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
