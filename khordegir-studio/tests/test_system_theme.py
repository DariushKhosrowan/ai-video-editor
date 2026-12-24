"""System theme: the Studio's editor chrome in light and dark (live_ui/theme.css + theme.js), never the video.

Static: every token studio.css / wordplay.css use is defined for dark AND light; no literal colours left in the chrome
outside the video picture and the fixed fills; the key text tokens pass WCAG AA (4.5:1) on every surface in both
themes. Browser (Playwright + Chromium): the Studio renders in light and dark (emulated prefers-color-scheme) with zero
page / console errors; System follows the OS live (no reload); Preferences → Appearance → Theme persists; the prompter
stays dark ("Prompter always dark") or follows the theme; the stage page (the rendered video) is byte-identical in
every theme. Screenshots of the Studio, the dictionary popup and Preferences in light and dark go to $KHORDEGIR_SHOTS."""
import json
import os
import re
import shutil
import threading
from pathlib import Path

import pytest

from khordegir import dictionary as dic
from khordegir.live import LiveApp
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = PKG_DIR / "live_ui"

try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


# ------------------------------------------------------------------ tokens
def _blocks():
    css = (LIVE_UI / "theme.css").read_text(encoding="utf-8")
    dark = re.search(r":root \{(.*?)\n\}", css, re.S).group(1)
    light = re.search(r':root\[data-color-scheme="light"\] \{(.*?)\n\}', css, re.S).group(1)
    pl = re.search(r':root\[data-color-scheme="light"\]:not\(\[data-prompter="dark"\]\) \{(.*?)\n\}', css, re.S).group(1)
    tok = lambda b: dict(re.findall(r"(--[\w-]+):\s*([^;]+);", b))
    return tok(dark), tok(light), tok(pl)


def _rgb(c):
    c = c.strip()
    if c.startswith("#"):
        h = c[1:]
        h = "".join(x * 2 for x in h) if len(h) in (3, 4) else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + ((int(h[6:8], 16) / 255) if len(h) == 8 else 1.0,)
    p = [float(x) for x in re.findall(r"[\d.]+", c)]
    return (p[0], p[1], p[2], p[3] if len(p) > 3 else 1.0)


def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _ratio(a, b):
    la, lb = _lum(_rgb(a)), _lum(_rgb(b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def test_every_used_token_has_a_dark_and_a_light_value():
    dark, light, plight = _blocks()
    used = set()
    for f in ("studio.css", "wordplay.css"):
        used |= set(re.findall(r"var\((--[kp]-[\w-]+)", (LIVE_UI / f).read_text(encoding="utf-8")))
    assert len(used) > 150
    missing_dark = sorted(t for t in used if t not in dark)
    assert not missing_dark, missing_dark
    # a light value for each (the generated tokens only get one when it differs; same value = same in both)
    for t in used:
        if t.startswith("--p-"):
            assert t in plight or t in ("--p-bg", "--p-fg", "--p-acc", "--p-dim", "--p-line"), t
    for t in ("--k-bg", "--k-text", "--k-panel", "--k-acc", "--k-acc-fill", "--k-line", "--k-ok", "--k-danger", "--k-focus"):
        assert t in light and light[t] != dark[t], t


def test_no_hard_coded_colours_left_in_the_chrome():
    """Only the video picture (stage / camera / logo preview, next-beat thumbnail) and fixed fills (white on a red
    badge, dark text on the amber accent, the meter's coloured zones, progress bars) may keep a literal colour."""
    allowed = re.compile(r"#stageArea|#stageBox|#camPreview|#nextThumb \.th|\.blank-tag|\.rec-badge|#meter|\.dot\b|"
                         r"\.on\b|pressed|\.primary|^\s*\d+%|\.jumpbuf|-bar\b.* i\b|\.pl-go|-dot|\.wc-steps|\.pj-chips")
    left = []
    for f in ("studio.css", "wordplay.css"):
        for line in (LIVE_UI / f).read_text(encoding="utf-8").splitlines():
            for rule in re.findall(r"[^{}]*\{[^{}]*\}", line):
                if re.search(r"#[0-9a-fA-F]{3,8}\b(?![^(]*\))|rgba?\(", rule.split("{", 1)[1]) and not allowed.search(rule.split("{", 1)[0]):
                    left.append(rule.strip()[:120])
    assert not left, left
    for f in ("studio.html", "dictionary.js", "job-panel.js", "job-windows.js", "float-window.js", "wordplay.js"):
        assert not re.search(r"(?:color|background)\s*:\s*#[0-9a-fA-F]{3,6}\b", (LIVE_UI / f).read_text(encoding="utf-8")), f


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_key_tokens_pass_wcag_aa(scheme):
    dark, light, _ = _blocks()
    t = dict(dark)
    if scheme == "light":
        t.update(light)
    surfaces = ["--k-bg", "--k-surface", "--k-panel", "--k-raised", "--k-control"] + (["--k-hover"] if scheme == "light" else [])
    texts = ["--k-text", "--k-text-strong", "--k-text-dim", "--k-acc", "--k-ok", "--k-danger-text", "--k-warn", "--k-info"]
    bad = [(x, s, round(_ratio(t[x], t[s]), 2)) for x in texts for s in surfaces if _ratio(t[x], t[s]) < 4.5]
    assert not bad, bad
    assert _ratio(t["--k-on-acc"], t["--k-acc-fill"]) >= 7          # dark text on the amber buttons
    assert _ratio(t["--k-focus"], t["--k-panel"]) >= 3               # the focus ring (non-text: 3:1)
    assert _ratio(t["--k-acc-line"], t["--k-panel"]) >= 3
    # every generated text colour: AA on the panel (dialogs, where the long tail lives)
    weak = [(n, v) for n, v in t.items() if n.startswith("--k-fg-") and _rgb(v)[3] > 0.99 and _ratio(v, t["--k-panel"]) < 4.5
            and _ratio(dark[n], dark["--k-panel"]) >= 4.5]
    assert not weak, weak
    if scheme == "light":
        _, _, pl = _blocks()
        assert _ratio(pl["--p-fg"], pl["--p-bg"]) >= 7 and _ratio(pl["--p-dim"], pl["--p-bg"]) >= 4.5


# ------------------------------------------------------------------ browser
@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _entry(w):
    w = dic.normalize(w)
    sense = {"id": f"oewn-{w}", "pos": "noun", "definition": "a sweet round fruit that grows on a tree", "examples": ["I ate an apple."],
             "synonyms": ["fruit"], "antonyms": []}
    return {"ok": True, "word": w, "lemma": w, "lemmas": [], "ipa": "/ˈæp.əl/", "pos": ["noun"], "fa": [], "sources": [],
            "groups": [{"pos": "noun", "lemma": w, "senses": [sense], "examples": sense["examples"], "synonyms": ["fruit"], "antonyms": []}],
            "senses": [sense], "simple": [{"pos": "noun", "word": w, "lemma": w, "source": "simple", "source_name": "x",
                                           "senses": [{"id": f"simple:{w}", "pos": "noun", "definition": "An apple is a sweet round fruit.", "examples": ["I ate an apple after lunch."], "labels": []}]}],
            "level": {"zipf": 4, "band": "common"}, "pictures": []}


def _open(pw, url, scheme, errs, tag):
    b = pw.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1366, "height": 820}, color_scheme=scheme)
    ctx.route("https://**/*", lambda r: r.abort())
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(f"{tag} pageerror: {e}"))
    # a resource the test blocks on purpose (offline: web fonts of the stage, sense pictures) is not an error of the page;
    # every same-origin request that fails is
    pg.on("console", lambda m: errs.append(f"{tag} console: {m.text}") if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
    # (the copied test deck leaves its picture folder out: the stage's own .jpg / .png 404 — not the Studio's)
    deck_pic = lambda u: "/live_ui/" not in u and re.search(r"\.(jpe?g|png|webp)(\?|$)", u)
    pg.on("response", lambda r: errs.append(f"{tag} http {r.status}: {r.url}") if r.status >= 400 and r.url.startswith(url) and not deck_pic(r.url) else None)
    # (a reload cancels the long polls in flight: ERR_ABORTED is the browser's own doing)
    pg.on("requestfailed", lambda r: errs.append(f"{tag} failed: {r.url} {r.failure}") if r.url.startswith(url) and "ERR_ABORTED" not in str(r.failure) else None)
    pg.goto(url + "/studio")
    pg.wait_for_function("window.studio && studio.ready", timeout=30000)
    return b, ctx, pg


def _bg(pg, sel):
    return pg.evaluate(f"getComputedStyle(document.querySelector({json.dumps(sel)})).backgroundColor")


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_studio_light_and_dark_in_browser(server, monkeypatch, tmp_path):
    url = server
    monkeypatch.setattr(dic, "lookup", _entry)
    shots = Path(os.environ.get("KHORDEGIR_SHOTS") or tmp_path)
    shots.mkdir(parents=True, exist_ok=True)
    errs = []
    with sync_playwright() as pw:
        try:
            pw.chromium.launch(args=["--no-proxy-server"]).close()
        except Exception as e:  # pragma: no cover - missing system libraries
            pytest.skip(f"chromium does not start: {e}")
        seen = {}
        for scheme in ("dark", "light"):
            b, ctx, pg = _open(pw, url, scheme, errs, scheme)
            # System (the default) follows the emulated OS theme before anything else ran
            assert pg.evaluate("document.documentElement.dataset.colorScheme") == scheme
            assert pg.evaluate("document.documentElement.dataset.themeChoice") == "system"
            assert pg.evaluate("studio.prefs().theme") == "system" and pg.evaluate("studio.prefs().prompterAlwaysDark") is False
            seen[scheme] = {s: _bg(pg, s) for s in ("body", "#menubar", "#controls", "#prompterArea", "#stageArea")}
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(shots / f"theme-studio-{scheme}.png"))
            # the dictionary popup
            pg.evaluate("KhordegirDict.showWord('apple', {left: 900, top: 200, right: 940, bottom: 220, width: 40, height: 20}, '', {tap: true})")
            pg.wait_for_selector("#dictPop:not([hidden]) .dp-word", timeout=10000)
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(shots / f"theme-dictionary-{scheme}.png"))
            seen[scheme]["pop"] = _bg(pg, "#dictPop")
            pg.keyboard.press("Escape")
            # Preferences → Appearance
            pg.evaluate("document.querySelector('[data-act=prefs]').click()")
            pg.wait_for_selector("#dlgPrefs[open]")
            pg.click("#dlgPrefs .tabs button[data-tab=appearance]")
            assert pg.input_value("#pTheme") == "system" and not pg.is_checked("#pPrompterDark")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(shots / f"theme-preferences-{scheme}.png"))
            seen[scheme]["dlg"] = _bg(pg, "#dlgPrefs")
            pg.keyboard.press("Escape")
            # the timeline canvas reads its colours from the tokens
            if pg.evaluate("!!document.querySelector('[data-act=timeline]')"):
                pg.evaluate("document.querySelector('[data-act=timeline]').click()")
                pg.wait_for_timeout(400)
                pg.screenshot(path=str(shots / f"theme-timeline-{scheme}.png"))
                pg.keyboard.press("Escape")
            ctx.close(); b.close()
        # chrome differs between the themes; the video picture (the stage area) does not
        for s in ("body", "#menubar", "#controls", "pop", "dlg"):
            assert seen["dark"][s] != seen["light"][s], s
        assert seen["dark"]["#stageArea"] == seen["light"]["#stageArea"] == "rgb(0, 0, 0)"
        lum = lambda c: sum(int(x) for x in re.findall(r"\d+", c)[:3])
        assert seen["dark"]["#prompterArea"] == "rgb(11, 11, 13)" and lum(seen["light"]["#prompterArea"]) > 700  # the prompter follows the theme
        assert lum(seen["light"]["body"]) > 600 and lum(seen["dark"]["body"]) < 60

        # ---- live switching + the setting
        b, ctx, pg = _open(pw, url, "dark", errs, "switch")
        pg.evaluate("window.__loads = performance.getEntriesByType('navigation').length; window.__marker = 42; window.__themeEvents = []; addEventListener('khordegir:theme', (e) => __themeEvents.push(e.detail.effective))")
        pg.emulate_media(color_scheme="light")          # the OS switches to light: System follows, no reload
        pg.wait_for_function("document.documentElement.dataset.colorScheme === 'light'", timeout=3000)
        assert pg.evaluate("window.__marker") == 42 and pg.evaluate("__themeEvents") == ["light"]
        assert lum(_bg(pg, "body")) > 600
        pg.emulate_media(color_scheme="dark")
        pg.wait_for_function("document.documentElement.dataset.colorScheme === 'dark'", timeout=3000)
        # Preferences → Appearance → Light: applies at once, saved in prefs (server + cache), survives a reload
        pg.evaluate("document.querySelector('[data-act=prefs]').click()")
        pg.click("#dlgPrefs .tabs button[data-tab=appearance]")
        with pg.expect_request(lambda r: r.method == "POST" and r.url.endswith("/live/prefs"), timeout=5000):
            pg.select_option("#pTheme", "light")
        assert pg.evaluate("document.documentElement.dataset.colorScheme") == "light"
        pg.emulate_media(color_scheme="dark")           # an explicit Light ignores the OS
        assert pg.evaluate("document.documentElement.dataset.colorScheme") == "light"
        # Prompter always dark off → the prompter text area follows the light theme
        assert lum(_bg(pg, "#prompterArea")) > 700 and pg.evaluate("document.documentElement.dataset.prompter") == "theme"
        with pg.expect_request(lambda r: r.method == "POST" and r.url.endswith("/live/prefs"), timeout=5000):
            pg.check("#pPrompterDark")
        assert _bg(pg, "#prompterArea") == "rgb(11, 11, 13)" and pg.evaluate("document.documentElement.dataset.prompter") == "dark"
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(500)
        saved = json.loads(__import__("urllib.request").request.build_opener(__import__("urllib.request").request.ProxyHandler({})).open(url + "/live/prefs").read())
        assert saved.get("theme") == "light" and saved.get("prompterAlwaysDark") is True, saved
        pg.reload()
        pg.wait_for_function("window.studio && studio.ready", timeout=30000)
        assert pg.evaluate("document.documentElement.dataset.colorScheme") == "light"   # before first paint: from the cache
        # your own prompter colours always win (Fonts & colours)
        pg.evaluate("studio.prefs().bg = '#203040'; studio.prefs().fg = '#ffffff'")
        pg.evaluate("document.querySelector('[data-act=prefs]').click()")
        pg.click("#dlgPrefs .tabs button[data-tab=appearance]")
        pg.select_option("#pTheme", "dark")
        assert pg.evaluate("document.documentElement.dataset.colorScheme") == "dark" and _bg(pg, "#prompterArea") == "rgb(32, 48, 64)"
        pg.select_option("#pTheme", "system")
        pg.keyboard.press("Escape")
        # other windows (the prompter page) follow the saved choice
        pg2 = ctx.new_page()
        pg2.on("pageerror", lambda e: errs.append(f"prompter pageerror: {e}"))
        pg2.goto(url + "/prompter")
        pg2.wait_for_timeout(500)
        assert pg2.evaluate("document.documentElement.dataset.colorScheme") == "dark"
        ctx.close(); b.close()
    assert not errs, errs


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_stage_render_is_byte_identical_in_every_theme(server):
    """The rendered video never changes with the theme: the stage page (what is recorded and exported) is
    pixel-for-pixel the same with the OS / the Studio in light or dark, and it loads no theme file."""
    url = server
    html = (LIVE_UI / "stage.html").read_text(encoding="utf-8")
    assert "theme.css" not in html and "theme.js" not in html
    shots = {}
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch(args=["--no-proxy-server"])
        except Exception as e:  # pragma: no cover
            pytest.skip(f"chromium does not start: {e}")
        for scheme, choice in (("dark", "dark"), ("light", "light"), ("light", "system"), ("dark", "light")):
            ctx = b.new_context(viewport={"width": 1920, "height": 1080}, color_scheme=scheme)
            ctx.route("https://**/*", lambda r: r.abort())
            pg = ctx.new_page()
            pg.goto(url + "/studio")
            pg.wait_for_function("window.studio && studio.ready", timeout=30000)
            pg.evaluate(f"KhordegirTheme.set({{theme: {json.dumps(choice)}}})")
            pg.goto(url + "/stage?thumb=1")
            pg.wait_for_timeout(1500)
            pg.evaluate("document.getAnimations().forEach((a) => { try { a.finish(); } catch (_) {} })")
            pg.wait_for_timeout(300)
            shots[(scheme, choice)] = pg.screenshot(animations="disabled")
            ctx.close()
        b.close()
    first = next(iter(shots.values()))
    assert len(first) > 10000
    for k, v in shots.items():
        assert v == first, k


def test_jobs_window_uses_the_theme_tokens():
    """The Exports & Uploads window (jobs.html / jobs.css) loads theme.js + theme.css first and reads every colour from
    the --k-* tokens (its own --jw-* names only alias them; the literals left are fallbacks for an old Studio)."""
    html = (LIVE_UI / "jobs.html").read_text(encoding="utf-8")
    i_js, i_css, i_jobs = html.index("/live_ui/theme.js"), html.index("/live_ui/theme.css"), html.index("/live_ui/jobs.css")
    assert i_js < i_css < i_jobs
    css = (LIVE_UI / "jobs.css").read_text(encoding="utf-8")
    tokens = (LIVE_UI / "theme.css").read_text(encoding="utf-8")
    for line in css.splitlines():
        m = re.match(r"\s*(--jw-[a-z-]+):\s*(.+);", line)
        if m and re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", m.group(2)):
            assert m.group(2).startswith("var(--k-"), line  # a literal only as the token's fallback
    for t in sorted(set(re.findall(r"var\((--k-[a-z0-9-]+)", css))):
        assert tokens.count(f"  {t}:") >= 2 or t in ("--k-shadow",), t  # a dark AND a light value
    # outside the custom-property blocks: no literal colours at all
    body = css[css.index("@media (prefers-color-scheme: light)"):]
    body = body[body.index("}\n}") + 3:]
    assert not re.search(r"(?<![\w-])#[0-9a-fA-F]{3,8}\b|rgba?\(", body), re.findall(r".*(?:#[0-9a-fA-F]{3,8}\b|rgba?\().*", body)[:5]


