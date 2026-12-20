"""Show a short notice for DrKonqi's socket-activated crash reports."""
import json
import os
from pathlib import Path
import socket
import sys

from . import paths, settings
from .run import run

# Never turn the reported executable, command line, desktop ID or arguments into a launch command.
_APPS = {
    "/usr/bin/kate": ("Kate", "/usr/bin/kate"),
    "/usr/bin/dolphin": ("Files", "/usr/bin/dolphin"),
    "/usr/bin/konsole": ("Terminal", "/usr/bin/konsole"),
    "/usr/lib/firefox-esr/firefox-esr": ("Browser", "/usr/bin/firefox-esr"),
    "/usr/bin/systemsettings": ("Settings", "/usr/bin/systemsettings"),
    "/usr/bin/keepassxc": ("Vault", "/usr/bin/keepassxc"),
    "/usr/bin/wireshark": ("Wireshark", "/usr/bin/wireshark"),
}


def configure(enable):
    """Only override this account's launcher. Keep any locally edited drop-in."""
    folder = paths.CONFIG.parent / "systemd/user/drkonqi-coredump-launcher@.service.d"
    dropin = folder / "90-tiger-shell.conf"
    contents = (paths.PLASMA / "config/crash.conf").read_bytes()
    if dropin.is_symlink() or folder.is_symlink():
        return
    if dropin.exists():
        if dropin.read_bytes() != contents or enable:
            return
        dropin.unlink()
    elif enable:
        settings.write_private(dropin, contents)
    else:
        return
    # The first login can run before the user manager is ready. It also reads the file at sign-in.
    run(["systemctl", "--user", "daemon-reload"])


def read_report(connection):
    """The launcher's single systemd fd carries a JSON object in sequential packets."""
    connection.settimeout(3)
    raw = bytearray()
    while True:
        part, _, flags, _ = connection.recvmsg(262144)
        if not part:
            break
        if flags & socket.MSG_TRUNC or len(raw) + len(part) > 1048576:
            raise ValueError("Incomplete report")
        raw.extend(part)
    data = json.loads(raw)
    if not isinstance(data, dict) or str(data.get("COREDUMP_UID")) != str(os.getuid()):
        raise ValueError("Unexpected report owner")
    exe = data.get("COREDUMP_EXE")
    if not isinstance(exe, str) or not Path(exe).is_absolute():
        raise ValueError("Missing program")
    return _APPS.get(exe, ("An app", None))


def main():
    if os.getenv("LISTEN_PID") != str(os.getpid()) or os.getenv("LISTEN_FDS") != "1":
        return 2
    for name in ("LISTEN_PID", "LISTEN_FDS", "LISTEN_FDNAMES"):
        os.environ.pop(name, None)
    try:
        with socket.socket(fileno=3) as connection:
            if connection.family != socket.AF_UNIX or connection.type != socket.SOCK_SEQPACKET:
                return 2
            name, executable = read_report(connection)
    except (OSError, ValueError, RecursionError):
        return 2

    from .ui_main import start
    created = start("Crash.qml")
    if not created:
        return 1
    app, engine = created
    notice = engine.rootObjects()[0]
    notice.setProperty("program", name)
    notice.setProperty("canReopen", bool(executable and os.access(executable, os.X_OK)))
    notice.show()
    code = app.exec()
    if executable and notice.property("reopen"):
        # Start outside the short-lived crash service, so exiting it does not kill the new window.
        result = run(["systemd-run", "--user", "--collect", "--", executable])
        return 0 if result.ok else 1
    return code


if __name__ == "__main__":
    sys.exit(main())
