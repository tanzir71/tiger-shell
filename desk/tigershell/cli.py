"""Plain-language desk command, with the same requests locally and over D-Bus."""
import asyncio
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sys

from .controls import ControlError, Controls
from .run import Result

BUS = "io.github.tanzir71.TigerShell"
OBJECT = "/io/github/tanzir71/TigerShell"
INTERFACE = BUS + ".Desk"
WINDOWS = {"launcher": 4, "toolbox": 5, "cheats": 5, "control": 4, "capture": 4, "watch": 7, "stick": 8,
           "phone": 7, "connections": 4, "look": 4, "arrivals": 7, "clips": 4, "welcome": 8, "leave": 10,
           "shortcut": 11,
           "toolbox.learn": 5, "toolbox.find": 5, "toolbox.recipes": 5, "toolbox.practice": 5, "phone.send": 7}
HELP = """desk — control Tiger Shell from the terminal
  list [words]                 Find a setting
  get ID | set ID VALUE        Read or change it
  why ID | undo                Explain it or undo the last change
  find "words" | tool NAME     Search the desk or look up a tool
  put "line"                   Fill the terminal without pressing Enter
  type "text" [--terminal]     Paste text into the active window
  theme [ID [--login] | --next] Show or change the theme, optionally at login
  wallpaper [ID | mine]        Show or change the picture
  capture MODE                 Area, window, screen, record or text
  practice start|open|stop SITE  Use dvwa or juice-shop on this computer
  report KIND SCOPE [INPUT]    Read local evidence using a recipe from Toolbox
  review TOPIC SOURCE          Read local evidence or use --example in Toolbox
  phone list|pair|ring|forget  Manage your phone
  phone link [on|off]          Read or change the phone link
  phone send FILE...           Send files to your phone
  phone share FILE             Copy a file into Shared with phone
  arrivals | networks | devices See files, connections or devices
  loadout show                 Read your setup
  loadout save|check|use FILE   Save, review or apply a setup
  stick [setup]                Check space or set up saving
  stick copy DEVICE            Erase another USB stick and make a bootable copy
  stick restore FILE           Put an encrypted backup back on this stick
  setup [--undo]               Use Tiger Shell or return to stock Kali
  app NAME                     Open a pinned Tiger Shell app
  ui toggle WINDOW             Open or close a panel
  xray [on|off]                Read the switch, show or hide commands
  xray file PATH               Show commands for a file in this window
Add --json for data. Press Tab in zsh to see choices."""


@dataclass(frozen=True)
class Request:
    method: str
    args: tuple
    milestone: int


