"""Build a wallpaper once per device, palette and native screen size."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading

from . import paths, settings
from .controls import ControlError
from .run import run

_CACHE = paths.STATE / "wallpapers"
_LOCK = threading.Lock()
_progress = None


def progress():
    path = _progress
    if path is None:
        return None
    try:
        return min(98, path.stat().st_size)
    except OSError:
        return 0


def personal(key):
    return isinstance(key, str) and re.fullmatch(r"local-[a-f0-9]{32}-(png|jpg)", key) is not None


def import_picture(file):
    """Keep an ordinary local PNG or JPEG. The original path never goes into a loadout."""
    from PIL import Image
    if not isinstance(file, str) or not file.startswith("/") or file.startswith("//") or not file.isprintable():
        raise ControlError("Choose a picture from this computer.")
    limit = 32 * 1024 * 1024
    with os.fdopen(os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ControlError("Choose a PNG or JPEG up to 32 MB.")
        data = stream.read(limit + 1)
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as image:
            if len(data) > limit or image.width * image.height > 40000000:
                raise ControlError("Choose a picture up to 40 megapixels and 32 MB.")
            suffix = "png" if image.format == "PNG" else "jpg"
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as error:
        raise ControlError("Choose a readable PNG or JPEG.") from error
    key = f"local-{sha256(data).hexdigest()[:32]}-{suffix}"
    settings.write_private(_CACHE / f"{key}.{suffix}", data)
    return key


def recipes():
    return json.loads((paths.WALLPAPERS / "recipes.json").read_text(encoding="utf-8"))


def _seed():
    """The original serial or machine id never leaves this function."""
    medium = Path("/run/live/medium")
    identity = None
    if medium.exists():
        mounted = run(["findmnt", "--noheadings", "--output", "MAJ:MIN", "--mountpoint", str(medium)])
        if mounted.ok:
            try:
                import pyudev
                major, minor = map(int, mounted.output.split(":"))
                device = pyudev.Devices.from_device_number(pyudev.Context(), "block", os.makedev(major, minor))
                disk = device if device.device_type == "disk" else device.find_parent("block", "disk")
                for source in (disk, device):
                    if source is not None:
                        identity = source.get("ID_SERIAL_SHORT") or source.get("ID_SERIAL")
                        if identity:
                            break
            except (ImportError, OSError, ValueError, LookupError) as error:
                raise ControlError("Could not read the stick. Check python3-pyudev and the live medium.", 4) from error
            if not identity:
                raise ControlError("This stick has no readable serial number. Choose a supplied picture.", 4)
    if not identity:
        try:
            identity = Path("/etc/machine-id").read_text(encoding="ascii").strip()
        except OSError as error:
            raise ControlError("A live stick or Linux machine id is needed to weave a wallpaper.", 4) from error
        if not identity or identity == "uninitialized":
            raise ControlError("The computer has no machine id. Choose a supplied picture.", 4)
    return sha256(b"Tiger Shell wallpaper\0" + identity.encode()).digest()


def screen_size():
    result = run(["kscreen-doctor", "--json"])
    if not result.ok:
        raise ControlError("Could not read the display size. Check KScreen in Plasma.", 4)
    try:
        outputs = json.loads(result.output)["outputs"]
        display = min((o for o in outputs if o["enabled"]), key=lambda o: o.get("priority") or 999)
        size = next(m["size"] for m in display["modes"] if m["id"] == display["currentModeId"])
        w, h = int(size["width"]), int(size["height"])
        if min(w, h) < 64 or max(w, h) > 16384 or w * h > 40000000:
            raise ValueError
        return (h, w) if display.get("rotation") in (2, 8) else (w, h)
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        raise ControlError("Check that the primary display has a supported size.", 4) from error


def _parameters(recipe, digest):
    def vary(index, span):
        return (int.from_bytes(digest[index:index + 2], "big") / 65535 * 2 - 1) * span

    r = recipe.copy()
    r["seed"] ^= int.from_bytes(digest[:4], "big")
    r["rot"] += vary(4, .16)
    r["warp"] *= 1 + vary(6, .09)
    r["scale"] *= 1 + vary(8, .08)
    return [str(v) for v in (r["seed"], r["rot"], r["fx"], r["fy"], r["warp"], r["scale"],
                             r["bump"], *r["colours"], r["spec"], r["gloss"], r["fireflies"],
                             r["vignette"], r["rim"])]


def picture(choice, theme, palette=None, *, variation=""):
    global _progress
    if personal(choice):
        return _CACHE / f"{choice}.{choice[-3:]}"
    available = recipes()
    if choice != "mine":
        if choice not in available:
            raise ControlError("Choose mine or one of: " + ", ".join(available) + ".")
        return paths.WALLPAPERS / f"{choice}.jpg"
    recipe = available.get(theme)
    if recipe is None:
        if not palette:
            raise ControlError("Choose a theme with wallpaper colours.")
        recipe = dict(available["monsoon"], colours=[palette[k].lstrip("#") for k in (
            "surfaceTerminal", "surfaceWindow", "surfaceRaised", "accentBase", "textPrimary")])
    width, height = screen_size()
    seed = _seed()
    if variation:
        seed = sha256(seed + variation.encode()).digest()
    args = _parameters(recipe, seed)
    key = sha256(" ".join(args).encode()).hexdigest()[:20]
    output = _CACHE / f"{key}-{width}x{height}.png"
    with _LOCK:
        if output.is_file() and not output.is_symlink() and output.stat().st_size:
            return output
        _CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
        binary = paths.WALLPAPERS / "weave" if paths.CHECKOUT else paths.LIB / "weave"
        if not binary.is_file():
            raise ControlError("The wallpaper renderer is missing. Install the Tiger Shell look package.", 4)
        with tempfile.TemporaryDirectory(dir=_CACHE) as directory:
            temp = Path(directory) / "weave.png"
            _progress = Path(directory) / "progress"
            try:
                result = run(["nice", "-n", "15", str(binary), str(temp), str(width), str(height), *args],
                             timeout=120, env={"LC_ALL": "C", "OMP_NUM_THREADS": str(min(4, os.cpu_count() or 1)),
                                               "TIGER_WEAVE_PROGRESS": str(_progress)})
            finally:
                _progress = None
            if not result.ok:
                raise ControlError(result.message, 1)
            temp.chmod(0o600)
            temp.replace(output)
    return output
