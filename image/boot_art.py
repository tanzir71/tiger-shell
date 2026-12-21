"""Build the GRUB nine-slice fills, glyphs and BIOS background from desk assets."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
DESK = HERE.parent / "desk"
sys.path.insert(0, str(DESK))
from icons.build import glyph

LOADERS = HERE / "variant-tiger/bootloaders"
THEME = LOADERS / "grub-pc/theme"


def slices(name, colour, compact=False):
    # GRUB stretches the centre between these margins around the title.
    tile = Image.new("RGBA", (40 * 4, 44 * 4))
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, tile.width - 1, tile.height - 1), 32 if compact else 40, fill=colour)
    tile = tile.resize((40, 44), Image.Resampling.LANCZOS)
    for y, row in enumerate((("nw", "n", "ne"), ("w", "c", "e"), ("sw", "s", "se"))):
        for x, suffix in enumerate(row):
            left, right = (0, 16, 24, 40)[x:x + 2]
            top, bottom = ((0, 8, 36, 44) if compact else (0, 10, 16, 44))[y:y + 2]
            tile.crop((left, top, right, bottom)).save(THEME / f"{name}_{suffix}.png")


def build():
    splash = DESK / "plymouth/tiger-shell"
    field = Image.new("RGBA", (1120, 144))
    ImageDraw.Draw(field).rounded_rectangle((0, 0, 1119, 143), 32, fill="#1b1e22")
    field.resize((280, 36), Image.Resampling.LANCZOS).save(splash / "field.png")
    Image.new("RGB", (2, 16), "#ffffff").save(splash / "cursor.png")
    (THEME / "icons").mkdir(parents=True, exist_ok=True)
    for name in ("usb", "eye-slash", "fingerprint", "gear-six"):
        glyph(name, "#A8AAAF").resize((18, 18), Image.Resampling.LANCZOS).save(THEME / "icons" / f"{name}.png")
    for row, focus, compact in (("row", "focus", False), ("option", "chosen", True)):
        slices(row, "#141619e6", compact)
        slices(focus, "#26292e", compact)
    key = Image.new("RGBA", (128, 72))
    ImageDraw.Draw(key).rounded_rectangle((0, 0, 127, 71), 16, fill="#ffffff18")
    key.resize((32, 18), Image.Resampling.LANCZOS).save(THEME / "esc.png")
    mark = Image.open(HERE.parent / "docs/assets/brand/tiger-shell-64.png").convert("RGBA")
    mark.resize((52, 52), Image.Resampling.LANCZOS).save(THEME / "tiger.png")
    background = Image.open(DESK / "wallpapers/kalo.jpg").convert("RGB")
    background.resize((1440, 900), Image.Resampling.LANCZOS).save(THEME / "kalo.png", optimize=True)
    bios = ImageOps.fit(background, (640, 480))
    bios.paste(mark, (288, 52), mark)
    bios.save(LOADERS / "syslinux_common/tiger.png", optimize=True)


if __name__ == "__main__":
    build()
