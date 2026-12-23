#!/usr/bin/env python3
"""Turn the hard-coded colours of a Studio stylesheet into design tokens (live_ui/theme.css).

    python3 tools/theme_convert.py khordegir/live_ui/studio.css [more.css ...] [--write] [--tokens live_ui/theme.css]

Every colour literal of the editor chrome becomes ``var(--k-…)``. The token keeps the exact dark value (the dark theme
looks exactly as before) and gets a light value from the colour's *role* (the CSS property it sits in):

  * text (``color``, ``fill``, ``caret-color``) — light neutrals become dark ink, saturated colours keep their hue and are
    darkened until they reach WCAG AA (4.5:1) on the light surfaces; dark text on a bright fill (``#111`` on amber) stays;
  * background — dark neutrals become the light canvas / white panels / light-grey controls, dark tinted fills become
    pale tints of the same hue; bright fills (amber, green, red, white) stay;
  * line (``border``, ``outline``, ``stroke``) — dark greys become light greys, bright lines are darkened to 3:1;
  * shadow — black shadows get much softer on light, coloured glows a darker tint.

A rule whose background is a bright fill keeps the colours of its text (white on a red badge stays white).
Selectors of the video picture (the stage preview, the camera preview, the logo preview) are never touched: the
rendered video keeps its own colours. The core tokens (``--k-bg``, ``--k-text``, ``--k-acc`` …) are hand-tuned and
documented in theme.css; the long tail is generated as ``--k-<role>-<hex>`` in the "generated" block of theme.css.
Re-running is safe: colours already turned into tokens are left alone; new ones are added to the generated block.
"""
import colorsys
import re
import sys
from pathlib import Path

