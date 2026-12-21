"""Local file identity, bounded phone messages and arrival rules."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from . import paths
from .controls import ControlError


def program_name(name):
    return Path(name).suffix.lower() in (".desktop", ".sh", ".appimage", ".exe", ".lnk", ".bat", ".cmd",
                                         ".com", ".run", ".msi", ".jar", ".ps1", ".py", ".js", ".deb")


def is_program(path):
    if program_name(path.name) or path.lstat().st_mode & 0o111:
        return True
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        return stream.read(4).startswith((b"#!", b"MZ", b"\x7fELF"))


def download_folder():
    from PySide6.QtCore import QStandardPaths

    home = Path.home()
    downloads = Path(QStandardPaths.writableLocation(QStandardPaths.DownloadLocation))
    if not downloads.is_absolute() or downloads in (home, Path("/")):
        downloads = home / "Downloads"
    return downloads.resolve()


def directories():
    from PySide6.QtCore import QSettings

    home = Path.home()
    roots = {download_folder()}
    config = paths.CONFIG.parent / "kdeconnect"
    for file in config.glob("*/kdeconnect_share/config"):
        if file.is_symlink() or not file.is_file():
            continue
        value = QSettings(str(file), QSettings.IniFormat).value("incoming_path", "")
        if not isinstance(value, str) or not value:
            continue
        folder = Path(value)
        if not folder.is_absolute() or ".." in folder.parts:
            continue
        # %1 is KDE Connect's per-device folder. Never expand a peer name into a path.
        if "%1" in folder.name:
            pattern = re.compile(re.escape(folder.name).replace("%1", ".+"))
            if folder.parent not in (home, Path("/")) and folder.parent.is_dir():
                roots.update(p.resolve() for p in folder.parent.iterdir()
                             if pattern.fullmatch(p.name) and not p.is_symlink() and p.is_dir())
        elif "%1" not in value:
            roots.add(folder.resolve())
    return {root for root in roots if root not in (home, Path("/"))}


def normal(name):
    return (isinstance(name, str) and 0 < len(name) <= 255 and name.isprintable()
            and not name.startswith((".", "tiger-")) and "/" not in name and "\\" not in name
            and not name.lower().endswith((".part", ".crdownload")))


def identity(path):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode):
        raise ValueError("Choose an ordinary file.")
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def fingerprint(path, expected):
    if identity(path) != expected:
        raise ControlError("The file changed. Choose its new entry.", 1)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or [st.st_dev, st.st_ino] != expected[:2]:
            raise ControlError("The file changed. Choose its new entry.", 1)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if identity(path) != expected:
        raise ControlError("The file is still changing. Wait for it to finish.", 1)
    return digest


def kind(name):
    suffix = Path(name).suffix.lower()
    if suffix == ".pdf":
        return "pdf"
    if suffix in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".heic"):
        return "screenshot" if re.match(r"screen[ _-]?shot|capture", name, re.I) else "photo"
    return "file"


def decision(rules, row):
    kinds = {"a photo or PDF": ("photo", "pdf"), "a photo": ("photo",), "a PDF": ("pdf",),
             "a screenshot": ("screenshot",), "a file": ("photo", "pdf", "screenshot", "file")}
    for rule in rules:
        if rule.get("enabled", True) and row["source"] == rule["lands"] and row["kind"] in kinds[rule["when"]]:
            return rule["do"]
    return "ask me"


def parse(name, payload):
    if not isinstance(name, str) or not isinstance(payload, (bytes, bytearray)) or len(payload) > 65536:
        return None
    match = re.fullmatch(r"tiger-(receipt|want|arrived)-[0-9]{1,16}\.json", name)
    if not match:
        return None
    try:
        data = json.loads(payload.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or type(data.get("v")) is not int or data["v"] != 1:
        return None
    digest = data.get("sha256")
    if not isinstance(digest, str) or not re.fullmatch("[0-9a-fA-F]{64}", digest):
        return None
    values = {"sha256": digest.lower()}
    if match[1] != "want":
        if not normal(data.get("name")) or type(data.get("size")) is not int or not 0 <= data["size"] < 2**63:
            return None
        values.update(name=data["name"], size=data["size"])
        if match[1] == "receipt":
            if type(data.get("kept")) is not bool:
                return None
            values["kept"] = data["kept"]
        else:
            value = data.get("kind")
            values["kind"] = value if value in ("photo", "pdf", "screenshot", "file") else kind(data["name"])
            origin = data.get("origin")
            if isinstance(origin, str) and origin.isprintable() and 0 < len(origin) <= 60:
                values["origin"] = origin
    return match[1], values
