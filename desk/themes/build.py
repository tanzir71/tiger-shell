"""Generate the committed desktop theme files from tokens.json. Pillow draws the popup shadow."""
from base64 import b64encode
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def ini(sections):
    return "\n".join(f"[{name}]\n" + "".join(f"{k}={v}\n" for k, v in values.items())
                     for name, values in sections.items())


def rgb(value):
    return tuple(bytes.fromhex(value[1:7]))


def solid(value, background):
    if not re.fullmatch(r"#[\da-fA-F]{6}(?:[\da-fA-F]{2})?", value):
        raise ValueError(f"Invalid colour {value}")
    if len(value) == 7:
        return value
    opacity = int(value[7:], 16) / 255
    return "#" + bytes(round(fg * opacity + bg * (1 - opacity))
                       for fg, bg in zip(rgb(value), rgb(background))).hex()


def luminance(colour):
    def linear(n):
        c = n / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(linear(v) * factor for v, factor in zip(rgb(colour), (.2126, .7152, .0722)))


def check(name, colours):
    backgrounds = ("surface.window", "surface.menu", "surface.sidebar", "surface.raised",
                   "surface.bar", "surface.hover", "surface.terminal", "accent.soft")
    ordinary = ("text.primary", "text.secondary", "text.tertiary", "accent.base",
                "state.ok", "state.warn", "state.stop", "code.command", "code.flag", "code.value")
    pairs = [(fg, bg) for fg in ordinary for bg in backgrounds] + [("accent.on", "accent.base")]
    failures = 0
    lowest = 21
    for fg, bg in pairs:
        dark, light = sorted(luminance(colours[key]) for key in (fg, bg))
        ratio = (light + .05) / (dark + .05)
        lowest = min(lowest, ratio)
        if ratio < 4.5:
            print(f"{name}: {fg} on {bg} is {ratio:.3f}:1")
            failures += 1
    print(f"{name}: {len(pairs)} text pairs, lowest {lowest:.3f}:1, {failures} below 4.5:1")
    return failures


def scheme(name, c, apps=False):
    """Apps get their chrome and side panels in `surface.sidebar`, matching the title bar, with the
    content views in `surface.window`, and a quiet `accent.soft` selection with ordinary text, as in
    the Files picture. Plasma keeps the solid accent its own menus use."""
    window = "surface.sidebar" if apps else "surface.window"
    sections = {
        "ColorEffects:Disabled": {"Enable": "false", "ChangeSelectionColor": "false", "ContrastEffect": 0,
                                  "ColorEffect": 0, "IntensityEffect": 0},
        "ColorEffects:Inactive": {"Enable": "false", "ChangeSelectionColor": "false", "ContrastEffect": 0,
                                  "ColorEffect": 0, "IntensityEffect": 0},
    }
    backgrounds = {
        "Button": ("surface.raised", "surface.hover"),
        "Complementary": ("surface.sidebar", "surface.raised"),
        "Header": ("surface.sidebar", "surface.menu"),
        "Header][Inactive": ("surface.window", "surface.sidebar"),
        "Selection": ("accent.soft", "accent.soft") if apps else ("accent.base", "accent.base"),
        "Tooltip": ("surface.menu", "surface.raised"),
        "View": ("surface.window", "surface.sidebar"),
        "Window": (window, "surface.raised" if apps else "surface.sidebar"),
    }
    foregrounds = {"Normal": "text.primary", "Inactive": "text.tertiary", "Active": "accent.base",
                   "Link": "accent.base", "Visited": "code.flag", "Negative": "state.stop",
                   "Neutral": "state.warn", "Positive": "state.ok"}
    for part, (normal, alt) in backgrounds.items():
        fields = {"BackgroundNormal": c[normal], "BackgroundAlternate": c[alt],
                  "DecorationFocus": c["accent.base"], "DecorationHover": c["accent.base"]}
        for role, token in foregrounds.items():
            fields["Foreground" + role] = c["accent.on" if part == "Selection" and not apps else token]
        sections["Colors:" + part] = fields
    sections["General"] = {"ColorScheme": name, "Name": name, "shadeSortColumn": "false"}
    sections["KDE"] = {"contrast": 4}
    sections["WM"] = {
        "activeBackground": c["surface.sidebar"], "activeForeground": c["text.primary"],
        "activeBlend": c["surface.sidebar"], "inactiveBackground": c["surface.window"],
        "inactiveForeground": c["text.secondary"], "inactiveBlend": c["surface.window"],
    }
    return ini(sections)


@lru_cache(maxsize=4)
def popup_shadow(radius):
    """One blurred tile, sliced for KWindowShadow. Offset the 36 px spread 14 px below the popup."""
    from PIL import Image, ImageDraw, ImageFilter
    spread = 36
    side = 2 * (spread + radius) + 16
    size = side + 2 * spread
    mask = Image.new("L", (size, size))
    ImageDraw.Draw(mask).rounded_rectangle((spread, spread, size - spread - 1, size - spread - 1),
                                           radius, fill=82)
    image = Image.new("RGBA", mask.size, "#03080f")
    image.putalpha(mask.filter(ImageFilter.GaussianBlur(18)))
    edges = (0, size // 2 - 8, size // 2 + 8, size)
    parts = []
    for y, vertical in enumerate(("top", "", "bottom")):
        for x, horizontal in enumerate(("left", "", "right")):
            if not vertical and not horizontal:
                continue
            tile = image.crop((edges[x], edges[y], edges[x + 1], edges[y + 1]))
            stream = BytesIO()
            tile.save(stream, "PNG")
            encoded = b64encode(stream.getvalue()).decode("ascii")
            parts.append(f'  <image id="shadow-{vertical}{horizontal}" x="{edges[x]}" y="{edges[y]}" '
                         f'width="{tile.width}" height="{tile.height}" xlink:href="data:image/png;base64,{encoded}"/>')
    for name, width, height in (("top", 1, 22), ("bottom", 1, 50), ("left", 36, 1), ("right", 36, 1)):
        parts.append(f'  <rect id="shadow-hint-{name}-margin" width="{width}" height="{height}" fill-opacity="0"/>')
    return size, parts


def frame(colour, radius, margins=None, shadow=False):
    """A flat FrameSvg. Plasma stretches the centre and edges, keeping each corner at 1:1.

    Plasma insets content by the corner size unless margin hints say otherwise. `margins` maps a
    prefix to its hint, and each prefix gets its own copy of the frame. The colour may carry
    alpha as #rrggbbaa."""
    r = radius
    m, end = r + 16, 2 * r + 16
    copies = margins or {"": None}
    opacity = f' fill-opacity="{int(colour[7:9], 16) / 255:.3f}"' if len(colour) == 9 else ""
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{end + 16}" height="{end * len(copies)}">']
    if shadow:
        size, tiles = popup_shadow(radius)
        parts[0] = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                    f'width="{size}" height="{size + end}">')
        parts.extend(['  <g transform="translate(0 %d)">' % end, *tiles, '  </g>'])
    for row, (prefix, margin) in enumerate(copies.items()):
        p = prefix + "-" if prefix else ""
        parts.append(f'  <g fill="{colour[:7]}"{opacity} transform="translate(0 {row * end})">')
        if margin is not None:
            for name, w, h in (("left", margin, 1), ("right", margin, 1), ("top", 1, margin), ("bottom", 1, margin)):
                parts.append(f'    <rect id="{p}hint-{name}-margin" x="{end + 4}" y="0" width="{w}" height="{h}"'
                             ' fill-opacity="0"/>')
        for name, x, y, w, h in (("center", r, r, 16, 16), ("left", 0, r, r, 16),
                                  ("top", r, 0, 16, r), ("right", m, r, r, 16), ("bottom", r, m, 16, r)):
            if w and h:
                parts.append(f'    <rect id="{p}{name}" x="{x}" y="{y}" width="{w}" height="{h}"/>')
        if r:
            for name, path in (
                ("topleft", f"M0 {r} A{r} {r} 0 0 1 {r} 0 V{r}Z"),
                ("topright", f"M{m} 0 A{r} {r} 0 0 1 {end} {r} H{m}Z"),
                ("bottomright", f"M{end} {m} A{r} {r} 0 0 1 {m} {end} V{m}Z"),
                ("bottomleft", f"M{r} {end} A{r} {r} 0 0 1 0 {m} H{r}Z"),
            ):
                parts.append(f'    <path id="{p}{name}" d="{path}"/>')
        parts.append("  </g>")
    return "\n".join([*parts, "</svg>"])


