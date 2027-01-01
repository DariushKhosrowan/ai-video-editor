"""Phase 1.3 — Stage-side history foundation (stage/history-core.js) and its Python twin (history/stage_math.py).

Parity is checked by running the real JS files in node (vm sandbox) on the same inputs as Python:
* easing tokens, viewport / camera transform: bit-identical where only + - * / are involved (power eases,
  transform, clamp); within 1e-12 where libm functions are involved (sine ease, geometric zoom: cos / exp / log)
* seeded randomness: key derivation + Stage.fx.rngFor draws are bit-identical
* each easing token's curve equals the GSAP ease it maps to (vendor/gsap.min.js parseEase) within 1e-12
The optional browser test loads the history_map template in the real stage.html (Playwright) and compares the camera.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir.history import contract as C
from khordegir.history import determinism as D
from khordegir.history import stage_export as X
from khordegir.history import stage_math as M

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "khordegir"
STAGE = PKG / "stage"
TPL = PKG / "templates" / "history_map"
SMOKE = ROOT / "examples" / "history-stage-smoke"
TOL = 1e-12
PURE_TOKENS = [t for t, g in C.EASE_TOKENS.items() if g.startswith("power") or g == "none"]  # no libm calls

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

GRID = [i / 64 for i in range(65)] + [0.1, 0.2, 0.3, 1 / 3, 0.49999, 0.5, 0.50001, 2 / 3, 0.7, 0.9, 0.999, -0.5, 1.5]
VIEWPORTS = [(1920, 1080), (1080, 1920), (1080, 1080), (1280, 720)]
CAMS = [{"x": 0.5, "y": 0.5, "zoom": 1}, {"x": 0.42, "y": 0.6, "zoom": 1.6}, {"x": 0.0, "y": 1.0, "zoom": 3.3},
        {"x": 0.97, "y": 0.03, "zoom": 8.5}, {"x": 0.3, "y": 0.7, "zoom": 0.4}]
POINTS = [(0, 0), (1, 1), (0.4, 0.62), (0.123456789, 0.987654321), (0.5, 0.5)]
MOVE = {"from": {"x": 0.5, "y": 0.5, "zoom": 1}, "to": {"x": 0.42, "y": 0.6, "zoom": 1.6}, "at_s": 0.3, "duration_s": 2.2,
        "ease": "slow_in_out"}
TIMES = [i / 30 for i in range(0, 151, 7)] + [0.3, 2.5, 4.99]
SLIDES = [({"_seed": "history-stage-smoke:7:1", "seed": 3}, "paper"),
          ({"_seed": "a:b:c:-2:12", "seed": 17.9}, "route.main"),
          ({"_seed": "خرده‌گیر:0:4"}, "place.x"),
          ({"_num": 5, "seed": True}, "")]


def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


def _fx_rng_source() -> str:
    src = (STAGE / "fx.js").read_text(encoding="utf-8")
    h = re.search(r"function hash\(str\) \{.*?\n  \}\n", src, re.S).group(0)
    m = re.search(r"function mulberry32\(a\) \{.*?\n  \}\n", src, re.S).group(0)
    return h + m


def _js_harness(body: str) -> str:
    """history-contract.js + history-core.js in a vm sandbox whose Stage.fx.rngFor is fx.js's own code."""
    files = json.dumps([str(STAGE / "history-contract.js"), str(STAGE / "history-core.js")])
    return (
        "const vm=require('vm'),fs=require('fs');"
        "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL};sb.window=sb;"
        + _fx_rng_source()
        + "sb.Stage={fx:{rngFor:(k)=>mulberry32(hash(String(k)))}};vm.createContext(sb);"
        + f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
        + "const H=sb.Stage.history;"
        + body
    )


