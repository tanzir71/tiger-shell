"""Every font the desk writes must read back in Qt 6 with the weight we meant."""
import os
import re

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QFont, QGuiApplication  # noqa: E402

from tigershell import appearance, paths, settings, theme  # noqa: E402
from tigershell.controls import ControlError  # noqa: E402

app = QGuiApplication.instance() or QGuiApplication([])


@pytest.mark.parametrize("changed", ["clock", "theme", "none"])
def test_appearance_undo_is_short_lived_and_preserves_the_picture(monkeypatch, changed):
    saved = dict(theme="monsoon", wallpaper="sundar", textSize=100)
    clock = [10]
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "test")
    monkeypatch.setattr(theme, "_undo", None)
    monkeypatch.setattr(theme.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(theme, "state", saved.copy)
    monkeypatch.setattr(settings, "read", lambda: {"look": saved.copy()})

    def apply(action, choice, login, previous_picture=None, *, variation=None):
        saved.update(theme=choice, wallpaper=previous_picture or choice)
        return {"ok": True}

    monkeypatch.setattr(theme, "_apply", apply)
    result = theme.change("theme", {"id": "padma"})
    assert result["previous"] == "monsoon"
    request = {"id": result["putBack"]}
    with pytest.raises(ControlError):
        theme.change("putBack", {"id": "another"})
    if changed == "clock":
        clock[0] += 6.1
    elif changed == "theme":
        saved["theme"] = "neel"
    else:
        clock[0] += 5.9
        assert theme.change("putBack", request)["ok"]
        assert saved == dict(theme="monsoon", wallpaper="sundar", textSize=100)
    with pytest.raises(ControlError):
        theme.change("putBack", request)


def test_next_theme_wraps_and_keeps_the_short_undo(monkeypatch):
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "test")
    monkeypatch.setattr(theme, "_undo", None)
    monkeypatch.setattr(settings, "read", lambda: {})
    monkeypatch.setattr(theme, "state", lambda: {"theme": "neel", "wallpaper": "kash",
                        "themes": [{"id": "monsoon"}, {"id": "neel"}]})
    monkeypatch.setattr(theme, "_apply", lambda action, choice, login, *args, **kwargs: {"ok": True, "value": choice})
    result = theme.change("next", {})
    assert result["value"] == "monsoon" and result["previous"] == "neel"
    assert theme.change("putBack", {"id": result["putBack"]})["value"] == "neel"


def weight(text):
    font = QFont()
    assert font.fromString(text), text
    return font


def test_first_login_fonts():
    script = (paths.PLASMA / "config/defaults.sh").read_text(encoding="utf-8")
    fonts = re.findall(r"'([^',]+(?:,[^',]+){9,})'", script)
    assert len(fonts) == 4
    sizes = []
    for text in fonts:
        font = weight(text)
        assert font.family() in ("Geist", "Geist Mono")
        assert font.weight() == (QFont.Weight.Medium if ",500," in text else QFont.Weight.Normal), text
        sizes.append(font.pointSizeF())
    assert sizes == [10, 9, 10, 9]  # Body, menu, fixed, active window title.


@pytest.mark.parametrize("profile", sorted((paths.THEMES / "out").glob("*/*.profile")), ids=lambda p: p.parent.name)
def test_terminal_profiles(profile):
    line, = [row for row in profile.read_text(encoding="utf-8").splitlines() if row.startswith("Font=")]
    font = weight(line[5:])
    # 9 point matches the terminal text in handover/design/desk/1.1-desk.jpg: 7.2 px a character.
    assert font.family() == "Geist Mono" and font.weight() == QFont.Weight.Normal and font.pointSize() == 9


@pytest.mark.parametrize("size", [100, 110, 125, 150])
def test_text_size_fonts(monkeypatch, size):
    written = {}
    monkeypatch.setattr(theme, "_config", lambda file, groups, key, value: written.__setitem__(key, value))
    monkeypatch.setattr(appearance, "snapshot", lambda wallpaper=False: None)
    monkeypatch.setattr(appearance, "remember", lambda before: None)
    monkeypatch.setattr(settings, "read", lambda: {})
    monkeypatch.setattr(settings, "write", lambda prefs: None)
    told = []
    monkeypatch.setattr(appearance, "tell_apps", lambda **kinds: told.append(kinds))
    sizes = []
    monkeypatch.setattr(appearance, "size_bar", sizes.append)
    assert theme._apply("textSize", size, False)["ok"]
    assert sizes == [size]
    assert told == [{"icons": False}]
    assert set(written) == {"font", "menuFont", "toolBarFont", "fixed"}
    for key, text in written.items():
        font = weight(text)
        assert font.weight() == QFont.Weight.Normal, text
        assert font.pointSizeF() == (9 if key == "menuFont" else 10) * size / 100
        assert font.family() == ("Geist Mono" if key == "fixed" else "Geist")
