"""Calm cinema (edit_style: calm — PRINCIPLES.md → "Calm cinema"): calm but alive. Slow eased camera moves end-to-end over
each shot (push-ins onto a focal detail, full traverses), 2–3 cross-dissolving shots per beat (photos or muted PD/CC clips),
gentle rotating transitions through the outgoing frame, ambient life, chapter cards — and lint WARNs when an episode
breaks the rules. Legacy / fast formats keep their capped motion."""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import calm as CALM  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402
from khordegir.project import PKG_DIR, load_project  # noqa: E402

EPISODE = ROOT / "videos" / "medieval-christmas-en"
CALM_JS = (PKG_DIR / "stage" / "calm.js").read_text(encoding="utf-8")


def _js_list(name: str) -> list:
    m = re.search(rf"K\.{name}\s*=\s*\[([^\]]+)\]", CALM_JS)
    assert m, name
    return re.findall(r'"([^"]+)"', m.group(1))


def test_vocabulary_in_sync_between_engine_and_rules():
    assert tuple(_js_list("MOVES")) == CALM.MOVES
    assert tuple(_js_list("TRANSITIONS")) == CALM.TRANSITIONS
    assert tuple(_js_list("AMBIENT")) == CALM.AMBIENT
    assert tuple(_js_list("ROTATION")) == CALM.ROTATION
    for t in ("traverse-left", "traverse-right", "traverse-up"):
        assert t in CALM.MOVES


def test_engine_is_wired_everywhere_and_legacy_cap_unchanged():
    for html in ("stage/stage.html", "obs_stage/index.html", "editor/index.html", "live_ui/stage.html"):
        assert "calm.js" in (PKG_DIR / html).read_text(encoding="utf-8"), html
    core = (PKG_DIR / "stage" / "core.js").read_text(encoding="utf-8")
    assert "S.calm.capture(stage, slide)" in core and "S.calm.apply(" in core and "S._mediaWait" in core
    mt = (PKG_DIR / "stage" / "motion-tokens.js").read_text(encoding="utf-8")
    assert "const STAGE_ZOOM_CAP = 1.06;" in mt and "CALM_ZOOM_CAP" in mt   # the calm cap is its own token
    for tpl in ("photo_beat", "viral_podcast"):
        js = (PKG_DIR / "templates" / tpl / "template.js").read_text(encoding="utf-8")
        assert "Stage.calm.isOn(s)" in js and "Stage.capZoom(" in js       # legacy path keeps the 1.06 cap
    assert "Stage.calm.isOn(slide)" in (PKG_DIR / "obs_stage" / "obs-stage.js").read_text(encoding="utf-8")


def test_medieval_christmas_is_calm_cinema_and_lints_clean():
    # the authenticity WARNs (PRINCIPLES #26–#30, 2026-12-25) are newer than this episode and soft by design
    issues = [i for i in lint_video(EPISODE) if not i[2].startswith("authenticity:")]
    assert [i for i in issues if i[1] in ("ERROR", "WARN")] == [], issues
    proj = load_project(EPISODE, auto_lipsync=False)
    slides = proj["slides"]
    assert all(s.get("edit_style") == "calm" for s in slides)
    moves, last = [], None
    for s in slides:
        shots = CALM.beat_shots(s)
        assert len(shots) >= 2 and 7.0 <= s["duration"] / len(shots) <= 15.0
        assert s.get("ambient")
        m = [x["_move"] for x in shots]
        assert last != m[0] and all(a != b for a, b in zip(m, m[1:]))
        last = m[-1]
        moves += m
    assert {"traverse-right", "traverse-left", "traverse-up"} <= set(moves)
    assert sum(1 for s in slides for x in CALM.beat_shots(s) if x["_video"]) >= 4      # PD/CC clips
    assert sum(1 for s in slides if s.get("chapter_card")) == 5
    assert len({s.get("transition") for s in slides}) >= 5                              # the whole gentle set
    lic = (EPISODE / "img" / "LICENSES.md").read_text(encoding="utf-8")
    assert "Content ID" in lic and "clip-hearth-fire.webm" in lic


