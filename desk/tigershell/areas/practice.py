"""Start private practice sites only while the desk holds their systemd pipes."""
import asyncio
from http.client import HTTPConnection, HTTPException
from pathlib import Path
import re
from time import monotonic, strftime

from .. import paths
from ..controls import ControlError
from ..portal import require_unlocked
from ..run import launch, run, session

_SITES = {
    "dvwa": ("DVWA", 42001, "/etc/dvwa/nginx.conf", "/login.php"),
    "juice-shop": ("Juice Shop", 42000, "/var/lib/juice-shop/package.json", "/"),
}
_HELPER = paths.LIB / "practice-session"
_host = None
_sessions = {}
_ready = set()
_busy = set()
_starting = {}
_phase = {}
_since = {}
_errors = {}
_conflicts = {}
_closing = False
_tasks = set()


def bind(host):
    global _host, _closing
    _host, _closing = host, False


def _installed(key):
    return (_HELPER.is_file() and Path(_SITES[key][2]).is_file()
            and Path("/usr/lib/systemd/systemd-socket-proxyd").is_file())


def _url(key):
    return f"http://127.0.0.1:{_SITES[key][1]}{_SITES[key][3]}"


def state():
    return {"sites": [{"id": key, "name": info[0], "url": _url(key), "installed": _installed(key),
                       "ready": key in _ready, "busy": key in _busy, "since": _since.get(key, ""),
                       "phase": _phase.get(key, ""), "error": _errors.get(key, ""),
                       "owner": _conflicts.get(key, "")}
                      for key, info in _SITES.items()]}


def _listening(port):
    result = run(["ss", "-H", "-ltnp", "sport", "=", f":{port}"], timeout=3)
    if not result.ok:
        raise ControlError("Could not check the local port. Check the iproute2 package.", 4)
    if not result.output:
        return False
    for row in result.output.splitlines():
        fields = row.split()
        if (len(fields) < 5 or fields[0] != "LISTEN" or fields[3] not in
                (f"127.0.0.1:{port}", f"[::1]:{port}")):
            raise ControlError(f"Port {port} is not limited to this computer. Check the listening services.", 1)
    return True


def _owner(port):
    # Limit this to the occupied practice port and the process name visible to this login.
    info = run(["ss", "-H", "-ltnp", "sport", "=", f":{port}"], timeout=3)
    name = re.search(r'users:\(\("([^"\n]{1,64})"', info.output)
    if name:
        return f"{name[1]} is using port {port}. Close it only if you recognise it."
    return f"Plasma cannot see the program’s name. Ask the administrator about port {port}."


def _isolated(port):
    site = f"tiger-site-{port}.service"
    services = [site, f"tiger-practice@{port}.service"]
    if port == 42001:
        services.append("tiger-practice-php.service")
    for name in services:
        result = run(["systemctl", "show", "--property=PrivateNetwork,PrivateTmp,ProtectHome,JoinsNamespaceOf", name],
                     timeout=3)
        options = dict(row.split("=", 1) for row in result.output.splitlines() if "=" in row)
        if (not result.ok or any(options.get(key) != "yes" for key in ("PrivateNetwork", "PrivateTmp", "ProtectHome"))
                or name != site and site not in options.get("JoinsNamespaceOf", "").split()):
            raise ControlError("The private network is unavailable. Check the practice units.", 4)
    result = run(["systemctl", "show", "--value", "--property=Listen", f"tiger-practice@{port}.socket"],
                 timeout=3)
    if not result.ok or result.output.strip() != f"127.0.0.1:{port} (Stream)":
        raise ControlError("The practice socket must listen on this computer only.", 4)


def _answers(key):
    _, port, _, path = _SITES[key]
    if not _listening(port):
        return False
    # A different program taking the port after the initial check cannot
    # masquerade as a successfully activated practice socket.
    services = [f"tiger-practice@{port}.socket", f"tiger-site-{port}.service"]
    if key == "dvwa":
        services.append("tiger-practice-php.service")
    result = run(["systemctl", "is-active", *services], timeout=3)
    if not result.ok or result.output.splitlines() != ["active"] * len(services):
        return False
    connection = HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        connection.request("GET", path, headers={"Connection": "close"})
        with connection.getresponse() as response:
            # Do not follow redirects or use proxy settings from the environment.
            return 200 <= response.status < 400
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


async def _release(key):
    _ready.discard(key)
    _since.pop(key, None)
    process = _sessions.pop(key, None)
    if not process:
        return
    process.stdin.close()
    try:
        await asyncio.wait_for(process.wait(), 12)
    except TimeoutError:
        raise ControlError("The site did not confirm shutdown. Check the practice units.", 1) from None
    port = _SITES[key][1]
    deadline = monotonic() + 10
    while await asyncio.to_thread(_listening, port):
        if monotonic() >= deadline:
            raise ControlError(f"Something is still listening on port {port}. Check the practice units.", 1)
        await asyncio.sleep(.25)


