"""Read a KDE Connect mount one folder at a time, without following links."""
import asyncio
import os
from pathlib import Path
import stat
from uuid import uuid4

from .. import arrivals
from ..controls import ControlError
from ..stick import format_size
from . import phone

_SFTP = phone.DEVICE + ".sftp"
_IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".avif")
_LIMIT = 2048


async def mount(key, bluetooth_only=False):
    base = await phone.authorized(key, "files")
    if not await phone._call(base, phone.DEVICE, "hasPlugin", "s", ["kdeconnect_sftp"]):
        raise ControlError("Open the phone app and allow access to its folders.", 4)
    path = base + "/sftp"
    if not await phone._call(path, _SFTP, "isMounted"):
        if bluetooth_only:
            # The pinned SFTP mounter needs a LAN address to create a new mount.
            raise ControlError("Connect both devices to Wi-Fi to browse phone folders.", 4)
        await phone._call(path, _SFTP, "mount")
        for _ in range(12):
            await asyncio.sleep(.25)
            if await phone._call(path, _SFTP, "isMounted"):
                break
        else:
            raise ControlError("Open the phone app and share a folder, then try again.", 4)
    point = await phone._call(path, _SFTP, "mountPoint")
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", ""))
    root = runtime / key
    if not runtime.is_absolute() or point != str(root) or not await asyncio.to_thread(os.path.ismount, root):
        raise ControlError("The phone folder is unavailable.", 4)
    directories = await phone._call(path, _SFTP, "getDirectories")
    return root, [Path(d) for d in directories if Path(d).is_relative_to(root) and ".." not in Path(d).parts]


def _inside(root, folder):
    if not isinstance(folder, str) or len(folder) > 2048 or Path(folder).is_absolute():
        raise ControlError("Choose a folder on this phone.")
    path = root
    for name in Path(folder).parts:
        if not arrivals.normal(name):
            raise ControlError("Choose a folder on this phone.")
        path /= name
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise ControlError("Choose a folder on this phone.")
    return path


def _camera(root, shared):
    # Android can advertise e.g. /storage/emulated/0 as the storage root.
    candidates = [p for p in shared if p.name.casefold() == "camera"]
    for base in shared or [root]:
        candidates.extend([base / "Camera"] if base.name == "DCIM" else [base / "DCIM/Camera", base / "DCIM"])
    for path in candidates:
        try:
            return _inside(root, str(path.relative_to(root)))
        except (ControlError, OSError):
            continue
    raise ControlError("The phone has not shared its photos yet.", 4)


def _thumbnails(camera):
    folder = (camera if camera.name == "DCIM" else camera.parent) / ".thumbnails"
    thumbs = {}
    try:
        if not stat.S_ISDIR(folder.lstat().st_mode):
            return thumbs
        with os.scandir(folder) as entries:
            for entry in entries:
                if len(thumbs) >= _LIMIT:
                    break
                if not arrivals.normal(entry.name) or not entry.name.lower().endswith(_IMAGES):
                    continue
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISREG(info.st_mode) and info.st_size <= 512 * 1024:
                    thumbs[entry.name] = Path(entry.path).as_uri()
    except OSError:
        pass
    return thumbs


def listing(root, shared, photos, folder):
    path = _camera(root, shared) if photos else _inside(root, folder)
    thumbs = _thumbnails(path) if photos else {}
    items, sources = [], {}
    with os.scandir(path) as entries:
        for entry in entries:
            if not arrivals.normal(entry.name) or (photos and not entry.name.lower().endswith(_IMAGES)):
                continue
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            directory = stat.S_ISDIR(info.st_mode)
            if not (directory and not photos or stat.S_ISREG(info.st_mode)):
                continue
            source = Path(entry.path)
            key = uuid4().hex
            row = {"name": entry.name, "id": key, "directory": directory, "date": int(info.st_mtime),
                   "image": entry.name.lower().endswith(_IMAGES)}
            if directory:
                row["folder"] = str(source.relative_to(root))
            else:
                stamp = [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]
                sources[key] = (source, stamp)
                row.update(size=format_size(info.st_size), url=source.as_uri())
                if photos:
                    # A numeric thumbnail without a known original is not a safe match.
                    row["preview"] = thumbs.get(entry.name, thumbs.get(entry.name + ".jpg", ""))
            items.append(row)
    if photos:
        items.sort(key=lambda row: -row["date"])
    else:
        items.sort(key=lambda row: (not row["directory"], row["name"].casefold()))
    return items, sources


def count(root, folder):
    """One visible folder's direct children, with neither recursion nor file reads."""
    path = _inside(root, folder)
    with os.scandir(path) as entries:
        return sum(1 for item in entries if arrivals.normal(item.name)
                   and (item.is_file(follow_symlinks=False) or item.is_dir(follow_symlinks=False)))


def read_source(root, source, stamp):
    """Pin every directory while opening the read-only source on the mount."""
    parts = source.relative_to(root).parts
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    folder = os.open(root, flags)
    try:
        for name in parts[:-1]:
            parent = folder
            folder = os.open(name, flags, dir_fd=parent)
            os.close(parent)
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    finally:
        os.close(folder)
    stream = os.fdopen(fd, "rb")
    st = os.fstat(fd)
    if not stat.S_ISREG(st.st_mode) or [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns] != stamp:
        stream.close()
        raise ControlError("That file changed. Choose it again.", 4)
    return stream
