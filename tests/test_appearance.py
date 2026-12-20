"""The appearance restore point, written and read back through KConfig's own tools."""
import json
import shutil
from xml.etree import ElementTree

import pytest

from tigershell import appearance, paths
from tigershell.controls import ControlError
from tigershell.run import Result, run

pytestmark = pytest.mark.skipif(not shutil.which("kwriteconfig6"), reason="Needs KConfig tools")


@pytest.mark.parametrize("name", ["Monsoon", "Padma", "Jonaki", "Neel"])
def test_aurorae_edges_and_button_states(name):
    theme = json.loads((paths.THEMES / "out" / name.lower() / "theme.json").read_text())
    folder = paths.PLASMA / "aurorae" / ("Tiger" + name)
    frame = ElementTree.parse(folder / "decoration.svg")
    for side in ("top", "left", "right", "bottom", "bottomleft", "bottomright", "topleft", "topright"):
        edge = frame.find(f".//*[@id='decoration-{side}']")
        assert {part.get("fill") for part in edge if part.get("fill", "").startswith("#")} == {theme["surfaceSidebar"]}
    for button in ("close", "maximize", "restore", "minimize"):
        svg = ElementTree.parse(folder / (button + ".svg"))
        active = svg.find(".//*[@id='active-center']")
        assert active[0].get("fill") == "none" and active[1].get("stroke") == theme["textSecondary"]
        assert svg.find(".//*[@id='inactive-center']")[1].get("stroke") == theme["textTertiary"]
        hover = svg.find(".//*[@id='hover-center']")[0]
        assert (hover.get("width"), hover.get("height")) == ("28", "24")
        assert hover.get("fill") == theme["stateStop" if button == "close" else "surfaceHover"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    config = tmp_path / "config"
    config.mkdir()
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setattr(paths, "CONFIG", config / "tigershell")
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    calls = []

    def guarded(argv, **kwargs):
        if argv[0] == "qdbus6":
            calls.append(argv)
            return Result(1, "", "No session")
        return run(argv, **kwargs)

    monkeypatch.setattr(appearance, "run", guarded)
    return config


def write(name, groups, key, value):
    argv = ["kwriteconfig6", "--file", name]
    for group in groups:
        argv += ["--group", group]
    assert run([*argv, "--key", key, "--", value]).ok


def value(name, groups, key):
    return appearance._read(name).get((tuple(groups), key))


def test_reads_kconfig_escapes(home):
    (home / "kdeglobals").write_text("# note\n[General]\nfont=Noto Sans,10\nfixed[$e]=x\n"
                                     "[Colors:View]\nlead=\\sone\\ttwo\\\\three\\;\n"
                                     "[A][B][$i]\nkey = spaced \n", encoding="utf-8")
    values = appearance._read("kdeglobals")
    assert values == {(("General",), "font"): "Noto Sans,10", (("Colors:View",), "lead"): " one\ttwo\\three\\;",
                      (("A", "B"), "key"): "spaced"}


def test_restores_only_untouched_settings(home):
    write("kdeglobals", ["Icons"], "Theme", "breeze-dark")
    write("konsolerc", ["Desktop Entry"], "DefaultProfile", "Original.profile")
    gtk = home / "gtk-4.0"
    gtk.mkdir()
    (gtk / "gtk.css").write_text("window { margin: 1px; }\n", encoding="utf-8")
    before = appearance.snapshot()
    write("kdeglobals", ["Icons"], "Theme", "TigerShell")
    write("kwinrc", ["org.kde.kdecoration2"], "library", "org.kde.kwin.aurorae.v2")
    write("kwinrc", ["org.kde.kdecoration2"], "theme", "__aurorae__svg__TigerMonsoon")
    write("konsolerc", ["Desktop Entry"], "DefaultProfile", "TigerMonsoon.profile")
    write("kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"], "Image",
          "file:///usr/share/tigershell/wallpapers/monsoon.jpg")
    for version in ("gtk-3.0", "gtk-4.0"):
        css = home / version / "gtk.css"
        css.parent.mkdir(exist_ok=True)
        existing = css.read_text(encoding="utf-8") if css.exists() else ""
        css.write_text('@import url("tiger-shell.css");\n' + existing, encoding="utf-8")
        (home / version / "tiger-shell.css").write_text("window {}\n", encoding="utf-8")
    appearance.remember(before)

    second = appearance.snapshot()
    write("kdeglobals", ["Icons"], "Theme", "TigerShell-Light")
    appearance.remember(second)
    saved = json.loads((paths.STATE / "appearance.json").read_text(encoding="utf-8"))
    assert ["kdeglobals", ["Icons"], "Theme", "breeze-dark", "TigerShell-Light"] in saved["keys"]
    assert saved["gtk"] == {"gtk-3.0": "created", "gtk-4.0": "added"}

    write("konsolerc", ["Desktop Entry"], "DefaultProfile", "Mine.profile")
    assert appearance.restore() == []
    assert value("kdeglobals", ["Icons"], "Theme") == "breeze-dark"
    assert value("kwinrc", ["org.kde.kdecoration2"], "theme") is None
    assert value("kwinrc", ["org.kde.kdecoration2"], "library") is None
    assert value("konsolerc", ["Desktop Entry"], "DefaultProfile") == "Mine.profile"
    assert value("kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"], "Image") is None
    assert not (home / "gtk-3.0/gtk.css").exists()
    assert (gtk / "gtk.css").read_text(encoding="utf-8") == "window { margin: 1px; }\n"
    assert not list(home.glob("gtk-*/tiger-shell.css"))
    assert not (paths.STATE / "appearance.json").exists()
    assert appearance.restore() == []


