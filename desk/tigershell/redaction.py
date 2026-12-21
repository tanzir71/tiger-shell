"""Local picture review. OCR text is ephemeral, and never copied to a sidecar or event."""
from collections import defaultdict
from io import BytesIO
from ipaddress import ip_address
import os
from base64 import b64encode
import re
import socket
import stat
import subprocess
from uuid import uuid4

from PIL import Image, ImageDraw, ImageOps

from .controls import ControlError

MAX_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 36_000_000
MAX_BOXES = 256
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".avif"}
FORMATS = ("PNG", "JPEG", "WEBP", "BMP", "TIFF", "GIF", "AVIF")
CHANGED = "The picture changed. Choose it again."


def identity(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ControlError("Choose an ordinary file.")
    return _stamp(info)


def _stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def picture(path):
    if path.suffix.lower() in IMAGE_TYPES:
        return True
    # A renamed screenshot is still a picture. Only examine the signature.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ControlError("Choose an ordinary file.")
        head = stream.read(16)
    return (head.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"BM",
                             b"II*\0", b"MM\0*")) or head[8:12] == b"WEBP" or head[4:12] == b"ftypavif")


def _load(path, stamp):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        if _stamp(os.fstat(source.fileno())) != stamp or identity(path) != stamp:
            raise ControlError(CHANGED)
        if stamp[2] > MAX_BYTES:
            raise ControlError("Choose a picture smaller than 64 MB.")
        Image.init()
        with Image.open(source, formats=[fmt for fmt in FORMATS if fmt in Image.OPEN]) as image:
            if image.width * image.height > MAX_PIXELS or getattr(image, "is_animated", False):
                raise ControlError("Choose a still picture up to 36 megapixels.")
            # Match the orientation shown by the reviewer. Flatten transparent pixels onto white.
            rgba = ImageOps.exif_transpose(image).convert("RGBA")
            canvas = Image.new("RGB", rgba.size, "white")
            canvas.paste(rgba, mask=rgba.getchannel("A"))
    if identity(path) != stamp:
        raise ControlError(CHANGED)
    return canvas


def rectangle(x, y, w, h):
    return dict(x=x, y=y, w=w, h=h)


def save(path, stamp, rectangles, directory):
    if not isinstance(rectangles, list) or not 1 <= len(rectangles) <= MAX_BOXES:
        raise ControlError("Cover at least one place and up to 256.")
    canvas = _load(path, stamp)
    draw = ImageDraw.Draw(canvas)
    for box in rectangles:
        if not isinstance(box, dict) or not all(type(box.get(k)) is int for k in ("x", "y", "w", "h")):
            raise ControlError("Check the places to cover.")
        x, y, w, h = (box[k] for k in ("x", "y", "w", "h"))
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > canvas.width or y + h > canvas.height:
            raise ControlError("Draw inside the picture.")
        draw.rectangle((x, y, x + w - 1, y + h - 1), fill="black")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.is_symlink() or not directory.is_dir():
        raise ControlError("Check your Captures folder.")
    target = directory / f"Covered {uuid4().hex[:12]}.png"
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        try:
            canvas.save(out, "PNG")
            out.flush()
            os.fsync(out.fileno())
            if identity(path) != stamp or identity(target) != _stamp(os.fstat(out.fileno())):
                raise ControlError(CHANGED)
        except Exception:
            target.unlink(missing_ok=True)
            raise
    return target


_MAC = re.compile(r"(?i)(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}")
_MAIL = re.compile(r"[\w.%+-]+@[\w.-]+\.[\w-]+")
_RANDOM = re.compile(r"[a-zA-Z0-9_+/=-]{16,}")
_HOST = re.compile(r"(?i)[\w-]+\.(?:local|lan|home|internal)")


def classify(word, machine):
    value = word.strip(".,;()<>[]{}'\"!?")
    if not value:
        return
    if match := _MAIL.search(value):
        return match[0].split("@")[0][:12] + "@…", "An email address"
    if match := _MAC.search(value):
        return match[0][:6] + "…" + match[0][-6:], "A hardware address"
    address = value.split("/", 1)[0]
    if "." in address:
        address = address.split(":", 1)[0]
    try:
        ip = ip_address(address)
    except ValueError:
        pass
    else:
        return str(ip), "An address"
    if (machine and value.casefold() == machine.casefold()) or _HOST.fullmatch(value):
        return value[:3] + "…", "A computer name"
    for match in _RANDOM.finditer(value):
        token = match[0]
        if (any(c.isalpha() for c in token) and any(c.isdigit() for c in token)
                or re.fullmatch(r"[a-fA-F0-9]{24,}", token)):
            return token[:7] + "…", "Long and random"


def _bounds(words, width, height):
    x = max(0, min(w[0] for w in words) - 4)
    y = max(0, min(w[1] for w in words) - 3)
    right = min(width, max(w[0] + w[2] for w in words) + 4)
    bottom = min(height, max(w[1] + w[3] for w in words) + 3)
    return rectangle(x, y, right - x, bottom - y)


def suggestions(tsv, width, height, machine):
    lines = defaultdict(list)
    for line in tsv.splitlines():
        row = line.split("\t", 11)
        if len(row) != 12 or row[0] != "5" or not row[11].strip():
            continue
        x, y, w, h = map(int, row[6:10])
        if 0 <= x < x + w <= width and 0 <= y < y + h <= height:
            lines[tuple(row[1:5])].append((x, y, w, h, float(row[10]), row[11].strip()))
    boxes, warnings = [], []
    for words in lines.values():
        uncertain = False
        i = 0
        while i < len(words):
            word = words[i]
            uncertain |= word[4] < 45 or word[3] < 9
            end = i + 1
            value = word[5]
            # Join punctuation split off by OCR, e.g. "user @ example.org".
            while end < min(i + 8, len(words)):
                after = words[end][5]
                if value[-1] not in "@.:-_" and after[0] not in "@.:-_":
                    break
                value += after
                end += 1
            found = classify(value, machine)
            if not found and end > i + 1:
                end = i + 1
                found = classify(word[5], machine)
            if found:
                boxes.append(dict(**_bounds(words[i:end], width, height), label=found[0], reason=found[1]))
            if len(boxes) >= MAX_BOXES:
                return boxes, [rectangle(0, 0, width, height)]
            i = end
        if uncertain:
            warnings.append(_bounds(words, width, height))
    if not lines or len(warnings) > 60:
        warnings = [rectangle(0, 0, width, height)]
    return boxes, warnings


def read(path, stamp):
    canvas = _load(path, stamp)
    width, height = canvas.size
    # A bounded, independently encoded preview has exactly the same orientation as the export.
    canvas.thumbnail((1440, 1080))
    data = BytesIO()
    canvas.save(data, "PNG")
    return dict(width=width, height=height, url="data:image/png;base64," + b64encode(data.getvalue()).decode())


def scan(path, stamp):
    canvas = _load(path, stamp)
    source = BytesIO()
    canvas.save(source, "PNG")
    try:
        raw = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng+ben", "--psm", "11", "tsv"],
                             input=source.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                             timeout=30, check=True).stdout
        return suggestions(raw.decode("utf8"), *canvas.size, socket.gethostname())
    except (OSError, ValueError, subprocess.SubprocessError):
        return [], [rectangle(0, 0, *canvas.size)]