def _calm_project(tmp_path: Path, slides, **top) -> Path:
    vdir = tmp_path / "calm-ep"
    (vdir / "img").mkdir(parents=True, exist_ok=True)
    shutil.copy(EPISODE / "img" / "wm-bruegel-mill.jpg", vdir / "img" / "a.jpg")
    shutil.copy(EPISODE / "img" / "wm-holly-snow.jpg", vdir / "img" / "b.jpg")
    (vdir / "img" / "LICENSES.md").write_text("- `a.jpg` — test\n- `b.jpg` — test\n", encoding="utf-8")
    doc = {"title": "T | Calm History for Bedtime", "theme": "mazda-media", "presenter": "hidden", "edit_style": "calm", "slides": slides}
    doc.update(top)
    (vdir / "video.yaml").write_text(json.dumps(doc), encoding="utf-8")
    return vdir


def test_lint_warns_when_a_calm_episode_breaks_the_rules(tmp_path):
    good = {"template": "viral_podcast", "act": 1, "say": "x " * 40, "duration": 22, "photo": "img/a.jpg", "ambient": ["snow"],
            "shots": [{"photo": "img/a.jpg", "move": "push-in"}, {"photo": "img/b.jpg", "move": "pan-left"}]}
    bad = [
        dict(good),
        {"template": "viral_podcast", "act": 1, "say": "y " * 60, "duration": 30, "photo": "img/a.jpg", "motion": "static",
         "text": "Big words", "transition": "whip-pan"},                                   # one 30 s still hold, text, whip
        dict(good, act=2, shots=[{"photo": "img/b.jpg", "move": "pan-left"}, {"photo": "img/a.jpg", "move": "pan-left", "zoom": 1.5}]),
        dict(good, act=2, sfx=[{"type": "whoosh"}], shots=[{"photo": "img/a.jpg", "move": "tilt-up"}, {"video": "img/clips/none.webm"}]),
    ]
    msgs = [f"{n}:{lvl}:{m}" for n, lvl, m in lint_video(_calm_project(tmp_path, bad))]
    text = "\n".join(msgs)
    assert "2:WARN:calm cinema: one picture holds ~30 s" in text
    assert "holds still" in text and "on-screen text" in text and "not in the gentle set" in text
    assert "no ambient layer" in text
    assert "3:WARN:calm cinema: first beat of a chapter has no `chapter_card:`" in text
    assert "repeats shot 1's move 'pan-left'" in text
    assert "only holds ~1.1" in text                                                       # 1920 px file asked for 1.5x
    assert "4:WARN:calm cinema: 'sfx'" in text and "4:ERROR:missing clip file 'img/clips/none.webm'" in text


def test_calm_episode_without_the_profile_gets_a_hint_and_new_calm_episodes_get_defaults(tmp_path):
    slide = {"template": "viral_podcast", "act": 1, "say": "x " * 30, "photo": "img/a.jpg"}
    vdir = _calm_project(tmp_path, [slide], music={"profile": "sleep"})
    doc = json.loads((vdir / "video.yaml").read_text(encoding="utf-8"))
    doc.pop("edit_style")
    (vdir / "video.yaml").write_text(json.dumps(doc), encoding="utf-8")
    assert any("add `edit_style: calm`" in m for _, _, m in lint_video(vdir))
    d = CALM.apply_defaults({"chapters": [{"title": "ONE", "short": "One"}, {"title": "TWO", "short": "Two"}],
                             "slides": [{"act": 1}, {"act": 1}, {"act": 2}]})
    assert d["edit_style"] == "calm" and d["transition"] == "auto" and d["film_grain"] is True
    assert d["slides"][2]["chapter_card"] == {"number": "II", "title": "Two"} and d["slides"][2]["transition"] == "dip-warm"
    assert all(s.get("ambient") for s in d["slides"])


