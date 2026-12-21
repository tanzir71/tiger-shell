"""Report the writable filesystem used by this session, including a live overlay."""
import asyncio
import json
import os
from pathlib import Path
import re
import shutil

from ..controls import ControlError
from ..portal import require_unlocked
from ..run import launch, run
from ..stick import format_size, space_used, usage

_host = None
_medium = None
_blocks = Path("/sys/dev/block")
_media = {}


def bind(host):
    global _host, _medium
    _host = host
    _medium = None


def _media_status(mounts):
    """Remember the live block device through removal, even after the mount vanishes."""
    global _medium
    mount = next((m.split() for m in mounts if m.split()[4] == "/run/live/medium"), None)
    if mount:
        device = _blocks / mount[2]
        if device.exists():
            _medium = device
    return bool(mount or _medium), bool(_medium and not _medium.exists())


def _medium_space(device):
    """Estimate unallocated space for Welcome. Only the storage helper can approve a plan."""
    if not device:
        return {}
    try:
        part = device.resolve(strict=True)
        disk = part.parent if (part / "partition").exists() else part
        total = int((disk / "size").read_text())
        model = " ".join(" ".join((disk / "device" / key).read_text().split()) for key in ("vendor", "model"))
        name = re.sub(r"[^A-Za-z0-9 _+.-]", "", model).strip()[:60] or "USB stick"
        parts = [p.parent for p in disk.glob("*/partition")]
        end = max(int((p / "start").read_text()) + int((p / "size").read_text()) for p in parts)
        end = max(end, (shutil.disk_usage("/run/live/medium").total + 511) // 512)
        free = max(0, total // 2048 - (end + 2047) // 2048) * 1048576
        storage = next((p for p in parts if (p / "partition").read_text().strip() == "3"), None)
        locked = int((storage / "size").read_text()) * 512 if storage else 0
        return {"name": f"{name}, {format_size(total * 512)}", "total": total * 512, "free": free,
                "disk": "/dev/" + disk.name, "required": end * 512, "locked": locked,
                "freeLabel": format_size(free) + " free", "hasStorage": len(parts) > 2}
    except (OSError, ValueError):
        return {}


def _encrypted(mounts, upper):
    for line in mounts:
        fields = line.split()
        mount = fields[4]
        if mount in ("/run/live/overlay", "/home") or (
                upper and mount != "/" and upper[1].startswith(mount + "/")):
            try:
                if (_blocks / fields[2] / "dm/uuid").read_text().startswith("CRYPT-"):
                    return True
            except OSError:
                continue
    return False


def _space(usage):
    return {"used": usage.used, "total": usage.total, "free": usage.free,
            "low": usage.free < 5_000_000_000 or usage.free * 20 < usage.total,
            "freeLabel": format_size(usage.free) + " left", "usage": space_used(usage.used, usage.total)}


def state():
    if os.name != "posix" or not Path("/proc/self/mountinfo").is_file():
        raise ControlError("Check space from your Linux session.", 4)
    try:
        mounts = Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines()
        live, missing = _media_status(mounts)
        saved = not live
        mode = "Installed system"
        if live:
            options = set(Path("/proc/cmdline").read_text(encoding="utf-8", errors="replace").split())
            mode = ("Touch nothing" if {"noswap", "noautomount"} <= options else
                    "My desk" if "persistence" in options else "Leave no trace")
            root = next((m for m in mounts if m.split()[4] == "/"), "")
            upper = re.search(r"(?:,| )upperdir=([^, ]+)", root)
            saved = bool(upper and upper[1].startswith(("/run/live/persistence/", "/lib/live/mount/persistence/")))
            if not saved:
                saved = any(m.split()[4] in ("/run/live/overlay", "/home")
                            and " - tmpfs " not in m and " /dev/" in m for m in mounts)
        usage = shutil.disk_usage(Path.home()) if not missing else None
    except OSError as error:
        raise ControlError("Could not read the space in your home folder.", 1) from error
    if missing:
        return {"live": True, "saved": False, "missing": True, "used": 0, "free": 0, "total": 0,
                "mode": mode, "label": "Stick is out", "usage": "Put the stick back", "text": "Put the stick back"}
    label = mode + (" · Temporary" if mode == "My desk" and not saved else "")
    space = _space(usage)
    if live:
        space["medium"] = _medium_space(_medium)
    return {"live": live, "saved": saved, "encrypted": live and saved and _encrypted(mounts, upper),
            **space, "mode": mode, "label": label, "text": f"{label}. {space['usage']}."}


def _drive(device):
    """Describe only the newly attached, unmounted USB filesystem. Never probe its files."""
    if (device.get("ID_BUS") != "usb" or device.get("ID_FS_USAGE") != "filesystem"
            or not re.fullmatch(r"/dev/[a-zA-Z0-9_-]+", device.device_node or "")):
        return None
    parent = device.find_parent("block", "disk") or device
    model = device.get("ID_FS_LABEL") or device.get("ID_MODEL") or "USB drive"
    model = "".join(c for c in model if c.isprintable()).replace("_", " ").strip()[:48] or "USB drive"
    return (device.device_node, parent.attributes.asstring("diskseq"), device.get("ID_FS_UUID"),
            device.get("ID_FS_TYPE"), model, int(device.attributes.asstring("size")) * 512)


def _mounted(node):
    result = run(["findmnt", "--json", "--source", node, "--output", "TARGET,OPTIONS"], timeout=3)
    if result.code == 1:
        return None
    if not result.ok:
        raise ControlError("Check the drive in Files.")
    return json.loads(result.output)["filesystems"][0]


async def _plugged(device):
    drive = _drive(device)
    if not drive or await asyncio.to_thread(_mounted, drive[0]):
        return
    node, _, _, _, label, size = drive
    locked = (await asyncio.to_thread(state))["mode"] == "Touch nothing"
    message = "Found, not opened." if locked else "Plugged in. Nothing on it was opened."
    actions = [] if locked else [{"id": "open", "title": "Open"}]
    actions.append({"id": "read", "title": "Look, change nothing"})
    ident = await _host.notice("stick", f"{label}, {format_size(size)}", message, actions,
                               tag="drive:" + node, icon="tiger-usb")
    while len(_media) >= 32:
        _media.pop(next(iter(_media)))
    _media[ident] = drive


def _open_drive(drive, readonly):
    import pyudev

    node, _, _, kind, _, _ = drive
    # Device names can be reused immediately. Bind a click to this disk sequence and filesystem.
    def check():
        try:
            current = _drive(pyudev.Devices.from_device_file(pyudev.Context(), node))
        except pyudev.DeviceNotFoundError as exc:
            raise ControlError("The drive is no longer connected.") from exc
        if current != drive:
            raise ControlError("The drive changed. Choose it in Files.")

    check()
    mount = _mounted(node)
    if not mount:
        command = ["udisksctl", "mount", "--block-device", node]
        if readonly:
            opts = {"ext3": ",noload", "ext4": ",noload", "xfs": ",norecovery", "btrfs": ",nologreplay"}
            command.extend(["--options", "ro,nosuid,nodev,noexec" + opts.get(kind, "")])
        if not run(command, timeout=30).ok:
            raise ControlError("Could not open that drive. Check its format and permissions.")
        check()
        mount = _mounted(node)
    if not mount or (readonly and "ro" not in mount["options"].split(",")):
        raise ControlError("Could not open a read-only view of this drive.")
    target = Path(mount["target"])
    if not target.is_absolute() or not launch(["dolphin", target.as_uri()]).ok:
        raise ControlError("Open the drive in Files.")


async def act(action, args):
    if action == "notice" and isinstance(args.get("id"), str):
        drive = _media.pop(args["id"], None)
        if not drive or args.get("action") not in ("read", "open"):
            raise ControlError("Choose the drive again.")
        try:
            await require_unlocked(_host.bus)
            await asyncio.to_thread(_open_drive, drive, args["action"] == "read")
            return {"ok": True}
        except (OSError, LookupError, ValueError, TypeError, ControlError) as exc:
            await _host.notice("stick", "Could not open the drive", "Check the drive in Files.", icon="tiger-warning")
            raise ControlError("Check the drive in Files.") from exc
    if args:
        raise ControlError("Review the stick in its own window.")
    if action == "usage":
        return await asyncio.to_thread(usage)
    if action == "setup":
        _host.ShowWindow("stick:setup")
        return {"ok": True, "message": "Review storage in the stick window."}
    raise ControlError("Use desk stick to check space.")


async def watch():
    # Re-read the mounted medium on hardware changes. A vanished mount can
    # otherwise look like an installed system until the next space update.
    if not _blocks.is_dir():
        await asyncio.Future()
    try:
        import pyudev
        monitor = pyudev.Monitor.from_netlink(pyudev.Context())
        monitor.filter_by("block")
        monitor.start()
    except (ImportError, OSError):
        await asyncio.Future()
    loop = asyncio.get_running_loop()
    changes = asyncio.Queue(maxsize=32)

    def changed():
        device = monitor.poll(timeout=0)
        if device is not None and _medium is not None:
            _host.Changed("stick")
        if device is not None and device.action in ("add", "remove") and not changes.full():
            changes.put_nowait(device)

    loop.add_reader(monitor.fileno(), changed)
    try:
        while True:
            device = await changes.get()
            try:
                if device.action == "add":
                    await _plugged(device)
                elif device.device_node:
                    for key, drive in list(_media.items()):
                        if drive[0] == device.device_node:
                            del _media[key]
                            await _host.dismiss("drive:" + device.device_node)
            except (ControlError, OSError, LookupError, ValueError, TypeError):
                continue
    finally:
        _media.clear()
        loop.remove_reader(monitor.fileno())
