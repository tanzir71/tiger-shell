"""Every font the desk writes must read back in Qt 6 with the weight we meant."""
import os
import re

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QFont, QGuiApplication  # noqa: E402

from tigershell import appearance, paths, settings, theme  # noqa: E402
from tigershell.controls import ControlError  # noqa: E402

app = QGuiApplication.instance() or QGuiApplication([])


def test_offline_review_and_next_path():
    from types import SimpleNamespace
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlEngine, QQmlComponent
    from PySide6.QtQuick import QQuickItem
    from tigershell import offline
    from tigershell.bus import StatesBus

    def reply(method, args):
        if method == "State":
            cases = offline.public({})
            for step in cases[0]["steps"]:
                step["done"] = True
            return {"steps": [], "offline": cases}
        return {"ok": True, "preview": "example", "location": "/example"}

    engine = QQmlEngine()
    desk = StatesBus(SimpleNamespace(entry=lambda: {}, answer=reply), engine)
    engine.rootContext().setContextProperty("desk", desk)
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(paths.UI / "OfflinePaths.qml")))
    view = component.createWithInitialProperties({"active": False, "width": 520, "height": 440})
    assert isinstance(view, QQuickItem), component.errorString()
    view.setProperty("active", True)
    app.processEvents()
    view.open(1)
    assert view.property("finished")
    view.choose(0)
    app.processEvents()
    assert view.property("count") == 6 and view.property("location") == "/example"
    view.advance()
    assert view.property("finished")
    view.open(2)
    app.processEvents()
    assert view.property("position") == 0 and view.property("count") == 0
    view.back()
    assert view.property("gallery")


def test_detail_keeps_review_available_on_second_use():
    from types import SimpleNamespace
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlEngine, QQmlComponent
    from PySide6.QtQuick import QQuickItem
    from tigershell.bus import StatesBus

    engine = QQmlEngine()
    desk = StatesBus(SimpleNamespace(entry=lambda: {}, answer=lambda method, args: {"ok": True}), engine)
    engine.rootContext().setContextProperty("desk", desk)
    component = QQmlComponent(engine)
    component.setData(b'''
        import QtQuick
        ToolDetail {
            width: 300; height: 430
            resultCount: 1; compact: false; learning: false; known: false
            manual: ""; temporary: false; offline: false
            tool: ({id: "example", name: "Example", first: "example FILE", parts: [],
                    instead: [{id: "other", why: "A different view"}]})
            lookup: ({other: {name: "Other"}})
            onUsed: {
                if (!known) {
                    known = true
                    congratulate(1)
                }
            }
        }
    ''', QUrl.fromLocalFile(str(paths.UI / "DetailTest.qml")))
    detail = component.create()
    assert isinstance(detail, QQuickItem), component.errorString()
    assert not detail.property("explaining")
    detail.pick("file:///tmp/example.txt")
    assert detail.property("explaining")
    detail.primary()
    app.processEvents()
    assert detail.property("milestone") == "You know Example now. That makes 1."
    review = next(item for item in detail.findChildren(QQuickItem)
                  if item.inherits("QQuickAbstractButton") and item.property("text") == "Ask me again")
    assert review.isVisible() and review.isEnabled()
    detail.primary()
    app.processEvents()
    assert not detail.property("milestone") and detail.property("phase") == "sent"


def test_small_screen_metrics_and_fixed_answers():
    from types import SimpleNamespace
    from PySide6.QtCore import QUrl
    from PySide6.QtQml import QQmlEngine, QQmlComponent
    from PySide6.QtQuick import QQuickItem, QQuickWindow
    from tigershell.bus import StatesBus

    engine = QQmlEngine()
    size = 100
    desk = StatesBus(SimpleNamespace(entry=lambda: {"text": size}), engine)
    engine.rootContext().setContextProperty("desk", desk)
    component = QQmlComponent(engine)
    component.setData(b'''
        import QtQuick
        import "kit" as Kit
        Kit.Question {
            availableHeight: 240
            availableWidth: 600
            title: "Save a copy?"
            text: "Choose the drive where the copy will go. ".repeat(25)
            actions: [{id: "cancel", title: "Not now"}, {id: "save", title: "Save", kind: "main"}]
            readonly property int heading: Kit.Theme.title
            readonly property int iconSize: Kit.Theme.icon
            readonly property int twoLines: Kit.Theme.listHeight
            readonly property int threshold: Kit.Theme.menuThreshold
        }
    ''', QUrl.fromLocalFile(str(paths.UI / "SizingTest.qml")))
    question = component.create()
    assert isinstance(question, QQuickItem), component.errorString()
    window = QQuickWindow()
    window.resize(600, 240)
    question.setParentItem(window.contentItem())
    window.show()
    app.processEvents()
    assert (question.width(), question.property("heading"), question.property("iconSize")) == (372, 20, 16)
    size = 150
    desk._look()
    app.processEvents()
    window.grabWindow()  # Run layout polish at the new text size.
    assert (question.width(), question.property("heading"), question.property("iconSize")) == (502, 28, 20)
    assert (question.property("twoLines"), question.property("threshold")) == (58, 1240)
    assert question.height() == 240 and question.property("radius") == 14
    body = next(i for i in question.childItems() if i.inherits("QQuickFlickable"))
    assert body.property("contentHeight") > body.height() > 0
    footer = question.findChild(QQuickItem, "questionActions")
    assert footer.y() >= body.y() + body.height()
    assert footer.y() + footer.height() <= question.height()
    assert footer.height() == 38  # Both answers fit on a single line.
    window.close()
    question.deleteLater()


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
