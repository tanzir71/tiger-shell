"""Build both freedesktop icon themes. Build dependencies: Pillow and PySide6 QtSvg."""
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageDraw
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

HERE = Path(__file__).resolve().parent
SIZES = (16, 22, 24, 32, 44, 48, 64, 96, 128, 256)
DOCK_SLOT, DOCK_TILE = 48, 44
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
    """The 16-pixel tiger from the website, scaled by whole pixels and centred so it stays sharp.

    Drawn from the SVG's squares rather than rendered: the file moves them half a pixel down, and Qt ignores
    crispEdges, so a render smears every row over two at partial opacity."""
    svg = (HERE.parent.parent / "docs/assets/brand/tiger-shell.svg").read_text(encoding="utf-8")
    squares = re.findall(r'<rect x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)" fill="(#[0-9A-Fa-f]{6})"/>', svg)
    if not squares or len(squares) != svg.count("<rect "):
        raise ValueError("Check docs/assets/brand/tiger-shell.svg")
    mark = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(mark)
    for x, y, width, height, fill in squares:
        x, y, width, height = int(x), int(y), int(width), int(height)
        draw.rectangle((x, y, x + width - 1, y + height - 1), fill=fill)
    step = max(1, size // 16) * 16
    image = Image.new("RGBA", (size, size))
    image.paste(mark.resize((step, step), Image.Resampling.NEAREST), ((size - step) // 2, (size - step) // 2))
    return image


# Small places and folders as the line glyphs in 1.2's Files sidebar and rows. Larger sizes are
# left to the parent theme, so big folder icons stay full colour.
PLACES = {
    "folder": ("user-home", "folder"),
    "monitor": ("user-desktop",),
    "file-text": ("folder-documents",),
    "download-simple": ("folder-downloads",),
    "image": ("folder-pictures",),
    "trash": ("user-trash", "user-trash-full"),
    "share-network": ("folder-network", "network-workgroup"),
    "clock": ("document-open-recent", "go-jump-today", "view-calendar-day"),
    "usb": ("drive-removable-media", "drive-removable-media-usb", "drive-removable-media-usb-pendrive"),
    "hard-drives": ("drive-harddisk",),
}
PLACE_SIZES = (16, 22, 24, 32)


def place(source, colour, opacity=0.7):
    """KDE repaints ColorScheme-Text with the palette's text colour; 0.7 of it is the design's grey."""
    svg = (HERE / "ui" / f"{source}.svg").read_text(encoding="utf-8")
    body = svg[svg.index(">") + 1:svg.rindex("</svg>")]
    fade = f' opacity="{opacity}"' if opacity < 1 else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">'
            f'<style id="current-color-scheme" type="text/css">.ColorScheme-Text {{ color:{colour}; }}</style>'
            f'<g class="ColorScheme-Text" fill="currentColor"{fade}>{body}</g></svg>\n')


# Every line glyph as tiger-<name>, for the bar widgets. Kirigami tints a theme icon while loading
# it, so the colour holds with software rendering, where its mask shader never runs.
GLYPHS = "scalable/actions"


def build(name, parent, colour):
    root = HERE / name
    folders = {size: f"{size}x{size}/apps" for size in SIZES}
    places = {size: f"{size}x{size}/places" for size in PLACE_SIZES}
    # Apps recolour ColorScheme-Text in our glyphs with their own palette only when the theme says so. Without
    # it each glyph keeps the colour in its file, and apps that pick up a theme change late show the wrong set.
    index = ["[Icon Theme]", f"Name={name}", f"Inherits={parent},hicolor", "FollowsColorScheme=true",
             "Directories=" + ",".join([*folders.values(), *places.values(), GLYPHS])]
    for size, folder in folders.items():
        (root / folder).mkdir(parents=True, exist_ok=True)
        index.extend(["", f"[{folder}]", f"Size={size}", "Context=Applications", "Type=Fixed"])
    for size, folder in places.items():
        (root / folder).mkdir(parents=True, exist_ok=True)
        index.extend(["", f"[{folder}]", f"Size={size}", "Context=Places", "Type=Fixed"])
        for source, aliases in PLACES.items():
            for alias in aliases:
                (root / folder / f"{alias}.svg").write_text(place(source, colour), encoding="utf-8", newline="\n")
    (root / GLYPHS).mkdir(parents=True, exist_ok=True)
    index.extend(["", f"[{GLYPHS}]", "Size=16", "MinSize=8", "MaxSize=512", "Context=Actions", "Type=Scalable"])
    glyphs = sorted(path.stem for path in (HERE / "ui").glob("*.svg"))
    for stem in glyphs:
        (root / GLYPHS / f"tiger-{stem}.svg").write_text(place(stem, colour, 1), encoding="utf-8", newline="\n")
    (root / "index.theme").write_text("\n".join(index) + "\n", encoding="utf-8", newline="\n")
    for tile, (small, aliases) in APPS.items():
        mark = glyph(small, colour)
        with Image.open(HERE / f"{tile}.png") as original:
            image = rounded(original)
        for size, folder in folders.items():
            source = mark if size <= 22 else image
            data = BytesIO()
            if size == DOCK_SLOT:
                # The dock asks for 48 (Kirigami rounds smaller slots down to 32), and 1.1's tiles are 44:
                # the tile is drawn at 44 in the middle of the 48 picture.
                picture = Image.new("RGBA", (size, size))
                inset = (size - DOCK_TILE) // 2
                picture.paste(source.resize((DOCK_TILE, DOCK_TILE), Image.Resampling.LANCZOS), (inset, inset))
                picture.save(data, format="PNG")
            else:
                source.resize((size, size), Image.Resampling.LANCZOS).save(data, format="PNG")
            for alias in aliases:
                (root / folder / f"{alias}.png").write_bytes(data.getvalue())
    for size, folder in folders.items():
        brand(size).save(root / folder / "tiger-shell.png", format="PNG")
    print(f"{name}: {len(APPS)} apps, {sum(len(a) for _, a in APPS.values())} names, {len(SIZES)} sizes, "
          f"{sum(len(a) for a in PLACES.values())} places")


if __name__ == "__main__":
    tokens = json.loads((HERE.parent / "themes/tokens.json").read_text(encoding="utf-8"))
    ink = {theme["id"]: theme["colour"]["text.primary"] for theme in tokens["themes"]}
    build("TigerShell", "breeze-dark", ink["monsoon"])
    build("TigerShell-Light", "breeze", ink["padma"])
