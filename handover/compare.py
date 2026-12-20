#!/usr/bin/env python3
"""Hold one of our screenshots against its picture. Needs Pillow (pip install pillow), nothing else.

  python handover/compare.py R4.1 shot.png              find the part in the screenshot and compare it
  python handover/compare.py R4.1 shot.png --at 612,44  the part starts at 612,44 in the screenshot
  python handover/compare.py R4.1 shot.png --theme padma  the screenshot is in another theme: colours are
                                                        looked up there, the picture stays as it is
  python handover/compare.py --numbers R4.1             print the sizes, words and colours of the picture

It prints what does not match, in numbers, then writes two files:

  build/look/R4.1.png            the picture, ours, and the difference, side by side. OPEN THIS AND LOOK
  tests/parity/refine/R4/R4.1.jpg  ours, cut to the same frame. It is committed, so the owner can see it

The numbers find wrong colours and wrong sizes. They do not find wrong words, wrong icons or missing parts:
only looking does. handover/refine/COMPARE.md has the 7 questions to answer while you look.
"""
import datetime as dt
import json
import os
import re
import sys

try:
    from PIL import Image, ImageChops, ImageDraw, ImageStat
except ImportError:
    sys.exit("This needs Pillow: python -m pip install pillow")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATES = ("handover/refine/states.json", "handover/android/states.json")
SAME = 14          # how far a colour may be off, 0 to 255, before it counts as different
NEAR = 3           # a point may be this many pixels off before it counts as different


def path(p):
    return os.path.join(ROOT, *p.split("/"))


def find_state(iid):
    for p in STATES:
        with open(path(p), encoding="utf-8") as f:
            d = json.load(f)
        for s in d["states"]:
            if s["id"].lower() == iid.lower():
                return p, d, s
    sys.exit(f"No state called {iid}. Run: python handover/state.py states")


def numbers(s):
    """The lines of this state in its sheet's text file."""
    out, on = [], False
    with open(path(s["numbers"]), encoding="utf-8") as f:
        for line in f:
            if line.startswith("== "):
                on = line.split()[1] == s["id"]
            if on:
                out.append(line.rstrip("\n"))
    return out


def points(s):
    """Every filled box with a bare spot: (x, y, w, h, name, px, py)."""
    out = []
    for line in numbers(s):
        m = re.match(r"([-\d.]+),([-\d.]+) ([\d.]+)x([\d.]+)(?: r[\d.]+)? (.+?)(?: shadow)? @(\d+),(\d+)$", line)
        if m:
            x, y, w, h = (float(v) for v in m.groups()[:4])
            out.append((x, y, w, h, m.group(5), int(m.group(6)), int(m.group(7))))
    return out


def off(a, b):
    return max(abs(a[i] - b[i]) for i in range(3))


def tokens(theme):
    with open(path("desk/themes/tokens.json"), encoding="utf-8") as f:
        for t in json.load(f)["themes"]:
            if t["id"] == theme:
                return t["colour"]
    sys.exit(f"No theme called {theme}.")


def rgb(text):
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def hexa(colour):
    return "#%02x%02x%02x" % tuple(colour[:3])


def unlike(a, b):
    """Mean difference of two small pictures. One very different area counts no more than a different one."""
    d = ImageChops.difference(a, b).point(lambda v: min(v, 70))
    return ImageStat.Stat(d).mean[0]