def plasma(out, name, colours, kde, radii, bar):
    root = out / "plasma" / name
    metadata = {"KPlugin": {"Id": name, "Name": name, "Version": "1.0", "License": "GPL-3.0-or-later",
                             "Description": "Tiger Shell desktop style"}, "X-Plasma-API": "5.0"}
    write(root / "metadata.json", json.dumps(metadata, indent=2))
    write(root / "colors", kde)
    write(root / "plasmarc", ini({"ContrastEffect": {"enabled": "false"},
                                  "BlurBehindEffect": {"enabled": "false"}}))
    # A full-width bar draws only its bottom edge, so the corners show on the floating dock alone.
    # The floating copy's margins are the dock's gap to the screen edge. The bar and dock show the
    # wallpaper through surface.bar, as in the pictures, and turn solid beside a maximized window.
    # Plasma reads the solid one from solid/; without it Breeze's own was drawn.
    margins = {"": 1, "floating": DOCK["gap"]}
    write(root / "widgets/panel-background.svg", frame(bar, radii["dock"], margins))
    write(root / "solid/widgets/panel-background.svg", frame(colours["surface.bar"], radii["dock"], margins))
    for file, token, radius in (("widgets/background", "surface.raised", radii["tile"]),
                                ("dialogs/background", "surface.menu", radii["panel"]),
                                ("widgets/tooltip", "surface.menu", radii["control"])):
        write(root / f"{file}.svg", frame(colours[token], radius, shadow=file == "dialogs/background"))
    write(root / "widgets/tasks.svg", tasks(colours))
    write(root / "widgets/tabbar.svg",
          clear([f"{side}-active-tab" for side in ("north", "south", "east", "west")] + ["active-tab"]))


