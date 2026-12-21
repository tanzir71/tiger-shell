"""Offline recipe reports. Inputs are Watch records or user-selected local evidence."""
import csv
from html.parser import HTMLParser
from io import StringIO
import json
import os
from pathlib import Path
import posixpath
import re
import stat
from urllib.parse import urlsplit, unquote

CARDS = {
    "inventory": "map-my-network",
    "device": "see-what-a-device-offers",
    "clients": "who-is-using-my-wifi",
    "stack": "what-is-this-site-built-with",
    "tls": "is-its-encryption-current",
    "pages": "find-pages-it-doesnt-link-to",
    "forms": "test-a-form-there",
}
PRACTICE = {"http://127.0.0.1:42001": "DVWA", "http://127.0.0.1:42000": "Juice Shop"}
# Small, labelled teaching examples. None are observations about a running service.
SAMPLES = {
    "DVWA": {"composer.json": '{"require":{"php":"8.2"}}', "nginx.conf": "server { listen 80; }",
             "index.php": '<a href="login.php">Sign in</a>', "setup.php": "", "login.php":
             '<form method="post"><input name="username"><input name="password" type="password"></form>'},
    "Juice Shop": {"package.json": '{"dependencies":{"express":"4","@angular/core":"17"}}',
                   "index.html": '<form role="search"><input name="q" type="search"></form>',
                   "about.html": ""},
}
SAMPLE_FILES = {"forms": {"DVWA": "login.php", "Juice Shop": "index.html"}}
MAX_BYTES = 2 * 1024 * 1024


def read(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError("Choose a regular file up to 2 MB.")
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("Choose a text file up to 2 MB.")
    return data.decode("utf-8-sig", errors="replace")


def clean(value, length=90):
    return "".join(c for c in str(value) if c.isprintable()).strip()[:length]


def inventory(rows):
    label = "device" if len(rows) == 1 else "devices"
    yield f"Watch has recorded {len(rows)} {label}. These are past observations."
    for row in rows:
        yield f"{row['address']:<16}  {clean(row['title'], 32):<32}  {row['last']}"


def device(rows, mac):
    row = next((r for r in rows if r["mac"] == mac), None)
    if not row:
        raise ValueError("Choose a device that is still in Watch.")
    yield "Watch history for " + clean(row["title"])
    for label, key in (("Address", "address"), ("Hardware address", "mac"), ("Reported name", "name"),
                       ("Maker", "maker"), ("First seen", "first"), ("Last seen", "last"), ("Observations", "count")):
        yield f"{label:<20}  {clean(row.get(key, '')) or 'Unknown'}"
    yield "Seen in the last ten minutes" if row.get("here") else "No recent observation"
    if row.get("private"):
        yield "This address may change. A phone you know can appear more than once."


def clients(rows, text):
    table = csv.DictReader(StringIO(text))
    keys = {re.sub("[^a-z]", "", key.lower()): key for key in table.fieldnames or ()}
    field = keys.get("mac") or keys.get("macaddress") or keys.get("hardwareaddress")
    if not field:
        raise ValueError("Choose a router CSV export with a MAC address column.")
    known = {row["mac"].lower(): row for row in rows}
    results = {}
    skipped = 0
    for index, item in enumerate(table):
        if index >= 4096:
            raise ValueError("Choose an export with at most 4,096 rows.")
        mac = (item.get(field) or "").strip().lower().replace("-", ":")
        if not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}", mac):
            skipped += 1
            continue
        name = clean(item.get(keys.get("hostname") or keys.get("name") or "") or "", 40)
        if mac in known:
            status = "In Watch"
            name = clean(known[mac].get("label") or name or known[mac].get("title", ""))
        else:
            status = "Not seen in Watch"
        results[mac] = (status, name)
    unseen = sum(status == "Not seen in Watch" for status, _ in results.values())
    noun = "device" if len(results) == 1 else "devices"
    yield f"{len(results)} {noun} in the router export. {unseen} missing from Watch."
    for mac, (status, name) in sorted(results.items(), key=lambda r: r[1][0] == "In Watch"):
        yield f"{mac}  {status:<18}  {name}"
    if skipped:
        yield f"Skipped {skipped} rows without a usable hardware address."


def project(folder):
    base = Path(folder)
    seen = 0
    files = {}
    if base.is_symlink() or not base.is_dir():
        raise ValueError("Choose an ordinary project folder.")
    def fail(error):
        raise error
    for parent, dirs, names in os.walk(base, onerror=fail):
        seen += len(dirs) + len(names)
        if seen > 10000:
            raise ValueError("Choose a smaller project with at most 10,000 entries.")
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in
                         {"node_modules", "vendor", "__pycache__"} and not (Path(parent) / d).is_symlink())
        for name in sorted(names):
            path = Path(parent) / name
            if not name.startswith(".") and not path.is_symlink() and path.is_file():
                files[path.relative_to(base).as_posix()] = path
    return files


def stack(files):
    hints = {"composer.json": "PHP", "package.json": "Node.js", "requirements.txt": "Python",
             "pyproject.toml": "Python", "nginx.conf": "Nginx", "httpd.conf": "Apache HTTP Server",
             "apache2.conf": "Apache HTTP Server", "Gemfile": "Ruby", "go.mod": "Go"}
    names = set()
    languages = {"express": "Express", "@angular/core": "Angular", "react": "React", "vue": "Vue",
                 "laravel/framework": "Laravel", "symfony/framework-bundle": "Symfony"}
    for path, value in files.items():
        name = Path(path).name
        if name in hints:
            names.add((hints[name], path))
        if path in ("package.json", "composer.json"):
            try:
                data = json.loads(read(value) if isinstance(value, Path) else value)
                parts = data.get("dependencies" if path == "package.json" else "require", {}) if isinstance(data, dict) else {}
                if isinstance(parts, dict):
                    names.update((title, path) for key, title in languages.items() if key in parts)
            except (ValueError, RecursionError):
                pass  # The file name still identifies a package manager.
        if path.endswith(".php") and not any(n[0] == "PHP" for n in names):
            names.add(("PHP", path))
    yield f"{len(set(n for n, _ in names))} technologies indicated by local project files."
    for tech, path in sorted(names):
        yield f"{tech:<22}  {clean(path)}"


class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.forms = []
        self.form = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("a", "area") and values.get("href"):
            self.links.append(values["href"])
        elif tag == "form":
            method = (values.get("method") or "get").lower()
            self.form = []
            self.forms.append((method, self.form))
        elif self.form is not None and tag in ("input", "textarea", "select"):
            kind = (values.get("type") or ("text" if tag == "input" else tag)).lower()
            self.form.append((clean(values.get("name") or "(unnamed)"), clean(kind)))

    def handle_endtag(self, tag):
        if tag == "form":
            self.form = None


def forms(text):
    records = Markup(text).forms
    yield f"{len(records)} {'form' if len(records) == 1 else 'forms'} in the saved HTML. No values displayed or submitted."
    for i, (method, fields) in enumerate(records, 1):
        yield f"Form {i}   {clean(method).upper()}   {len(fields)} fields"
        for name, kind in fields:
            yield f"  {name:<28}  {kind}"


def pages(files, site):
    paths = {p for p in files if p.lower().endswith((".html", ".htm", ".php"))}
    if len(paths) > 512:
        raise ValueError("Choose a project with at most 512 pages.")
    linked = set()
    total = 0
    for name in sorted(paths):
        value = files[name]
        text = read(value) if isinstance(value, Path) else value
        total += len(text)
        if total > 16 * MAX_BYTES:
            raise ValueError("Choose a smaller set of pages.")
        for link in Markup(text).links:
            try:
                url = urlsplit(link)
            except ValueError:
                continue
            if url.scheme and url.scheme != urlsplit(site).scheme or url.netloc and url.netloc != urlsplit(site).netloc:
                continue
            if not url.path:
                continue
            target = posixpath.normpath(posixpath.join("/", posixpath.dirname(name), unquote(url.path))).lstrip("/")
            if target != name:
                linked.add(target)
    missing = sorted(p for p in paths - linked if Path(p).stem.lower() != "index")
    yield f"{len(missing)} of {len(paths)} pages have no incoming link in the saved markup."
    yield from (clean(name, 220) for name in missing)
    yield "Index pages are excluded. Links generated by scripts can be missing."


def protocols(text):
    lines = [line.split("#", 1)[0].strip() for line in text.splitlines()]
    found = []
    for n, line in enumerate(lines, 1):
        match = re.match(r"(?i)^(ssl_protocols|sslprotocol|minprotocol|maxprotocol)\s*(?:=\s*|\s+)([^;]+)", line)
        if match:
            found.append(f"Line {n:<4}  {clean(match[1])}  {clean(match[2])}")
    if not found:
        yield "No explicit TLS versions found in this file. Check inherited settings."
        return
    yield f"{len(found)} TLS {'setting' if len(found) == 1 else 'settings'} in the saved configuration. The live service may differ."
    yield from found
    yield "Check which protocol versions your policy allows, including inherited defaults."


def lines(kind, scope, value="", rows=()):
    if kind == "inventory":
        yield from inventory(rows)
    elif kind == "device":
        yield from device(rows, value)
    elif kind == "clients":
        yield from clients(rows, read(value))
    elif kind in ("stack", "tls", "pages", "forms"):
        sample = PRACTICE.get(scope) if value == "--example" else None
        if value == "--example" and not sample:
            raise ValueError("Select a local file for this site.")
        if kind in ("stack", "pages"):
            files = SAMPLES[sample] if sample else project(value)
            output = stack(files) if kind == "stack" else pages(files, scope)
        else:
            if sample and kind == "tls":
                text = "ssl_protocols TLSv1.2 TLSv1.3;"
            elif sample:
                text = SAMPLES[sample][SAMPLE_FILES[kind][sample]]
            else:
                text = read(value)
            output = forms(text) if kind == "forms" else protocols(text)
        for i, line in enumerate(output):
            yield sample + " example · " + line if sample and not i else line
    else:
        raise ValueError("Choose a report from a recipe card.")


def terminal(args, evidence):
    try:
        for line in lines(*args, rows=evidence.get("rows", ())):
            print(line, flush=True)
    except (OSError, ValueError, csv.Error) as error:
        raise ValueError(str(error) if isinstance(error, ValueError) else "Could not read this local evidence.") from error
