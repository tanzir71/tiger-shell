#!/usr/bin/env python3
"""Tiger Shell build state. Standard library only, Python 3.9 or newer, any system.

docs/data/roadmap.json (the desk) and docs/data/android.json (the phone app) are
the only record of what is built. The website reads the same files.

  next                    what to do now, and where its brief is
  start  ID               mark as being built
  save   ID "progress"    note where you stopped, commit and push
  ship   ID "what it does" mark as built, commit and push
  block  ID "why"         mark as paused, commit and push
  todo   ID               put it back in the queue
  tested ID "result"      only in the last milestone, for items already built
  list                    everything, one line each
  check                   look for mistakes in the state and briefs
  sync                    rewrite the progress page from the state

From M10 on, an item is a list of small things, each with its own line in handover/refine/states.json:
pictures (R4.1) and features (F5). This is how the next agent knows exactly what is left.

  states [R4 | M10-03]    what an item or a sheet is made of, and how far each part is
  built  ID ID ...        the code for these is in. Commit and push. Do this every few parts
  seen   ID "result"      held against its picture (handover/compare.py) or, for a feature, proved by running it
  skip   ID "why"         can't or shouldn't be built, with the reason
  reopen ID "why"         it was not right after all
  look                    open every picture beside ours in a browser

  ship refuses while a part is not seen or skipped. No Docker here? Say so:
  ship   ID "what it does" --not-compared "No Docker on this computer"
  and the next agent who has it gets the list.

Options:  --track phone   work on the phone app (the Android agent always uses this)
          --by NAME       who is building, for example codex, claude, gemini
          --no-push       commit only
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACKS = {
    "desk": dict(data="docs/data/roadmap.json", page="ROADMAP.md",
                 briefs="handover/milestones", later="handover/LATER.md",
                 parts="handover/refine/states.json", parts_page="handover/refine/PROGRESS.md"),
    "phone": dict(data="docs/data/android.json", page="handover/android/PROGRESS.md",
                  briefs="handover/android", later="handover/android/LATER.md",
                  parts="handover/android/states.json", parts_page="handover/android/STATES.md"),
}
# What each track may commit. Keeps two agents out of each other's way.
PHONE_PATHS = ["android", "handover/android", "docs/data/android.json", "docs/data/android-release.json",
               ".github/workflows/android.yml", ".github/workflows/android-release.yml"]
WORDS = {"todo": "Planned", "doing": "Building now", "done": "Built",
         "tested": "Tested", "blocked": "Paused"}
LOG_LIMIT = 80
# One picture or one feature of a refinement item.
PART = {"todo": "To do", "built": "Built, not checked", "seen": "Checked", "skip": "Left out"}


def path(p):
    return os.path.join(ROOT, *p.split("/"))


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def load(track):
    with open(path(TRACKS[track]["data"]), encoding="utf-8") as f:
        return json.load(f)


def write(p, text):
    with open(path(p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def store(track, d):
    d["updated"] = now()
    write(TRACKS[track]["data"], json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def items(d):
    return [(m, i) for m in d["milestones"] for i in m["items"]]


def load_parts(track):
    with open(path(TRACKS[track]["parts"]), encoding="utf-8") as f:
        return json.load(f)


def parts(d, item=None):
    """Pictures first, then features, in the order they were drawn."""
    return [p for p in d["states"] + d["checks"] if item is None or p["item"] == item]


def store_parts(track, d):
    write(TRACKS[track]["parts"], json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    parts_page(track, d)


def by_item(rows):
    """Item ids in the order they are built."""
    return sorted({p["item"] for p in rows}, key=lambda k: [int(n) if n.isdigit() else n for n in re.split(r"(\d+)", k)])


def short(rows):
    """R4.1-8, R4.16: the ids of these parts, with runs folded."""
    out = []
    for p in rows:
        head, dot, n = p["id"].rpartition(".")
        n = int(n) if dot else None
        if out and dot and out[-1][0] == head and out[-1][2] == n - 1:
            out[-1][2] = n
        else:
            out.append([head, n, n] if dot else [p["id"], None, None])
    return ", ".join(h if a is None else f"{h}.{a}" + (f"-{b}" if b > a else "") for h, a, b in out) or "-"


def find_part(d, pid):
    for p in parts(d):
        if p["id"].lower() == pid.lower():
            return p
    sys.exit(f"No part called {pid}. Run: states")


def bar(done, total, width=20):
    n = round(width * done / total) if total else 0
    return "#" * n + "." * (width - n)


def parts_page(track, d):
    """What is left, small enough to read. Written for the owner and for the next agent."""
    names = {i["id"]: i["title"] for _, i in items(load(track))}
    everything = parts(d)
    count = {k: sum(p["status"] == k for p in everything) for k in PART}
    out = ["# What is left of the refinement\n\nWritten by `handover/state.py`. Do not edit by hand. Pictures are R, "
           "features are F. To see pictures beside ours: `python handover/state.py look`.\n\n"
           f"**{count['seen'] + count['skip']} of {len(everything)} finished.** "
           + ", ".join(f"{count[k]} {PART[k].lower()}" for k in PART) + ".\n\n"
           "| Item | Checked | Built, not checked | To do |\n|---|---|---|---|\n"]

    for key in by_item(everything):
        rows = [p for p in everything if p["item"] == key]
        ready = [p for p in rows if p["status"] in ("seen", "skip")]
        out.append(f"| {key} {names.get(key, '')} | {len(ready)} of {len(rows)} | "
                   f"{short([p for p in rows if p['status'] == 'built'])} | {short([p for p in rows if p['status'] == 'todo'])} |\n")
    left_out = [p for p in everything if p["status"] == "skip"]
    if left_out:
        out.append("\n## Left out, and why\n\n")
        out += [f"- **{p['id']} {p['title']}**: {p['said']}\n" for p in left_out]
    told = sorted((p for p in everything if p["status"] == "seen"), key=lambda p: p["at"], reverse=True)[:40]
    if told:
        out.append("\n## Checked last\n\n")
        out += [f"- **{p['id']} {p['title']}** ({p['at'][:10]}, {p['by'] or 'unnamed'}): {p['said']}\n" for p in told]
    write(TRACKS[track]["parts_page"], "".join(out))


def mark(track, ids, status, text, by, push, accept=False):
    d = load_parts(track)
    done = []
    for pid in ids:
        p = find_part(d, pid)
        picture = "picture" in p
        if status == "seen":
            if p["status"] == "todo":
                sys.exit(f"{p['id']} is not built yet. First: built {p['id']}")
            if picture and (not p["compared"] or p["compared"] < p["at"] and p["status"] == "built"):
                sys.exit(f"{p['id']} has not been held against its picture since it was built.\n"
                         f"Take the screenshot, then: python handover/compare.py {p['id']} SCREENSHOT\n"
                         "How: handover/refine/COMPARE.md")
            if picture and p["points"] and p["points"][1] >= 4 and p["points"][0] < .7 * p["points"][1] and not accept:
                sys.exit(f"Only {p['points'][0]} of {p['points'][1]} colour points agreed. If that is allowed, say why in the "
                         "sentence and add --accept.")
        p.update(status=status, said=text or ("" if status == "built" else p["said"]), by=by or p["by"], at=now())
        done.append(p["id"])
    store_parts(track, d)
    word = {"built": "built", "seen": "checked", "skip": "left out", "todo": "reopened"}[status]
    item = find_part(d, done[0])["item"]
    if status == "todo":
        road = load(track)
        i = find(road, item)[1]
        if built(i):  # it was shipped, so it goes back in the queue
            i.update(status="todo", finished="", note=f"{', '.join(done)} reopened: {text}")
            store(track, road)
            progress_page(track)
            print(f"{item} is back in the queue.")
    commit(track, f"{item}: {', '.join(done)} {word}" + (f". {text}" if text else ""), push)
    rest = [p for p in parts(d, item) if p["status"] == "todo"]
    print(f"Left to build in {item}: {short(rest) if rest else 'nothing'}")


def show_parts(track, key):
    d = load_parts(track)
    rows = [p for p in parts(d) if key is None or p["item"].lower() == key.lower()
            or p["id"].lower() == key.lower() or p["id"].lower().startswith(key.lower() + ".")]
    if not rows:
        sys.exit(f"Nothing called {key}. Use a sheet (R4), a picture (R4.1), a feature (F5) or an item (M10-03).")
    if key is None:
        for item in by_item(rows):
            mine = [p for p in rows if p["item"] == item]
            n = sum(p["status"] in ("seen", "skip") for p in mine)
            print(f"{item:7} {bar(n, len(mine))} {n} of {len(mine)} checked, "
                  f"{sum(p['status'] == 'built' for p in mine)} built and waiting")
        return
    for p in rows:
        print(f"{p['id']:7} {PART[p['status']]:19} {p['title']}" + (f". {p['said']}" if p["said"] else ""))
        if len(rows) == 1:
            for k in ("note", "want", "have", "where", "prove", "picture", "numbers", "ours"):
                if p.get(k):
                    print(f"        {k}: {p[k]}")


def look():
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 8124), handler) as server:
        print("Open http://127.0.0.1:8124/handover/refine/   Press Ctrl and C to stop.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def ready_to_ship(track, iid, status, excuse):
    """A refinement item is finished when each of its parts is."""
    mine = parts(load_parts(track), iid)
    todo = [p for p in mine if p["status"] == "todo"]
    waiting = [p for p in mine if p["status"] == "built"]
    if todo:
        sys.exit(f"{iid} is not finished. Not built: {short(todo)}.\nBuild them, or: skip ID \"why\". "
                 "Out of room? Use save, not ship.")
    if waiting and not (excuse and status == "done"):
        sys.exit(f"{iid} is built, but not checked: {short(waiting)}.\n"
                 "Compare each one (handover/refine/COMPARE.md), then: seen ID \"result\".\n"
                 "Can't run the desk here? ship ID \"...\" --not-compared \"why not\"")
    if waiting:
        d = load_parts(track)
        for p in waiting:
            find_part(d, p["id"])["said"] = f"Not checked yet. {excuse}"
        store_parts(track, d)


def find(d, iid):
    for m, i in items(d):
        if i["id"].lower() == iid.lower():
            return m, i
    for l in d["later"]:
        if l["id"].lower() == iid.lower():
            sys.exit(f"{l['id']} is a later idea. Do not build it. See the LATER file.")
    sys.exit(f"No item called {iid}. Run: list")


def brief_of(track, iid):
    """Return (file, line) of the heading '### ID' for this item."""
    folder = TRACKS[track]["briefs"]
    for name in sorted(os.listdir(path(folder))):
        if not name.endswith(".md"):
            continue
        with open(path(f"{folder}/{name}"), encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if re.match(rf"###\s+{re.escape(iid)}\b", line):
                    return f"{folder}/{name}", n
    return None


def built(i):
    return i["status"] in ("done", "tested")


def progress_page(track):
    out = []
    head = ("# Roadmap\n\nWritten by `handover/state.py`. Do not edit by hand. "
            "The same data drives the roadmap page on the website.\n\n"
            "Built means the code is in. Tested comes at the end, for everything at once.\n")
    if track == "phone":
        head = ("# Phone app progress\n\nWritten by `handover/state.py --track phone`. "
                "Do not edit by hand.\n")
    out.append(head)
    for t in (("desk", "phone") if track == "desk" else ("phone",)):
        try:
            d = load(t)
        except FileNotFoundError:
            continue
        all_i = [i for _, i in items(d)]
        out.append(f"\n## {d['title']}: {sum(map(built, all_i))} of {len(all_i)} built\n")
        for m in d["milestones"]:
            n = sum(map(built, m["items"]))
            out.append(f"\n### {m['id']} {m['title']} ({n} of {len(m['items'])})\n\n{m['summary']}\n\n"
                       "| Item | State | Note |\n|---|---|---|\n")
            for i in m["items"]:
                note = i["note"].replace("|", "/").replace("\n", " ")
                out.append(f"| {i['id']} {i['title']} | {WORDS[i['status']]} | {note} |\n")
        out.append(f"\n### Later, {d['title'].lower()}\n\n")
        for l in d["later"]:
            out.append(f"- **{l['title']}** ({l['id']}). {l['why']}\n")
    write(TRACKS[track]["page"], "".join(out))


def git(*a, check=True, quiet=False):
    r = subprocess.run(["git", *a], cwd=ROOT, text=True, capture_output=True)
    if not quiet and r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode and check:
        print(r.stderr.strip())
        sys.exit(f"git {' '.join(a)} failed. Nothing is lost. Fix it, then run the same command again.")
    return r


def commit(track, message, push):
    if git("rev-parse", "--is-inside-work-tree", check=False, quiet=True).returncode:
        print("Not a git repository yet, so the state is saved but not committed. See M0-01.")
        return
    if track == "phone":
        git("add", "-A", "--", *[p for p in PHONE_PATHS if os.path.exists(path(p))])
    else:
        git("add", "-A", "--", ".", *[f":(exclude){p}" for p in PHONE_PATHS])
    if git("diff", "--cached", "--quiet", check=False, quiet=True).returncode == 0:
        print("Nothing to commit.")
        return
    git("commit", "-q", "-m", message)
    print("Committed:", message)
    if not push:
        return
    if not git("remote", check=False, quiet=True).stdout.strip():
        print("No remote yet, so nothing was pushed. See M0-01.")
        return
    for _ in range(4):
        if git("push", "-q", "origin", "HEAD:main", check=False, quiet=True).returncode == 0:
            print("Pushed to main.")
            return
        r = git("pull", "--rebase", "--autostash", "-q", "origin", "main", check=False, quiet=True)
        if r.returncode:
            print(r.stderr.strip())
            git("rebase", "--abort", check=False, quiet=True)
            sys.exit("Could not join the other agent's work by itself. Your commit is safe here. "
                     "Run: git pull --rebase origin main, fix the files it names, then git push origin HEAD:main")
    sys.exit("Push did not go through. The commit is safe here. Check the network and login, then: git push origin HEAD:main")


def change(track, iid, status, text, by, push, do_commit, excuse=""):
    d = load(track)
    m, i = find(d, iid)
    if status in ("done", "tested"):
        ready_to_ship(track, i["id"], status, excuse)
    if status == "tested" and not built(i):
        sys.exit(f"{i['id']} is not built yet, so it can't be tested.")
    i["status"] = status
    if status == "doing" and not i["started"]:
        i["started"] = now()
    i["finished"] = (i["finished"] or now()) if status in ("done", "tested") else ""
    if text is not None:
        i["note"] = text
    if by:
        i["by"] = by
    if do_commit:
        d["log"].insert(0, dict(at=now(), id=i["id"], state=status, text=text or i["title"], by=by or i["by"]))
        d["log"] = d["log"][:LOG_LIMIT]
    store(track, d)
    progress_page(track)
    print(f"{i['id']} {i['title']}: {WORDS[status]}")
    if do_commit:
        verb = {"doing": "progress", "done": "built", "tested": "tested", "blocked": "paused"}[status]
        commit(track, f"{i['id']}: {text or i['title']} ({verb})", push)


def unsaved(track):
    r = git("status", "--porcelain", check=False, quiet=True)
    files = [line[3:] for line in r.stdout.splitlines()]
    mine = [f for f in files if any(f.startswith(p) for p in PHONE_PATHS) == (track == "phone")]
    if mine:
        print(f"{len(mine)} changed files were never saved. If you did not change them, the last session stopped halfway: "
              "they belong to the unfinished item. Read them (git diff) before you go on.")
        for f in mine[:8]:
            print("  " + f)
        print("")


def show_next(track):
    unsaved(track)
    d = load(track)
    p = load_parts(track)
    doing = [x for x in items(d) if x[1]["status"] == "doing"]
    todo = [x for x in items(d) if x[1]["status"] == "todo"]
    stuck = [x for x in items(d) if x[1]["status"] == "blocked"]
    if not doing and not todo:
        print("Everything is built." + ("" if not stuck else " Paused items are left:"))
    elif doing:
        print("Unfinished work from the last session. Finish this first.\n")
    waiting = [x for x in items(d) if built(x[1]) and any(q["status"] == "built" for q in parts(p, x[1]["id"]))]
    opt = " --track phone" if track == "phone" else ""
    if doing or todo:
        m, i = (doing or todo)[0]
        b = brief_of(track, i["id"])
        print(f"{i['id']}  {i['title']}\n{i['summary']}\nMilestone {m['id']}: {m['title']}")
        print(f"Brief: {b[0]}, line {b[1]}" if b else "Brief: MISSING. Run check.")
        if i["note"]:
            print(f"Last note: {i['note']}")
        mine = parts(p, i["id"])
        if mine:
            left = [q for q in mine if q["status"] not in ("seen", "skip")]
            print(f"\n{len(mine) - len(left)} of {len(mine)} parts finished. Left:")
            for q in left:
                print(f"  {q['id']:7} {PART[q['status']]:19} {q['title']}")
            pictures = [q for q in mine if "picture" in q]
            if pictures:
                print("Pictures and exact numbers: " + ", ".join(sorted({q["numbers"] for q in pictures})))
        if i["status"] == "todo":
            print(f"\nBegin with: python handover/state.py start {i['id']}{opt}")
        left = [x for x in m["items"] if not built(x)]
        print(f"\n{len(left)} left in this milestone, {len(doing) + len(todo)} left in all.")
    if waiting:
        n = sum(q["status"] == "built" for x in waiting for q in parts(p, x[1]["id"]))
        print(f"\nBuilt without being compared: {n} parts in {', '.join(x[1]['id'] for x in waiting)}."
              + (" Can you run the desk? Then compare these now (handover/refine/COMPARE.md)." if not (doing or todo) else
                 " If you can run Docker, do these before new work."))
    for m, i in stuck:
        print(f"Paused: {i['id']} {i['title']}. {i['note']}")


def check():
    bad = []
    seen = set()
    for track in TRACKS:
        d = load(track)
        state_of = {i["id"]: i["status"] for _, i in items(d)}
        used = set()
        for p in parts(load_parts(track)):
            if p["id"] in used:
                bad.append(f"{p['id']} is used twice")
            used.add(p["id"])
            if p["item"] not in state_of:
                bad.append(f"{p['id']} belongs to {p['item'] or 'no item'}, which does not exist")
            elif state_of[p["item"]] in ("done", "tested") and p["status"] == "todo":
                bad.append(f"{p['item']} is shipped, but {p['id']} is not built")
            if p["status"] not in PART:
                bad.append(f"{p['id']} has an unknown state: {p['status']}")
            if p["status"] in ("seen", "skip") and not p["said"]:
                bad.append(f"{p['id']} is {p['status']} without a sentence")
            for k in ("picture", "numbers", "ours"):
                if p.get(k) and not os.path.exists(path(p[k])):
                    bad.append(f"{p['id']}: {p[k]} is missing")
        for m, i in items(d):
            if i["id"] in seen:
                bad.append(f"{i['id']} is used twice")
            seen.add(i["id"])
            if i["status"] not in WORDS:
                bad.append(f"{i['id']} has an unknown state: {i['status']}")
            if not i["id"].startswith(m["id"] + "-"):
                bad.append(f"{i['id']} is in the wrong milestone")
            if not brief_of(track, i["id"]):
                bad.append(f"{i['id']} has no brief")
        for l in d["later"]:
            with open(path(TRACKS[track]["later"]), encoding="utf-8") as f:
                if l["id"] not in f.read():
                    bad.append(f"{l['id']} is missing from {TRACKS[track]['later']}")
    manual = path("docs/data/manual.json")
    if os.path.exists(manual):
        with open(manual, encoding="utf-8") as f:
            for ch in json.load(f)["chapters"]:
                for p in ch["pages"]:
                    if p.get("item") and p["item"] not in seen:
                        bad.append(f"manual page {p['slug']} points to unknown item {p['item']}")
                    if p["written"] and not os.path.exists(path(f"docs/manual/{p['slug']}/index.html")):
                        bad.append(f"manual page {p['slug']} is marked written but has no file")
    print("\n".join(bad) if bad else "State and briefs agree.")
    sys.exit(1 if bad else 0)


def main():
    a = sys.argv[1:]

    def take(name, default=None):
        if name in a:
            k = a.index(name)
            v = a[k + 1]
            del a[k:k + 2]
            return v
        return default

    track, by = take("--track", "desk"), take("--by", "")
    excuse = take("--not-compared", "")
    push, accept = "--no-push" not in a, "--accept" in a
    a[:] = [x for x in a if x not in ("--no-push", "--accept")]
    if track not in TRACKS:
        sys.exit("Track is desk or phone.")
    cmd = a[0] if a else "next"
    if cmd == "next":
        show_next(track)
    elif cmd == "list":
        for m, i in items(load(track)):
            print(f"{i['id']:7} {WORDS[i['status']]:13} {i['title']}")
    elif cmd == "check":
        check()
    elif cmd == "sync":
        progress_page(track)
        parts_page(track, load_parts(track))
        print("Progress pages written.")
    elif cmd in ("start", "todo"):
        if len(a) < 2:
            sys.exit(f"Usage: {cmd} ID")
        change(track, a[1], "doing" if cmd == "start" else "todo", None, by, push, False)
    elif cmd in ("save", "ship", "block", "tested"):
        if len(a) < 3 or not a[2].strip():
            sys.exit(f'Usage: {cmd} ID "one plain sentence"')
        st = {"save": "doing", "ship": "done", "block": "blocked", "tested": "tested"}[cmd]
        change(track, a[1], st, a[2].strip(), by, push, True, excuse)
    elif cmd == "states":
        show_parts(track, a[1] if len(a) > 1 else None)
    elif cmd == "look":
        look()
    elif cmd == "built":
        if len(a) < 2:
            sys.exit("Usage: built ID ID ...")
        mark(track, a[1:], "built", "", by, push)
    elif cmd in ("seen", "skip", "reopen"):
        if len(a) < 3 or len(a[2].strip()) < 8:
            sys.exit(f'Usage: {cmd} ID "one plain sentence that says what you saw"')
        mark(track, [a[1]], {"seen": "seen", "skip": "skip", "reopen": "todo"}[cmd], a[2].strip(), by, push, accept)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        main()
    except BrokenPipeError:
        os._exit(0)
