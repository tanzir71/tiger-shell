"""Open every desk window in each theme, save its picture and report clipped or faint text.

Run instead of the window service in an expendable Plasma test session. It changes that
session's theme, text size and X-ray switch:

    TIGER_DISPOSABLE_SESSION=1 python3 -Es tests/theme-windows.py OUTPUT LABEL [TEXT_SIZE]

Or show the states a sheet of pictures draws, from tests/states/R7.json, and save OUTPUT/R7.1.png and
so on, plus OUTPUT/R7.json with what looked shortened or faint. Name pictures to take only those:

    TIGER_DISPOSABLE_SESSION=1 python3 -Es tests/theme-windows.py --states R7 OUTPUT [R7.3 ...]

With STATES_DISPLAY set to the X display KWin draws into (tests/desk-shots.sh does this), each picture
is the whole window with KWin's frame, as the pictures are. Without it, only what is inside the frame.
"""
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desk"))

from PySide6.QtCore import QEventLoop, QRectF, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QFont  # noqa: E402
from PySide6.QtQml import QQmlComponent, QQmlEngine, QQmlExpression  # noqa: E402
from shiboken6 import getCppPointer  # noqa: E402

from tigershell import ui_main  # noqa: E402
from tigershell.cli import Request, encode, invoke, parse  # noqa: E402

THEMES = ("monsoon", "padma", "jonaki", "neel")
WINDOWS = ("launcher", "look", "xray", "capture", "toolbox", "cheats", "phone", "arrivals", "watch", "stick",
           "welcome", "networks")
# Windows in the state a picture shows: the name for the file, the window, what to run after it opens,
# words to type into its first field, and what to run after typing.
STATES = (
    ("launcher-query", "launcher", "", "what is on my network", "launcher.search()"),
    ("toolbox-find", "toolbox", "toolbox.browse('', false)", "find pages my site doesn't link to",
     "toolbox.search(false)"),
    ("toolbox-tool", "toolbox", "toolbox.openLesson('ffuf')", "", ""),
    ("toolbox-path", "toolbox", "toolbox.openPath()", "", ""),
    ("toolbox-recipe", "toolbox", "toolbox.openRecipe('see-what-a-device-offers')", "", ""),
    ("phone-pair", "phone", "phone.pair()", "", ""),
    ("speak", "speak", "speak.phase = 'listening'; speak.seconds = 6; speak.levels = [.2, .5, .8, .4, .9, .3, .6, .7, .2, .5, .8, .3, .6, .4, .7, .2, .5, .3]; speak.show()", "", ""),
)


def luminance(colour):
    def linear(n):
        c = n / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return .2126 * linear(colour[0]) + .7152 * linear(colour[1]) + .0722 * linear(colour[2])


def ratio(a, b):
    dark, light = sorted((luminance(a), luminance(b)))
    return (light + .05) / (dark + .05)


def walk(item):
    yield item
    for child in item.childItems():
        yield from walk(child)


def opacity(item):
    value = 1.0
    while item is not None:
        value *= item.opacity()
        item = item.parentItem()
    return value


def clip_rect(item, window):
    """The visible area, and whether a scrolling list does the clipping."""
    rect = QRectF(0, 0, window.width(), window.height())
    scrolls = False
    parent = item.parentItem()
    while parent is not None:
        if parent.clip():
            rect = rect.intersected(parent.mapRectToScene(QRectF(0, 0, parent.width(), parent.height())))
            if parent.inherits("QQuickFlickable") and (
                    (parent.property("contentHeight") or 0) > parent.height() + 1
                    or (parent.property("contentWidth") or 0) > parent.width() + 1):
                scrolls = True
        parent = parent.parentItem()
    return rect, scrolls


def background(image, rect, ratio_px):
    """The most common colour in a ring just outside the text box."""
    left, top = int(rect.left() * ratio_px) - 2, int(rect.top() * ratio_px) - 2
    right, bottom = int(rect.right() * ratio_px) + 2, int(rect.bottom() * ratio_px) + 2
    width, height = image.width(), image.height()
    seen = Counter()
    for x in range(max(left, 0), min(right, width - 1) + 1, 2):
        for y in (top, bottom):
            if 0 <= y < height:
                seen[image.pixel(x, y) & 0xffffff] += 1
    for y in range(max(top, 0), min(bottom, height - 1) + 1, 2):
        for x in (left, right):
            if 0 <= x < width:
                seen[image.pixel(x, y) & 0xffffff] += 1
    if not seen:
        return None
    value = seen.most_common(1)[0][0]
    return (value >> 16 & 255, value >> 8 & 255, value & 255)