def test_values_from_the_desk_are_not_restored(home):
    write("kdeglobals", ["Icons"], "Theme", "TigerShell")
    write("kdeglobals", ["General"], "font", "Geist,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
    write("kwinrc", ["org.kde.kdecoration2"], "library", "org.kde.kwin.aurorae.v2")
    write("kwinrc", ["org.kde.kdecoration2"], "theme", "__aurorae__svg__TigerMonsoon")
    before = appearance.snapshot()
    write("kdeglobals", ["Icons"], "Theme", "TigerShell-Light")
    write("kdeglobals", ["General"], "font", "Geist,12.5,-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
    write("kwinrc", ["org.kde.kdecoration2"], "theme", "__aurorae__svg__TigerPadma")
    appearance.remember(before)
    assert appearance.restore() == []
    assert appearance._read("kdeglobals") == {}
    assert appearance._read("kwinrc") == {}


def test_wallpaper_goes_back_unless_changed(home, monkeypatch):
    desktops = {"1": ["org.kde.image", "file:///home/me/sea.jpg"], "2": ["org.kde.color", ""],
                "3": ["org.kde.image", "file:///usr/share/tigershell/wallpapers/neel.jpg"]}
    scripts = []

    def plasma(script):
        scripts.append(script)
        if script == appearance._READ:
            return [[key, *row] for key, row in desktops.items()]
        return ["1", "3"]

    monkeypatch.setattr(appearance, "_plasma", plasma)
    before = appearance.snapshot(wallpaper=True)
    ours = "file:///usr/share/tigershell/wallpapers/padma.jpg"
    desktops.update({key: ["org.kde.image", ours] for key in desktops})
    appearance.remember(before)
    saved = json.loads((paths.STATE / "appearance.json").read_text(encoding="utf-8"))
    assert saved["wallpaper"] == {"1": ["org.kde.image", "file:///home/me/sea.jpg", ours],
                                  "2": ["org.kde.color", "", ours],
                                  "3": ["org.kde.image", "file:///usr/share/tigershell/wallpapers/neel.jpg", ours]}
    assert appearance.restore() == []
    sent = json.loads(scripts[-1].rsplit("})(", 1)[1].removesuffix(");"))
    assert sent["1"] == ["org.kde.image", "file:///home/me/sea.jpg", ours]
    assert sent["2"] == ["org.kde.color", "", ours]
    assert sent["3"] == ["org.kde.image", "", ours]


def test_wallpaper_failure_is_kept(home, monkeypatch):
    state = paths.STATE / "appearance.json"
    state.parent.mkdir()
    state.write_text(json.dumps({"keys": [], "gtk": {},
                                 "wallpaper": {"1": ["org.kde.image", "", "file:///x.jpg"]}}), encoding="utf-8")

    def plasma(script):
        raise ControlError("Plasma is not running.")

    monkeypatch.setattr(appearance, "_plasma", plasma)
    assert appearance.restore() == ["wallpaper"]
    assert json.loads(state.read_text(encoding="utf-8"))["wallpaper"] == {"1": ["org.kde.image", "", "file:///x.jpg"]}


@pytest.mark.parametrize("content", ["{", "[]", '{"keys": [["passwd", ["A"], "k", null, "v"]], "wallpaper": {}, "gtk": {}}',
                                     '{"keys": [], "wallpaper": {}, "gtk": {"gtk-2.0": "created"}}'])
def test_refuses_a_damaged_record(home, content):
    state = paths.STATE / "appearance.json"
    state.parent.mkdir()
    state.write_text(content, encoding="utf-8")
    with pytest.raises(ControlError, match="appearance.json"):
        appearance.snapshot()
    with pytest.raises(ControlError, match="appearance.json"):
        appearance.restore()