# ------------------------------------------------------------------------------------------- generated contract
def test_stage_contract_file_is_current_and_mirrors_python():
    ok, msg = X.is_current()
    assert ok, msg
    p = X.stage_payload()
    assert p["engine_version"] == C.ENGINE_VERSION and p["contract_version"] == C.CONTRACT_VERSION
    assert p["ease_tokens"] == C.EASE_TOKENS and p["atlas_tokens"] == C.ATLAS_TOKENS
    assert [a["id"] for a in p["assets"]] == ["geo.ne50m.east_med", "illus.synthetic.caravanserai", "illus.synthetic.letter", "illus.synthetic.tablet",
                                           "map.synthetic.open_valley", "units.app6.neutral",
                                           "units.classical.achaemenid_greek"]  # sorted by id
    # no paths beyond the file; attribution / creator / license since Phase 5.1 (the evidence caption's credit line)
    assert all(set(a) <= set(X.ASSET_FIELDS) for a in p["assets"])


def test_engine_version_bumped_for_stage_core():
    assert C.parse_version(C.ENGINE_VERSION) >= (1, 2, 0)


def test_every_easing_token_has_a_curve_with_fixed_ends():
    assert set(M.EASES) == set(C.EASE_TOKENS)
    for tok in C.EASE_TOKENS:
        assert M.ease(tok, 0) == 0.0 and M.ease(tok, 1) == 1.0
        assert M.ease(tok, -3) == 0.0 and M.ease(tok, 9) == 1.0
        vals = [M.ease(tok, p) for p in [i / 100 for i in range(101)]]
        assert all(b >= a - 1e-15 for a, b in zip(vals, vals[1:])), tok  # monotone (no overshoot tokens in HSD 1.x)
    with pytest.raises(ValueError):
        M.ease("bouncy", 0.5)


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
@needs_node
def test_easing_parity_python_js_and_gsap():
    gsap = str(PKG / "vendor" / "gsap.min.js")
    js = _js_harness(
        f"const g={{console,setTimeout,clearTimeout}};g.window=g;g.self=g;vm.createContext(g);"
        f"vm.runInContext(fs.readFileSync({json.dumps(gsap)},'utf8'),g);"
        f"const grid={json.dumps(GRID)};const out={{}};"
        "for(const tok of H.easeTokens){const ge=g.gsap.parseEase(H.gsapEase(tok));"
        "out[tok]={h:grid.map(p=>H.ease(tok,p)),g:grid.map(p=>ge(Math.min(1,Math.max(0,p))))};}"
        "console.log(JSON.stringify(out));"
    )
    out = _node(js)
    assert set(out) == set(C.EASE_TOKENS)
    for tok, row in out.items():
        py = [M.ease(tok, p) for p in GRID]
        if tok in PURE_TOKENS:
            assert row["h"] == py, tok  # bit-identical
        else:
            assert max(abs(a - b) for a, b in zip(row["h"], py)) <= TOL, tok
        assert max(abs(a - b) for a, b in zip(row["g"], py)) <= TOL, f"{tok} differs from GSAP {C.EASE_TOKENS[tok]}"
    assert PURE_TOKENS  # at least the power eases are checked bit-exactly


