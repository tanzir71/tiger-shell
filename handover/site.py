#!/usr/bin/env python3
"""Website helper. Standard library only. There is no build step: docs/ is served as it is.

  stamp                        put the same nav and footer on every page in docs/
  page PATH "Title" "Summary"  make a new page from handover/site-page.html, then stamp
  serve                        look at the site on http://localhost:4173

Pages mark where the shared parts go:
  <!-- nav:roadmap --> ... <!-- /nav -->      the word after the colon is the current link
  <!-- footer --> ... <!-- /footer -->
"""
import functools
import html
import http.server
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
REPO = "https://github.com/tanzir71/tiger-shell"
NAV = [("desk", "The desk", "#xray"), ("toolbox", "Toolbox", "toolbox/"), ("phone", "Phone", "#phone"),
       ("roadmap", "Roadmap", "roadmap/"), ("manual", "Manual", "manual/"), ("source", "Source", REPO)]
FOOT = [("Roadmap", "roadmap/"), ("Download", "download/"), ("Manual", "manual/"), ("Source", REPO), ("Toolbox", "toolbox/"),
        ("Security", "manual/security/"), ("Trademark notes", "manual/trademarks/"), ("tanziro.com", "https://tanziro.com")]


def url(up, to):
    return to if to.startswith("http") else up + to


def nav(up, here):
    li = "\n".join(
        f'      <li><a href="{url(up, to)}"{" aria-current=\"page\"" if key == here else ""}>{label}</a></li>'
        for key, label, to in NAV)
    return f"""<a class="skip" href="#main">Skip to the page</a>
  <nav class="nav wrap" aria-label="Site">
    <a class="brand" href="{up}"><img src="{up}assets/brand/tiger-shell.svg" alt="" width="32" height="32">Tiger Shell</a>
    <button class="menu" type="button" aria-expanded="false" aria-controls="links">Menu</button>
    <ul id="links">
{li}
      <li class="only-small" hidden><a href="{up}download/">Download</a></li>
    </ul>
    <a class="button" href="{up}download/">Download</a>
  </nav>"""


def footer(up):
    li = "\n".join(f'      <li><a href="{url(up, to)}">{label}</a></li>' for label, to in FOOT)
    return f"""<footer class="footer dark"><div class="wrap">
    <div>
      <a class="brand" href="{up}"><img src="{up}assets/brand/tiger-shell.svg" alt="" width="32" height="32">Tiger Shell</a>
      <p>Based on Kali Linux. Not affiliated with or endorsed by OffSec. Kali Linux is a trademark of OffSec. Other names belong to their owners.</p>
    </div>
    <ul>
{li}
    </ul>
  </div></footer>
  <script type="module" src="{up}assets/js/site.js"></script>"""


def chapters():
    """Keep a usable index in the HTML while data loads or scripts are off."""
    with open(os.path.join(DOCS, "data", "manual.json"), encoding="utf-8") as f:
        manual = json.load(f)
    lines = ["<!-- chapters -->"]
    for chapter in manual["chapters"]:
        lines.append(f'      <section class="card" id="{html.escape(chapter["id"])}">')
        lines.append(f'        <h2>{html.escape(chapter["title"])}</h2>')
        lines.append(f'        <p>{html.escape(chapter["summary"])}</p><ul>')
        for item in chapter["pages"]:
            if item["written"]:
                lines.append(f'          <li><a class="link" href="{html.escape(item["slug"])}/">'
                             f'{html.escape(item["title"])}</a></li>')
        lines.append("        </ul></section>")
    return "\n".join(lines + ["    <!-- /chapters -->"])


def stamp():
    n = 0
    for folder, _, files in os.walk(DOCS):
        for name in files:
            if not name.endswith(".html"):
                continue
            p = os.path.join(folder, name)
            depth = os.path.relpath(folder, DOCS).replace("\\", "/")
            up = "./" if depth == "." else "../" * len(depth.split("/"))
            if name == "404.html":
                up = "/tiger-shell/"
            with open(p, encoding="utf-8") as f:
                s = f.read()
            t = re.sub(r"<!-- nav:(\w*) -->.*?<!-- /nav -->",
                       lambda m: f"<!-- nav:{m[1]} -->\n  {nav(up, m[1])}\n  <!-- /nav -->", s, flags=re.S)
            t = re.sub(r"<!-- footer -->.*?<!-- /footer -->",
                       lambda m: f"<!-- footer -->\n  {footer(up)}\n  <!-- /footer -->", t, flags=re.S)
            if "<!-- chapters -->" in t:
                t = re.sub(r"<!-- chapters -->.*?<!-- /chapters -->", lambda _: chapters(), t, flags=re.S)
            if t != s:
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(t)
                n += 1
    print(f"{n} pages changed.")


def page(where, title, summary):
    where = where.strip("/")
    p = os.path.join(DOCS, *where.split("/"), "index.html")
    if os.path.exists(p):
        sys.exit(f"{where} already exists.")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(os.path.join(ROOT, "handover", "site-page.html"), encoding="utf-8") as f:
        s = f.read()
    up = "../" * len(where.split("/"))
    s = (s.replace("{{title}}", html.escape(title)).replace("{{summary}}", html.escape(summary))
          .replace("{{up}}", up).replace("{{path}}", where).replace("{{here}}", where.split("/")[0]))
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print("Made", os.path.relpath(p, ROOT))
    stamp()


class SiteHandler(http.server.SimpleHTTPRequestHandler):
    """Serve both local links and the project paths used on the GitHub Pages error page."""
    def translate_path(self, path):
        if path.startswith("/tiger-shell/"):
            path = path[len("/tiger-shell"):]
        return super().translate_path(path)

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        with open(os.path.join(DOCS, "404.html"), "rb") as f:
            body = f.read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


def serve():
    h = functools.partial(SiteHandler, directory=DOCS)
    print("http://localhost:4173  (Ctrl C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", 4173), h).serve_forever()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["stamp"]:
        stamp()
    elif a[:1] == ["serve"]:
        serve()
    elif a[:1] == ["page"] and len(a) == 4:
        page(*a[1:])
    else:
        sys.exit(__doc__)