def pointer(window):
    return getCppPointer(window)[0]


def pixel_size(font: QFont):
    return font.pixelSize() if font.pixelSize() > 0 else font.pointSizeF() * 96 / 72


def inspect(window, image):
    findings = []
    ratio_px = image.width() / max(1, window.width())
    for item in walk(window.contentItem()):
        if not item.inherits("QQuickText") or not item.isVisible() or opacity(item) < .05:
            continue
        text = str(item.property("text") or "").strip()
        if not text:
            continue
        box = item.mapRectToScene(QRectF(0, 0, item.width(), item.height()))
        visible, scrolls = clip_rect(item, window)
        if box.width() < 1 or box.height() < 1 or not visible.intersects(box):
            continue
        short = " ".join(text.split())[:60]
        content = item.property("contentWidth") or 0
        # A row marked "previewed" repeats a sentence that shows in full beside the list.
        if item.property("truncated") and item.objectName() != "previewed":
            findings.append({"kind": "shortened", "text": short})
        elif content - item.width() > 1.5 and not item.property("elide"):
            findings.append({"kind": "overflows its box", "text": short, "by": round(content - item.width(), 1)})
        shown = visible.intersected(box)
        if not scrolls and (shown.width() + 1 < box.width() or shown.height() + 1 < box.height()):
            findings.append({"kind": "cut off", "text": short})
        colour = QColor(item.property("color"))
        behind = background(image, box, ratio_px)
        # Commands colour each part inside the text, so the item's own colour says nothing.
        if behind is None or "<font color=" in text:
            continue
        alpha = colour.alphaF() * opacity(item)
        front = tuple(round(f * alpha + b * (1 - alpha)) for f, b in
                      zip((colour.red(), colour.green(), colour.blue()), behind))
        font = item.property("font")
        large = pixel_size(font) >= 24 or (pixel_size(font) >= 18.66 and font.bold())
        needed = 3 if large else 4.5
        value = ratio(front, behind)
        if value < needed:
            findings.append({"kind": "faint" if item.isEnabled() else "faint, disabled", "text": short,
                             "ratio": round(value, 2), "colour": "#%02x%02x%02x" % front,
                             "background": "#%02x%02x%02x" % behind})
    screen = window.screen().availableGeometry()
    if window.width() > screen.width() or window.height() > screen.height():
        findings.append({"kind": "larger than the screen", "size": [window.width(), window.height()]})
    return findings


def natural(name):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]


def kwin_script(code):
    """Run a KWin script and return what it printed. KWin writes print() to its log, /tmp/kwin.log here."""
    log = Path("/tmp/kwin.log")
    mark = f"TIGER{time.monotonic_ns()}"
    file = Path(f"/tmp/{mark}.js")
    file.write_text(code.replace("TIGERMARK", mark), encoding="utf-8")
    start = log.stat().st_size if log.exists() else 0
    loaded = subprocess.run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.loadScript",
                             str(file), mark], capture_output=True, text=True)
    number = loaded.stdout.strip()
    subprocess.run(["qdbus6", "org.kde.KWin", f"/Scripting/Script{number}", "org.kde.kwin.Script.run"],
                   capture_output=True)
    time.sleep(.3)
    subprocess.run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", mark],
                   capture_output=True)
    file.unlink(missing_ok=True)
    if not log.exists():
        return []
    with log.open("rb") as f:
        f.seek(start)
        return [line.split(mark, 1)[1].split() for line in f.read().decode("utf-8", "replace").splitlines()
                if mark in line]


def frame(title, size, origin=None):
    """Use the reference frame size, centered unless the picture specifies a desktop position."""
    width, height = size or (0, 0)
    kwin_script(f"""
    workspace.windowList().forEach(function (w) {{
        if (w.pid !== {os.getpid()} || w.caption !== {json.dumps(title)}) return;
        var area = workspace.clientArea(KWin.MaximizeArea, w);
        var width = {width} || w.frameGeometry.width, height = {height} || w.frameGeometry.height;
        var pos = {json.dumps(origin)};
        w.frameGeometry = {{x: pos ? pos[0] : Math.round(area.x + (area.width - width) / 2),
                            y: pos ? pos[1] : Math.round(area.y + Math.max(0, (area.height - height) / 2)),
                            width: width, height: height}};
        print("TIGERMARK", "moved");
    }});""")


