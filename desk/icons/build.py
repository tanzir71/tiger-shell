"""Build both freedesktop icon themes. Build dependencies: Pillow and PySide6 QtSvg."""
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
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
            image = original.convert("RGBA")
        for size, folder in folders.items():
            source = mark if size <= 22 else image
            data = BytesIO()
            source.resize((size, size), Image.Resampling.LANCZOS).save(data, format="PNG")
            for alias in aliases:
                (root / folder / f"{alias}.png").write_bytes(data.getvalue())
    print(f"{name}: {len(APPS)} apps, {sum(len(a) for _, a in APPS.values())} names, {len(SIZES)} sizes")


if __name__ == "__main__":
    tokens = json.loads((HERE.parent / "themes/tokens.json").read_text(encoding="utf-8"))
    ink = {theme["id"]: theme["colour"]["text.primary"] for theme in tokens["themes"]}
    build("TigerShell", "breeze-dark", ink["monsoon"])
    build("TigerShell-Light", "breeze", ink["padma"])
