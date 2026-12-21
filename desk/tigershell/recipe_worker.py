"""Private Linux worker for a fixed list of read-only Toolbox recipes."""
import ctypes
import json
import os
from pathlib import Path
import platform
import resource
import signal
import socket
import sys

# The service and this child both verify the exact recipe. A new or edited YAML line
# cannot acquire an execution button by describing itself as read-only.
COMMANDS = {
    "what-is-listening": "ss -lntup",
    "who-is-this-computer-talking-to": "ss -ntp state established",
    "what-starts-by-itself": "systemctl list-unit-files --type=service --state=enabled",
    "make-room-on-the-stick": "du -h --max-depth=1 ~",
    "what-is-inside-this-file": "file -- {file}",
    "is-this-download-genuine": "sha256sum -- {file}",
    "what-does-this-photo-say-about-me": "exiftool {file}",
    "is-my-routers-page-safe": "openssl x509 -in {file} -noout -subject -issuer -dates -checkip {router}",
    "map-my-network": "desk report inventory {network}",
    "see-what-a-device-offers": "desk report device {network} {device}",
    "who-is-using-my-wifi": "desk report clients {network} {file}",
    "what-is-this-site-built-with": "desk report stack {site} {folder}",
    "is-its-encryption-current": "desk report tls {site} {file}",
    "find-pages-it-doesnt-link-to": "desk report pages {site} {folder}",
    "test-a-form-there": "desk report forms {site} {file}",
}
UNAVAILABLE = 125


def accepts(card):
    return (card["admin"] is False and card["changes"] == "Nothing"
            and COMMANDS.get(card["id"]) == card["command"])


def _check(value):
    if value < 0:
        raise OSError("Cannot enforce the read-only policy.")


def restrict(parent):
    """Fail closed. Install restrictions in this fresh, single-threaded child before reading evidence."""
    if platform.machine() not in ("x86_64", "aarch64", "riscv64"):
        raise OSError("Unknown Landlock syscall numbers.")
    libc = ctypes.CDLL(None, use_errno=True)
    _check(libc.prctl(1, signal.SIGKILL, 0, 0, 0))  # PR_SET_PDEATHSIG
    if os.getppid() != parent:
        raise OSError("The desktop closed.")
    _check(libc.prctl(38, 1, 0, 0, 0))  # PR_SET_NO_NEW_PRIVS
    for kind, maximum in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 0),
                          (resource.RLIMIT_CPU, 25), (resource.RLIMIT_AS, 512 << 20)):
        resource.setrlimit(kind, (maximum, maximum))
    # Landlock ABI 3 covers file writes, creation, removal, reparenting and truncation.
    abi = libc.syscall(444, 0, 0, 1)
    if abi < 3:
        raise OSError("Landlock ABI 3 required.")
    rights = ctypes.c_uint64((1 << 1) | sum(1 << i for i in range(4, 15)))
    rules = libc.syscall(444, ctypes.byref(rights), ctypes.sizeof(rights), 0)
    _check(rules)
    try:
        _check(libc.syscall(446, rules, 0))
    finally:
        os.close(rules)
    _guard()


class _Compare(ctypes.Structure):
    _fields_ = [("arg", ctypes.c_uint), ("op", ctypes.c_int),
                ("a", ctypes.c_uint64), ("b", ctypes.c_uint64)]


def _guard():
    """Stop on a write attempt, including metadata operations outside Landlock's scope."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ctypes.c_void_p
    context = ctypes.c_void_p(lib.seccomp_init(0x7fff0000))  # SCMP_ACT_ALLOW
    if not context:
        raise OSError("No syscall filter.")
    def deny(name, condition=None):
        number = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        if number == -1:
            raise OSError("Unknown syscall.")
        _check(lib.seccomp_rule_add_array(context, 0x00030000, number, int(condition is not None),
                                          ctypes.byref(condition) if condition is not None else None))
    try:
        # SCMP_ACT_TRAP makes even a program that ignores a refused write stop.
        for name in ("creat openat2 truncate ftruncate rename renameat renameat2 unlink unlinkat link linkat "
                     "symlink symlinkat mkdir mkdirat rmdir chmod fchmod fchmodat fchmodat2 chown fchown "
                     "fchownat lchown utime utimes utimensat futimesat setxattr lsetxattr fsetxattr "
                     "removexattr lremovexattr fremovexattr mknod mknodat mount umount2 ptrace "
                     "process_vm_writev io_uring_setup open_by_handle_at").split():
            deny(name)
        for name, arg in (("open", 1), ("openat", 2)):
            for flag in (os.O_WRONLY, os.O_RDWR, os.O_CREAT, os.O_TRUNC, os.O_APPEND):
                deny(name, _Compare(arg, 7, flag, flag))  # SCMP_CMP_MASKED_EQ
        for domain in (socket.AF_INET, socket.AF_INET6, socket.AF_PACKET):
            deny("socket", _Compare(0, 4, domain, 0))  # SCMP_CMP_EQ
        _check(lib.seccomp_load(context))
    finally:
        lib.seccomp_release(context)


def main():
    request = json.load(sys.stdin)
    key = request["id"]
    argv = request["argv"]
    template = COMMANDS[key].split()
    if len(argv) != len(template) or any(a != t and not t.startswith("{") for a, t in zip(argv, template)):
        return UNAVAILABLE
    try:
        restrict(request["parent"])
    except (OSError, ValueError, AttributeError):
        return UNAVAILABLE
    if argv[:2] == ["desk", "report"]:
        sys.path.insert(0, str(Path(__file__).parent))
        import reports
        try:
            reports.terminal(argv[2:], request)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if argv[0] == "du":
        argv[-1] = request["home"]
    try:
        os.execv("/usr/bin/" + argv[0], argv)
    except OSError:
        return 127


if __name__ == "__main__":
    sys.exit(main())
