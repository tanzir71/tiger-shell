"""Build an immutable search index. Queries only read memory."""
from collections import Counter, defaultdict
import configparser
from dataclasses import dataclass, field
from difflib import SequenceMatcher, get_close_matches
import os
from pathlib import Path
import re
import unicodedata

import yaml

from . import paths
from .controls import ControlError, Controls

KINDS = ("Recipe", "Tool", "App", "Setting", "Cheat-sheet", "Shortcut", "Sheet", "File")
_ID = re.compile(r"[a-zA-Z0-9_.+-]+")
_PLACES = (Path("/usr/share/applications"), Path("/usr/local/share/applications"),
           paths.STATE.parent / "applications", paths.SHARE / "apps")


def normal(text):
    # Keep combining marks: \w alone splits words in Bangla.
    text = unicodedata.normalize("NFC", text.casefold()).replace("wi-fi", "wifi")
    return " ".join("".join(c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
                            for c in text).split())


def clean(text):
    return " ".join(str(text).split())[:320]


def _grams(word):
    return {word[n:n + 3] for n in range(len(word) - 2)}


@dataclass
class Entry:
    id: str
    kind: str
    title: str
    text: str
    icon: str
    words: str = ""
    command: str = ""
    explain: list = field(default_factory=list)
    reads: str = ""
    changes: str = "Nothing"
    time: str = ""
    admin: bool = False
    path: Path | None = None
    window: str = ""
    mine_only: bool = False
    # Ties within a kind, after results that hold the words in their own name or description: easiest
    # first, as in the Toolbox. Tools that only support others go last.
    level: int = 0
    installed: bool | None = None
    switch: bool = False
    needs: str = ""

    def public(self, score):
        review = self.kind == "Tool" and self.command.startswith("desk review ")
        actions = []
        if self.path:
            actions.append({"id": "open", "title": "Open"})
        if self.window:
            actions.append({"id": "window", "title": "Open Appearance" if self.window == "look" else "Open Shortcut"})
        if self.command:
            actions.append({"id": "put", "title": "Put in Terminal"})
        if review:
            actions.append({"id": "visit", "title": "Open in Toolbox"})
        elif self.kind == "Tool":
            actions.append({"id": "learn", "title": "Learn it"})
        actions.append({"id": "copy", "title": "Copy command" if self.command else "Copy name"})
        if self.kind == "Recipe":
            actions = [{"id": "card", "title": "Open recipe"}]
        if self.kind == "Tool" and self.installed is False and not review:
            actions = [{"id": "install", "title": "Put install line in Terminal"}] if self.command else []
            actions.append({"id": "learn", "title": "Open in Toolbox"})
        return {"id": self.id, "kind": self.kind, "title": self.title, "text": self.text,
                "icon": self.icon, "score": score, "actions": actions, "installed": self.installed,
                "switch": self.switch, "needs": self.needs, "review": review,
                "preview": {"command": self.command, "explain": self.explain,
                            "reads": self.reads, "changes": self.changes,
                            "time": self.time, "admin": self.admin}}


def _desktop_files():
    seen = set()
    for directory in reversed(_PLACES):
        for file in sorted(directory.glob("*.desktop")):
            if file.stem in seen or not _ID.fullmatch(file.stem):
                continue
            seen.add(file.stem)
            config = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                config.read(file, encoding="utf-8")
                d = config["Desktop Entry"]
                if (d.get("Type") != "Application" or d.getboolean("Hidden", False)
                        or d.getboolean("NoDisplay", False) or not d.get("Name")):
                    continue
                # No .desktop Exec field is parsed or interpolated into a command.
                trusted = (directory in _PLACES[:2] and file.resolve().parent == directory
                           and file.stat().st_uid == 0 and not file.stat().st_mode & 0o022)
                yield Entry("app:" + file.stem, "App", clean(d["Name"]),
                            clean(d.get("Comment") or d.get("GenericName") or "Desktop application"),
                            "squares-four", clean(d.get("Keywords", "")),
                            path=file if trusted and not file.stem.startswith("kali-") else None)
            except (OSError, ValueError, KeyError, configparser.Error):
                continue


