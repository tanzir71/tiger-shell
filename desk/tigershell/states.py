"""Answers from a file of pictured states, so a test can show any screen without a phone or a full stick.

Only for tests: TIGER_STATES names a file such as tests/states/R7.json, or the folder that holds them. The
window bridge (bus.py) then answers from it and never reaches the bus; the service answers what it answers and
does the rest itself, so Plasma widgets see the same. The shape is in handover/refine/COMPARE.md.
"""
import asyncio
import json
import os
from pathlib import Path
import sys

# Areas whose answer is read from the desk's own files, so a state file can start from it and change a little.
LOCAL = ("tools", "learn", "recipes", "cheats")
UNAVAILABLE = {"ok": False, "message": "The desk service is unavailable."}


def from_environment():
    value = os.environ.get("TIGER_STATES", "")
    return States(value) if value else None


def merge(base, change):
    """Change a copy of base. In a list of records, a key names the record with that id, and "*" every one."""
    if isinstance(base, dict) and isinstance(change, dict):
        out = dict(base)
        for key, value in change.items():
            out[key] = merge(base[key], value) if key in base else value
        return out
    if isinstance(base, list) and isinstance(change, dict) and all(isinstance(r, dict) for r in base):
        every = change.get("*", {})
        return [merge(merge(r, every), change[r.get("id")]) if r.get("id") in change else merge(r, every)
                for r in base]
    return change


class States:
    def __init__(self, place):
        self.place = Path(place)
        self.sheets = {}
        self.current = ""
        self.cache = {}
        first = self.place if self.place.is_file() else None
        if first is None and not self.place.is_dir():
            raise OSError(f"TIGER_STATES: no file or folder at {place}")
        if first:
            self.current = next(iter(self.entries(first.stem)), "")

    def sheet(self, name):
        if name not in self.sheets:
            file = self.place if self.place.is_file() else self.place / f"{name}.json"
            data = json.loads(file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"{file} must hold one object")
            self.sheets[name] = data
        return self.sheets[name]

    def entries(self, name):
        return {k: v for k, v in self.sheet(name).items() if k != "shared"}

    def use(self, picture):
        """Choose the entry for one picture, such as R7.3. Returns the areas whose answers may have changed."""
        before = set(self._areas())
        name = picture.split(".")[0]
        if picture not in self.entries(name):
            raise KeyError(f"No state {picture} in {name}.json")
        self.current = picture
        return sorted(before | set(self._areas()))

    def entry(self):
        if not self.current:
            return {}
        name = self.current.split(".")[0]
        shared = self.sheet(name).get("shared", {})
        own = self.sheet(name)[self.current]
        return {**shared, **own, "answers": {**shared.get("answers", {}), **own.get("answers", {})}}

    def _areas(self):
        return [key.split()[1] for key in self.entry().get("answers", {})
                if key.startswith(("State ", "Act ")) and len(key.split()) > 1]

    def lookup(self, method, args):
        """(found, answer). The key is the method and its words: "Act phone pair", then "Act phone", then "Act".
        An answer {"from": "desk", "change": {...}} starts from the desk's own answer: see local()."""
        words = [method] + [str(a) for a in args if isinstance(a, str) and not a.lstrip().startswith(("{", "["))]
        answers = self.entry().get("answers", {})
        for n in range(len(words), 0, -1):
            key = " ".join(words[:n])
            if key in answers:
                return True, answers[key]
        return False, None

    @staticmethod
    def local(method, args, answer):
        """The area this answer starts from, or "" when the file gives the whole answer."""
        if not (isinstance(answer, dict) and answer.get("from") == "desk"):
            return ""
        area = args[0] if method in ("State", "Act") and args else ""
        if area == "cheats" and method == "Act" and (len(args) < 2 or args[1] != "lists"):
            raise ValueError("Give Shortcut actions a test answer.")
        if area not in LOCAL:
            raise ValueError(f'"from": "desk" works for State and Act of {" and ".join(LOCAL)}, not {method} {area}')
        return area

    def answer(self, method, args):
        """The answer for the window bridge, which never reaches the bus. None: it never comes, as a call that
        hangs. A question the file does not answer gets the answer of a stopped service, and a line on stderr."""
        found, value = self.lookup(method, args)
        if not found:
            print(f"states: {self.current or self.place.name} has no answer for {method} {list(args)}",
                  file=sys.stderr)
            return UNAVAILABLE
        area = self.local(method, args, value)
        if not area:
            return value
        from .controls import ControlError
        module = __import__(f"tigershell.areas.{area}", fromlist=["state"])
        try:
            if area == "cheats":
                # The fixture picks an app. Only read the installed lists. Never
                # press keys, touch settings or open anything from a pictured action.
                change = value.get("change", {})
                if method == "Act" and args[1] == "lists":
                    return merge({"ok": True, "lists": module._lists({}), "line": {}}, change)
                if method != "State":
                    raise ValueError("Give Shortcut actions a test answer.")
                app = change.get("app", "dolphin")
                return merge(dict(app=app, name=module._NAMES[app], keys=module._rows(app, {}),
                                  deskKeys=module._rows("desk", {}), examples=[], word="", private=False,
                                  line={}, window="test"), change)
            if area == "recipes":
                if method != "State":
                    raise ValueError("Give recipe actions a test answer.")
                from .recipes import cards
                change = value.get("change", {})
                return merge(module.listing(cards(), change.get("network", {}), True), change)
            if method == "Act":
                self.cache.pop(area, None)
                return merge(asyncio.run(_wait(module.act(args[1], json.loads(args[2])))), value.get("change", {}))
            if area not in self.cache:
                self.cache[area] = asyncio.run(_wait(module.state()))
        except ControlError as error:
            return {"ok": False, "message": str(error)}
        change = value.get("change", {})
        answer = merge(self.cache[area], change)
        if area == "tools" and "progress" in change:
            # Only the saved history is a fixture. Recalculate the real suggestions and counts.
            from .tool_progress import learning
            answer.update(learning(*module.catalogue(), change["progress"]))
        return answer


async def _wait(value):
    return await value if asyncio.iscoroutine(value) else value