def where(title):
    """Where the frame of our window with this title is: x, y, width, height. None when KWin does not say."""
    found = kwin_script(f"""
    workspace.windowList().forEach(function (w) {{
        if (w.pid !== {os.getpid()} || w.caption !== {json.dumps(title)}) return;
        var g = w.frameGeometry;
        print("TIGERMARK", Math.round(g.x), Math.round(g.y), Math.round(g.width), Math.round(g.height));
    }});""")
    return tuple(int(float(v)) for v in found[-1]) if found and len(found[-1]) == 4 else None


def grab_screen(display, box, target):
    """The part of the X screen KWin draws into, with the frame and what is behind the corners."""
    x, y, width, height = box
    code = ("import sys\nfrom PySide6.QtGui import QGuiApplication\napp = QGuiApplication(sys.argv)\n"
            f"image = app.primaryScreen().grabWindow(0, {x}, {y}, {width}, {height})\n"
            f"sys.exit(0 if image.save({str(target)!r}) else 1)\n")
    env = {**os.environ, "DISPLAY": display, "QT_QPA_PLATFORM": "xcb"}
    return subprocess.run([sys.executable, "-Es", "-c", code], env=env, capture_output=True).returncode == 0


def states(sheet, out, only):
    """Show each state of tests/states/SHEET.json as its picture draws it, and save OUT/<id>.png."""
    file = ROOT / "tests" / "states" / f"{sheet}.json"
    os.environ["TIGER_STATES"] = str(file)
    data = json.loads(file.read_text(encoding="utf-8"))
    # Entries without a window are for the whole-screen steps in tests/states/SHEET.sh.
    entries = {k: v for k, v in data.items() if k != "shared" and "window" in {**data.get("shared", {}), **v}}
    chosen = sorted((only or entries), key=natural)
    missing = [p for p in chosen if p not in entries]
    if missing:
        sys.exit(f"Not in {file.name}: {', '.join(missing)}")
    out.mkdir(parents=True, exist_ok=True)
    created = ui_main.start()
    if not created:
        sys.exit("The windows did not load.")
    app, engine = created
    host = engine.rootObjects()[0]
    bridge = engine.keep[0]
    display = os.environ.get("STATES_DISPLAY", "")
    galleries = {}

    def wait(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
            time.sleep(.02)

    def script(code):
        if not code:
            return None
        expression = QQmlExpression(engine.rootContext(), host, code)
        value = expression.evaluate()
        if expression.hasError():
            raise RuntimeError(expression.error().toString())
        return value[0] if isinstance(value, tuple) else value

    def desk(request):
        try:
            return asyncio.run(invoke(request))
        except Exception as error:  # Without the service the colours still come from the file.
            print(f"{request.args[:2]}: {error}", file=sys.stderr)

    def window(name):
        """A window of main.qml by name, or a QML file under tests/states/ made for one sheet."""
        if not name.endswith(".qml"):
            return None
        if name not in galleries:
            component = QQmlComponent(engine, QUrl.fromLocalFile(str(ROOT / name)))
            made = component.create(engine.rootContext())
            if made is None:
                raise RuntimeError("; ".join(e.toString() for e in component.errors()))
            QQmlEngine.setObjectOwnership(made, QQmlEngine.ObjectOwnership.CppOwnership)
            galleries[name] = (component, made)
        return galleries[name][1]

    wait(3)
    look = (None, None)
    report = {}
    for picture in chosen:
        bridge.use(picture)
        entry = bridge.states.entry()
        theme, text = entry.get("theme", "monsoon"), entry.get("text", 100)
        if (theme, text) != look:
            # The real theme too, for KWin's frame and the widget style around our windows.
            desk(parse(["theme", theme]))
            desk(Request("Act", ("look", "textSize", encode({"id": text})), 3))
            look = (theme, text)
            wait(3)
        for other in (*WINDOWS, "asking", "leave", "shortcut", "shortcutSettings"):
            script(f"{other}.hide()")
        for _, made in galleries.values():
            made.hide()
        wait(.4)
        script(entry.get("reset", ""))
        before = {pointer(w) for w in app.allWindows() if w.isVisible()}
        made = window(entry["window"])
        if made is not None:
            made.show()
        else:
            script(f"if (!{entry['window']}.visible) {entry['window']}.toggle()")
        wait(1.5)
        if made is not None and entry.get("open"):
            # A gallery's own properties, such as its page.
            QQmlExpression(engine.rootContext(), made, entry["open"]).evaluate()
        else:
            script(entry.get("open", ""))
        wait(1)
        shown = [w for w in app.allWindows() if w.isVisible() and pointer(w) not in before
                 and hasattr(w, "grabWindow")]
        if len(shown) != 1:
            report[picture] = [{"kind": "did not open", "new": [w.title() for w in shown]}]
            print(f"{picture}: did not open ({len(shown)} new windows)", file=sys.stderr)
            continue
        target = shown[0]
        problems = []
        for kind, code in entry.get("inside", {}).items():
            part = next((i for i in walk(target.contentItem()) if i.isVisible() and
                         i.metaObject().className().split("_QMLTYPE")[0] == kind), None)
            if part is None:
                problems.append({"kind": f"no {kind} to run inside"})
                continue
            expression = QQmlExpression(QQmlEngine.contextForObject(part), part, code)
            expression.evaluate()
            if expression.hasError():
                problems.append({"kind": f"{kind}: {expression.error().toString()}"})
            wait(.5)
        if entry.get("type"):
            inside = next((i for i in walk(target.contentItem()) if i.isVisible() and
                           i.metaObject().className().split("_QMLTYPE")[0] == entry.get("field")),
                          target.contentItem())
            field = next((i for i in walk(inside) if i.inherits("QQuickTextInput") and i.isVisible()), None)
            if field is None:
                problems.append({"kind": "no field to type into"})
            else:
                field.setProperty("text", entry["type"])
                field.forceActiveFocus()
        script(entry.get("then", ""))
        wait(.5)
        # A quiz answer can repeat a description in the results list.
        scope = target.contentItem()
        if entry.get("clickInside"):
            scope = next((i for i in walk(scope) if i.isVisible() and
                          i.metaObject().className().split("_QMLTYPE")[0] == entry["clickInside"]), None)
            if scope is None:
                problems.append({"kind": f"no {entry['clickInside']} to click inside"})
        for words in entry.get("click", []) if scope is not None else []:
            button = next((i for i in walk(scope) if i.inherits("QQuickAbstractButton")
                           and i.isVisible() and i.isEnabled() and words in " ".join(
                               str(t.property("text") or "") for t in walk(i))), None)
            if button is None:
                problems.append({"kind": "nothing to click", "text": words})
                continue
            QQmlExpression(QQmlEngine.contextForObject(button), button, "click()").evaluate()
            wait(.8)
        if display:
            frame(target.title(), entry.get("size"), entry.get("origin"))
        wait(float(entry.get("wait", 1.5)))
        path = out / f"{picture}.png"
        box = (entry.get("screen") or where(target.title())) if display else None
        if box and "hoverAt" in entry:
            dx, dy = entry["hoverAt"]
            subprocess.run(["xdotool", "mousemove", str(box[0] + dx), str(box[1] + dy)],
                           env={**os.environ, "DISPLAY": display}, check=True)
            wait(.35)
        if box and "detailBox" in entry:
            dx, dy, w, h = entry["detailBox"]
            box = (box[0] + dx, box[1] + dy, w, h)
        if box is None or not grab_screen(display, box, path):
            if display:
                print(f"{picture}: KWin gave no frame, so the picture has none", file=sys.stderr)
            target.grabWindow().save(str(path))
        if display and "hoverAt" in entry:
            subprocess.run(["xdotool", "mousemove", "0", "0"], env={**os.environ, "DISPLAY": display}, check=True)
        report[picture] = problems + inspect(target, target.grabWindow())
        for problem in problems:
            print(f"{picture}: {problem}", file=sys.stderr)
        print(f"{picture}: {entry['window']} {theme} {text}%" + (f" at {box[0]},{box[1]} {box[2]}x{box[3]}"
                                                                if box else ""))
    (out / f"{sheet}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    counts = Counter(f["kind"] for findings in report.values() for f in findings)
    print(f"{sheet}: {len(report)} pictures, " + (", ".join(f"{n} {k}" for k, n in counts.items())
                                                  or "no findings"))


def main():
    if os.environ.get("TIGER_DISPOSABLE_SESSION") == "1" and len(sys.argv) >= 4 and sys.argv[1] == "--states":
        return states(sys.argv[2], Path(sys.argv[3]), sys.argv[4:])
    if os.environ.get("TIGER_DISPOSABLE_SESSION") != "1" or len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    out, label = Path(sys.argv[1]), sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) == 4 else 100
    out.mkdir(parents=True, exist_ok=True)
    created = ui_main.start()
    if not created:
        sys.exit("The windows did not load.")
    app, engine = created
    host = engine.rootObjects()[0]

    def wait(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
            time.sleep(.02)

    def script(code):
        expression = QQmlExpression(engine.rootContext(), host, code)
        value = expression.evaluate()
        if expression.hasError():
            raise RuntimeError(expression.error().toString())
        return value[0] if isinstance(value, tuple) else value

    def desk(request):
        try:
            return asyncio.run(invoke(request))
        except Exception as error:  # Record and carry on: a missing wallpaper must not stop the colours.
            print(f"{request.args[:2]}: {error}", file=sys.stderr)

    wait(3)
    desk(Request("Act", ("look", "textSize", encode({"id": size})), 3))
    desk(parse(["xray", "on"]))
    report = {}
    for theme in THEMES:
        desk(parse(["theme", theme]))
        wait(3)
        for name in WINDOWS:
            key = f"{label}-{size}-{theme}-{name}"
            for other in WINDOWS:
                script(f"{other}.hide()")
            wait(.4)
            before = {pointer(w) for w in app.allWindows() if w.isVisible()}
            script(f"{name}.toggle()")
            wait(2.5)
            shown = [w for w in app.allWindows() if w.isVisible() and pointer(w) not in before
                     and hasattr(w, "grabWindow")]
            if not script(f"{name}.visible") or len(shown) != 1:
                report[key] = [{"kind": "did not open", "new": [w.title() for w in shown],
                                "others": [w.title() for w in app.allWindows() if w.isVisible()]}]
                continue
            image = shown[0].grabWindow()
            image.save(str(out / f"{key}.png"))
            report[key] = inspect(shown[0], image)
        for state, name, opened, words, typed in STATES:
            key = f"{label}-{size}-{theme}-{state}"
            for other in WINDOWS:
                script(f"{other}.hide()")
            wait(.4)
            before = {pointer(w) for w in app.allWindows() if w.isVisible()}
            script(f"if (typeof {name}.toggle === 'function') {name}.toggle()")
            wait(1.5)
            if opened:
                script(opened)
                wait(1.5)
            shown = [w for w in app.allWindows() if w.isVisible() and pointer(w) not in before
                     and hasattr(w, "grabWindow")]
            if len(shown) != 1:
                report[key] = [{"kind": "did not open", "new": [w.title() for w in shown]}]
                continue
            if words:
                field = next((i for i in walk(shown[0].contentItem())
                              if i.inherits("QQuickTextInput") and i.isVisible()), None)
                if field is None:
                    report[key] = [{"kind": "no field to type into"}]
                    continue
                field.setProperty("text", words)
                script(typed)
                wait(2.5)
            image = shown[0].grabWindow()
            image.save(str(out / f"{key}.png"))
            report[key] = inspect(shown[0], image)
            if state == "toolbox-tool":
                # The text audit cannot see an entire row that moved off screen.
                frame_box = QRectF(0, 0, shown[0].width(), shown[0].height())
                if not any(item.inherits("QQuickAbstractButton") and item.isVisible()
                           and item.property("text") == "Back to the tool"
                           and frame_box.contains(item.mapRectToScene(QRectF(0, 0, item.width(), item.height())))
                           for item in walk(shown[0].contentItem())):
                    report[key].append({"kind": "missing or clipped Back to the tool"})
            if words:
                field.setProperty("text", "")
            script(f"{name}.hide()")
        # Windows keep the page they last showed; the next theme's plain pictures start from the first page.
        script("toolbox.page = 'catalogue'; toolbox.learning = true; toolbox.job = ''; phone.choosing = false")
    (out / f"{label}-{size}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n",
                                              encoding="utf-8")
    font = app.font()
    if font.weight() != QFont.Weight.Normal:
        report[f"{label}-{size}-application font"] = [{"kind": "wrong weight", "font": font.toString()}]
    counts = Counter(f["kind"] for findings in report.values() for f in findings)
    print(f"{label} at {size}%: {len(report)} windows, " + (", ".join(f"{n} {k}" for k, n in counts.items())
                                                           or "no findings"))


if __name__ == "__main__":
    main()