def _documents():
    home = Path.home()
    roots = {home / "Documents", home / "Notes"}
    try:
        for line in (paths.CONFIG.parent / "user-dirs.dirs").read_text(encoding="utf-8").splitlines():
            match = re.fullmatch(r'XDG_DOCUMENTS_DIR="\$HOME/([^"]+)"', line)
            if match and ".." not in Path(match[1]).parts:
                roots.add(home / match[1])
    except OSError:
        pass
    return [p for p in roots if p.is_dir() and not p.is_symlink() and p != home]


def _notes():
    home = Path.home()
    for root in [home, *_documents()]:
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if root != home and not d.startswith(".") and d != "node_modules"]
            for name in files:
                file = Path(base) / name
                if (name.startswith(".") or not name.isprintable() or file.suffix.lower() not in (".md", ".markdown")
                        or file.is_symlink() or not file.is_file()):
                    continue
                kind = "Sheet" if root == home / "Notes" else "File"
                relative = file.relative_to(home).as_posix()
                yield Entry("file:" + relative, kind, name, "~/" + relative, "file-md", path=file)


def _catalogue():
    yield Entry("desk:shortcut", "App", "Shortcut", "Keys for the app in front", "keyboard",
                "cheat sheet hotkeys", window="shortcut")
    from .areas.tools import catalogue, _packages, _availability
    tools, jobs = catalogue()
    packages = _packages()
    topics = {job["id"]: job["title"] + " " + job["question"] for job in jobs}
    for key, tool in tools.items():
        available = _availability(tool, packages)
        missing = available["installed"] is False and not tool.get("review")
        line = available["install"] if missing else tool["first"]
        words = " ".join(topics.get(j, "") for j in tool["jobs"])
        summary = "Local review · " + tool["parts"][2][1] if tool.get("review") else tool["does"]
        yield Entry("tool:" + key, "Tool", tool["name"], summary, "terminal", words, line,
                    [] if missing else tool["parts"],
                    "Built-in example" if tool.get("review") else "Selected files" if "FILE" in line or "FOLDER" in line else "",
                    "Installs a package" if missing else
                    "Creates a folder of recovered copies" if key == "foremost" else "Nothing",
                    admin=line.startswith("sudo "), level=tool["level"] or 4, installed=available["installed"])
    from .recipes import cards
    for recipe in cards().values():
        yield Entry("recipe:" + recipe["id"], "Recipe", recipe["title"], recipe["asks"], "cards-three",
                    recipe["group"], command=recipe["command"] if not recipe["mine_only"] else "",
                    explain=recipe["parts"], reads=recipe["touches"], changes=recipe["changes"],
                    time=recipe["time"], admin=recipe["admin"], mine_only=recipe["mine_only"],
                    needs=" · ".join(recipe["needs"].values()))
    yield Entry("sheet:local-listeners", "Cheat-sheet", "List open ports",
                "Show listening sockets on this computer.", "terminal", "ss local", "ss -l",
                [["-l", "Only show sockets listening on this computer."]])
    from .areas import cheats
    for file in sorted((paths.REGISTRY / "keys").glob("*.yaml")):
        rows = yaml.safe_load(file.read_text(encoding="utf-8")) or []
        name = cheats._NAMES.get(file.stem, file.stem)
        yield Entry("sheet:" + file.stem, "Cheat-sheet", name + " shortcuts",
                    f"{len(rows)} keys", "keyboard", file.stem, window="cheats",
                    explain=[[r["keys"], r["title"]] for r in rows])
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or not row.get("title"):
                continue
            yield Entry(f"keys:{file.stem}:{index}", "Shortcut", row["title"],
                        clean(row.get("keys") or row.get("key") or file.stem), "keyboard", file.stem, window="cheats")
    try:
        saved = cheats._public_lines(cheats._mine())
    except (OSError, ControlError, ValueError, yaml.YAMLError):
        return  # A broken personal file must not take down the launcher.
    for row in saved:
        if row["line"]:
            yield Entry("mine:" + row["id"], "Cheat-sheet", row["title"], "My own", "terminal",
                        command=row["line"], changes="Review your saved line")


def _control(item, value=None):
    key = item["id"]
    icon = {"wifi": "wifi-high", "sound": "speaker-high", "screen": "monitor",
            "bluetooth": "bluetooth", "look": "palette", "power": "power"}.get(key.split(".")[0], "gear-six")
    verb = "get" if item["kind"] != "action" or key in ("power.battery", "stick.space") else "why"
    command, change = f"desk {verb} {key}", "Nothing"
    identity = "control:" + key
    title = item["title"]
    if value is not None:
        valid = item.get("values", {}) if item["kind"] == "switch" else [o["id"] for o in item.get("options", [])]
        if value not in valid:
            raise ValueError(f"Invalid choice for {key}")
        command, change = f"desk set {key} {value}", item["touches"]
        identity += ":" + value
        title += " · " + value
    return Entry(identity, "Setting", title, item["explain"], icon, " ".join(item["words"]), command,
                 reads=item["title"], changes=change, window="look" if key.startswith("look.") else "",
                 switch=item["kind"] == "switch" and value is None and set(item["values"]) == {"on", "off"})


def phone_rows(state, query):
    devices = [d for d in state.get("devices", []) if d.get("paired")]
    phone = next((d for d in devices if d["id"] == state.get("main")), None)
    if not devices:
        choices = [("pair", "Pair a phone", "device-mobile")]
    elif not phone or not phone["reachable"]:
        choices = [("open", "Choose a connected phone", "device-mobile")]
    else:
        choices = []
        if phone["permissions"].get("ring"):
            choices.append(("ring", "Ring " + phone["name"], "bell"))
        if phone["permissions"].get("files"):
            choices.extend([("send", "Send a file…", "share-network"),
                            ("clip", "Choose a clip to send", "copy")])
        if not choices:
            choices.append(("open", "Check phone permissions", "device-mobile"))
    return [dict(Entry("phone:" + key, "Phone", title, "", icon).public(1),
                 phone=state.get("main", ""), actions=[{"id": key, "title": title}])
            for key, title, icon in choices if normal(query) in normal(title)]


