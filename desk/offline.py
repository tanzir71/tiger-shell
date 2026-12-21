"""Render the public manual for file:// during package staging. No server or module loader."""
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urljoin

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def document(title, body, index=False):
    base = "../" if index else "../../"
    home = "index.html" if index else "../index.html"
    styles = "".join(f'<link rel="stylesheet" href="{base}assets/{name}.css">\n'
                     for name in ("tokens", "site", "catalogue", "manual"))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src file: 'self'; img-src file: 'self'; font-src file: 'self'; script-src file: 'self'; base-uri 'none'; form-action 'none'">
<title>{escape(title)} | Tiger Shell</title>
<link rel="icon" href="{base}assets/brand/tiger-shell.svg">
{styles}<script defer src="{base}assets/js/offline.js"></script>
</head>
<body>
<header class="dark{' header' if index else ''}">
<a class="skip" href="#main">Skip to the page</a>
<nav class="nav wrap" aria-label="Manual">
  <a class="brand" href="{home}"><img src="{base}assets/brand/tiger-shell.svg" alt="">Tiger Shell</a>
  <a class="link" href="{home}">Offline manual</a>
</nav>
{body}
</body>
</html>
"""


def article(page, section, slugs):
    slug = page["slug"]
    src = (DOCS / "manual" / slug / "index.html").read_text(encoding="utf-8")
    match = re.search(fr'<article id="{slug}">(.*?)</article>', src, re.S)
    if not match:
        sys.exit(f"Missing manual article: {slug}")
    outline = []

    def link(m):
        url, text = m.groups()
        local = re.fullmatch(r"\.\./([a-z0-9-]+)/?(#[a-z0-9-]+)?", url)
        if local and local[1] in slugs:
            target, fragment = local[1], local[2] or ""
            if fragment:
                other = (DOCS / "manual" / target / "index.html").read_text(encoding="utf-8")
                if f'id="{fragment[1:]}"' not in other:
                    sys.exit(f"Unknown manual section in {slug}: {url}")
            return f'<a class="link" href="../{target}/index.html{fragment}">{text}</a>'
        if url.startswith("../") and not url.startswith("../../"):
            sys.exit(f"Unknown manual link in {slug}: {url}")
        # Preserve the readable address for licence, release and reporting references.
        address = urljoin(f"https://tanzir71.github.io/tiger-shell/manual/{slug}/", url)
        return f'{text} <span class="online-source">(online: {escape(address)})</span>'

    def heading(m):
        key = m[1] or f"section-{len(outline) + 1}"
        outline.append(f'<a href="#{key}">{m[2]}</a>')
        return f'<h2 id="{key}">{m[2]}</h2>'

    text = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', link, match[1], flags=re.S)
    text = re.sub(r'<h2(?: id="([a-z0-9-]+)")?>(.*?)</h2>', heading, text)
    if re.search(r'(?:href|src)="(?!\.\./[a-z0-9-]+/index\.html(?:#[a-z0-9-]+)?")|<script\b', text):
        sys.exit(f"Check local references in {slug}")
    return f'<p class="kicker">{escape(section)}</p>{text}', "".join(outline)


def build(dest):
    if dest == DOCS:
        sys.exit("Choose a staging directory outside the public website.")
    manual = dest / "manual"
    assets = dest / "assets"
    for name in ("tokens.css", "site.css", "catalogue.css", "manual.css", "brand/tiger-shell.svg"):
        path = assets / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DOCS / "assets" / name, path)
    shutil.copytree(DOCS / "assets/fonts", assets / "fonts", dirs_exist_ok=True)
    copy = (DOCS / "assets/js/copy.js").read_text(encoding="utf-8").removeprefix("\ufeff")
    write(assets / "js/offline.js", copy.replace("export function copyButton", "function copyButton")
          + "\n" + (HERE / "offline.js").read_text(encoding="utf-8"))
    chapters = json.loads((DOCS / "data/manual.json").read_text(encoding="utf-8"))["chapters"]
    pages = [(p, c) for c in chapters for p in c["pages"] if p["written"]]
    slugs = {p["slug"] for p, _ in pages}
    if len(slugs) != len(pages) or not all(re.fullmatch("[a-z0-9-]+", s) for s in slugs):
        sys.exit("Check the manual page names.")
    cards, nav = [], []
    for chapter in chapters:
        label = escape(chapter["title"])
        key = escape(chapter["id"])
        nav.append(f'<a class="kicker" href="../index.html#{key}">{label}</a>')
        items = []
        for p in chapter["pages"]:
            if not p["written"]:
                continue
            href, title = p["slug"] + "/index.html", escape(p["title"])
            nav.append(f'<a href="../{href}">{title}</a>')
            items.append(f'<li data-search="{escape(p["summary"])}"><a class="link" href="{href}">{title}</a></li>')
        cards.append(f'<section class="card" id="{key}"><h2>{label}</h2><p>{escape(chapter["summary"])}</p>'
                     f'<ul>{"".join(items)}</ul></section>')
    body = f"""<div class="wrap headline">
    <div><p class="kicker">On this stick</p><h1>How to use the desk</h1>
      <p class="muted">All {len(pages)} pages are here. You can read them without a connection.</p></div>
    <label class="search"><input type="search" id="query" aria-label="Search the manual"
        placeholder="Search the manual" aria-keyshortcuts="/" autocomplete="off"><kbd>/</kbd></label>
    </div></header>
    <main id="main" class="wrap chapters"><p id="message" role="status"></p>
    <div class="cards">{"".join(cards)}</div></main>"""
    write(manual / "index.html", document("Manual", body, True))
    for index, (page, chapter) in enumerate(pages):
        slug = page["slug"]
        text, outline = article(page, chapter["title"], slugs)
        path = f'href="../{slug}/index.html"'
        sidebar = "".join(nav).replace(path, path + ' aria-current="page"')
        adjacent = []
        for label, pos in (("Before", index - 1), ("Next", index + 1)):
            if 0 <= pos < len(pages):
                other = pages[pos][0]
                adjacent.append(f'<a href="../{other["slug"]}/index.html"><p class="kicker">{label}</p>'
                                f'{escape(other["title"])}</a>')
        body = f"""</header>
        <main id="main" class="white"><div class="wrap reading">
          <details open class="chapters-nav"><summary>Manual chapters</summary>
            <nav aria-label="Manual chapters">{sidebar}</nav></details>
          <article id="{slug}">{text}
            <nav aria-label="More pages" class="adjacent">{"".join(adjacent)}</nav></article>
          <nav class="outline" aria-label="On this page"><p class="kicker">On this page</p>{outline}</nav>
        </div></main>"""
        write(manual / slug / "index.html", document(page["title"], body))
    print(f"Staged {len(pages)} offline manual articles and the chapter index.")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