# ------------------------------------------------------------------ colour maths
def parse(c):
    c = c.strip().lower()
    if c.startswith("#"):
        h = c[1:]
        if len(h) in (3, 4):
            h = "".join(x * 2 for x in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return r, g, b, a
    m = re.match(r"rgba?\(([^)]*)\)", c)
    parts = [p.strip() for p in re.split(r"[,\s/]+", m.group(1)) if p.strip()]
    r, g, b = (int(float(x)) for x in parts[:3])
    a = float(parts[3]) if len(parts) > 3 else 1.0
    return r, g, b, a


def fmt(r, g, b, a=1.0):
    r, g, b = (max(0, min(255, int(round(x)))) for x in (r, g, b))
    if a >= 0.999:
        return f"#{r:02x}{g:02x}{b:02x}"
    return f"rgba({r},{g},{b},{round(a, 3):g})"


def lum(r, g, b):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(c1, c2):
    l1, l2 = lum(*c1[:3]), lum(*c2[:3])
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def hls(r, g, b):
    return colorsys.rgb_to_hls(r / 255, g / 255, b / 255)


def from_hls(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return r * 255, g * 255, b * 255


# the light surfaces text has to stay readable on (worst = the hover / chip grey)
LIGHT_WORST_BG = parse("#e3e0d8")
LIGHT_CANVAS = parse("#ecebe6")
WARM_HUE = 0.11  # the Studio's warm neutral (cream / amber)


def neutral(r, g, b):
    h, l, s = hls(r, g, b)
    return s < 0.16 or (max(r, g, b) - min(r, g, b)) < 22


def darken_to(rgb, target, against=LIGHT_WORST_BG, sat_boost=1.0):
    h, l, s = hls(*rgb[:3])
    s = min(1, s * sat_boost)
    for _ in range(200):
        c = from_hls(h, l, s)
        if contrast(c, against) >= target:
            return c
        l -= 0.005
    return from_hls(h, 0.05, s)


def light_bg(r, g, b, a):
    h, l, s = hls(r, g, b)
    if a < 0.999:                      # a translucent layer
        if (r, g, b) == (0, 0, 0) or l < 0.08:
            return 0, 0, 0, round(a * 0.45, 3)          # a dark veil → a soft one
        if l > 0.92 and neutral(r, g, b):
            return 0, 0, 0, round(min(0.12, a * 0.9), 3)  # a white sheen on dark → a grey sheen on light
        if l > 0.45:                                   # a coloured tint (amber .15 …): a little stronger on white
            c = darken_to((r, g, b), 1.0) if False else (r, g, b)
            return (*c, round(min(1, a * 1.35), 3))
        return (*from_hls(h, 0.55, s), round(a, 3))
    if l >= 0.5 or (s > 0.4 and l >= 0.28):
        return r, g, b, a                               # a bright / saturated fill stays
    if neutral(r, g, b):
        if l < 0.055:
            nl = 0.925 + l * 0.6                        # the darkest canvas → the light canvas
        elif l < 0.115:
            nl = 1.0 - (l - 0.055) * 0.25               # panels / dialogs → white (or very near)
        else:
            nl = 0.972 - (l - 0.115) * 0.62             # buttons, chips, hovers → light greys, darker = more raised
        return (*from_hls(WARM_HUE, max(0.78, nl), 0.14 if nl < 0.995 else 0.0), 1.0)
    # a dark tinted fill (green ok-box, red error-box, amber note) → a pale tint of the same hue
    return (*from_hls(h, 0.935 - l * 0.25, min(0.75, 0.35 + s * 0.5)), 1.0)


def light_fg(r, g, b, a, on_fill=False):
    h, l, s = hls(r, g, b)
    if on_fill or (l < 0.25 and a > 0.5):
        return r, g, b, a                               # text on a bright fill (or dark text already)
    if neutral(r, g, b):
        nl = 0.085 + (1 - l) * 0.62                     # bright = main ink, dim = grey ink
        c = from_hls(WARM_HUE, nl, 0.08)
        if contrast(c, LIGHT_WORST_BG) < 4.5:
            c = darken_to(c, 4.5)
        return (*c, 1.0 if a > 0.5 else a)
    c = darken_to((r, g, b), 4.6, sat_boost=1.08)
    return (*c, a if a < 0.999 else 1.0)


def light_line(r, g, b, a):
    h, l, s = hls(r, g, b)
    if a < 0.999:
        if l > 0.9 and neutral(r, g, b):
            return 0, 0, 0, round(min(0.3, a * 1.2), 3)
        return r, g, b, min(1, a * 1.4)
    if neutral(r, g, b):
        if l < 0.5:
            nl = 0.875 - max(0, l - 0.14) * 0.95        # #26262c → light line, #4a4a55 → stronger line
            return (*from_hls(WARM_HUE, max(0.62, nl), 0.1), 1.0)
        c = darken_to((r, g, b), 3.0)                   # a bright line (white focus ring) → a dark one
        return (*c, 1.0)
    if l < 0.4:                                         # a dark tinted line → a mid tint
        return (*from_hls(h, 0.62, min(0.7, s + 0.15)), 1.0)
    c = darken_to((r, g, b), 3.0, sat_boost=1.05)       # bright accent lines: visible (3:1) on light
    return (*c, 1.0)


def light_shadow(r, g, b, a):
    h, l, s = hls(r, g, b)
    if l < 0.1:
        return 40, 32, 16, round(min(0.22, a * 0.34), 3)
    if l > 0.9 and neutral(r, g, b):
        return 0, 0, 0, round(min(0.18, a * 0.5), 3)
    c = darken_to((r, g, b), 2.2)
    return (*c, round(min(0.6, a * 1.3), 3))


# ------------------------------------------------------------------ the core tokens (hand-tuned)
# (role, dark colour) → (token name, light value)
CORE = {
    ("bg", "#050506"): ("--k-bg", "#e9e7e1"),           # the window behind everything
    ("bg", "#101013"): ("--k-surface", "#f7f6f2"),      # menu bar, controls bar
    ("bg", "#141418"): ("--k-panel", "#ffffff"),        # the old --panel
    ("bg", "#1a1a1f"): ("--k-raised", "#ffffff"),       # menus, popups
    ("bg", "#1d1d23"): ("--k-control", "#f1efea"),      # buttons, inputs
    ("bg", "#2a2a33"): ("--k-hover", "#e5e2da"),        # hover / pressed
    ("fg", "#e9e6df"): ("--k-text", "#1c1b18"),
    ("fg", "#f4f1ea"): ("--k-text-strong", "#141310"),
    ("fg", "#ffffff"): ("--k-text-max", "#0d0c0a"),
    ("fg", "#8d8a83"): ("--k-text-dim", "#5b5850"),
    ("line", "#26262c"): ("--k-line", "#d9d6cf"),       # the old --line
    ("line", "#3a3a43"): ("--k-line-strong", "#bcb8af"),
    ("fg", "#ffcc4d"): ("--k-acc", "#855a00"),          # accent as text / icon
    ("bg", "#ffcc4d"): ("--k-acc-fill", "#ffc43a"),     # accent as a fill (dark text on it)
    ("line", "#ffcc4d"): ("--k-acc-line", "#b07a00"),
    ("acc", "#ffcc4d"): ("--k-acc", "#855a00"),
    ("fg", "#111111"): ("--k-on-acc", "#111111"),
    ("fg", "#2ecc71"): ("--k-ok", "#16723c"),
    ("bg", "#2ecc71"): ("--k-ok-fill", "#2ecc71"),
    ("fg", "#e74c3c"): ("--k-danger", "#b8281b"),
    ("fg", "#ff8a80"): ("--k-danger-text", "#ad2318"),
    ("fg", "#ffb74d"): ("--k-warn", "#8f5200"),
    ("fg", "#5aa9ff"): ("--k-info", "#1a5cab"),
    ("shadow", "rgba(0,0,0,0.55)"): ("--k-shadow", "rgba(40,32,16,0.18)"),
    ("bg", "rgba(0,0,0,0.6)"): ("--k-scrim", "rgba(28,26,22,0.32)"),
}
# the old variable names (other pages / windows may use them): aliases of the chrome tokens
ALIASES_VAR = {"bg": "--k-bg", "fg": "--k-text", "dim": "--k-text-dim", "acc": "--k-acc", "panel": "--k-panel", "line": "--k-line"}
# var(--acc) in each role
ACC_ROLE = {"bg": "--k-acc-fill", "fg": "--k-acc", "line": "--k-acc-line", "acc": "--k-acc", "shadow": "--k-acc-line"}

# the video picture: never themed
EXCLUDE = re.compile(r"#nextThumb \.th\b|#stageArea|#stageBox|#stageFrame|#camPreview|#logoPreview|#thNext\b|\.th iframe")
# the prompter text area: its own colours (Preferences → Fonts & colours, "Prompter always dark")
PROMPTER = re.compile(r"#prompterArea|#read\b|#now\b|#next\b|#nextThumb|#faLine")
P_VARS = {"bg": "--p-bg", "fg": "--p-fg", "dim": "--p-dim", "acc": "--p-acc", "line": "--p-line"}

COLOR_RE = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3,4}\b|rgba?\([^)]*\)")


