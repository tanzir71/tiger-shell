"""Build an immutable search index. Queries only read memory."""
from collections import Counter, defaultdict
import configparser
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import unicodedata

import yaml

from . import paths
from .controls import ControlError, Controls

KINDS = ("Recipe", "Tool", "App", "Setting", "Cheat-sheet", "Sheet", "File")
STOP = frozenset("what is my the a an how do i to on".split())
_ID = re.compile(r"[a-zA-Z0-9_.+-]+")
_EXAMPLES = {
    "autopsy": "autopsy", "binwalk": "binwalk FILE", "clamav": "clamscan -r FOLDER",
    "libimage-exiftool-perl": "exiftool FILE", "foremost": "foremost -i FILE -o found",
    "jadx": "jadx-gui FILE", "wireshark": "wireshark", "yara": "yara FILE FOLDER",
    "chkrootkit": "sudo chkrootkit", "lynis": "sudo lynis audit system",
}
_PARTS = {"FILE": "Replace with the path to your file.", "FOLDER": "Choose a folder you own.",
          "-r": "Include the folders inside it.", "-i": "Read from the following file.",
          "-o": "Write recovered copies to this folder.", "sudo": "Requires administrator approval."}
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

    def public(self, score):
        actions = []
        if self.path:
            actions.append({"id": "open", "title": "Open"})
        if self.window:
            actions.append({"id": "window", "title": "Open Appearance"})
        if self.command:
            actions.append({"id": "put", "title": "Put in Terminal"})
        actions.append({"id": "copy", "title": "Copy command" if self.command else "Copy name"})
        return {"id": self.id, "kind": self.kind, "title": self.title, "text": self.text,
                "icon": self.icon, "score": score, "actions": actions,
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
    data = json.loads((paths.DATA / "tools.json").read_text(encoding="utf-8"))
    topics = {job["id"]: job["title"] + " " + job["question"] for job in data["jobs"]}
    for tool in data["tools"]:
        key = tool["id"]
        line = _EXAMPLES.get(key, "")
        words = " ".join(topics.get(j, "") for j in tool["jobs"])
        yield Entry("tool:" + key, "Tool", tool["name"], tool["does"], "toolbox", words, line,
                    [[part, _PARTS[part]] for part in line.split() if part in _PARTS],
                    "Selected files" if "FILE" in line or "FOLDER" in line else "",
                    "Creates a folder of recovered copies" if key == "foremost" else "Nothing",
                    admin=line.startswith("sudo "))
    for file in sorted((paths.REGISTRY / "recipes").glob("*.yaml")):
        recipe = yaml.safe_load(file.read_text(encoding="utf-8"))
        if recipe.get("mine_only"):
            continue  # A network-specific card requires the ownership check in the recipe area.
        yield Entry("recipe:" + recipe["id"], "Recipe", recipe["title"], recipe["asks"], "cards-three",
                    recipe["group"], explain=[], reads=recipe["touches"], changes=recipe["changes"],
                    time=recipe["time"], admin=recipe["admin"])
    for file in sorted((paths.REGISTRY / "keys").glob("*.yaml")):
        for index, row in enumerate(yaml.safe_load(file.read_text(encoding="utf-8")) or []):
            if not isinstance(row, dict) or not row.get("title"):
                continue
            yield Entry(f"keys:{file.stem}:{index}", "Cheat-sheet", row["title"],
                        clean(row.get("keys") or row.get("key") or file.stem), "keyboard", file.stem)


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
                 reads=item["title"], changes=change, window="look" if key.startswith("look.") else "")


class Index:
    def __init__(self, controls=None):
        self.entries = {}
        self.names = {}
        self.tokens = defaultdict(set)
        self.grams = defaultdict(set)
        self.phrases = defaultdict(set)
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
                for key in ("say", "bn"):
                    if key in row:
                        self.phrases[normal(row[key])].add(target)

    def _add(self, item):
        self.entries[item.id] = item
        name = normal(item.title)
        self.names[item.id] = name
        for word in normal(" ".join((item.title, item.id.partition(":")[2], item.text, item.words))).split():
            if word not in STOP:
                self.tokens[word].add(item.id)
        for gram in _grams(name):
            self.grams[gram].add(item.id)

    def search(self, query):
        if not isinstance(query, str) or len(query) > 256:
            raise ControlError("Use a search of up to 256 characters.")
        key = normal(query)
        if not key:
            return []
        terms = set(key.split()) - STOP
        scores = {}
        if terms:
            matches = set.intersection(*(self.tokens.get(term, set()) for term in terms))
            scores.update(dict.fromkeys(matches, .7))
        for phrase, targets in self.phrases.items():
            if " " + phrase + " " in " " + key + " ":
                scores.update(dict.fromkeys(targets, .85))
        for id, name in self.names.items():
            if name.startswith(key):
                scores[id] = 1.0 if name == key else .9
        if 3 <= len(key) <= 80:
            near = Counter(i for gram in _grams(key) for i in self.grams.get(gram, ()) if i not in scores)
            for id, _ in near.most_common(48):
                name = self.names[id]
                if abs(len(name) - len(key)) <= 3 and SequenceMatcher(None, key, name).ratio() >= .72:
                    scores[id] = .4
        if not scores:
            return []
        order = lambda id: (-scores[id], KINDS.index(self.entries[id].kind), self.names[id], id)
        ranked = sorted(scores, key=order)
        chosen = [ranked[0]]
        for kind in KINDS:
            chosen.extend([id for id in ranked[1:] if self.entries[id].kind == kind][:4])
        return [self.entries[id].public(scores[id]) for id in chosen]

    def resolve(self, key, action):
        item = self.entries.get(key) if isinstance(key, str) else None
        if not item or action not in [a["id"] for a in item.public(0)["actions"]]:
            raise ControlError("That result changed. Search again.")
        return item


def watch_roots():
    return [(Path.home(), False), *((p, True) for p in _documents()),
            *((p, False) for p in _PLACES if p.is_dir()), (paths.REGISTRY, True), (paths.DATA, False)]