def clear(prefixes):
    """Frames that draw nothing. Without our tabbar.svg, Plasma underlines a bar item whose popup is
    open with Breeze's blue line; the pictures show the popup and no mark."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">']
    for prefix in prefixes:
        p = prefix + "-"
        for name in ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright"):
            parts.append(f'  <rect id="{p}{name}" x="0" y="0" width="4" height="4" fill-opacity="0"/>')
    return "\n".join([*parts, "</svg>"])


# Each task is as wide as the dock is high (the task manager fills the panel), and Kirigami rounds
# icon slots down to 48. The 48 picture holds a 44 tile (icons/build.py DOCK_TILE), so 58 high gives
# 44 tiles 14 apart, 7 below the dock's top, 12 in from its ends (Plasma adds 5), and room for the
# dot under the tile: the closest the task manager comes to 1.1's 44 tiles, 10 apart, 8 below the top.
DOCK = {"height": 58, "top": 5, "bottom": 5, "dot": 4, "gap": 10}


def tasks(c):
    """Plasma stretches the edge between two fixed corners. Keep each mark in that edge."""
    height, top, bottom, dot = DOCK["height"], DOCK["top"], DOCK["bottom"], DOCK["dot"]
    middle = height - top - bottom
    # The hover-only frame keeps the launchers unmarked. Other states hold their
    # own dot under the hover fill. Plasma clips progress to the current fraction.
    states = {"": (4, None), "normal": (4, "text.primary"), "focus": (12, "text.primary"),
              "minimized": (4, "text.tertiary"), "attention": (4, "accent.base"),
              "progress": (56, "accent.base"), "multiple": (14, "text.primary"),
              "keyboard": (28, "accent.base"), "failed": (4, "state.stop")}
    width = height
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width + 8}" height="{(len(states)+1) * (height + 4)}">']
    for row, (state, (span, token)) in enumerate(states.items()):
        p, y0 = state + "-" if state else "", row * (height + 4)
        corner = (width - span) // 2
        for name, x, y, w, h in (("topleft", 0, 0, corner, top), ("top", corner, 0, span, top),
                                 ("topright", corner + span, 0, corner, top), ("left", 0, top, corner, middle),
                                 ("center", corner, top, span, middle), ("right", corner + span, top, corner, middle),
                                 ("bottomleft", 0, top + middle, corner, bottom),
                                 ("bottomright", corner + span, top + middle, corner, bottom)):
            parts.append(f'  <rect id="{p}{name}" x="{x}" y="{y0 + y}" width="{w}" height="{h}" fill-opacity="0"/>')
        parts.append(f'  <g id="{p}bottom">')
        parts.append(f'    <rect x="{corner}" y="{y0 + top + middle}" width="{span}" height="{bottom}" fill-opacity="0"/>')
        if token:
            colour = c[token]
            cy = y0 + height - 3
            if state == "multiple":
                for x in (corner + dot // 2, width - corner - dot // 2):
                    parts.append(f'    <circle cx="{x}" cy="{cy}" r="2" fill="{colour}"/>')
            else:
                thickness = 2 if state in ("progress", "keyboard") else dot
                parts.append(f'    <rect x="{corner}" y="{cy - thickness // 2}" width="{span}" '
                             f'height="{thickness}" rx="{thickness // 2}" fill="{colour}"/>')
        parts.append("  </g>")
        for name, w, h in (("left", 1, 1), ("right", 1, 1), ("top", 1, top), ("bottom", 1, bottom)):
            parts.append(f'  <rect id="{p}hint-{name}-margin" x="{width + 4}" y="{y0}" width="{w}" height="{h}"'
                         ' fill-opacity="0"/>')
        parts.append(f'  <rect id="{p}hint-stretch-borders" x="{width + 6}" y="{y0}" width="1" height="1"'
                     ' fill-opacity="0"/>')
    parts.append(f'  <g transform="translate(0 {len(states) * (height + 4)})">')
    hover = frame(c["surface.hover"], 14, {"hover": 1})
    parts.extend(hover.splitlines()[1:-1])
    parts.append("  </g>")
    # Our multiple prefix draws the group count in place of the native chevron.
    parts.append('  <rect id="group-expander-bottom" width="4" height="4" fill-opacity="0"/>')
    return "\n".join([*parts, "</svg>"])


def konsole(out, name, c, mono):
    sections = {"General": {"Description": name, "Blur": "false", "Opacity": "1", "Wallpaper": ""}}
    palette = ["text.tertiary", "state.stop", "code.value", "state.warn",
               "code.command", "code.flag", "state.ok", "text.primary"]
    for suffix in ("", "Intense", "Faint"):
        sections["Background" + suffix] = {"Color": c["surface.terminal"]}
        sections["Foreground" + suffix] = {"Color": c["text.primary"]}
        for i, token in enumerate(palette):
            sections[f"Color{i}{suffix}"] = {"Color": c[token]}
    write(out / f"{name}.colorscheme", ini(sections))
    write(out / f"{name}.profile", ini({
        "General": {"Name": name, "Parent": "FALLBACK/", "Command": "/usr/bin/zsh", "TerminalMargin": 16,
                    "InvertSelectionColors": "false",
                    "LocalTabTitleFormat": "%d", "RemoteTabTitleFormat": "%H"},
        # R18.13–16 use a 20 px baseline step with 16 px glyphs.
        "Appearance": {"ColorScheme": name, "Font": f"{mono},9,-1,5,400,0,0,0,0,0,0,0,0,0,0,1",
                       "LineSpacing": 4, "TabActivityColor": c["accent.base"]},
        "Cursor Options": {"UseCustomCursorColor": "true", "CustomCursorColor": c["accent.base"],
                           "CustomCursorTextColor": c["surface.terminal"]},
        "Scrolling": {"ScrollBarPosition": 1, "HighlightScrolledLines": "false"},
    }))


GTK = {
    "theme_bg_color": "surface.window", "theme_fg_color": "text.primary",
    "theme_base_color": "surface.window", "theme_text_color": "text.primary",
    "theme_selected_bg_color": "accent.base", "theme_selected_fg_color": "accent.on",
    "theme_unfocused_bg_color": "surface.sidebar", "theme_unfocused_fg_color": "text.secondary",
    "insensitive_fg_color": "text.tertiary", "borders": "line.hairline",
    "window_bg_color": "surface.window", "window_fg_color": "text.primary",
    "view_bg_color": "surface.window", "view_fg_color": "text.primary",
    "headerbar_bg_color": "surface.sidebar", "headerbar_fg_color": "text.primary",
    "tiger_entry_bg_color": "surface.raised",
    "popover_bg_color": "surface.menu", "popover_fg_color": "text.primary",
    "card_bg_color": "surface.raised", "card_fg_color": "text.primary",
    "accent_color": "accent.base", "accent_bg_color": "accent.base", "accent_fg_color": "accent.on",
    "success_color": "state.ok", "warning_color": "state.warn", "error_color": "state.stop",
    "destructive_color": "state.stop",
}

# Slate packages/tokens/src/themes.ts, at the revision pinned in M6.
SLATE = {
    "bg-app": "surface.window", "bg-panel": "surface.sidebar", "bg-canvas": "surface.window",
    "bg-raised": "surface.raised", "bg-hover": "surface.hover", "bg-selected": "accent.soft",
    "bg-subtle": "surface.sidebar", "bg-inverse": "text.primary", "border-subtle": "line.hairline",
    "border-default": "line.hairline", "border-strong": "line.strong", "border-focus": "accent.base",
    "text-primary": "text.primary", "text-secondary": "text.secondary", "text-tertiary": "text.tertiary",
    "text-accent": "accent.base", "text-on-accent": "accent.on", "text-inverse": "surface.window",
    "md-marker": "text.tertiary", "md-code-bg": "surface.terminal", "md-highlight": "accent.soft",
    "md-link": "accent.base", "accent-default": "accent.base", "accent-hover": "accent.base",
    "accent-soft": "accent.soft", "status-success": "state.ok", "status-warning": "state.warn",
    "status-danger": "state.stop", "space-work": "accent.base", "space-blog": "state.ok",
    "space-research": "code.flag", "space-novel": "state.warn", "icon-default": "text.secondary",
    "icon-muted": "text.tertiary", "icon-accent": "accent.base",
}


EDGE = 4  # Window frame sides and bottom, in px. KWin's BorderSize=Normal keeps 4 to 6.


def decoration_svg(colours, shape):
    """FrameSvg edges include the shadow padding. Only the top corners hold title pixels."""
    shadow = shape["shadow"]
    r = shape["radius"]["window"]
    title = colours["surface.sidebar"]
    side, top, bottom = shadow["left"], shadow["top"], shadow["bottom"]
    width, height = side + r, top + shape["title_bar"]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*width+16}" height="{height+16+r+bottom}">',
             '  <defs>']
    for edge, coords in (("left", 'x1="1" x2="0" y1="0" y2="0"'),
                         ("top", 'x1="0" x2="0" y1="1" y2="0"'),
                         ("bottom", 'x1="0" x2="0" y1="0" y2="1"'),
                         ("corner", 'cx="1" cy="0" r="1"')):
        tag = "radialGradient" if edge == "corner" else "linearGradient"
        parts.append(f'    <{tag} id="fade-{edge}" {coords}>')
        for offset, alpha in [(0, .34), (.3, .17), (.7, .035), (1, 0)]:
            parts.append(f'      <stop offset="{offset}" stop-color="{shadow["colour"]}" stop-opacity="{alpha}"/>')
        parts.append(f'    </{tag}>')
    parts.append('  </defs>')

    def rect(w, h, fill, x=0, y=0):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'

    def element(name, x, y, body, mirror=False):
        transform = f"translate({x} {y})" + (" scale(-1 1)" if mirror else "")
        parts.append(f'  <g id="decoration-{name}" transform="{transform}">{body}</g>')

    # The title and every visible strip of the 4 px frame use one colour.
    # Files and Terminal paint different client backgrounds inside this edge.
    element("center", width, height, rect(16, 16, title))
    element("top", width, 0, rect(16, top, "url(#fade-top)") + rect(16, height - top, title, 0, top))
    element("bottom", width, height + 16, rect(16, r, title) + rect(16, bottom, "url(#fade-bottom)", 0, r))
    # FrameSvg draws each corner as wide as its side edge, so the sides reach r into the window,
    # under the app, and the rounded title corner keeps its size.
    for edge, x, mirror in (("left", 0, False), ("right", 2 * width + 16, True)):
        element(edge, x, height, rect(side, 16, "url(#fade-left)") + rect(r, 16, title, side),
                mirror)
        corner = (rect(side, height - top, "url(#fade-left)", 0, top)
                  + rect(r, top, "url(#fade-top)", side)
                  + f'<path fill="{title}" d="M{side} {height}V{top+r}A{r} {r} 0 0 1 {width} {top}V{height}Z"/>')
        element("top" + edge, x, 0, corner, mirror)
        # The bottom corner is round at r. With EDGE >= r(1 - 1/sqrt 2) the curve passes outside the
        # app's own square corner, so the window reads round without KWin clipping it.
        element("bottom" + edge, x, height + 16,
                rect(side, r, "url(#fade-left)")
                + f'<path fill="{title}" d="M{side} 0H{width}V{r}A{r} {r} 0 0 1 {side} 0Z"/>'
                + rect(side, bottom, "url(#fade-corner)", 0, r) + rect(r, bottom, "url(#fade-bottom)", side, r),
                mirror)
    parts.append(f'  <rect id="decoration-maximized-center" width="16" height="16" fill="{title}"/>')
    return "\n".join([*parts, "</svg>"])


# Thin glyphs on a 28 by 24 button, measured from 1.1-desk.jpg: a 10 line, a 10 square, an 8 cross.
BUTTONS = {
    "minimize": "M9 12h10",
    "maximize": "M9.5 7.5h9v9h-9z",
    "restore": "M9.5 9.5h7v7h-7z M11.5 7.5h7v7h-2",
    "close": "M10 8l8 8M18 8l-8 8",
}


def button_svg(button, c, radius):
    layers = ['<svg xmlns="http://www.w3.org/2000/svg" width="112" height="24">']
    for index, (state, background, ink) in enumerate((
            ("active", "none", "text.secondary"), ("hover", "surface.hover", "text.primary"),
            ("pressed", "accent.soft", "accent.base"), ("inactive", "none", "text.tertiary"))):
        fill = c.get(background, "none")
        if button == "close" and state in ("hover", "pressed"):
            fill, ink = c["state.stop"], "surface.window"
            if state == "pressed":
                fill = solid(c["text.primary"] + "38", fill)
        layers.append(f'  <g id="{state}-center" transform="translate({index*28} 0)">'
                      f'<rect width="28" height="24" rx="{radius}" fill="{fill}"/>'
                      f'<path d="{BUTTONS[button]}" fill="none" stroke="{c[ink]}" '
                      f'stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return "\n".join([*layers, "</svg>"])


def aurorae(root, name, colours, shape):
    shadow = shape["shadow"]
    write(root / "metadata.desktop", ini({"Desktop Entry": {
        "Name": name, "Type": "Service", "X-KDE-PluginInfo-Name": name,
        "X-KDE-PluginInfo-License": "GPL-3.0-or-later", "X-KDE-PluginInfo-Version": "1.0",
    }}))
    write(root / (name + "rc"), ini({
        "General": {"TitleAlignment": "Left", "TitleVerticalAlignment": "Center",
                    "ActiveTextColor": colours["text.primary"], "InactiveTextColor": colours["text.tertiary"],
                    "Animation": 0, "UseTextShadow": "false", "HaloActive": "false", "HaloInactive": "false",
                    "Shadow": "true", "DecorationPosition": 0},
        "Layout": {"BorderLeft": EDGE, "BorderRight": EDGE, "BorderBottom": EDGE, "BorderTop": 0,
                   "TitleEdgeTop": 0, "TitleEdgeBottom": 0, "TitleEdgeLeft": 0, "TitleEdgeRight": 8,
                   "TitleEdgeRightMaximized": 8, "TitleBorderLeft": 14, "TitleBorderRight": 10,
                   "TitleHeight": shape["title_bar"], "ButtonWidth": 28, "ButtonHeight": 24,
                   "ButtonSpacing": 0, "ButtonMarginTop": 6, "ButtonMarginTopMaximized": 6,
                   **{"Padding" + s.title(): shadow[s] for s in ("left", "right", "top", "bottom")}},
    }))
    write(root / "decoration.svg", decoration_svg(colours, shape))
    for button in BUTTONS:
        write(root / f"{button}.svg", button_svg(button, colours, shape["radius"]["control"]))


class Sheet:
    """Kvantum's SVG: named pieces side by side. A clear rectangle in each gives its exact bounds."""
    WIDTH = 1600

    def __init__(self, defs=""):
        self.defs, self.parts, self.x, self.y, self.row = defs, [], 0, 0, 0

    def piece(self, name, w, h, body=""):
        if self.x + w > self.WIDTH:
            self.x, self.y, self.row = 0, self.y + self.row + 4, 0
        self.parts.append(f'<g id="{name}" transform="translate({self.x} {self.y})">'
                          f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{body}</g>')
        self.x, self.row = self.x + w + 4, max(self.row, h)

    def svg(self):
        return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.WIDTH}" height="{self.y + self.row}">',
                          f"<defs>{self.defs}</defs>", *self.parts, "</svg>"])


def paint(colour, opacity=1):
    return f'fill="{colour}"' + (f' fill-opacity="{opacity:g}"' if opacity < 1 else "")


def sides(value):
    return value if isinstance(value, tuple) else (value,) * 4


EDGE_KV = 16  # The stretched middle of every Kvantum piece


def box(sheet, name, colour=None, frame=6, radius=6, inset=0, opacity=1, interior=True):
    """A rounded rectangle in Kvantum's nine pieces: name, name-top, ..., name-bottomright. The frame
    holds the corners, so radius + inset fits in it. No colour gives clear pieces that draw nothing."""
    (L, T, R, B), (mL, mT, mR, mB), r, e = sides(frame), sides(inset), radius, EDGE_KV
    if r > min(L - mL, T - mT, R - mR, B - mB):
        raise ValueError(f"{name}: corner {r} does not fit its frame")
    fill = paint(colour, opacity) if colour else ""

    def rect(x, y, w, h):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {fill}/>' if fill and w > 0 and h > 0 else ""

    def corner(d, x, y, w, h):
        return (f'<path d="{d}" {fill}/>' if r else rect(x, y, w, h)) if fill else ""

    if interior:
        sheet.piece(name, e, e, rect(0, 0, e, e))
    x2, y2 = R - mR, B - mB
    sheet.piece(name + "-top", e, T, rect(0, mT, e, T - mT))
    sheet.piece(name + "-bottom", e, B, rect(0, 0, e, y2))
    sheet.piece(name + "-left", L, e, rect(mL, 0, L - mL, e))
    sheet.piece(name + "-right", R, e, rect(0, 0, x2, e))
    sheet.piece(name + "-topleft", L, T, corner(f"M{mL} {mT + r}A{r} {r} 0 0 1 {mL + r} {mT}H{L}V{T}H{mL}Z",
                                                mL, mT, L - mL, T - mT))
    sheet.piece(name + "-topright", R, T, corner(f"M0 {mT}H{x2 - r}A{r} {r} 0 0 1 {x2} {mT + r}V{T}H0Z",
                                                 0, mT, x2, T - mT))
    sheet.piece(name + "-bottomright", R, B, corner(f"M0 0H{x2}V{y2 - r}A{r} {r} 0 0 1 {x2 - r} {y2}H0Z",
                                                    0, 0, x2, y2))
    sheet.piece(name + "-bottomleft", L, B, corner(f"M{mL} 0H{L}V{y2}H{mL + r}A{r} {r} 0 0 1 {mL} {y2 - r}Z",
                                                   mL, 0, L - mL, y2))


def foot(sheet, name, colour, frame=6):
    """The one focus mark (03-DESIGN): a 2 px line inside the foot, clear of the corners."""
    L, T, R, B = sides(frame)
    e = EDGE_KV
    for side, w, h in (("top", e, T), ("left", L, e), ("right", R, e), ("topleft", L, T), ("topright", R, T),
                       ("bottomright", R, B), ("bottomleft", L, B)):
        sheet.piece(f"{name}-{side}", w, h)
    sheet.piece(name + "-bottom", e, B, f'<rect y="{B - 2}" width="{e}" height="2" {paint(colour)}/>')


SHADE = ((0, .2), (.45, .07), (1, 0))