def locate(shot, part, picture):
    """Where the part sits in the screenshot: try every place on a quarter size copy, then close in."""
    x, y, w, h = part
    piece = picture.crop((x, y, x + w, y + h)).convert("L")
    grey = shot.convert("L")
    best = (1e9, 0, 0)
    f = 4 if min(w, h) >= 60 else 2
    small = piece.resize((max(w // f, 1), max(h // f, 1)), Image.Resampling.BOX)
    field = grey.resize((max(grey.width // f, 1), max(grey.height // f, 1)), Image.Resampling.BOX)
    if f == 2 and field.width * field.height > 200000:
        step = 2
    else:
        step = 1
    for b in range(0, max(1, field.height - small.height + 1), step):
        for a in range(0, max(1, field.width - small.width + 1), step):
            score = unlike(small, field.crop((a, b, a + small.width, b + small.height)))
            if score < best[0]:
                best = (score, a * f, b * f)
    _, cx, cy = best
    best = (1e9, cx, cy)
    for b in range(cy - f * step - 1, cy + f * step + 2):
        for a in range(cx - f * step - 1, cx + f * step + 2):
            score = unlike(piece, grey.crop((a, b, a + w, b + h)))
            if score < best[0]:
                best = (score, a, b)
    return best[1], best[2], best[0]


def reach(image, x, y, colour, limit=1500):
    """How far the fill under x,y goes left, right, up and down. A step of more than 4 from one pixel to the
    next is an edge, so two dark fills side by side stay apart while a slow shade does not stop it."""
    px = image.load()
    out = []
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        n, a, b, last = 0, x + dx, y + dy, px[x, y]
        while (0 <= a < image.width and 0 <= b < image.height and n < limit
               and off(px[a, b], last) <= 4 and off(px[a, b], colour) <= SAME):
            last = px[a, b]
            n, a, b = n + 1, a + dx, b + dy
        out.append(n)
    return out


def edges(image, part, colour):
    """Width and height of the part's own fill, read along its padding: top row and left column."""
    px, (x, y, w, h) = image.load(), part
    size = []
    for a, b, step in ((x + w // 2, y + 4, (1, 0)), (x + 4, y + h // 2, (0, 1))):
        if not (0 <= a < image.width and 0 <= b < image.height) or off(px[a, b], colour) > SAME:
            return None
        back, on = (reach(image, a, b, px[a, b])[n] for n in ((0, 1) if step[0] else (2, 3)))
        size.append((back, on))
    return size


def settle(shot, place, part, picture, pts, want):
    """The points can agree a few pixels away when our layout differs. Line up the top left corner instead."""
    outer = [(p, c) for p, c in zip(pts, want) if abs(p[2] - part[2]) < 2 and abs(p[3] - part[3]) < 2]
    if not outer:
        return place
    (p, colour), px = outer[0], shot.load()
    x, y = place[0] + p[5] - part[0], place[1] + p[6] - part[1]
    for dx in range(0, 60):
        for nx in (x - dx, x + dx):
            if 0 <= nx < shot.width and 0 <= y < shot.height and off(px[nx, y], colour) <= 9:
                mine, theirs = reach(shot, nx, y, px[nx, y]), reach(picture, p[5], p[6], picture.load()[p[5], p[6]])
                if max(mine) < 8:
                    continue
                left = nx - mine[0] - (p[5] - theirs[0] - part[0])
                # The column beside the cards must run free to the top, or it says nothing about the top edge.
                col = min(left + p[5] - part[0], shot.width - 1)
                if left < -40 or off(px[max(col, 0), y], colour) > SAME:
                    return place
                top = y - reach(shot, max(col, 0), y, px[max(col, 0), y])[2] - (p[6] - theirs[2] - part[1])
                if abs(left - place[0]) > 80 or abs(top - place[1]) > 80:
                    return place
                return left, top
    return place


def sheet(picture, ours, iid):
    diff = ImageChops.difference(picture, ours).point(lambda v: min(255, v * 3))
    w, h = picture.size
    stack = w > 700
    size = (w + 32, (h + 34) * 3 + 8) if stack else ((w + 16) * 3 + 16, h + 50)
    out = Image.new("RGB", size, (221, 225, 229))
    d = ImageDraw.Draw(out)
    for n, (name, im) in enumerate((("PICTURE", picture), ("OURS", ours), ("DIFFERENCE, 3 times brighter", diff))):
        x, y = (16, n * (h + 34) + 26) if stack else (16 + n * (w + 16), 34)
        d.text((x, y - 17), f"{iid}  {name}", fill=(20, 27, 34))
        out.paste(im, (x, y))
        for t in range(0, w, 50):
            d.line((x + t, y - 4, x + t, y - 1), fill=(91, 103, 115))
    target = path(f"build/look/{iid}.png")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    out.save(target)
    return f"build/look/{iid}.png"


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if a[0] == "--numbers" and len(a) == 2:
        print("\n".join(numbers(find_state(a[1])[2])))
        return
    place = theme = None
    if "--at" in a:
        k = a.index("--at")
        place = tuple(int(v) for v in a[k + 1].split(","))
        del a[k:k + 2]
    if "--theme" in a:
        k = a.index("--theme")
        theme = a[k + 1]
        del a[k:k + 2]
    if len(a) != 2:
        sys.exit(__doc__)
    if os.path.realpath(a[1]).startswith(os.path.realpath(path("handover/design"))):
        sys.exit("That is the picture itself. Give it a screenshot of the running desk.")
    file, data, s = find_state(a[0])
    iid, part = s["id"], s["part"]
    picture = Image.open(path(s["picture"])).convert("RGB")
    shot = Image.open(a[1]).convert("RGB")
    pts = points(s)
    px = picture.load()
    names = tokens(theme) if theme else None
    want = [rgb(names[p[4]]) if names and p[4] in names else
            px[min(p[5], picture.width - 1), min(p[6], picture.height - 1)] for p in pts]
    if place is None:
        x, y, score = locate(shot, part, picture)
        place = (x, y)
        if score > 9 and pts:
            # Laid out differently, so the best overlap means little. Line up the top left corners instead.
            place = settle(shot, place, part, picture, pts, want)
        if score > 22:
            print(f"Not sure this is it (the best place, {place[0]},{place[1]}, is still {score:.0f} off). Is it the right "
                  "state, size and theme? If it is, give the place with --at X,Y.")
    # Ours, cut so the part sits exactly where it sits in the picture.
    left, top = place[0] - part[0], place[1] - part[1]
    ours = Image.new("RGB", picture.size, (0, 0, 0))
    ours.paste(shot, (-left, -top))
    mine = ours.load()

    wrong, good = [], 0
    outer = next((c for p, c in zip(pts, want) if abs(p[2] - part[2]) < 2 and abs(p[3] - part[3]) < 2), None)
    if outer and not theme:
        a_, b_ = edges(picture, part, outer), edges(ours, part, outer)
        if a_ and b_:
            for word, full, n, m in (("wide", part[2], a_[0], b_[0]), ("high", part[3], a_[1], b_[1])):
                have = full + sum(m) - sum(n)
                if abs(have - full) > 1:
                    wrong.append(f"size    the whole part: want {full} {word}, have about {have}"
                                 " (the picture decides: a fill you can see through may end early here)")
    for p, colour in zip(pts, want):
        x, y = p[5], p[6]
        found = min((mine[min(max(x + i, 0), ours.width - 1), min(max(y + j, 0), ours.height - 1)]
                     for i in (-NEAR, 0, NEAR) for j in (-NEAR, 0, NEAR)), key=lambda c: off(c, colour))
        label = f"{p[0]:g},{p[1]:g} {p[2]:g}x{p[3]:g} {p[4]}"
        if off(found, colour) > SAME:
            now = mine[min(x, ours.width - 1), min(y, ours.height - 1)]
            wrong.append(f"colour  {label}: want {hexa(colour)}, have {hexa(now)}")
            continue
        good += 1
        if theme or off(mine[x, y], colour) > SAME:
            continue
        a_, b_ = reach(picture, x, y, px[x, y]), reach(ours, x, y, mine[x, y])
        sides = [f"{side} {abs(m - n)} px {'further' if m > n else 'short'}" for side, n, m in
                 zip(("left", "right", "top", "bottom"), a_, b_)
                 if abs(m - n) > 1 and 0 < n < 1400 and abs(m - n) < max(p[2], p[3])]
        if sides:
            wrong.append(f"size    {label}: " + ", ".join(sides))

    keep = f"handover/android/compare/{iid.split('.')[0]}/{iid}.jpg" if "android" in file else \
        f"tests/parity/refine/{iid.split('.')[0]}/{iid}.jpg"
    os.makedirs(os.path.dirname(path(keep)), exist_ok=True)
    # The Arrange pictures are 300 by 176 diagrams of an entire desktop. A crop
    # would archive only the first window's corner. Keep the native resolution
    # for review alongside the frame measurements from tests/states/Arrange.sh.
    arrangement = iid in {f"R18.{i}" for i in range(20, 28)}
    (shot if arrangement else ours).save(path(keep), quality=84)
    s["compared"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    s["points"] = [good, len(pts)]
    s["ours"] = keep
    with open(path(file), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")

    print(f"{iid}  {s['title']}")
    print(f"Found at {place[0]},{place[1]} in the screenshot. {good} of {len(pts)} colour points agree.")
    if wrong:
        print("\nDoes not match (positions are in the picture):")
        for line in wrong[:40]:
            print("  " + line)
        if len(wrong) > 40:
            print(f"  and {len(wrong) - 40} more")
    else:
        print("Every colour and size that can be measured agrees.")
    print(f"\nNow open {sheet(picture, ours, iid)} and look: picture, ours, difference.")
    print("Answer the 7 questions in handover/refine/COMPARE.md. Fix what is ours, take the shot again, compare again.")
    print(f'When only allowed differences are left:  python handover/state.py seen {iid} "what is the same, what '
          'differs and why that is allowed"')


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        main()
    except BrokenPipeError:
        pass