@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_jobs_window_follows_the_studio_theme(server):
    errs = []
    with sync_playwright() as pw:
        try:
            pw.chromium.launch(args=["--no-proxy-server"]).close()
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"chromium not available: {e}")
        b = pw.chromium.launch(args=["--no-proxy-server"])
        try:
            got = {}
            for os_scheme, choice in (("dark", "system"), ("light", "system"), ("dark", "light"), ("light", "dark")):
                ctx = b.new_context(viewport={"width": 900, "height": 600}, color_scheme=os_scheme)
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
                pg.goto(server + "/jobs")
                pg.evaluate("c => { localStorage.setItem('khordegir_studio_prefs', JSON.stringify({theme: c})); }", choice)
                pg.reload()
                pg.wait_for_selector("#summary")
                eff = pg.evaluate("document.documentElement.dataset.colorScheme")
                bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                tok = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--k-bg').trim()")
                got[(os_scheme, choice)] = (eff, bg, tok)
                ctx.close()
        finally:
            b.close()
    assert got[("dark", "system")][0] == "dark" and got[("light", "system")][0] == "light"
    assert got[("dark", "light")][0] == "light" and got[("light", "dark")][0] == "dark"  # the Studio's choice wins over the OS
    assert got[("dark", "light")][1] == got[("light", "system")][1] != got[("light", "dark")][1] == got[("dark", "system")][1]
    assert not errs, errs