def shadowed(sheet, name, colour, radius, depth, shadow):
    """A popup and its shadow, as Kvantum draws it with compositing: each frame piece is the shadow
    outside and the popup's own round edge inside. The hints tell Kvantum how deep the shadow is."""
    t, e, r, fill = radius + depth, EDGE_KV, radius, paint(colour)
    stops = "".join(f'<stop offset="{o}" stop-color="{shadow}" stop-opacity="{a}"/>' for o, a in SHADE)
    for side, x1, y1, x2, y2 in (("top", 0, 1, 0, 0), ("bottom", 0, 0, 0, 1), ("left", 1, 0, 0, 0),
                                 ("right", 0, 0, 1, 0)):
        sheet.defs += f'<linearGradient id="{name}-fade-{side}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>'
    corners = {"topleft": (t, t), "topright": (0, t), "bottomright": (0, 0), "bottomleft": (t, 0)}
    for corner, (cx, cy) in corners.items():
        # The shadow starts at the popup's edge, r out from the corner's centre.
        sheet.defs += (f'<radialGradient id="{name}-fade-{corner}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" '
                       f'r="{t}" fx="{cx}" fy="{cy}">'
                       + "".join(f'<stop offset="{r / t + (1 - r / t) * o:.3f}" stop-color="{shadow}" '
                                 f'stop-opacity="{a}"/>' for o, a in SHADE) + "</radialGradient>")
    pieces = {
        "top": (e, t, f'<rect width="{e}" height="{depth}" fill="url(#{name}-fade-top)"/>'
                      f'<rect y="{depth}" width="{e}" height="{r}" {fill}/>'),
        "bottom": (e, t, f'<rect width="{e}" height="{r}" {fill}/>'
                         f'<rect y="{r}" width="{e}" height="{depth}" fill="url(#{name}-fade-bottom)"/>'),
        "left": (t, e, f'<rect width="{depth}" height="{e}" fill="url(#{name}-fade-left)"/>'
                       f'<rect x="{depth}" width="{r}" height="{e}" {fill}/>'),
        "right": (t, e, f'<rect width="{r}" height="{e}" {fill}/>'
                        f'<rect x="{r}" width="{depth}" height="{e}" fill="url(#{name}-fade-right)"/>'),
        "topleft": (t, t, f'<path d="M{t} {t}H0V0H{t}Z" fill="url(#{name}-fade-topleft)"/>'
                          f'<path d="M{depth} {t}A{r} {r} 0 0 1 {t} {depth}V{t}Z" {fill}/>'),
        "topright": (t, t, f'<path d="M0 0H{t}V{t}H0Z" fill="url(#{name}-fade-topright)"/>'
                           f'<path d="M0 {depth}A{r} {r} 0 0 1 {r} {t}H0Z" {fill}/>'),
        "bottomright": (t, t, f'<path d="M0 0H{t}V{t}H0Z" fill="url(#{name}-fade-bottomright)"/>'
                              f'<path d="M0 0H{r}A{r} {r} 0 0 1 0 {r}Z" {fill}/>'),
        "bottomleft": (t, t, f'<path d="M0 0H{t}V{t}H0Z" fill="url(#{name}-fade-bottomleft)"/>'
                             f'<path d="M{t} {r}A{r} {r} 0 0 1 {depth} 0H{t}Z" {fill}/>'),
    }
    for side, (w, h, body) in pieces.items():
        sheet.piece(f"{name}-shadow-{side}", w, h, body)
    for side, w, h in (("top", e, depth), ("bottom", e, depth), ("left", depth, e), ("right", depth, e)):
        sheet.piece(f"{name}-shadow-hint-{side}", w, h)


def kvantum(out, name, c, radii, shadow, depth=8):
    """Kvantum: one SVG and one settings file draw the buttons, lists, fields and menus of every Qt
    program (Kate, Files, Terminal, Wireshark, KDE's own questions), instead of Breeze's outlines."""
    s = Sheet()
    r, menu, e = radii["control"], radii["menu"], EDGE_KV
    soft = solid(c["text.primary"] + "0f", c["surface.sidebar"])

    for element, states in {
        "button": {"normal": "surface.raised", "focused": "surface.hover", "pressed": "accent.soft",
                   "toggled": "accent.soft", "default": "accent.soft"},
        "tbutton": {"normal": None, "focused": soft, "pressed": "surface.hover", "toggled": "surface.hover"},
        "lineedit": {"normal": "surface.raised", "focused": "surface.raised"},
        "tab": {"normal": None, "focused": soft, "pressed": "surface.hover", "toggled": "surface.hover"},
        "itemview": {"normal": None, "focused": "surface.hover", "pressed": "accent.soft", "toggled": "accent.soft"},
        "header": {"normal": None, "focused": "surface.hover", "pressed": "accent.soft", "toggled": None},
        "menubaritem": {"normal": None, "focused": "surface.hover", "pressed": "surface.hover",
                        "toggled": "surface.hover"},
    }.items():
        for state, token in states.items():
            colour = c.get(token, token)
            box(s, f"{element}-{state}", colour, r, r)
            if element in ("button", "lineedit", "tbutton"):
                box(s, f"{element}-{state}-disabled", colour, r, r, opacity=.55)
    for element in ("button", "tbutton"):
        foot(s, f"{element}-focus", c["text.primary"])
    # Rows 26 tall, 5 in from the menu's edge (R2.2): the clear part of each side piece is that 5.
    for state in ("pressed", "toggled", "focused"):
        box(s, f"menuitem-{state}", c["accent.base"], (r + 5, r, r + 5, r), r, inset=(5, 0, 5, 0))
    box(s, "menuitem-normal", None, (r + 5, r, r + 5, r), 0)
    s.piece("menuitem-separator", e, 11, f'<rect y="5" width="{e}" height="1" {paint(c["line.hairline"])}/>')
    for state in ("normal", "focused"):
        s.piece(f"menuitem-tearoff-{state}", e, 6)
    # Without compositing a popup can't have clear corners, so its own frame is square.
    box(s, "menu-normal", c["surface.menu"], menu, 0)
    shadowed(s, "menu", c["surface.menu"], menu, depth, shadow)
    box(s, "tooltip-normal", c["surface.menu"], r, 0)
    shadowed(s, "tooltip", c["surface.menu"], r, 4, shadow)
    for element in ("common-normal", "group-normal", "tabframe-normal", "toolbar-normal", "spin-normal",
                    "spin-pressed", "spin-focused", "scrollbargroove-normal", "splitter-normal", "dock-normal",
                    "focus"):
        box(s, element, None, 2, 0)
    box(s, "dialog-normal", c["surface.window"], 2, 0)
    box(s, "titlebar-normal", c["surface.sidebar"], 2, 0)
    box(s, "titlebar-focused", c["surface.sidebar"], 2, 0)
    # A 6 wide bar with round ends in a 10 wide scroll bar (R18.13), and a thin groove for progress.
    for state, token in (("normal", "line.strong"), ("focused", "text.tertiary"), ("pressed", "text.tertiary")):
        box(s, f"scrollbarslider-{state}", c[token], (5, 3, 5, 3), 3, inset=(2, 0, 2, 0))
    box(s, "progress-normal", c["surface.raised"], 3, 3)
    box(s, "progress-pattern-normal", c["accent.base"], 3, 3)
    box(s, "progress-pattern-disabled", c["text.tertiary"], 3, 3)
    box(s, "slider-normal", c["surface.raised"], 2, 2)
    box(s, "slider-toggled", c["accent.base"], 2, 2)
    for element in ("slider-topglow-normal", "slider-bottomglow-normal", "slider-tick-normal", "sizegrip-normal",
                    "toolbar-handle", "toolbar-separator", "header-separator", "tab-tear", "dial-notches"):
        s.piece(element, e, e)
    for state, token in (("normal", "accent.base"), ("focused", "accent.base"), ("pressed", "accent.base"),
                         ("disabled", "text.tertiary")):
        s.piece(f"slidercursor-{state}", 16, 16, f'<circle cx="8" cy="8" r="8" {paint(c[token])}/>')
    s.piece("dial", 32, 32, f'<circle cx="16" cy="16" r="16" {paint(c["surface.raised"])}/>')
    s.piece("dial-handle", 8, 8, f'<circle cx="4" cy="4" r="3" {paint(c["accent.base"])}/>')
    for element in ("grip", "splitter-grip"):
        for state in ("normal", "focused", "pressed"):
            s.piece(f"{element}-{state}", e, e)

    def stroke(colour, d, width=1.5):
        return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" '
                'stroke-linecap="round" stroke-linejoin="round"/>')

    arrows = {"down": "M4 6.5l4 4 4-4", "up": "M4 9.5l4-4 4 4", "left": "M9.5 4l-4 4 4 4",
              "right": "M6.5 4l4 4-4 4", "plus": "M8 4v8M4 8h8", "minus": "M4 8h8"}
    for state, token in (("normal", "text.secondary"), ("focused", "text.primary"), ("pressed", "text.primary"),
                         ("toggled", "text.primary"), ("disabled", "text.tertiary")):
        for way, d in arrows.items():
            s.piece(f"arrow-{way}-{state}", 16, 16, stroke(c[token], d))
    for state, token in (("normal", "text.tertiary"), ("focused", "accent.on"), ("pressed", "accent.on"),
                         ("toggled", "accent.on"), ("disabled", "text.tertiary")):
        s.piece(f"menuitem-right-{state}", 16, 16, stroke(c[token], arrows["right"]))
        s.piece(f"menuitem-left-{state}", 16, 16, stroke(c[token], arrows["left"]))
    for state, token in (("normal", "text.tertiary"), ("focused", "text.primary"), ("pressed", "text.primary"),
                         ("disabled", "text.tertiary")):
        s.piece(f"tab-close-{state}", 16, 16, stroke(c[token], "M4.5 4.5l7 7M11.5 4.5l-7 7", 1.3))
    for state, token in (("normal", "text.tertiary"), ("focused", "text.primary"), ("pressed", "text.primary"),
                         ("disabled", "text.tertiary")):
        for button, d in (("close", "M4.5 4.5l7 7M11.5 4.5l-7 7"), ("maximize", "M4.5 4.5h7v7h-7z"),
                          ("minimize", "M4 8h8"), ("restore", "M4.5 6.5h5v5h-5zM6.5 4.5h5v5"),
                          ("shade", "M4 6h8"), ("menu", "M4 6h8M4 10h8")):
            s.piece(f"mdi-{button}-{state}", 16, 16, stroke(c[token], d, 1.2))

    # Tick boxes and choices as kit/Tick.qml: 16, corner 4, accent when ticked (R19.1).
    unticked = {"normal": c["line.strong"], "focused": solid(c["text.primary"] + "26", c["line.strong"]),
                "pressed": c["accent.soft"], "disabled": c["line.strong"]}
    check = stroke(c["accent.on"], "M4.5 8.3l2.4 2.4 4.6-5.2", 1.8)
    bar = f'<rect x="4" y="7" width="8" height="2" rx="1" {paint(c["accent.on"])}/>'
    for state, colour in unticked.items():
        faint = .45 if state == "disabled" else 1
        ticked = solid(c["text.primary"] + "1a", c["accent.base"]) if state == "focused" else c["accent.base"]
        square = f'<rect width="16" height="16" rx="4" {paint(colour, faint)}/>'
        filled = f'<rect width="16" height="16" rx="4" {paint(ticked, faint)}/>'
        s.piece(f"checkbox-{state}", 16, 16, square)
        s.piece(f"checkbox-checked-{state}", 16, 16, filled + check)
        s.piece(f"checkbox-tristate-{state}", 16, 16, filled + bar)
        s.piece(f"radio-{state}", 16, 16, f'<circle cx="8" cy="8" r="8" {paint(colour, faint)}/>')
        s.piece(f"radio-checked-{state}", 16, 16, f'<circle cx="8" cy="8" r="8" {paint(ticked, faint)}/>'
                f'<circle cx="8" cy="8" r="3" {paint(c["accent.on"])}/>')
        # In a menu a ticked row shows only the tick, in accent (R2.2).
        s.piece(f"menu-checkbox-{state}", 16, 16)
        s.piece(f"menu-checkbox-checked-{state}", 16, 16, stroke(c["accent.base"], "M3.5 8.3l3 3 6-6.6", 1.6))
        s.piece(f"menu-checkbox-tristate-{state}", 16, 16, f'<rect x="4" y="7" width="8" height="2" rx="1" '
                f'{paint(c["accent.base"])}/>')
        s.piece(f"menu-radio-{state}", 16, 16)
        s.piece(f"menu-radio-checked-{state}", 16, 16, f'<circle cx="8" cy="8" r="3" {paint(c["accent.base"])}/>')
    s.piece("button-default-indicator", 4, 4)
    # Kvantum calls every window without a menu bar or toolbar at its top left a dialog, and its body is
    # surface.window (R26.7, R26.12, Kate in R18.17). Files and Terminal keep surface.sidebar around their
    # views (R18.10, R18.13) through the second theme, which Kvantum gives only to them.
    for theme, dialogs in ((name, True), (name + SIDE, False)):
        write(out / "kvantum" / theme / f"{theme}.svg", s.svg())
        write(out / "kvantum" / theme / f"{theme}.kvconfig", kvantum_config(theme, c, radii, depth, dialogs))


