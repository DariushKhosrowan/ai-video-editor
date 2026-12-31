"""Phase 5.2: annotations on images and documents (HSD 1.13, engine 1.14.0, history/annotate.py, history_evidence).

* honest texts: an interpretation says so on its callout / inset; low / disputed / unknown certainty is said;
* plan: marks inside the image, callouts and insets inside the safe frame, never over the provenance tag, the caption,
  a strip or another callout on screen at the same time; leaders never cross a text box; strips inside the image;
* schedule / progress: reveal draws the mark then the label, hide fades; untargeted annotations show with the image;
* lint: geometry outside the image, an annotation on an image without an evidence record, an uncited claim, a mark
  over the provenance tag, event targets / duplicates / order / slide end, contract version, dropped callouts;
* Python ↔ JS (template.js Stage.history.annotations) plans and progress bit-identical at 16:9, 9:16 and 1:1;
* the real stage draws marks, labels, strip and inset under the tag at 16:9 and 9:16, nothing wraps;
* the 5.1 example (no annotations) builds no annotation layer; the example `history-annotations` lints clean;
* content-aware placement: every still asset has a current content map (data/content-maps.json, by sha256), busy()
  measures it, a callout that must sit on the image takes the quietest free place (ring slots, then the grid search),
  a stale / missing map and a callout over busy content are linted; Python ↔ JS busy() and plans bit-identical.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from khordegir.history import annotate as AN
from khordegir.history import evidence as EV
from khordegir.history.labels import MARGIN, _hit
from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
TEMPLATE = ROOT / "khordegir" / "templates" / "history_evidence" / "template.js"
EX = ROOT / "examples" / "history-annotations"
EX51 = ROOT / "examples" / "history-evidence"
SIZES = ((1920, 1080), (1080, 1920), (1080, 1080))

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _doc(ex=EX):
    return yaml.safe_load((ex / "video.yaml").read_text(encoding="utf-8"))


def _reg():
    return load_registry_file(BUILTIN_REGISTRY, verify_hash=True)


def _asset(aid):
    return AN.asset_view(_reg(), aid)


def _variants():
    """The example's slides plus variants: every shape, interpretation / certainty texts, untargeted annotations,
    a long label (cut), a wide detail (zoom capped), a translation without transcription."""
    base = _doc()["slides"]
    out = [copy.deepcopy(s) for s in base]
    s = copy.deepcopy(base[0])
    s.pop("events")
    for a in s["evidence_annotations"]:
        a["certainty"] = "disputed"
    s["evidence_annotations"][2]["label"] = "A very long description of a pack animal " + "and its load " * 12
    out.append(s)
    s = copy.deepcopy(base[1])
    s["evidence_annotations"][0].pop("transcription")
    s["evidence_annotations"][3]["box"] = [0.05, 0.6, 0.9, 0.3]
    s["evidence_annotations"][3]["zoom"] = 4
    s["evidence_annotations"][1]["certainty"] = "low"
    s["events"] = [e for e in s["events"] if e["action"] == "reveal_annotation"]
    out.append(s)
    # crowded: every annotation of both beats on screen together with longer labels (the content-aware search and
    # its busy fallback)
    s = copy.deepcopy(base[0])
    s.pop("events")
    for a in s["evidence_annotations"]:
        a["label"] = a["label"] + " (on screen with all the others)"
    out.append(s)
    return out


def _all_plans():
    for s in _variants():
        a = _asset(EV.record(s)["asset_ref"])
        for w, h in SIZES:
            yield s, w, h, AN.plan(s, a, w, h)


# ------------------------------------------------------------------------------------------------ texts
def test_qualifier_says_what_is_interpretation_and_how_certain():
    assert AN.qualifier({"reading": "interpretation", "certainty": "medium"}) == "interpretation"
    assert AN.qualifier({"reading": "interpretation", "certainty": "low"}) == "interpretation, uncertain"
    assert AN.qualifier({"reading": "interpretation", "certainty": "disputed"}) == "interpretation, disputed"
    assert AN.qualifier({"reading": "observation", "certainty": "high"}) == ""
    assert AN.qualifier({"certainty": "low"}) == "uncertain"
    assert AN.qualifier({"reading": "observation", "certainty": "unknown"}) == "unverified"
    assert AN.zoom_text(2.0) == "×2" and AN.zoom_text(1.6666) == "×1.7" and AN.zoom_text(2.25) == "×2.3"


def test_plan_callouts_and_insets_carry_the_qualifier():
    s = _doc()["slides"][0]
    p = AN.plan(s, _asset("illus.synthetic.caravanserai"), 1920, 1080)
    bales = [o for o in p["annotations"] if o["id"] == "an.bales"][0]
    assert bales["inset"]["placed"] and bales["inset"]["note"] == "interpretation, uncertain" and bales["dashed"]
    assert bales["color"] == "atlasRust"
    iwan = [o for o in p["annotations"] if o["id"] == "an.iwan"][0]
    assert iwan["label"]["text"] == "Central iwan, the main hall" and not iwan["dashed"]
    s2 = _doc()["slides"][1]
    p2 = AN.plan(s2, _asset("illus.synthetic.letter"), 1920, 1080)
    note = [o for o in p2["annotations"] if o["id"] == "an.note"][0]
    assert note["label"]["text"].endswith(" · interpretation") and note["label"]["tail"] == " · interpretation"


# ------------------------------------------------------------------------------------------------ plan geometry
def _inside(b, w, h, m):
    return b[0] >= m - 1e-9 and b[1] >= m - 1e-9 and b[0] + b[2] <= w - m + 1e-9 and b[1] + b[3] <= h - m + 1e-9


def test_plan_marks_inside_image_and_nothing_overlaps_on_screen_together():
    n_placed = 0
    for s, w, h, p in _all_plans():
        ix, iy, iw, ih = p["image"]
        boxes = []
        for o in p["annotations"]:
            b = o["mark"]["bbox"]
            assert b[0] >= ix - 1e-6 and b[1] >= iy - 1e-6 and b[0] + b[2] <= ix + iw + 1e-6 and b[1] + b[3] <= iy + ih + 1e-6
            assert not _hit(b, p["tag_box"]), (o["id"], w, h)
            sp = AN.window_span(o["window"])
            if o["strip"]:
                sb = o["strip"]["box"]
                assert sb[0] >= ix and sb[1] >= iy and sb[0] + sb[2] <= ix + iw + 1e-9 and sb[1] + sb[3] <= iy + ih + 1e-9
                boxes.append((sb, sp, o["id"]))
            for key in ("label", "inset"):
                it = o[key]
                if it and it["placed"]:
                    n_placed += 1
                    assert _inside(it["box"], w, h, MARGIN * p["k"]), (o["id"], key, w, h)
                    assert not _hit(it["box"], p["tag_box"]) and not (p["caption_box"] and _hit(it["box"], p["caption_box"]))
                    if o["leader"] is not None:
                        assert not AN._seg_hits(o["leader"], p["tag_box"])
                    boxes.append((it["box"], sp, o["id"]))
        for i, (a, sa, ia) in enumerate(boxes):
            for b, sb, ib in boxes[i + 1:]:
                if AN._meet(sa, sb):
                    assert not _hit(a, b), (ia, ib, w, h)
    assert n_placed > 40


def test_example_places_every_callout_and_inset_at_both_formats():
    reg = _reg()
    for s in _doc()["slides"]:
        a = AN.asset_view(reg, EV.record(s)["asset_ref"])
        for w, h in ((1920, 1080), (1080, 1920)):
            p = AN.plan(s, a, w, h)
            for o in p["annotations"]:
                it = o["inset"] or o["label"]
                assert it["placed"] and not it["cut"], (o["id"], w, h)


def test_plan_without_annotations_is_the_51_plan():
    s = _doc(EX51)["slides"][0]
    a = _asset("illus.synthetic.caravanserai")
    p = AN.plan(s, a, 1920, 1080)
    e = EV.plan(s, a, 1920, 1080)
    assert p["annotations"] == [] and p["image"] == e["image"] and p["tag_box"] == e["tag_box"]


def test_detail_zoom_capped_and_shrunk_to_fit():
    s = _variants()[3]   # the letter variant (wide detail, zoom 4)
    p = AN.plan(s, _asset("illus.synthetic.letter"), 1920, 1080)
    d = [o for o in p["annotations"] if o["id"] == "an.payment"][0]["inset"]
    assert d["zoom"] < 4 and d["zoom_text"] == AN.zoom_text(d["zoom"])


# ------------------------------------------------------------------------------------------------ time
def test_schedule_and_progress():
    s = _doc()["slides"][1]
    sch = AN.schedule(s)
    assert sch["an.line2"] == {"reveal": [1.2, 1.2], "hide": [4.2, 0.6]}
    assert sch["an.seal"]["hide"] is None
    pr = AN.progress(sch["an.line2"], 1.2)
    assert pr == {"mark": 0.0, "label": 0.0, "hide": 0.0}
    mid = AN.progress(sch["an.line2"], 1.2 + 0.6 * 1.2)
    assert mid["mark"] == 1.0 and 0 < mid["label"] < 1
    assert AN.progress(sch["an.line2"], 3.0)["label"] == 1.0
    assert AN.progress(sch["an.line2"], 5.0)["hide"] == 1.0
    assert AN.progress({"reveal": None, "hide": None}, 0.0) == {"mark": 1.0, "label": 1.0, "hide": 0.0}
    st = dict(s, events=[{"id": "e", "action": "reveal_annotation", "targets": ["an.note", "an.seal"], "at_s": 1,
                          "stagger_s": 0.5, "duration_s": 1}])
    sch = AN.schedule(st)
    assert sch["an.note"]["reveal"] == [1.0, 1.0] and sch["an.seal"]["reveal"] == [1.5, 1.0]
    assert sch["an.line2"]["reveal"] is None


# ------------------------------------------------------------------------------------------------ lint
def _lint(tmp_path, mut):
    from khordegir.lint import lint_video
    d = tmp_path / ("x" + str(len(list(tmp_path.iterdir())))) / EX.name
    shutil.copytree(EX, d)
    doc = _doc()
    mut(doc)
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return [(lvl, m) for no, lvl, m in lint_video(d) if lvl in ("ERROR", "WARN")]


def test_example_lints_clean(tmp_path):
    assert _lint(tmp_path, lambda d: None) == []


def _an(d, i, j=0):
    return d["slides"][i]["evidence_annotations"][j]


def test_lint_geometry_outside_the_image(tmp_path):
    def errs(mut):
        return [m for lvl, m in _lint(tmp_path, mut) if lvl == "ERROR"]

    assert any("outside the image bounds" in m for m in errs(lambda d: _an(d, 0).update({"box": [0.9, 0.1, 0.2, 0.1]})))
    assert any("outside the image bounds" in m for m in errs(lambda d: _an(d, 0, 2).update({"point": [1.2, 0.5]})))
    assert any("outside the image bounds" in m for m in errs(lambda d: _an(d, 0, 1)["points"].append([0.5, -0.1])))
    # a circle near the bottom: inside horizontally, but r × (width / height) reaches below the image
    assert any("circle reaches outside" in m for m in errs(lambda d: _an(d, 1, 2).update({"point": [0.5, 0.95], "r": 0.1})))
    e = errs(lambda d: _an(d, 0).update({"point": [0.5, 0.5]}))
    assert any("point is not used by a box annotation" in m for m in e)
    e = errs(lambda d: _an(d, 0, 2).pop("point"))
    assert any("a point annotation needs point" in m for m in e)
    e = errs(lambda d: _an(d, 0).update({"zoom": 2}))
    assert any("zoom is used by a detail annotation only" in m for m in e)
    e = errs(lambda d: _an(d, 0, 3).update({"zoom": 9}))
    assert any("zoom must be in" in m for m in e)
    e = errs(lambda d: _an(d, 0).update({"shape": "arrow"}))
    assert any("invalid shape 'arrow'" in m for m in e)
    e = errs(lambda d: _an(d, 0).update({"callout": "far"}))
    assert any("invalid callout 'far'" in m for m in e)


def test_lint_annotation_needs_an_evidence_record_and_a_citation(tmp_path):
    def errs(mut):
        return [m for lvl, m in _lint(tmp_path, mut) if lvl == "ERROR"]

    e = errs(lambda d: _an(d, 0).update({"record": "illus.synthetic.caravanserai"}))
    assert any("not an evidence record of this scene" in m for m in e)     # an asset id is not an evidence record
    e = errs(lambda d: _an(d, 0).pop("source_refs"))
    assert any("uncited claim in annotation 'an.iwan'" in m for m in e)
    e = errs(lambda d: _an(d, 1).update({"source_refs": []}))
    assert any("uncited claim" in m and "transcription" in m and "translation" in m for m in e)
    w = [m for lvl, m in _lint(tmp_path, lambda d: _an(d, 1).pop("credit")) if lvl == "WARN"]
    assert any("should say whose it is" in m for m in w)
    e = errs(lambda d: d["history"].update({"contract": "hsd/1.12.0"}))
    assert any("evidence_annotations" in m and "1.13" in m for m in e)
    assert any("reveal_annotation" in m and "1.13" in m for m in e)


def test_lint_events_and_timing(tmp_path):
    def errs(mut):
        return [m for lvl, m in _lint(tmp_path, mut) if lvl == "ERROR"]

    e = errs(lambda d: d["slides"][0]["events"][0].update({"target": "ev.courtyard"}))
    assert any("which is not an annotation" in m for m in e)
    e = errs(lambda d: d["slides"][0]["events"].append({"id": "e.dup", "action": "reveal_annotation", "target": "an.iwan",
                                                         "at_s": 3, "duration_s": 1}))
    assert any("already has a reveal_annotation" in m for m in e)
    e = errs(lambda d: d["slides"][1]["events"][2].update({"at_s": 1.5}))
    assert any("hidden before its reveal ends" in m for m in e)
    e = errs(lambda d: d["slides"][0]["events"][3].update({"at_s": 8.5}))
    assert any("after the slide" in m for m in e)
    e = errs(lambda d: d["slides"][0]["events"].append({"id": "e.x", "action": "highlight", "target": "an.iwan",
                                                         "at_s": 3, "duration_s": 1}))
    assert any("time it with reveal_annotation" in m for m in e)


def test_lint_mark_over_the_tag_and_dropped_callouts(tmp_path):
    e = [m for lvl, m in _lint(tmp_path, lambda d: _an(d, 0).update({"box": [0.01, 0.01, 0.2, 0.1]})) if lvl == "ERROR"]
    assert any("covers the provenance tag" in m for m in e)

    def crowd(d):
        s = d["slides"][0]
        s.pop("events")
        for i in range(14):
            s["evidence_annotations"].append({"id": f"an.c{i}", "record": "ev.courtyard", "shape": "point",
                                              "point": [0.5 + 0.01 * (i % 2), 0.6], "label": f"Crowded label {i}",
                                              "certainty": "low", "source_refs": ["src.editorial.annotations"]})
    w = [m for lvl, m in _lint(tmp_path, crowd) if lvl == "WARN"]
    assert any("has no free place" in m for m in w)

    def other(d):
        _an(d, 0)["record"] = "ev.other"
        d["slides"][0]["evidence"].append(dict(d["slides"][0]["evidence"][0], id="ev.other"))
    w = [m for lvl, m in _lint(tmp_path, other) if lvl == "WARN"]
    assert any("which this slide does not show" in m for m in w)


def test_lint_strips_together_and_marks_under_a_strip(tmp_path):
    def together(d):
        _an(d, 1, 1).update({"transcription": "vérifié", "credit": "editorial"})
        d["slides"][1]["events"] = [e for e in d["slides"][1]["events"] if e["id"] not in ("e.line2.off", "e.note.off")]
    w = [m for lvl, m in _lint(tmp_path, together) if lvl == "WARN"]
    assert any("are on screen together" in m for m in w)

    def under(d):
        _an(d, 1, 2).update({"point": [0.6, 0.86], "r": 0.08})
        d["slides"][1]["events"] = [e for e in d["slides"][1]["events"] if e["id"] != "e.line2.off"]
    w = [m for lvl, m in _lint(tmp_path, under) if lvl == "WARN"]
    assert any("lies under the transcription strip" in m for m in w)


def test_annotations_on_another_template_warn(tmp_path):
    from khordegir.lint import lint_video
    d = tmp_path / "hm"
    shutil.copytree(ROOT / "examples" / "history-map-layers", d)
    doc = yaml.safe_load((d / "video.yaml").read_text(encoding="utf-8"))
    doc["slides"][0]["evidence_annotations"] = []
    doc["slides"][0]["evidence_annotations"] = [{"id": "an.x", "record": "ev.x", "shape": "point", "point": [0.5, 0.5],
                                                 "label": "x", "certainty": "low"}]
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    msgs = [m for no, lvl, m in lint_video(d)]
    assert any("drawn by the history_evidence template only" in m for m in msgs)


def test_density_counts_annotation_reveals_as_shots():
    from khordegir.density import shot_count
    s = _doc()["slides"][0]
    assert shot_count(s) == 5
    assert shot_count(dict(s, events=[])) == 1


def test_fixture_generator_is_current():
    pytest.importorskip("fontTools")
    pytest.importorskip("brotli")
    r = subprocess.run([sys.executable, str(ROOT / "docs" / "historical-visual-system" / "tools" / "build_annotation_fixture.py"),
                        "--check"], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


# ------------------------------------------------------------------------------------------------ parity (node)
def _harness(body):
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js")] + [str(TEMPLATE)])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise,Infinity};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0},template:()=>{}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history;" + body)


def _clean(v):
    return json.loads(json.dumps(v, allow_nan=False))


@needs_node
def test_plan_and_progress_twin_bit_identical():
    cases = [{"s": s, "a": _asset(EV.record(s)["asset_ref"])} for s in _variants()]
    # the same slides on an asset whose content map is stale (sha256 differs): list-order placement on both sides
    cases += [{"s": c["s"], "a": dict(c["a"], sha256="0" * 64)} for c in cases[:2]]
    py = [[AN.plan(c["s"], c["a"], w, h) for w, h in SIZES] for c in cases]
    times = [0.0, 1.3, 1.9, 2.5, 4.4, 5.5, 6.9, 9.0]
    pyp = [[[AN.progress(o["window"], t) for t in times] for o in p[0]["annotations"]] for p in py]
    js = _harness(f"const C={json.dumps(cases)};const Z={json.dumps(SIZES)};const T={json.dumps(times)};"
                  "const P=C.map((c)=>Z.map(([w,h])=>H.annotations.plan(c.s,c.a,w,h)));"
                  "const Q=P.map((p)=>p[0].annotations.map((o)=>T.map((t)=>H.annotations.progress(o.window,t))));"
                  "process.stdout.write(JSON.stringify({P,Q}));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["P"] == _clean(py)
    assert out["Q"] == _clean(pyp)
    flat = [o for c in py for p in c for o in p["annotations"]]
    assert any(o["label"] and o["label"]["cut"] for o in flat)                  # the ellipsis path
    assert any(o["label"] and o["label"]["slot"] and o["label"]["slot"].startswith("P") for o in flat)   # paper slots
    assert any(o["label"] and o["label"]["slot"] and not o["label"]["slot"].startswith("P") for o in flat)
    assert any(o["inset"] and o["inset"]["placed"] for o in flat) and any(o["strip"] for o in flat)
    assert {o["shape"] for o in flat} == set(AN.SHAPES)
    assert any(o["label"] and o["label"]["slot"] == "Q" for o in flat)                 # the content-aware search
    assert any(o["label"] and o["label"]["busy"] > 0 for o in flat)


@needs_node
def test_seg_hits_twin():
    segs = [[0, 0, 10, 10], [0, 5, 10, 5], [5, -5, 5, 0], [-1, -1, -1, 20], [2, 2, 3, 3], [0, 0, 0, 0]]
    boxes = [[1, 1, 4, 4], [0, 5, 10, 2], [4, -1, 2, 1], [6, 6, 1, 1]]
    py = [[AN._seg_hits(s, b) for b in boxes] for s in segs]
    js = _harness(f"const S={json.dumps(segs)},B={json.dumps(boxes)};"
                  "process.stdout.write(JSON.stringify(S.map((s)=>B.map((b)=>H.annotations.segHits(s,b)))));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == py
    assert py[0][0] is True and py[3] == [False] * 4 and py[1][1] is False   # along an edge does not count


# ------------------------------------------------------------------------------------------------ real stage
def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    try:
        with pw.sync_playwright() as p:
            b = launch_chromium(p)
            try:
                return fn(b)
            finally:
                b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


PROBE = """() => {
  const g = document.querySelector('[data-evidence]');
  const layer = g && g.querySelector('[data-annotations]');
  const tag = g && g.querySelector('[data-provenance]');
  const r = (e) => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; };
  const labels = {}; document.querySelectorAll('[data-annotation-label]').forEach((e) => {
    labels[e.getAttribute('data-annotation-label')] = {box: r(e), op: +e.style.opacity, text: e.textContent,
      fits: e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1}; });
  const insets = {}; document.querySelectorAll('[data-annotation-inset]').forEach((e) => {
    insets[e.getAttribute('data-annotation-inset')] = {box: r(e), op: +e.style.opacity,
      fits: [...e.querySelectorAll('[data-inset-band] > div')].every((d) => d.scrollWidth <= d.parentElement.clientWidth + 1)}; });
  const strips = {}; document.querySelectorAll('[data-annotation-strip]').forEach((e) => {
    strips[e.getAttribute('data-annotation-strip')] = {box: r(e), op: +e.style.opacity,
      fits: e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1}; });
  const imgs = [...document.querySelectorAll('img')].every((i) => i.complete && i.naturalWidth > 0);
  return {layer: !!layer, under: !!(layer && tag && (layer.compareDocumentPosition(tag) & Node.DOCUMENT_POSITION_FOLLOWING)),
          inGroup: !!(layer && layer.parentElement === g), labels, insets, strips, imgs, st: Stage._historyAnnotations || null,
          marks: document.querySelectorAll('[data-annotation]').length};
}"""


def test_stage_draws_annotations_under_the_tag_at_16_9_and_9_16():
    doc = _doc()

    def go(b):
        res = []
        for fmt, (w, h) in (("16:9", (1920, 1080)), ("9:16", (1080, 1920))):
            for s in doc["slides"]:
                page = b.new_page(viewport={"width": w, "height": h})
                page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.route(re.compile(r"^https?://"), lambda r: r.abort())
                page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
                page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30})",
                              [s, doc["theme"], fmt])
                shots = {}
                for t in (0.5, 8.9):
                    page.evaluate("(t) => Stage.seek(t)", t)
                    shots[t] = page.evaluate(PROBE)
                res.append((fmt, w, h, s, shots, errors))
                page.close()
        return res

    for fmt, w, h, s, shots, errors in _run(go):
        assert errors == []
        p = AN.plan(s, _asset(EV.record(s)["asset_ref"]), w, h)
        early, late = shots[0.5], shots[8.9]
        assert late["layer"] and late["under"] and late["inGroup"] and late["imgs"]
        assert late["marks"] == len(p["annotations"])
        for o in p["annotations"]:
            if o["label"]:
                got = late["labels"][o["id"]]
                assert all(abs(a - b) < 0.6 for a, b in zip(got["box"], o["label"]["box"])), (fmt, o["id"])
                assert got["fits"] and got["text"] == o["label"]["text"]
                assert early["labels"][o["id"]]["op"] == 0
            if o["inset"]:
                got = late["insets"][o["id"]]
                assert all(abs(a - b) < 0.6 for a, b in zip(got["box"], o["inset"]["box"])) and got["fits"]
                assert got["op"] == 1
            if o["strip"]:
                assert late["strips"][o["id"]]["fits"]
        hidden = [o for o in p["annotations"] if o["window"]["hide"]]
        for o in hidden:
            assert late["st"][o["id"]]["label"] == 0          # hidden again at the end
        shown = [o for o in p["annotations"] if not o["window"]["hide"]]
        assert all(late["st"][o["id"]]["label"] == 1 for o in shown)


def test_stage_51_example_has_no_annotation_layer():
    doc = _doc(EX51)

    def go(b):
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
        page.route(re.compile(r"^https?://"), lambda r: r.abort())
        page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
        page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                      [doc["slides"][0], doc["theme"]])
        page.evaluate("() => Stage.seek(2)")
        out = page.evaluate("() => [document.querySelectorAll('[data-annotations]').length, "
                            "document.querySelector('[data-evidence]').children.length]")
        page.close()
        return out

    assert _run(go) == [0, 4]   # mount, image, neatline, tag — as in 5.1


# ------------------------------------------------------------------------------------------------ content maps
def _stills():
    reg = json.loads((ROOT / "khordegir" / "assets" / "history" / "registry.json").read_text(encoding="utf-8"))
    return [a for a in reg["assets"] if a.get("kind") in ("illustration", "photo", "document", "image", "scan")
            and str(a.get("format")).lower() in ("svg", "png", "jpg", "jpeg", "webp")]


def test_every_still_asset_has_a_current_content_map():
    assert _stills()
    for a in _stills():
        cm = AN.content_map(_asset(a["id"]))
        assert cm is not None, a["id"]
        assert len(cm["cells"]) == cm["rows"] and all(len(r) == cm["cols"] for r in cm["cells"])
        assert all(0 <= v <= 9 for r in cm["cells"] for v in r)
        assert cm["rows"] == int(cm["cols"] * a["dimensions"][1] / a["dimensions"][0] + 0.5)
    stale = dict(_asset("illus.synthetic.letter"), sha256="0" * 64)
    assert AN.content_map(stale) is None and AN.content_map(None) is None


def test_content_map_tool_is_current():
    pytest.importorskip("playwright.sync_api")
    r = subprocess.run([sys.executable, str(ROOT / "docs" / "historical-visual-system" / "tools" / "build_content_maps.py"),
                        "--check"], capture_output=True, text=True, timeout=300)
    if "Executable doesn't exist" in r.stderr or "playwright install" in r.stderr:
        pytest.skip("Playwright Chromium not installed")
    assert r.returncode == 0, r.stderr[-2000:]


def test_busy_measures_image_content():
    a = _asset("illus.synthetic.letter")
    cm = AN.content_map(a)
    img = [100.0, 50.0, 1200.0, 1500.0]   # 1 px per asset px
    assert AN.busy(cm, img, [100.0 + 150, 50.0 + 120, 300, 40]) == 0.0            # blank paper inside the border
    assert AN.busy(cm, img, [150.0 + 100, 50.0 + 440, 500, 40]) > AN.QUIET         # line 2 of the text
    assert AN.busy(cm, img, [1400.0, 50.0, 200, 40]) == 0.0                         # off the image
    assert AN.busy(None, img, [250.0, 490.0, 500, 40]) == 0.0                       # no map: no cost
    whole = AN.busy(cm, img, img)
    assert 0 < whole < 1


def _no_content(monkeypatch):
    monkeypatch.setattr(AN, "CONTENT", {})


def test_callouts_on_the_image_take_the_quietest_free_place(monkeypatch):
    """9:16 courtyard: no paper is free for the arcade callout (the tag, caption, inset and the iwan's label block it),
    so it sits on the image. With the content map it covers next to nothing; placed by list order alone (no map) it
    covered the arcade's own detail."""
    s = _doc()["slides"][0]
    a = _asset("illus.synthetic.caravanserai")
    cm = AN.content_map(a)
    p = AN.plan(s, a, 1080, 1920)
    arc = next(o for o in p["annotations"] if o["id"] == "an.arcade")
    assert arc["label"]["placed"] and _hit(arc["label"]["box"], p["image"])
    assert arc["label"]["busy"] <= AN.QUIET
    for w, h in SIZES:
        for o in AN.plan(s, a, w, h)["annotations"]:
            if o["label"] and o["label"]["placed"]:
                assert o["label"]["busy"] <= AN.QUIET, (w, h, o["id"])
                assert abs(AN.busy(cm, AN.plan(s, a, w, h)["image"], o["label"]["box"]) - o["label"]["busy"]) < 1e-12
    _no_content(monkeypatch)
    p0 = AN.plan(s, a, 1080, 1920)
    arc0 = next(o for o in p0["annotations"] if o["id"] == "an.arcade")
    assert arc0["label"]["placed"] and arc0["label"]["busy"] == 0.0     # no map: no measure, list order
    assert AN.busy(cm, p0["image"], arc0["label"]["box"]) > AN.QUIET        # … and it lands on busy content
    assert arc0["label"]["slot"] != "Q"


def test_without_a_content_map_the_grid_search_is_not_used(monkeypatch):
    _no_content(monkeypatch)
    for s, w, h, p in _all_plans():
        for o in p["annotations"]:
            if o["label"]:
                assert o["label"]["slot"] != "Q" and o["label"]["busy"] == 0.0
            if o["inset"]:
                assert o["inset"]["busy"] == 0.0


def test_lint_stale_content_map_and_busy_callout(tmp_path, monkeypatch):
    def crowd(d):
        s = d["slides"][0]
        s.pop("events")
        for a in s["evidence_annotations"]:
            a["label"] = "A much longer description of " + a["label"].lower() + " and everything around it"
    w = [m for lvl, m in _lint(tmp_path, crowd) if lvl == "WARN"]
    assert any("covers busy image content" in m or "has no free place" in m for m in w), w
    monkeypatch.setattr(AN, "CONTENT", {k: dict(v, sha256="0" * 64) for k, v in AN.CONTENT.items()})
    w2 = [m for lvl, m in _lint(tmp_path, lambda d: None) if lvl == "WARN"]
    assert any("content map of 'illus.synthetic.caravanserai' is stale" in m for m in w2), w2
    assert any("content map of 'illus.synthetic.letter' is stale" in m for m in w2), w2


@needs_node
def test_busy_twin_bit_identical():
    a = _asset("illus.synthetic.caravanserai")
    imgs = [[332.0, 64.0, 1256.0, 785.0], [64.0, 579.0, 952.0, 595.0], [17.3, 41.9, 333.3, 208.31]]
    import random
    rnd = random.Random(52)
    boxes = [[rnd.uniform(0, 1300), rnd.uniform(0, 900), rnd.uniform(1, 600), rnd.uniform(1, 120)] for _ in range(60)]
    py = [[AN.busy(AN.content_map(a), im, b) for b in boxes] for im in imgs]
    js = _harness(f"const a={json.dumps(a)},I={json.dumps(imgs)},B={json.dumps(boxes)};"
                  "const cm=H.annotations.contentMap(a);"
                  "process.stdout.write(JSON.stringify([cm===null, I.map((im)=>B.map((b)=>H.annotations.busy(cm,im,b)))]));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    nul, got = json.loads(r.stdout)
    assert nul is False and got == py
    assert any(v > AN.QUIET for row in py for v in row) and any(v == 0.0 for row in py for v in row)
