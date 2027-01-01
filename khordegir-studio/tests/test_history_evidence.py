"""Phase 5.1: evidence / reconstruction provenance (HSD 1.12, engine 1.13.0, history/evidence.py, history_evidence).

* tag texts and caption lines say what an image IS (original, photograph, replica, restoration, reconstruction,
  illustration, synthetic fixture), never more than its registry record;
* lint: status vs the asset's `reconstruction` and kind, a reconstruction is never a photograph, holder + sources for
  originals, an accession number only with a museum / archive record, basis + sources for reconstructions, the tag
  hidden only on an original, the slide shows exactly one record;
* Python ↔ JS (template.js Stage.history.evidence) plans bit-identical at 16:9, 9:16 and 1:1;
* the real stage draws the image with its tag inside one group (the tag fades with the image) at 16:9 and 9:16;
* the example `history-evidence` lints clean.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import evidence as EV
from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
TEMPLATE = ROOT / "khordegir" / "templates" / "history_evidence" / "template.js"
EX = ROOT / "examples" / "history-evidence"
SIZES = ((1920, 1080), (1080, 1920), (1080, 1080))

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _doc():
    return yaml.safe_load((EX / "video.yaml").read_text(encoding="utf-8"))


def _reg():
    return load_registry_file(BUILTIN_REGISTRY, verify_hash=True)


def _asset(aid):
    from khordegir.history.stage_export import ASSET_FIELDS
    rec = _reg().assets[aid].record
    return {k: rec[k] for k in ASSET_FIELDS if k in rec}


def _variants():
    """Slides covering every status and view option (assets: the two synthetic fixtures; plan-only, not linted)."""
    base = _doc()["slides"]
    out = [copy.deepcopy(s) for s in base]
    ev = out[0]["evidence"][0]
    for st, kind, extra in (("authentic", "photograph", {"holder": "A museum, a city", "accession": "INV 1"}),
                            ("restoration", "object", {"holder": "A site museum"}),
                            ("replica", "document", {"holder": "A study collection"}),
                            ("reconstruction", "site", {"basis": "a long basis " + "word " * 60}),
                            ("restoration", "photograph", {"holder": "An archive"})):
        s = copy.deepcopy(out[0])
        e = dict(ev, status=st, kind=kind, **extra)
        e.pop("basis", None) if st != "reconstruction" else None
        e["date_label"] = "c. 1600"
        s["evidence"] = [e]
        out.append(s)
    hid = copy.deepcopy(out[2])
    hid["evidence_view"] = {"show": hid["evidence"][0]["id"], "provenance": "hidden", "caption": "hidden"}
    out.append(hid)
    hid2 = copy.deepcopy(out[0])
    hid2["evidence_view"] = {"show": "ev.courtyard", "provenance": "hidden"}   # ignored: not an original
    out.append(hid2)
    return out


# ------------------------------------------------------------------------------------------------ texts
def test_tag_says_what_the_image_is():
    assert EV.tag_text({"status": "illustrative", "kind": "site"}) == ("ILLUSTRATION", "imagined from sources, not a record")
    assert EV.tag_text({"status": "synthetic"}) == ("SYNTHETIC FIXTURE", "not a historical image")
    assert EV.tag_text({"status": "reconstruction"})[0] == "RECONSTRUCTION"
    assert EV.tag_text({"status": "authentic", "kind": "photograph"}) == ("ARCHIVAL PHOTOGRAPH", "")
    assert EV.tag_text({"status": "authentic", "kind": "object"}) == ("ORIGINAL", "")
    assert EV.tag_text({"status": "replica", "kind": "photograph"})[0] == "REPLICA"   # never "photograph" for a copy
    assert set(EV.TAG) == set(EV.STATUSES)


def test_caption_lines_holder_for_originals_basis_for_reconstructions_and_credit():
    a = _asset("illus.synthetic.caravanserai")
    lines = EV.caption_lines({"label": "Courtyard", "date_label": "c. 1600", "status": "illustrative", "basis": "x"}, a)
    assert [l["text"] for l in lines] == ["Courtyard · c. 1600", "Based on: x",
                                          a["attribution"] + " · " + a["license"]]
    lines = EV.caption_lines({"label": "Bowl", "status": "authentic", "holder": "Museum", "accession": "1", "basis": "no"}, None)
    assert [l["text"] for l in lines] == ["Bowl", "Museum, 1"]


def test_plan_tag_inside_image_caption_below_and_hidden_only_for_originals():
    for s in _variants():
        ev = EV.record(s)
        a = _asset(ev["asset_ref"])
        for w, h in SIZES:
            p = EV.plan(s, a, w, h)
            x, y, iw, ih = p["image"]
            assert x >= 0 and y >= 0 and x + iw <= w + 1e-9 and y + ih <= h + 1e-9
            assert abs(iw / ih - a["dimensions"][0] / a["dimensions"][1]) < 1e-9
            if p["tag"]:
                tx, ty, tw, th = p["tag_box"]
                assert x < tx and y < ty and tx + tw < x + iw and ty + th < y + ih
            else:
                assert ev["status"] == "authentic" and s["evidence_view"]["provenance"] == "hidden"
            if p["caption_box"]:
                cx, cy, cw, ch = p["caption_box"]
                assert cy >= y + ih and cy + ch <= h and cx >= 0 and cx + cw <= w + 1e-9
    assert EV.plan(_variants()[-1], _asset("illus.synthetic.caravanserai"), 1920, 1080)["tag"]["word"] == "ILLUSTRATION"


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


def test_lint_no_reconstruction_presented_as_evidence(tmp_path):
    def ev(d, i=0):
        return d["slides"][i]["evidence"][0]

    def errs(mut):
        return [m for lvl, m in _lint(tmp_path, mut) if lvl == "ERROR"]

    e = errs(lambda d: ev(d).update({"status": "authentic", "holder": "A museum"}))
    assert any("recorded as illustrative" in m for m in e)          # more authentic than its asset
    assert any("synthetic fixture" in m and "cannot be shown as authentic" in m for m in e)
    assert any("record is shown from artifact_photo or document_scan" in m for m in e)
    e = errs(lambda d: ev(d).update({"kind": "photograph"}))
    assert any("never a photograph" in m for m in e)
    e = errs(lambda d: ev(d).pop("basis"))
    assert any(".basis" in m and "based on" in m for m in e)
    e = errs(lambda d: ev(d, 1).update({"status": "replica"}))
    assert any("holder" in m for m in e) and any("recorded as synthetic" in m for m in e)
    e = errs(lambda d: ev(d).update({"accession": "INV 12"}))
    assert any("accession number belongs to a held object" in m for m in e)
    e = errs(lambda d: d["slides"][0].update({"evidence_view": {"show": "ev.courtyard", "provenance": "hidden"}}))
    assert any("always labelled on screen" in m for m in e)
    e = errs(lambda d: d["slides"][0].update({"evidence_view": {"show": "ev.nothing"}}))
    assert any("is not an evidence id" in m for m in e)
    e = errs(lambda d: d["slides"][0].update({"evidence_view": {"show": "ev.courtyard", "tag": "x"}}))
    assert any("unknown key 'tag'" in m for m in e)
    e = errs(lambda d: ev(d).update({"status": "genuine"}))
    assert any("invalid status 'genuine'" in m for m in e)
    e = errs(lambda d: ev(d).update({"asset_ref": "map.synthetic.open_valley"}))
    assert any("is a map_base" in m for m in e)
    e = errs(lambda d: d["history"].update({"contract": "hsd/1.11.0"}))
    assert any("evidence" in m and "1.12" in m for m in e)
    e = errs(lambda d: d["slides"][0].pop("evidence_view") and d["slides"][0]["evidence"].append(dict(ev(d), id="ev.two")))
    assert any("shows one record" in m for m in e)


def test_lint_accession_needs_a_museum_record(tmp_path):
    def mut(d):
        d["history"]["sources"].append({"id": "src.museum.record", "title": "Collection record", "type": "museum_record",
                                        "note": "fixture"})
        e = d["slides"][0]["evidence"][0]
        e.update({"status": "reconstruction", "accession": "INV 1"})
    out = [m for lvl, m in _lint(tmp_path, mut) if lvl == "ERROR"]
    assert any("belongs to a held object" in m for m in out)
    from khordegir.history.validate import SceneContext, validate_scene
    reg = _reg()
    scene = {"id": "s", "evidence": [{"id": "ev.a", "kind": "object", "status": "authentic", "label": "A",
                                      "asset_ref": "illus.synthetic.tablet", "certainty": "high", "holder": "M",
                                      "accession": "1", "source_refs": ["src.note"]}]}
    ctx = SceneContext(sources={"src.note", "src.rec"}, registry=reg, source_types={"src.note": "editorial_note",
                                                                                     "src.rec": "museum_record"})
    msgs = [m for lvl, p, m in validate_scene(scene, ctx) if lvl == "ERROR"]
    assert any("museum_record or archive_record" in m for m in msgs)
    scene["evidence"][0]["source_refs"] = ["src.rec"]
    msgs = [m for lvl, p, m in validate_scene(scene, ctx) if lvl == "ERROR"]
    assert not any("museum_record or archive_record" in m for m in msgs)
    assert any("synthetic fixture" in m for m in msgs)   # still: the asset is a fixture, not an original


# ------------------------------------------------------------------------------------------------ parity (node)
def _harness(body):
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js")] + [str(TEMPLATE)])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0},template:()=>{}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history;" + body)


@needs_node
def test_plan_twin_bit_identical():
    cases = []
    for s in _variants():
        cases.append({"s": s, "a": _asset(EV.record(s)["asset_ref"])})
    py = [[EV.plan(c["s"], c["a"], w, h) for w, h in SIZES] for c in cases]
    js = _harness(f"const C={json.dumps(cases)};const Z={json.dumps(SIZES)};"
                  "process.stdout.write(JSON.stringify(C.map((c)=>Z.map(([w,h])=>H.evidence.plan(c.s,c.a,w,h)))));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == json.loads(json.dumps(py))
    assert any(l["text"].endswith(" …") for c in py for p in c for l in p["lines"])   # the ellipsis path is covered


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
  const t = g && g.querySelector('[data-provenance]');
  const img = g && g.querySelector('img');
  const cap = document.querySelector('[data-evidence-caption]');
  const r = (e) => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; };
  return {group: g ? +g.style.opacity : null, tag: t ? t.textContent : null, tagIn: !!(t && t.parentElement === g),
          img: img ? r(img) : null, tagBox: t ? r(t) : null, cap: cap ? +cap.style.opacity : null,
          ok: img ? img.complete && img.naturalWidth > 0 : false, st: Stage._historyEvidence,
          // nothing wraps or overflows: every line is one line high, the card and the tag hold their text
          fits: [cap, t].filter(Boolean).every((e) => e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1)
                && [...(cap ? cap.children : [])].every((l) => l.getBoundingClientRect().height < parseFloat(l.style.fontSize) * 1.3 + 1)};
}"""