@needs_node
def test_transform_and_camera_parity():
    js = _js_harness(
        f"const vps={json.dumps(VIEWPORTS)},cams={json.dumps(CAMS)},pts={json.dumps(POINTS)},"
        f"move={json.dumps(MOVE)},times={json.dumps(TIMES)};const out=[];"
        "for(const [w,h] of vps){for(const fit of ['cover','contain']){const vp=H.viewport(w,h,1600,900,fit);"
        "const row={vp,cams:[],moves:[]};"
        "for(const c of cams){const cc=H.clampCamera(c,vp);row.cams.push({cc,m:H.mapMatrix(cc,vp),"
        "to:pts.map(([u,v])=>H.toViewport(u,v,cc,vp)),back:pts.map(([u,v])=>{const xy=H.toViewport(u,v,cc,vp);return H.fromViewport(xy[0],xy[1],cc,vp);})});}"
        "for(const t of times) row.moves.push(H.cameraAt(t,move,vp));out.push(row);}}"
        "console.log(JSON.stringify(out));"
    )
    out = _node(js)
    k = 0
    for w, h in VIEWPORTS:
        for fit in ("cover", "contain"):
            row = out[k]
            k += 1
            vp = M.viewport(w, h, 1600, 900, fit)
            assert row["vp"] == vp
            for c, jc in zip(CAMS, row["cams"]):
                cc = M.clamp_camera(c, vp)
                assert jc["cc"] == cc  # bit-identical
                assert jc["m"] == M.map_matrix(cc, vp)
                assert jc["to"] == [list(M.to_viewport(u, v, cc, vp)) for u, v in POINTS]
                assert jc["back"] == [list(M.from_viewport(*M.to_viewport(u, v, cc, vp), cc, vp)) for u, v in POINTS]
                for (u, v), (bu, bv) in zip(POINTS, jc["back"]):
                    assert abs(bu - u) < 1e-12 and abs(bv - v) < 1e-12  # round trip
            for t, jm in zip(TIMES, row["moves"]):
                pm = M.camera_at(t, MOVE, vp)
                for key in ("x", "y", "zoom"):
                    assert abs(jm[key] - pm[key]) <= TOL, (w, h, fit, t, key)
    assert k == len(out)


@needs_node
def test_seeded_randomness_parity_through_stage_fx():
    js = _js_harness(
        f"const sl={json.dumps([s for s, _ in SLIDES])},sc={json.dumps([c for _, c in SLIDES])};"
        "console.log(JSON.stringify(sl.map((s,i)=>{const r=H.rng(s,sc[i]);"
        "return [H.seedKeyForSlide(s,sc[i]),...Array.from({length:6},()=>r())];})));"
    )
    out = _node(js)
    for (slide, scope), row in zip(SLIDES, out):
        key = M.seed_key_for_slide(slide, scope)
        assert row[0] == key
        r = D.rng_for(key)
        assert row[1:] == [r() for _ in range(6)]
    assert M.seed_key_for_slide(SLIDES[0][0], "paper") == D.seed_key("history-stage-smoke", 1, 3, "paper")


@needs_node
def test_asset_lookup_is_registry_only_and_exact():
    js = _js_harness(
        "const a=H.asset('map.synthetic.open_valley'),b=H.asset('map.synthetic.open-valley'),c=H.asset('https://x/y.svg');"
        "console.log(JSON.stringify({a,b,c,ids:H.assetIds}));"
    )
    out = _node(js)
    assert out["ids"] == ["geo.ne50m.east_med", "illus.synthetic.caravanserai", "illus.synthetic.letter", "illus.synthetic.tablet",
                          "map.synthetic.open_valley", "units.app6.neutral", "units.classical.achaemenid_greek"]
    assert out["a"]["asset"]["sha256"] == "e2e0f57d344451f53933835ba264d8c0f1a8bbfa99c13b6a77133eabf669e926"
    assert out["a"]["url"].endswith("../assets/history/synthetic/open-valley.svg")
    assert "never substituted" in out["b"]["error"] and "error" in out["c"]


# ------------------------------------------------------------------------------------------- determinism hygiene
@pytest.mark.parametrize("path", [STAGE / "history-core.js", TPL / "template.js"])
def test_no_clock_or_unseeded_randomness(path):
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8"), flags=re.S)
    for bad in ("Math.random", "Date.now", "new Date", "performance.now", "fetch(", "http://", "https://"):
        assert bad not in src, f"{path.name} uses {bad}"


def test_stage_pages_load_history_core_after_fx():
    for page in (STAGE / "stage.html", PKG / "live_ui" / "stage.html", PKG / "obs_stage" / "index.html"):
        s = page.read_text(encoding="utf-8")
        i_fx, i_hc, i_core = s.find("fx.js"), s.find("history-contract.js"), s.find("history-core.js")
        assert 0 < i_fx < i_hc < i_core, page


