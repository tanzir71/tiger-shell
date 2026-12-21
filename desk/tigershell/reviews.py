"""Offline Toolbox exercises. Use exactly one built-in example or a local input."""
from collections import Counter
import csv
from html.parser import HTMLParser
from io import StringIO
import os
from pathlib import Path
import stat
import struct

from . import reports


def _counts(spec, source):
    field = spec["field"]
    options = spec["values"]
    if source == "--example":
        text = "\n".join([field, *options, options[0], ""])
    else:
        text = reports.read(source)
    reader = csv.reader(StringIO(text), strict=True)
    try:
        columns = [v.strip().casefold() for v in next(reader, [])]
        if columns.count(field) != 1:
            raise ValueError(f"Use a CSV export with one {field} column.")
        index = columns.index(field)
        counts = Counter()
        for line in reader:
            if not line:
                continue
            if len(line) != len(columns):
                raise ValueError(f"Check the column count at row {reader.line_num}.")
            value = line[index].strip().casefold()
            counts[value if value in options else "unclassified"] += 1
    except csv.Error as error:
        raise ValueError("Check the CSV format and field lengths.") from error
    if not counts:
        raise ValueError("The CSV contains no records.")
    # Unrecognised values and other columns may contain personal information.
    yield f"{counts.total()} records grouped by {field}"
    for name in (*options, "unclassified"):
        if name in options or counts[name]:
            yield f"{name:<22} {counts[name]:>6}   {counts[name] / counts.total():.1%}"


def _capture(source, lengths):
    if source == "--example":
        data = struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
        for kept, original in ((64, 64), (64, 96)):
            data += struct.pack("<IIII", 0, 0, kept, original) + bytes(kept)
    else:
        with os.fdopen(os.open(source, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Choose a regular capture file.")
            data = stream.read(reports.MAX_BYTES + 1)
    if len(data) > reports.MAX_BYTES:
        raise ValueError("Choose a capture up to 2 MB.")
    magic = data[:4].hex()
    if len(data) < 24 or magic not in ("a1b2c3d4", "a1b23c4d", "d4c3b2a1", "4d3cb2a1"):
        raise ValueError("Choose a classic pcap file.")
    order = ">" if magic.startswith("a1") else "<"
    snaplen, = struct.unpack_from(order + "I", data, 16)
    offset = 24
    total = short = saved = full = 0
    while offset < len(data):
        if len(data) - offset < 16:
            raise ValueError("The last packet header is incomplete.")
        size, original = struct.unpack_from(order + "II", data, offset + 8)
        offset += 16 + size
        if offset > len(data) or size > min(original, snaplen):
            raise ValueError("Check the saved packet lengths.")
        saved += size
        full += original
        total += 1
        short += size < original
    if lengths:
        yield f"{short} of {total} records were shortened. {full - saved} bytes omitted."
    else:
        yield f"{total} packet records. {saved} bytes saved."


class _Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.images = self.forms = 0
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag == "img" and "alt" not in dict(attrs):
            self.images += 1
        if tag == "form":
            self.forms += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def _site(kind, source):
    files = ({"index.html": '<title>Home</title><a href="news.html">News</a>',
              "news.html": '<img src="logo.png"><form method="post"></form>', "draft.html": "",
              "package.json": '{"dependencies":{"express":"4"}}'}
             if source == "--example" else reports.project(source))
    if kind == "stack":
        yield from reports.stack(files)
    elif kind == "pages":
        yield from reports.pages(files, "")
    else:
        pages = sorted(k for k in files if k.lower().endswith((".htm", ".html", ".php")))
        if len(pages) > 512:
            raise ValueError("Choose a project with at most 512 pages.")
        if kind == "extensions":
            for ext, count in sorted(Counter(Path(k).suffix.lower() for k in pages).items()):
                yield f"{ext}   {count}"
            yield f"{len(pages)} pages in this folder."
            return
        size = found = 0
        for name in pages:
            text = reports.read(files[name]) if isinstance(files[name], Path) else files[name]
            size += len(text)
            if size > 16 * reports.MAX_BYTES:
                raise ValueError("Choose a smaller project.")
            page = _Page(text)
            count = {"titles": int(not page.title.strip()), "images": page.images, "pageforms": page.forms}[kind]
            if count:
                yield f"{reports.clean(name, 200)}   {count}"
                found += count
        label = {"titles": "missing titles", "images": "images without alt text", "pageforms": "forms"}[kind]
        yield f"{found} {label} across {len(pages)} pages."


def review(topic, source):
    from .areas.tools import catalogue
    row = next((t for t in catalogue()[0].values() if t.get("review", {}).get("topic") == topic), None)
    if not row or not source or source.startswith("-") and source != "--example":
        raise ValueError("Use desk review TOPIC --example or supply one local path.")
    spec = row["review"]
    kind = spec["kind"]
    if kind == "csv":
        lines = _counts(spec, source)
    elif kind in ("pcap", "lengths"):
        lines = _capture(source, kind == "lengths")
    elif kind == "forms":
        lines = reports.forms('<form method="post"><input name="contact"></form>'
                              if source == "--example" else reports.read(source))
    elif kind == "tls":
        lines = reports.protocols("ssl_protocols TLSv1.2 TLSv1.3;" if source == "--example" else reports.read(source))
    else:
        lines = _site(kind, source)
    return {"topic": topic, "example": source == "--example", "summary": row["parts"][2][1],
            "lines": list(lines), "limit": row["limit"], "input": row["parts"][3][1]}