def test_stage_draws_image_with_its_tag_in_one_group_at_16_9_and_9_16():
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
                shots = []
                for t in (0.0, 0.3, 2.0):
                    page.evaluate("(t) => Stage.seek(t)", t)
                    shots.append(page.evaluate(PROBE))
                res.append((fmt, s, shots, errors))
                page.close()
        return res

    for fmt, s, shots, errors in _run(go):
        assert errors == []
        ev = EV.record(s)
        w, h = (1920, 1080) if fmt == "16:9" else (1080, 1920)
        p = EV.plan(s, _asset(ev["asset_ref"]), w, h)
        for sh in shots:
            assert sh["tagIn"] and sh["ok"] and sh["fits"]
            assert sh["tag"].startswith(p["tag"]["word"])
            assert all(abs(a - b) < 0.6 for a, b in zip(sh["img"], p["image"]))
            assert all(abs(a - b) < 0.6 for a, b in zip(sh["tagBox"], p["tag_box"]))
        assert shots[0]["group"] == 0 and 0 < shots[1]["group"] < 1 and shots[2]["group"] == 1
        assert shots[2]["cap"] == 1 and shots[1]["cap"] < shots[1]["group"]   # the caption follows the labelled image


def test_schema_example_lints_without_errors(tmp_path):
    from khordegir.lint import lint_video
    schema = json.loads((TEMPLATE.parent / "schema.json").read_text(encoding="utf-8"))
    head = (EX / "video.yaml").read_text(encoding="utf-8").split("slides:")[0]
    (tmp_path / "sx").mkdir()
    (tmp_path / "sx" / "video.yaml").write_text(head + yaml.safe_dump({"slides": [schema["example"]]}, allow_unicode=True),
                                               encoding="utf-8")
    assert [i for i in lint_video(tmp_path / "sx") if i[1] == "ERROR"] == []