SIDE = "Side"
SIDE_APPS = "dolphin,konsole"


def kvantum_config(name, c, radii, depth, dialogs=True):
    r = radii["control"]
    label = {"text.normal.color": c["text.primary"], "text.focus.color": c["text.primary"],
             "text.press.color": c["text.primary"], "text.toggle.color": c["text.primary"], "text.shadow": "false",
             "text.margin": "true", "text.margin.top": 0, "text.margin.bottom": 0, "text.margin.left": 6,
             "text.margin.right": 6, "text.iconspacing": 6, "text.bold": "false"}
    frame = {f"frame.{side}": r for side in ("top", "bottom", "left", "right")}
    sections = {
        "%General": {
            "author": "Tiger Shell", "comment": "Generated from tokens.json by desk/themes/build.py",
            "respect_DE": "true", "x11drag": "menubar_and_primary_toolbar", "alt_mnemonic": "true",
            "composite": "true", "translucent_windows": "false", "blurring": "false", "popup_blurring": "false",
            "animate_states": "false", "no_inactiveness": "true", "menu_shadow_depth": depth,
            "tooltip_shadow_depth": 4, "spread_menuitems": "true", "menu_separator_height": 9,
            "submenu_overlap": 4, "scroll_width": 10, "scroll_min_extent": 36, "scroll_arrows": "false",
            "transient_scrollbar": "true", "transient_groove": "false", "slider_width": 4,
            "slider_handle_width": 16, "slider_handle_length": 16, "check_size": 16, "progressbar_thickness": 6,
            "spread_progressbar": "true", "splitter_width": 6, "combo_as_lineedit": "true", "combo_menu": "true",
            "hide_combo_checkboxes": "true", "combo_focus_rect": "false", "inline_spin_indicators": "true",
            "spin_button_width": 22, "left_tabs": "true", "attach_active_tab": "false",
            "joined_inactive_tabs": "false", "group_toolbar_buttons": "false", "small_icon_size": 16,
            "button_icon_size": 16, "toolbar_icon_size": 16, "layout_spacing": 6, "layout_margin": 12,
            # Gnome's order puts the main button last, at the right, as our own questions do (R26.7).
            "dialog_button_layout": 2, "fill_rubberband": "true", "tree_branch_line": "false",
            "opaque": "kaffeine,kmplayer,subtitlecomposer,kdenlive,vlc,smplayer,smplayer2,avidemux,"
                      "avidemux2_qt4,avidemux3_qt4,avidemux3_qt5,kamoso,QtCreator,VirtualBox,VirtualBoxVM,"
                      "trojita,dragon,digikam,lyx",
        },
        "GeneralColors": {
            # Apps keep their chrome in surface.sidebar and their content in surface.window, with a quiet
            # accent.soft selection, as scheme(apps=True) gives the KDE parts that read kdeglobals.
            "window.color": c["surface.sidebar"], "base.color": c["surface.window"],
            "alt.base.color": c["surface.sidebar"], "button.color": c["surface.raised"],
            "light.color": c["surface.hover"], "mid.light.color": c["surface.raised"],
            "dark.color": c["line.strong"], "mid.color": c["line.hairline"],
            "highlight.color": c["accent.soft"], "inactive.highlight.color": c["accent.soft"],
            "tooltip.base.color": c["surface.menu"], "text.color": c["text.primary"],
            "window.text.color": c["text.primary"], "button.text.color": c["text.primary"],
            "disabled.text.color": c["text.tertiary"], "tooltip.text.color": c["text.primary"],
            "highlight.text.color": c["text.primary"], "link.color": c["accent.base"],
            "link.visited.color": c["code.flag"], "progress.indicator.text.color": c["text.primary"],
        },
        "Hacks": {
            "respect_darkness": "false", "transparent_ktitle_label": "true", "transparent_menutitle": "true",
            # Dock actions use their desktop-file icons. Keep the compact app menus in Terminal and Files.
            "iconless_pushbutton": "true", "iconless_menu": "false" if dialogs else "true",
            "normal_default_pushbutton": "true",
            "no_selection_tint": "true", "tint_on_mouseover": 0, "disabled_icon_opacity": 45,
            "transparent_dolphin_view": "false", "kinetic_scrolling": "false",
        },
        "PanelButtonCommand": {"frame": "true", "frame.element": "button", **frame, "interior": "true",
                               "interior.element": "button", "indicator.size": 16, "indicator.element": "arrow",
                               "focusFrame": "true", "min_height": 28, **label},
        "PanelButtonTool": {"inherits": "PanelButtonCommand", "frame.element": "tbutton",
                            "interior.element": "tbutton"},
        "ToolbarButton": {"inherits": "PanelButtonTool", "frame.element": "tbutton", "interior.element": "tbutton"},
        "Dock": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false"},
        "DockTitle": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                      "text.normal.color": c["text.secondary"], "text.focus.color": c["text.secondary"]},
        "IndicatorSpinBox": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                             "frame.element": "spin", "interior.element": "spin", "indicator.element": "arrow",
                             "indicator.size": 16},
        "RadioButton": {"inherits": "PanelButtonCommand", "frame": "false", "interior.element": "radio",
                        "text.margin.left": 8, "text.margin.right": 2, "min_height": 20},
        "CheckBox": {"inherits": "PanelButtonCommand", "frame": "false", "interior.element": "checkbox",
                     "text.margin.left": 8, "text.margin.right": 2, "min_height": 20},
        "Focus": {"inherits": "PanelButtonCommand", "frame": "true", "frame.element": "focus", "interior": "false",
                  **{f"frame.{side}": 2 for side in ("top", "bottom", "left", "right")}},
        "GenericFrame": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                         "frame.element": "common", "interior.element": "common",
                         **{f"frame.{side}": 2 for side in ("top", "bottom", "left", "right")}},
        "LineEdit": {"inherits": "PanelButtonCommand", "frame.element": "lineedit", "interior.element": "lineedit",
                     "focusFrame": "false", "text.margin.left": 4, "text.margin.right": 4, "min_height": 28},
        "DropDownButton": {"inherits": "PanelButtonCommand", "indicator.element": "arrow-down"},
        "IndicatorArrow": {"indicator.element": "arrow", "indicator.size": 16},
        "ToolboxTab": {"inherits": "PanelButtonCommand", "text.normal.color": c["text.secondary"]},
        "Tab": {"inherits": "PanelButtonCommand", "frame.element": "tab", "interior.element": "tab",
                "indicator.element": "tab", "focusFrame": "false", "min_height": 26,
                "text.normal.color": c["text.secondary"], "text.margin.left": 4, "text.margin.right": 4},
        "TabFrame": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                     "frame.element": "tabframe", "interior.element": "tabframe"},
        "TabBarFrame": {"inherits": "GenericFrame", "frame": "false", "interior": "false"},
        "TreeExpander": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                         "indicator.size": 14},
        # Column names in 11 tertiary words with no lines between them (R18.10).
        "HeaderSection": {"inherits": "PanelButtonCommand", "frame.element": "header", "interior.element": "header",
                          "focusFrame": "false", "min_height": 24, "text.normal.color": c["text.tertiary"],
                          "text.focus.color": c["text.secondary"], "text.press.color": c["text.primary"],
                          "text.toggle.color": c["text.secondary"]},
        "SizeGrip": {"indicator.element": "sizegrip", "frame": "false", "interior": "false"},
        "Toolbar": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                    "indicator.element": "toolbar", "indicator.size": 5, "frame.element": "toolbar",
                    "interior.element": "toolbar", "text.margin": "false"},
        "Slider": {"inherits": "PanelButtonCommand", "frame.element": "slider", "interior.element": "slider",
                   "focusFrame": "false", **{f"frame.{side}": 2 for side in ("top", "bottom", "left", "right")}},
        "SliderCursor": {"inherits": "PanelButtonCommand", "frame": "false", "interior.element": "slidercursor"},
        "Progressbar": {"inherits": "PanelButtonCommand", "frame.element": "progress", "interior.element": "progress",
                        "focusFrame": "false", "text.margin": "false",
                        **{f"frame.{side}": 3 for side in ("top", "bottom", "left", "right")}},
        "ProgressbarContents": {"inherits": "PanelButtonCommand", "frame": "true",
                                "frame.element": "progress-pattern", "interior.element": "progress-pattern",
                                **{f"frame.{side}": 3 for side in ("top", "bottom", "left", "right")}},
        "ItemView": {"inherits": "PanelButtonCommand", "frame.element": "itemview", "interior.element": "itemview",
                     "focusFrame": "false", "min_height": 26, "text.margin.left": 4, "text.margin.right": 4},
        "Splitter": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                     "interior.element": "splitter", "frame.element": "splitter",
                     "indicator.element": "splitter-grip", "indicator.size": 16},
        "Scrollbar": {"inherits": "PanelButtonCommand", "indicator.size": 8, "focusFrame": "false"},
        "ScrollbarSlider": {"inherits": "PanelButtonCommand", "frame.element": "scrollbarslider",
                            "interior.element": "scrollbarslider", "indicator.element": "grip", "focusFrame": "false",
                            "frame.top": 3, "frame.bottom": 3, "frame.left": 5, "frame.right": 5},
        "ScrollbarGroove": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false",
                            "interior.element": "scrollbargroove", "frame.element": "scrollbargroove"},
        "MenuItem": {"inherits": "PanelButtonCommand", "frame": "true", "frame.element": "menuitem",
                     "interior.element": "menuitem", "indicator.element": "menuitem", "indicator.size": 14,
                     "focusFrame": "false", "min_height": radii.get("row", 26),
                     "frame.top": r - 2, "frame.bottom": r - 2, "frame.left": r + 5, "frame.right": r + 5,
                     "text.margin.left": 2, "text.margin.right": 2, "text.focus.color": c["accent.on"],
                     "text.press.color": c["accent.on"], "text.toggle.color": c["accent.on"]},
        "MenuBarItem": {"inherits": "PanelButtonCommand", "frame.element": "menubaritem",
                        "interior.element": "menubaritem", "focusFrame": "false", "min_height": 26},
        "MenuBar": {"inherits": "PanelButtonCommand", "frame": "false", "interior": "false"},
        "TitleBar": {"inherits": "PanelButtonCommand", "frame": "false", "interior.element": "titlebar",
                     "indicator.element": "mdi", "indicator.size": 16},
        "ComboBox": {"inherits": "PanelButtonCommand", "indicator.element": "arrow"},
        "Menu": {"inherits": "PanelButtonCommand", "frame.element": "menu", "interior.element": "menu",
                 "focusFrame": "false", **{f"frame.{side}": radii["menu"] for side in ("top", "bottom", "left", "right")}},
        # Groups are a title and space, never a frame (R26.12).
        "GroupBox": {"inherits": "GenericFrame", "frame": "false", "interior": "false", "frame.element": "group",
                     "interior.element": "group", "text.margin": "false", "text.normal.color": c["text.secondary"]},
        "ToolTip": {"inherits": "GenericFrame", "frame": "true", "interior": "true", "frame.element": "tooltip",
                    "interior.element": "tooltip", "text.margin": "false", **frame},
        "StatusBar": {"inherits": "GenericFrame", "frame": "false", "interior": "false"},
        "Window": {"interior": "false"},
    }
    if dialogs:
        sections["Dialog"] = {"interior": "true", "interior.element": "dialog", "frame": "false"}
    return ini(sections)


