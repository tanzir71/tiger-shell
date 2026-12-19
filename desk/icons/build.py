"""Build both freedesktop icon themes. Build dependencies: Pillow and PySide6 QtSvg."""
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

HERE = Path(__file__).resolve().parent
SIZES = (16, 22, 24, 32, 44, 48, 64, 96, 128, 256)
# Icon= in Kali's Dolphin, Firefox ESR, Konsole, Wireshark, kali-menu and
# keepassxc-{full,minimal} desktop files, plus the generic and legacy names.
APPS = {
    "files": ("folder-fill", ("org.kde.dolphin", "system-file-manager", "dolphin")),
    "browser": ("globe-hemisphere-east-fill", ("firefox-esr", "firefox")),
    "terminal": ("terminal-window-fill", ("utilities-terminal", "org.kde.konsole", "konsole")),
    "toolbox": ("toolbox-fill", ("tiger-toolbox",)),
    "wireshark": ("waveform", ("org.wireshark.Wireshark", "wireshark")),
    "burpsuite": ("arrows-left-right", ("kali-burpsuite", "burpsuite")),
    "watch": ("eye-fill", ("tiger-watch",)),
    "ingle": ("squares-four", ("tiger-ingle", "ingle")),
    "slate": ("note-pencil", ("tiger-slate", "slate")),
    "vault": ("lock-key-fill", ("keepassxc", "org.keepassxc.KeePassXC", "tiger-vault")),
    "phone": ("device-mobile", ("tiger-phone",)),
    "nabbit": ("copy", ("tiger-nabbit",)),
    "saydraft": ("microphone", ("tiger-saydraft", "saydraft")),
    "shortcut": ("keyboard", ("tiger-shortcut",)),
}


def glyph(source, colour):
    svg = (HERE / "ui" / f"{source}.svg").read_text(encoding="utf-8")
    renderer = QSvgRenderer(svg.replace("currentColor", colour).encode())
    if not renderer.isValid():
        raise ValueError(f"Check {source}.svg")
    canvas = QImage(256, 256, QImage.Format.Format_RGBA8888)
    canvas.fill(0)
    with QPainter(canvas) as painter:
        renderer.render(painter)
    return Image.frombytes("RGBA", (256, 256), bytes(canvas.constBits()))


def rounded(image):
    """Keep only the tile: corner 12 at 44, as in 03-DESIGN.md, inset 1.5 of 256 so none of the
    light background the tiles were painted on shows round the edge. Safe to run twice."""
    scale, size = 4, image.width
    big, inset = size * scale, 1.5 * size / 256 * scale
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle((inset, inset, big - inset - 1, big - inset - 1),
                                           radius=12 / 44 * big - inset, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    out = image.convert("RGBA")
    out.putalpha(ImageChops.multiply(out.getchannel("A"), mask))
    return out


def brand(size):
    """The 16-pixel tiger from the website, scaled by whole pixels and centred so it stays sharp."""
    renderer = QSvgRenderer(str(HERE.parent.parent / "docs/assets/brand/tiger-shell.svg"))
    if not renderer.isValid():
        raise ValueError("Check docs/assets/brand/tiger-shell.svg")
    canvas = QImage(16, 16, QImage.Format.Format_RGBA8888)
    canvas.fill(0)
    with QPainter(canvas) as painter:
        renderer.render(painter)
    mark = Image.frombytes("RGBA", (16, 16), bytes(canvas.constBits()))
    step = max(1, size // 16) * 16
    image = Image.new("RGBA", (size, size))
    image.paste(mark.resize((step, step), Image.Resampling.NEAREST), ((size - step) // 2, (size - step) // 2))
    return image


def build(name, parent, colour):
    root = HERE / name
    folders = {size: f"{size}x{size}/apps" for size in SIZES}
    index = ["[Icon Theme]", f"Name={name}", f"Inherits={parent},hicolor",
             "Directories=" + ",".join(folders.values())]
    for size, folder in folders.items():
        (root / folder).mkdir(parents=True, exist_ok=True)
        index.extend(["", f"[{folder}]", f"Size={size}", "Context=Applications", "Type=Fixed"])
    (root / "index.theme").write_text("\n".join(index) + "\n", encoding="utf-8", newline="\n")
    for tile, (small, aliases) in APPS.items():
        mark = glyph(small, colour)
        with Image.open(HERE / f"{tile}.png") as original:
            image = rounded(original)
        for size, folder in folders.items():
            source = mark if size <= 22 else image
            data = BytesIO()
            source.resize((size, size), Image.Resampling.LANCZOS).save(data, format="PNG")
            for alias in aliases:
                (root / folder / f"{alias}.png").write_bytes(data.getvalue())
    for size, folder in folders.items():
        brand(size).save(root / folder / "tiger-shell.png", format="PNG")
    print(f"{name}: {len(APPS)} apps, {sum(len(a) for _, a in APPS.values())} names, {len(SIZES)} sizes")


if __name__ == "__main__":
    tokens = json.loads((HERE.parent / "themes/tokens.json").read_text(encoding="utf-8"))
    ink = {theme["id"]: theme["colour"]["text.primary"] for theme in tokens["themes"]}
    build("TigerShell", "breeze-dark", ink["monsoon"])
    build("TigerShell-Light", "breeze", ink["padma"])
