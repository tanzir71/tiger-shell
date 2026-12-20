"""Every font the desk writes must read back in Qt 6 with the weight we meant."""
import os
import re

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QFont, QGuiApplication  # noqa: E402

from tigershell import appearance, paths, settings, theme  # noqa: E402

app = QGuiApplication.instance() or QGuiApplication([])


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