def editor(out, name, c):
    """Kate's editing area (KSyntaxHighlighting), in the code colours the desk's own windows use (R18.17)."""
    styles = {"Normal": "text.primary", "Keyword": "code.flag", "Function": "code.command", "Variable": "text.primary",
              "ControlFlow": "code.flag", "Operator": "text.secondary", "BuiltIn": "code.flag",
              "Extension": "code.command", "Preprocessor": "code.flag", "Attribute": "code.command",
              "Char": "code.value", "SpecialChar": "code.value", "String": "code.value", "VerbatimString": "code.value",
              "SpecialString": "code.value", "Import": "code.flag", "DataType": "code.command", "DecVal": "code.value",
              "BaseN": "code.value", "Float": "code.value", "Constant": "code.value", "Comment": "text.tertiary",
              "Documentation": "text.tertiary", "Annotation": "text.secondary", "CommentVar": "text.secondary",
              "RegionMarker": "text.tertiary", "Information": "state.ok", "Warning": "state.warn", "Alert": "state.warn",
              "Error": "state.stop", "Others": "text.primary"}
    colours = {"BackgroundColor": "surface.window", "BracketMatching": "surface.hover", "CodeFolding": "accent.soft",
               "CurrentLine": "surface.sidebar", "CurrentLineNumber": "text.secondary", "IconBorder": "surface.window",
               "IndentationLine": "line.hairline", "LineNumbers": "text.tertiary", "MarkBookmark": "accent.base",
               "MarkBreakpointActive": "state.stop", "MarkBreakpointReached": "state.warn",
               "MarkBreakpointDisabled": "text.tertiary", "MarkError": "state.stop", "MarkExecution": "state.ok",
               "MarkWarning": "state.warn", "ModifiedLines": "state.warn", "ReplaceHighlight": "surface.hover",
               "SavedLines": "state.ok", "SearchHighlight": "accent.soft", "Separator": "surface.window",
               "SpellChecking": "state.stop", "TabMarker": "line.hairline", "TemplateBackground": "surface.sidebar",
               "TemplateFocusedPlaceholder": "accent.soft", "TemplatePlaceholder": "surface.hover",
               "TemplateReadOnlyPlaceholder": "surface.sidebar", "TextSelection": "accent.soft",
               "WordWrapMarker": "line.hairline"}
    theme = {"metadata": {"name": name, "revision": 1, "license": "GPL-3.0-or-later", "author": "Tiger Shell"},
             "text-styles": {k: {"text-color": c[v], "selected-text-color": c[v]} for k, v in styles.items()},
             "editor-colors": {k: c[v] for k, v in colours.items()}}
    write(out / f"{name}.theme", json.dumps(theme, indent=1))


def generate(theme, tokens, destination=None, frames=None):
    name = "Tiger" + theme["name"]
    out = destination or HERE / "out" / theme["id"]
    # The fixed colours come first, so a theme of its own may leave them out.
    raw = {**{k: v for k, v in tokens.get("fixed", {}).items() if k != "about"}, **theme["colour"]}
    colours = {k: solid(value, raw["surface.window"]) for k, value in raw.items()}
    if check(name, colours):
        return False
    kde_rgb = {k: ",".join(map(str, rgb(v))) for k, v in colours.items()}
    write(out / f"{name}.colors", scheme(name, kde_rgb, apps=True))
    plasma(out, name, colours, scheme(name, kde_rgb), tokens["shape"]["radius"], raw["surface.bar"])
    aurorae((frames or HERE.parent / "plasma/aurorae") / name, name, colours, tokens["shape"])
    konsole(out, name, kde_rgb, tokens["type"]["mono"])
    shape = tokens["shape"]
    kvantum(out, name, colours, {**shape["radius"], "row": shape["row"]}, shape["shadow"]["colour"])
    editor(out, name, colours)
    gtk = "\n".join(f"@define-color {k} {colours[v]};" for k, v in GTK.items())
    write(out / "gtk.css", gtk + """
window.background {
  background: @window_bg_color;
  color: @window_fg_color;
}
.titlebar, .titlebar:backdrop, headerbar, headerbar:backdrop, notebook > header, toolbar, menubar {
  background: @headerbar_bg_color;
  color: @headerbar_fg_color;
}
entry, searchentry, textview, textview text {
  background: @tiger_entry_bg_color;
  color: @theme_text_color;
}
entry, searchentry {
  border-radius: 6px;
}
menu, .context-menu, popover.menu > contents {
  background: @popover_bg_color;
  color: @popover_fg_color;
  border: none;
  border-radius: 10px;
  padding: 5px;
  box-shadow: 0 14px 36px rgba(3, 8, 15, 0.32);
}
menuitem, .context-menu menuitem, popover.menu modelbutton {
  min-height: 26px;
  padding: 0 8px;
  border: none;
  border-radius: 6px;
  font: 12px Geist;
}
menuitem:hover, .context-menu menuitem:hover, popover.menu modelbutton:hover {
  background: @accent_bg_color;
  color: @accent_fg_color;
}
menuitem:disabled { color: @insensitive_fg_color; }
menu separator { min-height: 1px; margin: 4px 8px; background: @borders; }
""")
    css = "\n".join(f"  --{key}: {colours[value]};" for key, value in SLATE.items())
    write(out / "slate.css", ":root {\n" + css + "\n}")
    flat = {re.sub(r"\.(.)", lambda m: m[1].upper(), k): v for k, v in colours.items()}
    write(out / "theme.json", json.dumps(flat, indent=2))
    if destination is None:
        login = {"Background": "/usr/share/tigershell/wallpapers/" + theme["wallpaper"],
                 "Surface": flat["surfaceWindow"], "Raised": flat["surfaceRaised"],
                 "Text": flat["textPrimary"], "Secondary": flat["textSecondary"],
                 "Accent": flat["accentBase"], "OnAccent": flat["accentOn"],
                 "Warning": flat["stateWarn"], "Session": "plasma.desktop"}
        write(out / "login.conf", ini({"General": login}))
    return True


if __name__ == "__main__":
    tokens = json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))
    built = [generate(theme, tokens) for theme in tokens["themes"]]
    if not all(built):
        raise SystemExit("Fix the reported pairs in tokens.json and rebuild.")