class Index:
    def __init__(self, controls=None):
        self.entries = {}
        self.names = {}
        self.tokens = defaultdict(set)
        # Words in a result's own name and description, as opposed to the jobs it is listed under.
        self.own = defaultdict(set)
        self.grams = defaultdict(set)
        self.phrases = defaultdict(set)
        self.fallbacks = {}
        from .areas.tools import catalogue_data
        _, _, stop, asks = catalogue_data()
        self.stop = frozenset(stop)
        self.questions = [(self.terms(q["say"]), q["tools"]) for q in asks]
        for source in (_desktop_files(), _notes(), _catalogue()):
            for item in source:
                self._add(item)
        controls = controls or Controls()
        for item in controls.list():
            self._add(_control(item))
        for row in yaml.safe_load((paths.REGISTRY / "intents.yaml").read_text(encoding="utf-8")):
            target = row["to"]
            if "value" in row:
                item = _control(controls.entry(target.removeprefix("control:")), row["value"])
                self._add(item)
                target = item.id
            if target not in self.entries:
                target = row.get("fallback")
            if target in self.entries:
                if self.entries[target].mine_only and row.get("fallback") in self.entries:
                    self.fallbacks[target] = row["fallback"]
                for key in ("say", "bn"):
                    if key in row:
                        self.phrases[normal(row[key])].add(target)

    def _add(self, item):
        self.entries[item.id] = item
        name = normal(item.title)
        self.names[item.id] = name
        for word in normal(" ".join((item.title, item.id.partition(":")[2], item.text, item.words))).split():
            if word not in self.stop:
                self.tokens[word].add(item.id)
        for word in normal(" ".join((item.title, item.id.partition(":")[2], item.text))).split():
            if word not in self.stop:
                self.own[word].add(item.id)
        for gram in _grams(name):
            self.grams[gram].add(item.id)

    def terms(self, text):
        words = text.casefold().replace("’", "'").split()
        return set(normal(" ".join(w for w in words if w.strip(".,?!") not in self.stop)).split()) - self.stop

    def search(self, query, *, mine=False):
        if not isinstance(query, str) or len(query) > 256:
            raise ControlError("Use a search of up to 256 characters.")
        query = query.strip()
        sign = query[:1]
        if sign and sign in ">=@?$":
            query = query[1:].strip()
            if sign == "=":
                if not query:
                    return []
                from .calculator import calculate
                title, detail, parts = calculate(query)
                return [Entry("result:sum", "Sum", title, detail, "plus", explain=parts).public(1)]
            if sign == ">":
                if not query or not query.isprintable():
                    return []
                words = query.split()
                if words[:2] == ["desk", "review"]:
                    row = next((entry for entry in self.entries.values()
                                if entry.kind == "Tool" and entry.command == query), None)
                    if row:
                        return [Entry("result:line", "Command", query, row.text, "terminal",
                                      command=query, explain=row.explain, reads=row.reads).public(1)]
                help_text = {"-a": "Include hidden files.", "-l": "Show details for each file.",
                             "-h": "Use readable sizes."} if words[0] == "ls" else {}
                return [Entry("result:line", "Command", query, "Check the line before running it.", "terminal",
                              command=query, explain=[[w, help_text[w]] for w in words[1:] if w in help_text],
                              admin=words[0] in ("sudo", "pkexec", "doas"), changes="Review this command").public(1)]
            if sign == "@":
                return phone_rows({}, query)
        key = normal(query)
        only = {"?": "Cheat-sheet", "$": "Setting"}.get(sign)
        if only and not key:
            items = sorted((e for e in self.entries.values() if e.kind == only and e.id.count(":") == 1),
                           key=lambda e: (not e.id.startswith("mine:"), e.title.casefold()))
            return [e.public(1) for e in items]
        if not key:
            return []
        terms = self.terms(query)
        scores = {}
        own = set()
        if terms:
            matches = set.intersection(*(self.tokens.get(term, set()) for term in terms))
            scores.update(dict.fromkeys(matches, .7))
            own = set.intersection(*(self.own.get(term, set()) for term in terms))
            words, tools = max(self.questions, key=lambda q: len(terms & q[0]), default=(set(), ()))
            if len(terms & words) >= 2:
                for position, tool in enumerate(tools):
                    if "tool:" + tool in self.entries:
                        scores["tool:" + tool] = .84 - position * .001
        for phrase, targets in self.phrases.items():
            if " " + phrase + " " in " " + key + " ":
                for target in targets:
                    id = target if mine else self.fallbacks.get(target, target)
                    scores[id] = max(scores.get(id, 0), 1.005 if phrase == key else .85)
        for id, name in self.names.items():
            if name.startswith(key):
                scores[id] = max(scores.get(id, 0), 1.0 if name == key else .9)
        if 3 <= len(key) <= 80:
            near = Counter(i for gram in _grams(key) for i in self.grams.get(gram, ()) if i not in scores)
            for id, _ in near.most_common(48):
                name = self.names[id]
                if abs(len(name) - len(key)) <= 3 and SequenceMatcher(None, key, name).ratio() >= .72:
                    scores[id] = .4
        if not mine:
            scores = {id: score for id, score in scores.items() if not self.entries[id].mine_only}
        if only:
            scores = {id: score for id, score in scores.items() if self.entries[id].kind == only}
            if only == "Setting":
                scores = {id: score for id, score in scores.items() if id.count(":") == 1}
        for id in scores:
            if id.startswith("mine:") and id in own:
                scores[id] = 1.01
        if not scores:
            return []
        order = lambda id: (-scores[id], KINDS.index(self.entries[id].kind), id not in own,
                            self.entries[id].level, self.names[id], id)
        ranked = sorted(scores, key=order)
        chosen = [ranked[0]]
        for kind in KINDS:
            chosen.extend([id for id in ranked[1:] if self.entries[id].kind == kind][:4])
        return [self.entries[id].public(scores[id]) for id in chosen]

    def near(self, query):
        if not isinstance(query, str) or len(query) > 80:
            return {}
        key = normal(query)
        words = get_close_matches(key, sorted(self.tokens), n=1, cutoff=.72) if len(key) >= 3 else []
        word = words[0] if words and words[0] != key else ""
        return {"word": word, "count": len(self.search(word)) if word else 0,
                "tools": sum(item.kind == "Tool" for item in self.entries.values())}

    def resolve(self, key, action):
        item = self.entries.get(key) if isinstance(key, str) else None
        if not item or action not in [a["id"] for a in item.public(0)["actions"]]:
            raise ControlError("That result changed. Search again.")
        return item


def watch_roots():
    return [(Path.home(), False), *((p, True) for p in _documents()),
            *((p, False) for p in (paths.STATE, Path("/var/lib/dpkg")) if p.is_dir()),
            *((p, False) for p in _PLACES if p.is_dir()), (paths.REGISTRY, True), (paths.DATA, False)]