def encode(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def parse(words: list[str]) -> Request:
    cmd, *args = words
    count = len(args)

    def act(area, action, milestone, **params):
        return Request("Act", (area, action, encode(params)), milestone)

    if cmd == "list":
        return Request("List", (" ".join(args),), 2)
    if cmd in ("get", "why", "tool", "put") and count == 1:
        if cmd == "tool":
            return act("tools", "show", 5, name=args[0])
        return Request(cmd.title(), tuple(args), 2)
    if cmd == "set" and count in (1, 2):
        return Request("Set", (args[0], args[1] if count == 2 else ""), 2)
    if cmd == "undo" and not args:
        return Request("Undo", (), 2)
    if cmd == "find" and args:
        return Request("Find", (" ".join(args),), 4)
    if cmd == "type" and (count == 1 or count == 2 and args[1] == "--terminal"):
        return Request("Type", (args[0], count == 2), 2)
    if cmd == "theme" and args == ["--next"]:
        return act("look", "next", 3)
    if cmd in ("theme", "wallpaper") and count <= 1:
        return act("look", cmd, 3, **({"id": args[0]} if args else {}))
    if cmd == "theme" and count == 2 and args[1] == "--login":
        return act("look", cmd, 3, id=args[0], login=True)
    if cmd == "capture" and count == 1 and args[0] in ("area", "window", "screen", "record", "text"):
        return act("capture", args[0], 4)
    if cmd == "practice" and count == 2 and args[0] in ("start", "open", "stop") and args[1] in ("dvwa", "juice-shop"):
        return act("practice", args[0], 5, site=args[1])
    if cmd == "phone" and args:
        if count == 2 and args[0] == "share":
            return act("phoneextras", "share", 13, path=str(Path(args[1]).expanduser().absolute()))
        if args == ["link"]:
            return act("phone", "link", 7)
        if count == 2 and args[0] == "link" and args[1] in ("on", "off"):
            return act("phone", "link", 7, enabled=args[1] == "on")
        if args[0] == "send" and count > 1:
            return act("phone", "send", 7, files=[str(Path(p).expanduser().absolute()) for p in args[1:]])
        if count == 1 and args[0] in ("list", "pair", "ring", "forget"):
            return act("phone", args[0], 7)
    if cmd in ("arrivals", "networks", "devices", "stick") and not args:
        return Request("State", (cmd,), {"networks": 4, "arrivals": 7, "devices": 7, "stick": 8}[cmd])
    if cmd == "networks" and args == ["--vpn"]:
        return act("networks", "vpn", 4)
    if cmd == "loadout":
        if args == ["show"]:
            return act("loadout", "show", 6)
        if count == 2 and args[0] in ("save", "check", "use"):
            return act("loadout", args[0], 6, file=str(Path(args[1]).expanduser().absolute()))
    if cmd == "stick" and args == ["setup"]:
        return act("stick", "setup", 8)
    if cmd == "stick" and count == 2 and args[0] == "copy":
        return Request("Storage", ("clone", args[1]), 12)
    if cmd == "stick" and count == 2 and args[0] == "restore":
        return Request("Storage", ("restore", str(Path(args[1]).expanduser().absolute())), 12)
    if cmd == "setup" and (not args or args == ["--undo"]):
        return act("setup", "undo" if args else "apply", 3)
    if cmd == "ui" and count == 2 and args[0] == "toggle":
        if args[1] not in WINDOWS:
            raise ControlError("Choose a window: " + ", ".join(WINDOWS) + ".")
        return Request("Toggle", (args[1],), WINDOWS[args[1]])
    if cmd == "xray" and count == 2 and args[0] == "file" and args[1]:
        return act("xray", "file", 4, path=str(Path(args[1]).expanduser().absolute()))
    if cmd == "xray" and (not args or args in (["on"], ["off"])):
        return act("xray", args[0] if args else "show", 4)
    raise ControlError(f"Check the arguments for desk {cmd}. Run desk for help.")


def unavailable(request: Request):
    raise ControlError(f"This comes with M{request.milestone}.", 4)


def local(request: Request, controls: Controls | None = None):
    """The service can reuse these handlers without connecting back to its own bus."""
    if request.method == "Put":
        from .terminal import put
        return put(request.args[0])
    if request.method == "Find":
        from .find import Index
        return Index().search(request.args[0])
    if request.method == "State" and request.args[0] == "stick":
        from .areas.stick import state
        return state()
    if request.method == "Act" and request.args[0:2] == ("networks", "vpn"):
        from .areas.networks import vpn
        return vpn()
    if request.method == "Act" and request.args[:2] == ("tools", "show"):
        from .areas.tools import show
        return show(json.loads(request.args[2])["name"])
    if request.method == "Type":
        raise ControlError("Paste needs the running desktop service. Sign in to Plasma.", 4)
    if request.method == "Act" and request.args[0] in ("xray", "capture", "practice", "loadout", "phone"):
        raise ControlError("This needs the running desktop service. Sign in to Plasma.", 4)
    if request.method == "Act" and request.args[0] == "setup":
        raise ControlError("Start the Tiger Shell service in Plasma before changing panels.", 4)
    if request.method == "Act" and request.args[0] == "look":
        from .theme import change
        return change(request.args[1], json.loads(request.args[2]))
    if request.method not in ("List", "Get", "Set", "Undo", "Why"):
        unavailable(request)
    controls = controls or Controls(internal)
    method = {"List": controls.list, "Get": controls.get, "Set": controls.set,
              "Undo": controls.undo, "Why": controls.why}[request.method]
    return method(*request.args)


def internal(words: list[str]) -> Result:
    """Handle registry entries beginning with `desk` without starting another process."""
    as_json = "--json" in words
    request = parse([w for w in words if w != "--json"])
    data = local(request)
    if isinstance(data, dict) and data.get("ok") is False:
        return Result(data.get("code", 1), "", data["message"])
    return Result(0, encode(data) if as_json else describe(request, data), "Done")


async def invoke(request: Request):
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return local(request)
    try:
        from dbus_fast import Message, MessageFlag, MessageType
        from dbus_fast.aio import MessageBus
    except ImportError:
        return local(request)
    try:
        bus = await asyncio.wait_for(MessageBus().connect(), 3)
    except (OSError, EOFError, ValueError):
        return local(request)
    try:
        signature = "".join("b" if isinstance(arg, bool) else "s" for arg in request.args)
        msg = Message(destination=BUS, path=OBJECT, interface=INTERFACE, member=request.method,
                      signature=signature, body=list(request.args), flags=MessageFlag.NO_AUTOSTART)
        try:
            long_request = (request.method == "Act" and request.args[0] in ("look", "practice", "loadout", "setup") or
                            request.method in ("Undo", "Set") and
                            (not request.args or request.args[0].startswith(("look.", "practice."))))
            reply = await asyncio.wait_for(bus.call(msg), 240 if long_request else 30)
        except (OSError, EOFError, asyncio.TimeoutError) as error:
            # Never repeat a write if the service might already have applied it.
            raise ControlError("The desk stopped answering. Check the setting before trying again.", 1) from error
        if reply.message_type == MessageType.ERROR:
            if reply.error_name in ("org.freedesktop.DBus.Error.ServiceUnknown",
                                    "org.freedesktop.DBus.Error.NameHasNoOwner"):
                return local(request)
            codes = {"Failed": 1, "Usage": 2, "Admin": 3, "Unavailable": 4}
            code = codes.get(reply.error_name.rsplit(".", 1)[-1], 1)
            raise ControlError(reply.body[0] if reply.body else "The desk could not finish.", code)
        if request.method == "Toggle":
            return {"ok": True, "message": "Done"}
        return json.loads(reply.body[0])
    finally:
        bus.disconnect()


def describe(request: Request, data) -> str:
    if request.method == "List":
        return "\n".join(f"{i['id']:<24} {i['title']}" for i in data) or "No matching settings."
    if request.method == "Why":
        return "\n".join([data["explain"], "Command: " + data["command"], "Touches: " + data["touches"],
                          "Undo: " + (data["undo"] or "Unavailable"),
                          "Administrator approval: " + ("yes" if data["admin"] else "no")])
    if request.method == "Find":
        return "\n".join(f"{i['title']}  {i['text']}" for i in data) or "No matches."
    if isinstance(data, dict):
        for field in ("text", "message", "value"):
            if field in data:
                return str(data[field])
        return "\n".join(f"{key}: {value}" for key, value in data.items())
    if isinstance(data, list):
        return "\n".join(map(str, data))
    return str(data)


async def _confirmed(request):
    if request.method == "Storage":
        from .stick import terminal
        return terminal(*request.args)
    if request.method == "Act" and request.args[:2] == ("stick", "setup"):
        from .stick import terminal
        return terminal()
    if request.method == "State" and request.args == ("stick",):
        from .stick import usage
        state = await invoke(request)
        detail = await asyncio.to_thread(usage)
        return {**state, "folders": detail["folders"], "text": state["text"] + "\n" + detail["text"]}
    if request.method == "Act" and request.args[0] == "setup":
        from .activation import setup
        return await setup(request, invoke)
    if request.method != "Act" or request.args[:2] != ("loadout", "use"):
        return await invoke(request)
    review = await invoke(Request("Act", ("loadout", "check", request.args[2]), 6))
    if not review.get("changes"):
        return review
    print(review["text"], file=sys.stderr)
    if not sys.stdin.isatty():
        raise ControlError("Review and confirm in a terminal or in Appearance. Nothing changed.", 3)
    print("Apply these changes? [y/N] ", file=sys.stderr, end="", flush=True)
    if sys.stdin.readline().strip().casefold() not in ("y", "yes"):
        return {"ok": True, "message": "Cancelled. Nothing changed."}
    args = json.loads(request.args[2])
    args["review"] = review["review"]
    return await invoke(Request("Act", ("loadout", "use", encode(args)), 6))


def main(argv=None) -> int:
    words = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in words
    if as_json:
        words.remove("--json")
    if not words or words in (["-h"], ["--help"], ["help"]):
        print(encode({"help": HELP}) if as_json else HELP)
        return 0
    try:
        if words[0] == "review":
            from .reviews import review
            if len(words) != 3:
                raise ControlError("Use desk review TOPIC --example or supply one local path.")
            result = review(*words[1:])
            label = "Built-in example" if result["example"] else "Local review"
            print(encode(result) if as_json else "\n".join([
                f"{label} · {result['summary']}", *result["lines"], result["limit"], result["input"]]))
            return 0
        if words[0] == "report":
            from . import reports
            if len(words) not in (3, 4) or as_json:
                raise ControlError("Use the report line from Toolbox.")
            evidence = asyncio.run(invoke(Request("Act", ("recipes", "evidence", encode({"words": words[1:]})), 5)))
            if not evidence.get("ok"):
                raise ControlError("Review this card in Toolbox first.")
            reports.terminal(words[1:], evidence)
            return 0
        if words[0] == "app" and len(words) == 2:
            from .dock import open_app
            data = open_app(words[1])
            print(encode(data) if as_json else data["message"])
            return 0
        request = parse(words)
        data = asyncio.run(_confirmed(request))
        if isinstance(data, dict) and data.get("ok") is False:
            raise ControlError(data.get("message", "The change failed."), data.get("code", 1))
        print(encode(data) if as_json else describe(request, data))
        return 0
    except (ControlError, ValueError, OSError, RuntimeError) as error:
        code = error.code if isinstance(error, ControlError) else 1
        if as_json:
            print(encode({"ok": False, "message": str(error), "code": code}))
        else:
            print(str(error), file=sys.stderr)
        return code


if __name__ == "__main__":
    sys.exit(main())
