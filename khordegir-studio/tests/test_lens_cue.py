"""Lens cue — "Look at the lens" on the hook lines in the prompter.

* which beats are hooks (lens-cue.js isHook): the first beat, questions (also Persian ؟), "imagine…", "what if…",
  "the real reason", "nobody knew", a line ending in "!"; plain lines and visual beats are not; `lens: true / false` in
  video.yaml forces it; the hook sentence is the one to say into the lens;
* the Studio gets `lens` with each beat and the deck lint accepts the key;
* in the Studio (headless Chromium): the cue shows at the top of the prompter on a hook beat (pulsing at first), hides
  on a plain beat, follows `lens:` overrides, and View → Eye-contact cue on hook lines switches it off; it is never in
  the stage.
"""
import json
import os
import shutil
import subprocess
import threading
import urllib.request

import pytest

from khordegir.project import PKG_DIR

LC = PKG_DIR / "live_ui" / "lens-cue.js"
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_pw = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _node(body, payload):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    js = ("const vm=require('vm'),fs=require('fs');const m={exports:{}};vm.runInNewContext(fs.readFileSync(%s,'utf8'),{module:m,globalThis:{}});"
          "const LC=m.exports;const IN=JSON.parse(fs.readFileSync(0,'utf8'));%s") % (json.dumps(str(LC)), body)
    out = subprocess.run([node, "-e", js], input=json.dumps(payload), capture_output=True, text=True, timeout=60, cwd="/")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_hook_lines():
    beats = [
        ("Rome had a million people.", 0, True),                       # the first beat is the hook of the video
        ("The city had a million people.", 3, False),
        ("What if everything you knew was wrong?", 3, True),
        ("Imagine a city buried in ash.", 3, True),
        ("This is the real reason the empire fell.", 3, True),
        ("And then it was gone!", 3, True),
        ("People walked to the market.", 3, False),
        ("چرا روم سقوط کرد؟", 3, True),
        ("تصور کنید شهری زیر خاکستر.", 3, True),
        ("مردم به بازار رفتند.", 3, False),
        ("", 0, False),                                               # a visual beat: nothing to say
        ({"say": "A plain line.", "lens": True}, 3, True),
        ({"say": "Who built it?", "lens": False}, 3, False),
    ]
    got = _node("console.log(JSON.stringify(IN.map(([b,i])=>LC.isHook(typeof b==='string'?{say:b}:b,i))));", [[b, i] for b, i, _ in beats])
    assert got == [w for _, _, w in beats]
    s = _node("console.log(JSON.stringify(IN.map((t)=>LC.hookSentence(t))));",
              ["It was 79 AD. What did they see? The sky went dark.", "A plain line. Another one."])
    assert s == ["What did they see?", "A plain line."]


def test_studio_beats_carry_lens_and_lint_accepts_it(tmp_path):
    from khordegir import lint
    from khordegir.live import LiveApp
    assert "lens" in lint.COMMON_KEYS
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: one\n    lens: false\n  - say: two\n  - say: three\n    lens: true\n", encoding="utf-8")
    beats = LiveApp(proj).beats
    assert beats[0]["lens"] is False and "lens" not in beats[1] and beats[2]["lens"] is True


@needs_pw
def test_studio_prompter_shows_the_lens_cue_on_hooks(tmp_path):
    from khordegir.live import LiveApp
    proj = tmp_path / "p"
    proj.mkdir()
    (proj / "video.yaml").write_text(
        "title: t\nslides:\n"
        "  - say: Rome had a million people.\n    title: One\n"
        "  - say: The roads were paved with stone.\n    title: Two\n"
        "  - say: So why did it all fall apart?\n    title: Three\n"
        "  - say: Who built the walls?\n    title: Four\n    lens: false\n"
        "  - say: A plain line, said to camera anyway.\n    title: Five\n    lens: true\n", encoding="utf-8")
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def go(n):
        req = urllib.request.Request(base + "/live/go", data=json.dumps({"action": "goto", "beat": n}).encode(), headers={"Content-Type": "application/json"})
        _NOPROXY.open(req, timeout=10).read()
        pg.wait_for_function(f"() => window.studio.beat === {n}", timeout=10000)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio", wait_until="domcontentloaded")
            pg.wait_for_function("() => window.studio && window.studio.ready && !!window.KhLensCue && window.studio.beat >= 1", timeout=40000)
            go(1)
            pg.wait_for_selector("#read > #lensCue:not([hidden])", timeout=5000)
            assert "look at the lens" in pg.inner_text("#lensCue").lower()
            assert pg.evaluate("document.body.classList.contains('lens-hook')")
            # it sits at the top of the prompter, above the line being read
            assert pg.evaluate("document.getElementById('lensCue').getBoundingClientRect().top <= document.getElementById('now').getBoundingClientRect().top")
            go(2)
            assert pg.is_hidden("#lensCue") and not pg.evaluate("document.body.classList.contains('lens-hook')")
            go(3)
            assert pg.is_visible("#lensCue") and pg.evaluate("document.getElementById('lensCue').classList.contains('pulse')")
            assert "why did it all fall apart" in pg.get_attribute("#lensCue", "title")
            go(4)
            assert pg.is_hidden("#lensCue")                               # lens: false
            go(5)
            assert pg.is_visible("#lensCue")                              # lens: true
            # View → Eye-contact cue on hook lines: off
            pg.evaluate("() => { const c = document.getElementById('mLensCue'); c.checked = false; c.dispatchEvent(new Event('change')); }")
            assert pg.is_hidden("#lensCue") and pg.evaluate("studio.prefs().lensCue") is False
            go(3)
            assert pg.is_hidden("#lensCue")
            pg.evaluate("() => { const c = document.getElementById('mLensCue'); c.checked = true; c.dispatchEvent(new Event('change')); }")
            assert pg.is_visible("#lensCue")
            # never in the stage (the video)
            assert pg.evaluate("(() => { const f = document.getElementById('stageFrame'); const d = f && f.contentDocument; return !d || !d.getElementById('lensCue'); })()")
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