def role_of(prop):
    p = prop.strip().lower()
    if p in ("color", "caret-color", "-webkit-text-fill-color", "fill", "text-decoration-color", "column-rule-color"):
        return "fg"
    if p == "accent-color":
        return "acc"
    if p.startswith("background"):
        return "bg"
    if p.startswith("border") or p.startswith("outline") or p == "stroke":
        return "line"
    if "shadow" in p or p == "filter":
        return "shadow"
    if p.startswith("--"):
        return "bg"
    return "fg"


def norm(c):
    r, g, b, a = parse(c)
    return fmt(r, g, b, a) if a < 0.999 else f"#{r:02x}{g:02x}{b:02x}", (r, g, b, a)


def token_name(role, key):
    k = key.replace("#", "").replace("rgba(", "").replace(")", "").replace(",", "-").replace(".", "")
    return f"--k-{role}-{k}"


class Converter:
    def __init__(self, fallback=False, aliases=True):
        self.tokens = {}  # name -> (dark, light)
        self.fallback = fallback  # var(--k-x, #old): a page that may open without theme.css (quest.html as a file)
        self.aliases = aliases    # False: the page has its own --bg / --line … (quest.html) — leave them

    def token(self, role, c, on_fill=False, prompter=False):
        key, rgba = norm(c)
        if on_fill and role in ("fg", "line"):
            return None                                  # text / lines on a fill that does not change: keep them
        if (role, key) in CORE and not prompter:
            name, light = CORE[(role, key)]
            self.tokens[name] = (key, light)
            return name
        r, g, b, a = rgba
        f = {"bg": light_bg, "fg": light_fg, "line": light_line, "shadow": light_shadow, "acc": light_fg}[role]
        lv = fmt(*f(r, g, b, a))
        if lv == key:
            return None                                  # same in both themes: no token needed
        name = token_name(role, key)
        if prompter:  # the prompter text area: dark while "Prompter always dark" is on (theme.css)
            name = name.replace("--k-", "--p-", 1)
        self.tokens[name] = (key, lv)
        return name

    def convert_value(self, prop, value, sel, on_fill):
        role = role_of(prop)
        prompter = bool(PROMPTER.search(sel))

        def var_sub(m):
            v = m.group(1)
            if prompter and v in P_VARS:
                return f"var({P_VARS[v]})"
            if v == "acc":
                return f"var({ACC_ROLE[role]})"
            if v in ALIASES_VAR:
                return f"var({ALIASES_VAR[v]})"
            return m.group(0)
        if self.aliases:
            value = re.sub(r"var\(--(acc|bg|fg|dim|line|panel)(?:\s*,\s*[^()]*(?:\([^()]*\))?[^()]*)?\)", var_sub, value)

        def col_sub(m):
            t = self.token(role, m.group(0), on_fill and role in ("fg", "line"), prompter)
            if t and self.fallback:
                return f"var({t}, {m.group(0)})"
            return f"var({t})" if t else m.group(0)
        # colours inside var(--x, fallback) were handled above; skip what is already a var
        out, last = [], 0
        for m in COLOR_RE.finditer(value):
            if re.search(r"var\(--[\w-]+,\s*$", value[:m.start()]):
                continue                                 # already a fallback of a token
            out.append(value[last:m.start()])
            out.append(col_sub(m))
            last = m.end()
        out.append(value[last:])
        return "".join(out)

    def is_fill(self, decls):
        for prop, val in decls:
            if role_of(prop) != "bg":
                continue
            if re.search(r"var\(--(acc|k-acc-fill|k-ok-fill)\b", val):
                return True
            for m in COLOR_RE.finditer(val):
                r, g, b, a = parse(m.group(0))
                h, l, s = hls(r, g, b)
                if a > 0.7 and (l >= 0.5 or (s > 0.4 and l >= 0.28)):
                    return True
        return False

    def convert_css(self, css):
        def block(m):
            sel, body = m.group(1), m.group(2)
            if EXCLUDE.search(sel) or sel.strip().startswith(":root"):
                return m.group(0)
            decls = []
            for d in re.finditer(r"([-\w]+)\s*:\s*([^;]+)(;|$)", body):
                decls.append((d.group(1), d.group(2)))
            on_fill = self.is_fill(decls)

            def decl(d):
                prop, val = d.group(1), d.group(2)
                if prop.startswith("--"):
                    return d.group(0)
                nv = self.convert_value(prop, val, sel, on_fill)
                return d.group(0) if nv == val else d.group(0).replace(val, nv, 1)  # only colours change, not spacing
            new_body = re.sub(r"(?<![\w-])([-\w]+)\s*:\s*([^;{}]+?)\s*(;|(?=\s*$))", decl, body)
            return f"{sel}{{{new_body}}}"
        # innermost blocks: { … } without braces inside (works through @media / @keyframes wrappers)
        return re.sub(r"([^{}]*)\{([^{}]*)\}", block, css)


