"""Open every desk window in each theme, save its picture and report clipped or faint text.

Run instead of the window service in an expendable Plasma test session. It changes that
session's theme, text size and X-ray switch:

    TIGER_DISPOSABLE_SESSION=1 python3 -Es tests/theme-windows.py OUTPUT LABEL [TEXT_SIZE]
"""
import asyncio
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desk"))

from PySide6.QtCore import QEventLoop, QRectF  # noqa: E402
from PySide6.QtGui import QColor, QFont  # noqa: E402
from PySide6.QtQml import QQmlExpression  # noqa: E402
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


def main():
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