async def _monitor(key, process):
    await process.wait()
    if _sessions.get(key) is process:
        _sessions.pop(key)
        _ready.discard(key)
        _since.pop(key, None)
        _host.Changed("practice")


async def _start(key):
    if not _installed(key):
        raise ControlError("Check kali-linux-labs and the Tiger Shell practice units.", 4)
    port = _SITES[key][1]
    await asyncio.to_thread(_isolated, port)
    if await asyncio.to_thread(_listening, port):
        _conflicts[key] = await asyncio.to_thread(_owner, port)
        raise ControlError(f"Another program is using its port, {port}.", 1)
    if _closing:
        raise ControlError("The desk is closing.", 1)
    _phase[key] = "approval"
    _host.Changed("practice")
    # If Stop arrives during spawn, still acquire the pipe so _release can close it.
    spawning = asyncio.create_task(session(["/usr/bin/pkexec", "--disable-internal-agent", str(_HELPER), key]))
    try:
        process = await asyncio.shield(spawning)
    except asyncio.CancelledError:
        _sessions[key] = await spawning
        raise
    _sessions[key] = process
    # Only a successful new unit can echo this desk's input back to it.
    process.stdin.write(b"ready\n")
    answer = await asyncio.wait_for(process.stdout.readline(), 120)
    if answer != b"ready\n":
        code = await process.wait()
        if code in (126, 127):
            raise ControlError("Administrator approval was cancelled or refused.", 3)
        raise ControlError("Could not start the private site. Check the installed practice units.", 4)
    _phase[key] = "starting"
    _host.Changed("practice")
    deadline = monotonic() + 20
    while process.returncode is None and monotonic() < deadline and not _closing:
        if await asyncio.to_thread(_answers, key):
            if process.returncode is not None or _closing:
                break
            _ready.add(key)
            _since[key] = strftime("%H:%M")
            task = asyncio.create_task(_monitor(key, process))
            _tasks.add(task)
            task.add_done_callback(_tasks.discard)
            return
        await asyncio.sleep(.5)
    raise ControlError("The site did not answer. Check its package and try again.", 1)


async def act(action, args):
    key = args.get("site", "dvwa")
    if not isinstance(key, str) or key not in _SITES or action not in ("start", "open", "stop"):
        raise ControlError("Choose DVWA or Juice Shop and a practice action.")
    if action == "stop" and key in _starting and _phase.get(key) in ("approval", "starting"):
        if _starting[key].done():
            raise ControlError("The start finished. Choose Stop again.", 1)
        _phase[key] = "stopping"
        _starting[key].cancel()
        _host.Changed("practice")
        return {"ok": True, "message": "Stopping…"}
    if key in _busy or _closing:
        raise ControlError("Wait for the current change to finish.", 1)
    _busy.add(key)
    _errors.pop(key, None)
    _conflicts.pop(key, None)
    _phase[key] = "stopping" if action == "stop" else "checking"
    _host.Changed("practice")
    try:
        if action == "stop":
            await _release(key)
            return {"ok": True, "message": "Stopped"}
        await require_unlocked(_host.bus)
        if key not in _ready and action == "open":
            raise ControlError("Start this site in Toolbox first.", 1)
        try:
            if key not in _ready:
                task = _starting[key] = asyncio.create_task(_start(key))
                try:
                    await task
                except asyncio.CancelledError:
                    if _phase.get(key) != "stopping":
                        raise
                    await _release(key)
                    return {"ok": True, "message": "Stopped"}
                finally:
                    _starting.pop(key, None)
            elif not await asyncio.to_thread(_answers, key):
                raise ControlError("The private site stopped answering. Start it again.", 1)
            await require_unlocked(_host.bus)
            if key not in _ready or _closing or not await asyncio.to_thread(_listening, _SITES[key][1]):
                raise ControlError("The practice site closed. Try again.", 1)
            result = await asyncio.to_thread(launch, ["xdg-open", _url(key)])
            if not result.ok:
                raise ControlError("Could not open the practice page. Check your browser.", 4)
            return {"ok": True, "message": "Opened " + _SITES[key][0], "url": _url(key)}
        except (Exception, asyncio.CancelledError):
            await _release(key)
            raise
    except (TimeoutError, OSError) as error:
        _errors[key] = "Check administrator approval and the local practice services."
        raise ControlError(_errors[key], 1) from error
    except ControlError as error:
        _errors[key] = str(error)
        raise
    finally:
        _phase.pop(key, None)
        _busy.discard(key)
        _host.Changed("practice")


async def watch():
    global _closing
    try:
        await asyncio.Future()
    finally:
        _closing = True
        for task in list(_starting.values()):
            task.cancel()
        await asyncio.gather(*(_release(key) for key in list(_sessions)), return_exceptions=True)
        for task in list(_tasks):
            task.cancel()
        await asyncio.gather(*_tasks, return_exceptions=True)