# ------------------------------------------------------------------------------------------- template + lint
def test_history_map_template_is_flagged_and_indexed():
    schema = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    assert schema["name"] == "history_map" and schema["history_scene"] is True
    assert 'name: "history_map"' in (TPL / "template.js").read_text(encoding="utf-8")
    assert '"name": "history_map"' in (PKG / "templates" / "_index.js").read_text(encoding="utf-8")


def test_smoke_example_and_schema_example_lint_clean(tmp_path):
    from khordegir.lint import lint_video
    smoke = tmp_path / "smoke"  # lint writes script.md next to video.yaml: lint a copy, never the checked-in folder
    smoke.mkdir()
    shutil.copy(SMOKE / "video.yaml", smoke / "video.yaml")
    assert [i for i in lint_video(smoke) if i[1] != "INFO"] == []
    schema = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    doc = (SMOKE / "video.yaml").read_text(encoding="utf-8").split("slides:")[0]
    import yaml
    (tmp_path / "ex").mkdir()
    (tmp_path / "ex" / "video.yaml").write_text(doc + yaml.safe_dump({"slides": [schema["example"]]}, allow_unicode=True),
                                         encoding="utf-8")
    assert [i for i in lint_video(tmp_path / "ex") if i[1] == "ERROR"] == []


def test_camera_issues():
    assert M.camera_issues(MOVE) == []
    assert M.camera_issues(None) == []
    bad = {"from": {"x": 1.2, "zoom": 0.5}, "to": {"x": 0.5, "q": 1}, "at_s": -1, "duration_s": 99, "ease": "elastic", "spin": 1}
    msgs = " | ".join(m for _, m in M.camera_issues(bad))
    for frag in ("unknown key 'spin'", "camera.from.x", "camera.from.zoom", "unknown key 'q'", "camera.at_s",
                 "camera.duration_s", "camera.ease 'elastic'"):
        assert frag in msgs
    assert M.camera_issues("zoom in") and M.camera_issues({"from": 3})


def test_camera_math_properties():
    vp = M.viewport(1920, 1080, 1600, 900)
    assert vp["base"] == 1.2  # 1600x900 covers 1920x1080 exactly
    assert M.clamp_camera({"x": 0.1, "y": 0.9, "zoom": 1}, vp) == {"x": 0.5, "y": 0.5, "zoom": 1.0}
    c = M.clamp_camera({"x": 0.0, "y": 1.0, "zoom": 2}, vp)
    assert c == {"zoom": 2.0, "x": 0.25, "y": 0.75}  # view edge sits exactly on the map edge
    assert M.camera_at(0.0, MOVE, vp) == M.clamp_camera(MOVE["from"], vp)
    end = M.camera_at(2.5, MOVE, vp)
    assert abs(end["zoom"] - 1.6) < 1e-12 and end["x"] == 0.42 and end["y"] == 0.6
    mid = M.camera_at(0.3 + 1.1, MOVE, vp)
    assert abs(mid["zoom"] - math.sqrt(1.6)) < 1e-12  # geometric zoom: half way in time = half way in log-zoom


# ------------------------------------------------------------------------------------------- real browser (optional)
def test_real_stage_camera_matches_python():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(SMOKE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(re.compile(r"^https?://"), lambda r: r.abort())  # no network at runtime
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            info = page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                                 [slide, proj["theme"]])
            cams = page.evaluate("ts => ts.map(t => { Stage.seek(t); return Stage._historyCam; })", TIMES)
            b.close()
    except Exception as exc:  # Chromium not installed for Playwright
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert abs(info["duration"] - 5.0) < 1e-9
    assert len(cams) == len(TIMES) and all(isinstance(c, dict) for c in cams)
    vp = M.viewport(1920, 1080, 1600, 900)
    for t, jc in zip(TIMES, cams):
        pc = M.camera_at(t, MOVE, vp)
        for k in ("x", "y", "zoom"):
            assert abs(jc[k] - pc[k]) <= TOL
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []
