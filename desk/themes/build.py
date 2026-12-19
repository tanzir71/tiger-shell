"""Generate the committed desktop theme files from tokens.json. Standard library only."""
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


def scheme(name, c):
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
        "Selection": ("accent.base", "accent.base"),
        "Tooltip": ("surface.menu", "surface.raised"),
        "View": ("surface.window", "surface.sidebar"),
        "Window": ("surface.window", "surface.sidebar"),
    }
    foregrounds = {"Normal": "text.primary", "Inactive": "text.tertiary", "Active": "accent.base",
                   "Link": "accent.base", "Visited": "code.flag", "Negative": "state.stop",
                   "Neutral": "state.warn", "Positive": "state.ok"}
    for part, (normal, alt) in backgrounds.items():
        fields = {"BackgroundNormal": c[normal], "BackgroundAlternate": c[alt],
                  "DecorationFocus": c["accent.base"], "DecorationHover": c["accent.base"]}
        for role, token in foregrounds.items():
            fields["Foreground" + role] = c["accent.on" if part == "Selection" else token]
        sections["Colors:" + part] = fields
    sections["General"] = {"ColorScheme": name, "Name": name, "shadeSortColumn": "false"}
    sections["KDE"] = {"contrast": 4}
    sections["WM"] = {
        "activeBackground": c["surface.sidebar"], "activeForeground": c["text.primary"],
        "activeBlend": c["surface.sidebar"], "inactiveBackground": c["surface.window"],
        "inactiveForeground": c["text.secondary"], "inactiveBlend": c["surface.window"],
    }
    return ini(sections)


def frame(colour, radius):
    """A solid FrameSvg. Plasma stretches the centre and edges, keeping each corner at 1:1."""
    r = radius
    m, end = r + 16, 2 * r + 16
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{end}" height="{end}" viewBox="0 0 {end} {end}">',
             f'  <g fill="{colour}">']
    for name, x, y, w, h in (("center", r, r, 16, 16), ("left", 0, r, r, 16),
                              ("top", r, 0, 16, r), ("right", m, r, r, 16), ("bottom", r, m, 16, r)):
        if w and h:
            parts.append(f'    <rect id="{name}" x="{x}" y="{y}" width="{w}" height="{h}"/>')
    if r:
        for name, path in (
            ("topleft", f"M0 {r} A{r} {r} 0 0 1 {r} 0 V{r}Z"),
            ("topright", f"M{m} 0 A{r} {r} 0 0 1 {end} {r} H{m}Z"),
            ("bottomright", f"M{end} {m} A{r} {r} 0 0 1 {m} {end} V{m}Z"),
            ("bottomleft", f"M{r} {end} A{r} {r} 0 0 1 0 {m} H{r}Z"),
        ):
            parts.append(f'    <path id="{name}" d="{path}"/>')
    return "\n".join([*parts, "  </g>", "</svg>"])


def plasma(out, name, colours, kde, radii):
    root = out / "plasma" / name
    metadata = {"KPlugin": {"Id": name, "Name": name, "Version": "1.0", "License": "GPL-3.0-or-later",
                             "Description": "Tiger Shell desktop style"}, "X-Plasma-API": "5.0"}
    write(root / "metadata.json", json.dumps(metadata, indent=2))
    write(root / "colors", kde)
    write(root / "plasmarc", ini({"ContrastEffect": {"enabled": "false"},
                                  "BlurBehindEffect": {"enabled": "false"}}))
    for file, token, radius in (("widgets/panel-background", "surface.bar", 0),
                                ("widgets/background", "surface.raised", radii["tile"]),
                                ("dialogs/background", "surface.menu", radii["menu"]),
                                ("widgets/tooltip", "surface.menu", radii["control"])):
        write(root / f"{file}.svg", frame(colours[token], radius))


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
        "General": {"Name": name, "Parent": "FALLBACK/", "Command": "/usr/bin/zsh"},
        "Appearance": {"ColorScheme": name, "Font": f"{mono},11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1"},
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


def decoration_svg(colours, shape):
    """FrameSvg edges include the shadow padding. Only the top corners hold title pixels."""
    shadow = shape["shadow"]
    r = shape["radius"]["window"]
    title = colours["surface.sidebar"]
    side, top, bottom = shadow["left"], shadow["top"], shadow["bottom"]
    width, height = side + r, top + shape["title_bar"]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*width+16}" height="{height+16+bottom}">',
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

    element("center", width, height, rect(16, 16, colours["surface.window"]))
    element("top", width, 0, rect(16, top, "url(#fade-top)") + rect(16, height - top, title, 0, top))
    element("bottom", width, height + 16, rect(16, bottom, "url(#fade-bottom)"))
    for edge, x, mirror in (("left", 0, False), ("right", 2 * width + 16, True)):
        element(edge, x, height, rect(side, 16, "url(#fade-left)"), mirror)
        corner = (rect(side, height - top, "url(#fade-left)", 0, top)
                  + rect(r, top, "url(#fade-top)", side)
                  + f'<path fill="{title}" d="M{side} {height}V{top+r}A{r} {r} 0 0 1 {width} {top}V{height}Z"/>')
        element("top" + edge, x, 0, corner, mirror)
        # A soft corner joins the two shadow edges without a stroke.
        element("bottom" + edge, x, height + 16, rect(side, bottom, "url(#fade-corner)"), mirror)
    parts.append(f'  <rect id="decoration-maximized-center" width="16" height="16" fill="{title}"/>')
    return "\n".join([*parts, "</svg>"])


BUTTONS = {
    "minimize": "M10 12h8",
    "maximize": "M10 8h8v8h-8z",
    "restore": "M9 10h7v7H9z M12 8v-1h7v7h-1",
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
                      f'stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return "\n".join([*layers, "</svg>"])


def aurorae(root, name, colours, shape):
    shadow = shape["shadow"]
    write(root / "metadata.desktop", ini({"Desktop Entry": {
        "Name": name, "Type": "Service", "X-KDE-PluginInfo-Name": name,
        "X-KDE-PluginInfo-License": "GPL-3.0-or-later", "X-KDE-PluginInfo-Version": "1.0",
    }}))
    write(root / (name + "rc"), ini({
        "General": {"TitleAlignment": "Left", "TitleVerticalAlignment": "Center",
                    "ActiveTextColor": colours["text.primary"], "InactiveTextColor": colours["text.secondary"],
                    "Animation": 0, "UseTextShadow": "false", "HaloActive": "false", "HaloInactive": "false",
                    "Shadow": "true", "DecorationPosition": 0},
        "Layout": {"BorderLeft": 0, "BorderRight": 0, "BorderBottom": 0, "BorderTop": 0,
                   "TitleEdgeTop": 0, "TitleEdgeBottom": 0, "TitleEdgeLeft": 0, "TitleEdgeRight": 6,
                   "TitleEdgeRightMaximized": 0, "TitleBorderLeft": 14, "TitleBorderRight": 10,
                   "TitleHeight": shape["title_bar"], "ButtonWidth": 28, "ButtonHeight": 24,
                   "ButtonSpacing": 2, "ButtonMarginTop": 6, "ButtonMarginTopMaximized": 6,
                   **{"Padding" + s.title(): shadow[s] for s in ("left", "right", "top", "bottom")}},
    }))
    write(root / "decoration.svg", decoration_svg(colours, shape))
    for button in BUTTONS:
        write(root / f"{button}.svg", button_svg(button, colours, shape["radius"]["control"]))


def generate(theme, tokens, destination=None, frames=None):
    name = "Tiger" + theme["name"]
    out = destination or HERE / "out" / theme["id"]
    raw = theme["colour"]
    colours = {k: solid(value, raw["surface.window"]) for k, value in raw.items()}
    if check(name, colours):
        return False
    kde_rgb = {k: ",".join(map(str, rgb(v))) for k, v in colours.items()}
    kde = scheme(name, kde_rgb)
    write(out / f"{name}.colors", kde)
    plasma(out, name, colours, kde, tokens["shape"]["radius"])
    aurorae((frames or HERE.parent / "plasma/aurorae") / name, name, colours, tokens["shape"])
    konsole(out, name, kde_rgb, tokens["type"]["mono"])
    write(out / "gtk.css", "\n".join(f"@define-color {k} {colours[v]};" for k, v in GTK.items()))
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