def main(argv):
    write = "--write" in argv
    tok_out = None
    if "--tokens" in argv:
        tok_out = Path(argv[argv.index("--tokens") + 1])
    html_files = [Path(a) for a in argv if a.endswith(".html")]
    files = [Path(a) for a in argv if not a.startswith("--") and a.endswith(".css") and (tok_out is None or Path(a) != tok_out)]
    conv = Converter()
    for f in files:
        css = f.read_text(encoding="utf-8")
        new = conv.convert_css(css)
        if write:
            f.write_text(new, encoding="utf-8")
        print(f"{f}: {len(COLOR_RE.findall(css))} colours before, {len(COLOR_RE.findall(new))} literals left")
    # an .html page: its <style> blocks, with fallbacks and its own variables kept (quest.src.html)
    hconv = Converter(fallback=True, aliases=False)
    for f in html_files:
        html = f.read_text(encoding="utf-8")
        new = re.sub(r"(<style>)(.*?)(</style>)", lambda m: m.group(1) + hconv.convert_css(m.group(2)) + m.group(3), html, flags=re.S)
        if write:
            f.write_text(new, encoding="utf-8")
        print(f"{f}: converted <style> ({len(hconv.tokens)} tokens)")
    conv.tokens.update(hconv.tokens)
    gen = sorted((n, v) for n, v in conv.tokens.items() if n not in {c[0] for c in CORE.values()})
    core = sorted((n, v) for n, v in conv.tokens.items() if n in {c[0] for c in CORE.values()})
    print(f"{len(core)} core tokens used, {len(gen)} generated tokens")
    if tok_out:
        dark = "\n".join(f"  {n}: {d};" for n, (d, _l) in gen)
        light = "\n".join(f"  {n}: {l};" for n, (_d, l) in gen)
        text = tok_out.read_text(encoding="utf-8")
        # keep the tokens an earlier run generated (other files use them too)
        old_d = dict(re.findall(r"(--[kp]-[\w-]+): ([^;]+);", (re.search(r"@generated:dark \*/(.*?)/\* @end:dark", text, re.S) or [None, ""])[1]))
        old_l = dict(re.findall(r"(--[kp]-[\w-]+): ([^;]+);", "".join(re.findall(r"@generated:(?:prompter-)?light \*/(.*?)/\* @end:", text, re.S))))
        names = {n for n, _ in gen}
        gen = sorted(gen + [(n, (d, old_l.get(n, d))) for n, d in old_d.items() if n not in names])
        dark = "\n".join(f"  {n}: {d};" for n, (d, _l) in gen)
        light = "\n".join(f"  {n}: {l};" for n, (_d, l) in gen)
        start, end = "/* @generated:dark */", "/* @end:dark */"
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), start + "\n" + dark + "\n  " + end, text, flags=re.S)
        start, end = "/* @generated:light */", "/* @end:light */"
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), start + "\n" + "\n".join(x for x in light.split("\n") if not x.startswith("  --p-")) + "\n  " + end, text, flags=re.S)
        start, end = "/* @generated:prompter-light */", "/* @end:prompter-light */"
        text = re.sub(re.escape(start) + r".*?" + re.escape(end), start + "\n" + "\n".join(x for x in light.split("\n") if x.startswith("  --p-")) + "\n  " + end, text, flags=re.S)
        if write:
            tok_out.write_text(text, encoding="utf-8")
    for n, (d, l) in core:
        print(f"  {n}: {d} / {l}")


if __name__ == "__main__":
    main(sys.argv[1:])
