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
                 briefs="handover/milestones", later="handover/LATER.md"),
    "phone": dict(data="docs/data/android.json", page="handover/android/PROGRESS.md",
                  briefs="handover/android", later="handover/android/LATER.md"),
}
# What each track may commit. Keeps two agents out of each other's way.
PHONE_PATHS = ["android", "handover/android", "docs/data/android.json", "docs/data/android-release.json",
               ".github/workflows/android.yml", ".github/workflows/android-release.yml"]
WORDS = {"todo": "Planned", "doing": "Building now", "done": "Built",
         "tested": "Tested", "blocked": "Paused"}
LOG_LIMIT = 80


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


def change(track, iid, status, text, by, push, do_commit):
    d = load(track)
    m, i = find(d, iid)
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


def show_next(track):
    d = load(track)
    doing = [x for x in items(d) if x[1]["status"] == "doing"]
    todo = [x for x in items(d) if x[1]["status"] == "todo"]
    stuck = [x for x in items(d) if x[1]["status"] == "blocked"]
    if not doing and not todo:
        print("Everything is built." + ("" if not stuck else " Paused items are left:"))
    elif doing:
        print("Unfinished work from the last session. Finish this first.\n")
    if doing or todo:
        m, i = (doing or todo)[0]
        b = brief_of(track, i["id"])
        print(f"{i['id']}  {i['title']}\n{i['summary']}\nMilestone {m['id']}: {m['title']}")
        print(f"Brief: {b[0]}, line {b[1]}" if b else "Brief: MISSING. Run check.")
        if i["note"]:
            print(f"Last note: {i['note']}")
        if i["status"] == "todo":
            opt = " --track phone" if track == "phone" else ""
            print(f"\nBegin with: python handover/state.py start {i['id']}{opt}")
        left = [x for x in m["items"] if not built(x)]
        print(f"\n{len(left)} left in this milestone, {len(doing) + len(todo)} left in all.")
    for m, i in stuck:
        print(f"Paused: {i['id']} {i['title']}. {i['note']}")


def check():
    bad = []
    seen = set()
    for track in TRACKS:
        d = load(track)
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
    push = "--no-push" not in a
    a[:] = [x for x in a if x != "--no-push"]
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
        print("Progress page written.")
    elif cmd in ("start", "todo"):
        if len(a) < 2:
            sys.exit(f"Usage: {cmd} ID")
        change(track, a[1], "doing" if cmd == "start" else "todo", None, by, push, False)
    elif cmd in ("save", "ship", "block", "tested"):
        if len(a) < 3 or not a[2].strip():
            sys.exit(f'Usage: {cmd} ID "one plain sentence"')
        st = {"save": "doing", "ship": "done", "block": "blocked", "tested": "tested"}[cmd]
        change(track, a[1], st, a[2].strip(), by, push, True)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    main()