def test_shots_and_clips_resolve_for_the_stage(tmp_path):
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EPISODE, auto_lipsync=False)
    s5 = _prepare_stage_slide(proj["slides"][4], "16:9")
    vids = [x for x in s5["shots"] if "video" in x]
    assert vids and vids[0]["video"].startswith("file://") and vids[0]["video"].endswith(".webm")
    assert all(not k.startswith("_") for x in s5["shots"] for k in x)


def _stage(p):
    br = p.chromium.launch(headless=True)
    page = br.new_page(viewport={"width": 1920, "height": 1080})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    page.goto((PKG_DIR / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    return br, page


def test_stage_moves_dissolves_transitions_and_cards():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EPISODE, auto_lipsync=False)
    s2, s3 = proj["slides"][1], proj["slides"][2]          # beat 3: chapter card + dip to warm black
    errors = []
    with pw.sync_playwright() as p:
        try:
            br, page = _stage(p)
        except Exception as exc:  # pragma: no cover - chromium missing
            pytest.skip(f"chromium unavailable: {exc}")
        page.on("pageerror", lambda e: errors.append(str(e)))
        load = "async ([s, th]) => await Stage.load(s, { theme: th, format: '16:9', fps: 30 })"
        seek = "async t => { Stage.seek(t); await Stage.mediaReady(); }"
        info2 = page.evaluate(load, [_prepare_stage_slide(s2, "16:9"), proj["theme"]])
        assert info2["calm"]["shots"] == ["photo:pan-left", "photo:traverse-right"]
        tf = "() => [...document.querySelectorAll('#stage .calm-shot')].map(w => [w.style.opacity, w.querySelector('.calm-media').style.transform])"
        page.evaluate(seek, 0.5)
        a = page.evaluate(tf)
        page.evaluate(seek, s2["duration"] / 2)               # half-way: the two shots cross-dissolve
        b = page.evaluate(tf)
        page.evaluate(seek, s2["duration"] - 0.05)
        c = page.evaluate(tf)
        assert a[0][1] != b[0][1]                              # shot 1 moves
        assert 0.2 < float(b[1][0]) < 0.8 and c[1][0] in ("1", "1.0000")      # the cross-dissolve is under way mid-beat
        tx = lambda s: float(re.search(r"translate3d\((-?[\d.]+)px", s).group(1))  # noqa: E731
        assert abs(tx(c[1][1]) - tx(b[1][1])) > 400           # the traverse travels across the painting
        info3 = page.evaluate(load, [_prepare_stage_slide(s3, "16:9"), proj["theme"]])
        assert info3["calm"]["transition"] == "dip-warm" and info3["calm"]["card"] is True
        page.evaluate(seek, 0.6)
        assert page.evaluate("() => getComputedStyle(document.querySelector('#stage > .calm-ghost')).display") != "none"
        page.evaluate(seek, 3.0)
        assert page.evaluate("() => getComputedStyle(document.querySelector('#stage > .calm-ghost')).display") == "none"
        page.evaluate(seek, 5.0)
        assert float(page.evaluate("() => document.querySelector('#stage .calm-card').lastChild.style.opacity")) > 0.9
        assert page.evaluate("() => !!document.querySelector('#stage .calm-particles')")      # snow
        # a beat with a muted clip: the video frame is seeked deterministically
        s5 = proj["slides"][4]
        page.evaluate(load, [_prepare_stage_slide(s5, "16:9"), proj["theme"]])
        page.evaluate(seek, s5["duration"] - 1)
        vt = page.evaluate("() => { const v = document.querySelector('#stage video.calm-video'); return v ? [v.muted, v.currentTime, v.readyState] : null; }")
        assert vt and vt[0] is True and vt[1] > 1 and vt[2] >= 2
        br.close()
    assert not errors, errors
