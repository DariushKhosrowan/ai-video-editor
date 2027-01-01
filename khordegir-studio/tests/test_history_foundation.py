"""Historical documentary visual system — Phase 1.1 foundation (khordegir/history).

Covers: contract versioning, theme registration (no silent fallback), deterministic serialisation and the
fx.js-identical seeded RNG, the asset registry (local, hashed, licensed, exact resolution), semantic scene
validation, and the integration into the real pre-render gate (lint.lint_video / `khordegir lint` / build).
"""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir.history import contract as C  # noqa: E402
from khordegir.history import determinism as D  # noqa: E402
from khordegir.history import project_report  # noqa: E402
from khordegir.history.registry import BUILTIN_REGISTRY, load_for_project, load_registry_file  # noqa: E402
from khordegir.history.themes import manifest_is_current, registered_themes  # noqa: E402
from khordegir.history.validate import SceneContext, validate_scene  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402

PKG = ROOT / "khordegir"
FIXTURE = ROOT / "examples" / "history-foundation"
SVG = PKG / "assets" / "history" / "synthetic" / "open-valley.svg"


# ------------------------------------------------------------------------------------------- contract
@pytest.mark.parametrize("text,want", [("hsd/1.0.0", (1, 0, 0)), ("1.0", (1, 0, 0)), ("HSD/1.2", (1, 2, 0)),
                                       ("1.0.3", (1, 0, 3)), ("v1", None), ("", None), (None, None), ("1", None)])
def test_parse_version(text, want):
    assert C.parse_version(text) == want


def test_compatibility_rules():
    assert C.compatibility("hsd/1.0.0")[0]
    assert C.compatibility("hsd/1.0.9")[0]  # patch differences are compatible
    ok, msg = C.compatibility("hsd/1.99")   # a minor newer than this engine knows (1.9 is current since Phase 2.4)
    assert not ok and "newer" in msg
    ok, msg = C.compatibility("hsd/2.0")
    assert not ok and "major" in msg
    ok, msg = C.compatibility("one")
    assert not ok and "invalid" in msg


@pytest.mark.parametrize("value,ok", [("city_a", True), ("map.synthetic.open_valley", True), ("a", True),
                                      ("City A", False), ("Rome", False), ("-x", False), ("x-", False), (3, False)])
def test_ids_are_slugs_never_labels(value, ok):
    assert C.is_id(value) is ok


def test_unit_coordinates_reject_bools_and_out_of_range():
    assert C.is_unit(0) and C.is_unit(1) and C.is_unit(0.5)
    assert not C.is_unit(True) and not C.is_unit(1.0001) and not C.is_unit(-0.1) and not C.is_unit("0.5")


def test_ease_tokens_map_to_gsap_names():
    assert set(C.EASE_TOKENS) == {"linear", "soft_in_out", "soft_out", "slow_in_out", "gentle_settle"}
    assert all(re.fullmatch(r"none|(sine|power[1-4])\.(in|out|inOut)", v) for v in C.EASE_TOKENS.values())


# ------------------------------------------------------------------------------------------- themes
def test_theme_manifest_is_current_and_lists_living_atlas():
    ok, want = manifest_is_current()
    assert ok, f"themes/_list.js is stale; run python3 -m khordegir index\n{want}"
    assert "mazda-living-atlas.js" in json.loads(want.split("=", 1)[1].strip().rstrip(";"))


def test_living_atlas_is_registered_versioned_and_defines_every_contract_token():
    themes = registered_themes()
    t = themes["mazda-living-atlas"]
    assert t.file == "mazda-living-atlas.js" and t.version == "1.0.0"
    assert t.atlas_fallbacks() == []
    # the contract defaults are exactly the living-atlas values (one source of truth, checked)
    assert t.atlas_tokens == C.ATLAS_TOKENS


def test_every_registered_theme_has_a_unique_name_and_existing_themes_are_untouched():
    themes = registered_themes()
    for must in ("khordegir-dark", "mazda-media", "mazda-media-fa", "english-convey"):
        assert must in themes
        assert themes[must].atlas_tokens == {}  # Phase 1.1 adds nothing to existing themes
    from khordegir.history.themes import THEME_ALIASES
    real = {k: t for k, t in themes.items() if k not in THEME_ALIASES}   # asho-history(-fa) alias mazda-media(-fa)
    assert len({t.file for t in real.values()}) == len(real)
    assert themes["asho-history"] is themes["mazda-media"] and themes["asho-history-fa"] is themes["mazda-media-fa"]


def test_every_checked_in_project_names_a_registered_theme():
    from khordegir.history.validate import theme_issues
    bad = []
    for y in sorted(list((ROOT / "videos").glob("*/video.yaml")) + list((ROOT / "examples").glob("*/video.yaml"))):
        doc = yaml.safe_load(y.read_text(encoding="utf-8")) or {}
        if isinstance(doc, dict) and theme_issues(doc, doc.get("slides") or []):
            bad.append(str(y))
    assert bad == []


# ------------------------------------------------------------------------------------------- determinism
def test_canonical_json_is_order_independent_and_rejects_nan():
    a = {"b": [1, 2.5, {"z": 1, "a": "é"}], "a": None}
    b = {"a": None, "b": [1, 2.5, {"a": "é", "z": 1}]}
    assert D.canonical_json(a) == D.canonical_json(b) == '{"a":null,"b":[1,2.5,{"a":"é","z":1}]}'
    assert D.fingerprint(a) == D.fingerprint(b)
    with pytest.raises(ValueError):
        D.canonical_json({"x": float("nan")})


def test_seed_key_shape():
    assert D.seed_key("demo", 3, 17, "route.main") == "demo:3:17:route.main"
    assert D.seed_key("demo", 3, 17) == "demo:3:17"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_python_rng_is_identical_to_stage_fx_js():
    """Run fx.js's own hash + mulberry32 source in node and compare 8 draws for several keys."""
    src = (PKG / "stage" / "fx.js").read_text(encoding="utf-8")
    h = re.search(r"function hash\(str\) \{.*?\n  \}\n", src, re.S).group(0)
    m = re.search(r"function mulberry32\(a\) \{.*?\n  \}\n", src, re.S).group(0)
    keys = ["", "demo:1:0", "history-foundation:2:17:route.main", "خرده‌گیر:3:9", "x" * 300]
    js = h + m + f"const keys={json.dumps(keys)};" + \
        "console.log(JSON.stringify(keys.map(k=>{const r=mulberry32(hash(String(k)));return [hash(String(k)),...Array.from({length:8},()=>r())]})))"
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for k, row in zip(keys, out):
        r = D.rng_for(k)
        assert D.hash32(k) == row[0]
        assert [r() for _ in range(8)] == row[1:]


# ------------------------------------------------------------------------------------------- registry
def _write_registry(tmp_path: Path, assets, version="1.0.0") -> Path:
    (tmp_path / "svg").mkdir(exist_ok=True)
    shutil.copy(SVG, tmp_path / "svg" / "a.svg")
    p = tmp_path / "registry.json"
    p.write_text(json.dumps({"registry_version": version, "assets": assets}), encoding="utf-8")
    return p


def _asset(**kw):
    rec = {"id": "map.test.a", "name": "Test", "kind": "map_base", "file": "svg/a.svg", "format": "svg",
           "sha256": D.file_sha256(SVG), "license": "MIT", "creator": "Tests", "rights_status": "synthetic",
           "attribution": "None", "reconstruction": "synthetic", "period": "none"}
    rec.update(kw)
    return {k: v for k, v in rec.items() if v is not None}


def test_builtin_registry_is_clean_and_pinned():
    reg = load_registry_file(BUILTIN_REGISTRY)
    assert reg.issues == []
    assert reg.ids() == sorted(reg.ids()) and "map.synthetic.open_valley" in reg.ids()
    a = reg.assets["map.synthetic.open_valley"]
    assert a.path == SVG.resolve() and a.record["sha256"] == D.file_sha256(SVG)
    assert not a.production_ready  # synthetic: development only


def test_builtin_svg_is_local_vector_without_external_references():
    txt = SVG.read_text(encoding="utf-8")
    assert txt.lstrip().startswith("<?xml") and "<svg" in txt
    assert not re.search(r"(href|src)\s*=\s*[\"'](https?:|//)", txt) and "<image" not in txt and "<script" not in txt


@pytest.mark.parametrize("change,needle", [
    ({"sha256": "0" * 64}, "sha256 mismatch"),
    ({"file": "https://example.org/a.svg"}, "is a URL"),
    ({"file": "../a.svg"}, "leaves the registry folder"),
    ({"file": "/etc/a.svg"}, "absolute"),
    ({"file": "svg/missing.svg"}, "missing local file"),
    ({"license": "unknown"}, "unknown or unacceptable"),
    ({"rights_status": "rejected"}, "rejected"),
    ({"reconstruction": "authentic"}, "synthetic asset"),
    ({"format": "png"}, "does not match format"),
    ({"kind": "soldier"}, "invalid kind"),
    ({"id": "Map A"}, "invalid id"),
    ({"creator": None}, "missing required field 'creator'"),
    ({"colour": "red"}, "unknown field 'colour'"),
])
def test_registry_rejects_unsafe_or_unverifiable_assets(tmp_path, change, needle):
    reg = load_registry_file(_write_registry(tmp_path, [_asset(**change)]))
    errs = [m for lvl, m in reg.issues if lvl == "ERROR"]
    assert any(needle in m for m in errs), reg.issues
    assert reg.assets == {}  # an invalid asset is never resolvable


def test_registry_pending_rights_warns_but_resolves(tmp_path):
    reg = load_registry_file(_write_registry(tmp_path, [_asset(rights_status="pending", reconstruction="illustrative")]))
    assert [lvl for lvl, _ in reg.issues] == ["WARN"]
    assert "map.test.a" in reg.assets


def test_registry_version_and_duplicates(tmp_path):
    assert "newer" in load_registry_file(_write_registry(tmp_path, [], version="1.5")).issues[0][1]
    reg = load_registry_file(_write_registry(tmp_path, [_asset(), _asset()]))
    assert any("duplicate asset id" in m for _, m in reg.issues)


def test_resolution_is_exact_and_never_substitutes():
    reg = load_registry_file(BUILTIN_REGISTRY)
    a, err = reg.resolve("map.synthetic.open_valley")
    assert a and err is None
    a, err = reg.resolve("map.synthetic.open_vally")
    assert a is None and "did you mean 'map.synthetic.open_valley'" in err and "never substituted" in err


def test_project_registry_merges_but_never_overrides(tmp_path):
    p = _write_registry(tmp_path, [_asset(id="map.synthetic.open_valley")])
    reg = load_for_project(tmp_path, {"asset_registry": p.name})
    assert any("defined in both" in m for _, m in reg.issues)
    p = _write_registry(tmp_path, [_asset(id="map.project.b")])
    reg = load_for_project(tmp_path, {"asset_registry": p.name})
    assert reg.issues == [] and reg.ids() == ["geo.ne50m.east_med", "illus.synthetic.caravanserai", "illus.synthetic.letter", "illus.synthetic.tablet",
                                                "map.project.b", "map.synthetic.open_valley",
                                                "units.app6.neutral", "units.classical.achaemenid_greek"]


# ------------------------------------------------------------------------------------------- scene validation
def _ctx():
    return SceneContext(sources={"src.a"}, registry=load_registry_file(BUILTIN_REGISTRY))


GOOD = {
    "id": "scene.route_demo", "contract": "hsd/1.0", "seed": 17, "coordinate_space": "map_viewbox",
    "map_asset": "map.synthetic.open_valley", "asset_refs": ["map.synthetic.open_valley"], "source_refs": ["src.a"],
    "places": [{"id": "city_a", "label": "City A", "x": 0.18, "y": 0.70, "certainty": "high", "source_refs": ["src.a"]},
               {"id": "city_b", "label": "City B", "x": 0.49, "y": 0.49, "certainty": "unknown"}],
    "routes": [{"id": "main_route", "points": [[0.18, 0.70], [0.31, 0.61], [0.49, 0.49]], "style": "corridor",
                "certainty": "low"}],
    "territories": [{"id": "region_1", "date_label": "Period 1", "geometry": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]],
                     "certainty": "disputed"}],
    "edges": [{"id": "link_ab", "from": "city_a", "to": "city_b", "style": "dashed", "certainty": "medium",
               "source_refs": ["src.a"]}],
    "events": [{"id": "reveal_route", "action": "draw", "target": "main_route", "cue": "connected", "fallback_s": 2.0,
                "duration_s": 2.5, "ease": "slow_in_out"},
               {"id": "place_a", "action": "place", "target": "city_a", "at": 0.1, "duration_s": 1}],
}


def test_valid_scene_has_no_issues():
    assert validate_scene(copy.deepcopy(GOOD), _ctx()) == []


def _mut(path_fn):
    s = copy.deepcopy(GOOD)
    path_fn(s)
    return s


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s.pop("id"), "stable id"),
    (lambda s: s.update(id="Route Demo"), "invalid scene id"),
    (lambda s: s.update(contract="hsd/2.0"), "major"),
    (lambda s: s.update(seed=1.5), "seed must be an integer"),
    (lambda s: s.update(colour="red"), "unknown scene field"),
    (lambda s: s.update(coordinate_space="wgs84"), "unsupported coordinate space"),
    (lambda s: s.update(map_asset="map.nowhere"), "unknown asset id"),
    (lambda s: s["places"][0].update(x=1.2), "normalised map-viewBox"),
    (lambda s: s["places"][1].update(id="city_a"), "duplicate id"),
    (lambda s: s["places"][0].update(source_refs=[]), "without source_refs"),
    (lambda s: s["places"][0].update(source_refs=["src.b"]), "unresolved source id 'src.b'"),
    (lambda s: s["places"][0].update(certainty="certain"), "invalid certainty"),
    (lambda s: s["places"][0].update(kind="metropolis"), "invalid kind"),
    (lambda s: s["routes"][0].update(points=[[0.1, 0.1]]), "at least 2 points"),
    (lambda s: s["routes"][0]["points"].append([0.5, 2]), "point must be [x, y]"),
    (lambda s: s["territories"][0].update(geometry=[[0.1, 0.1], [0.2, 0.2]]), "at least 3 points"),
    (lambda s: s["edges"][0].update(to="city_z"), "not a declared place id"),
    (lambda s: s["events"][0].update(action="explode"), "invalid action"),
    (lambda s: s["events"][0].update(ease="back.out(3)"), "invalid ease"),
    (lambda s: s["events"][0].update(target="nowhere"), "not a declared scene element"),
    (lambda s: s["events"][0].pop("fallback_s"), "fallback_s"),
    (lambda s: s["events"][0].update(duration_s=45), "duration_s must be"),
    (lambda s: s["events"][1].pop("at"), "event has no timing"),
    (lambda s: s["events"][1].update(at_s=1.0), "not both"),
    (lambda s: s["events"][1].update(at=1.5), "scene-progress"),
])
def test_scene_semantic_errors(mutate, needle):
    errs = [f"{p}: {m}" for lvl, p, m in validate_scene(_mut(mutate), _ctx()) if lvl == "ERROR"]
    assert any(needle in e for e in errs), errs


def test_validation_is_deterministic():
    bad = _mut(lambda s: (s["places"][0].update(x=9), s["events"][0].update(action="zap")))
    assert validate_scene(copy.deepcopy(bad), _ctx()) == validate_scene(copy.deepcopy(bad), _ctx())


# ------------------------------------------------------------------------------------------- lint integration
def _project(tmp_path: Path, doc: dict) -> Path:
    d = tmp_path / "proj"
    d.mkdir(exist_ok=True)
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return d


def _fixture_doc() -> dict:
    return yaml.safe_load((FIXTURE / "video.yaml").read_text(encoding="utf-8"))


def _errors(d):
    return [m for _, lvl, m in lint_video(d) if lvl == "ERROR"]


def test_fixture_project_lints_clean():
    issues = lint_video(FIXTURE)
    assert [i for i in issues if i[1] in ("ERROR", "WARN")] == []


def test_unknown_theme_is_a_blocking_error(tmp_path):
    doc = _fixture_doc()
    doc["theme"] = "mazda-living-atlass"
    errs = _errors(_project(tmp_path, doc))
    assert any("unknown theme 'mazda-living-atlass'" in e and "did you mean 'mazda-living-atlas'" in e for e in errs)


def test_random_theme_warns_about_preview_export_mismatch(tmp_path):
    doc = _fixture_doc()
    doc["theme"] = "random"
    warns = [m for _, lvl, m in lint_video(_project(tmp_path, doc)) if lvl == "WARN"]
    assert any("theme 'random'" in w for w in warns)


@pytest.mark.parametrize("mutate,needle", [
    (lambda h: h.pop("contract"), "missing contract version"),
    (lambda h: h.update(contract=f"hsd/1.{C.parse_version(C.CONTRACT_VERSION)[1] + 1}"), "newer than this Studio"),  # next minor
    (lambda h: h.update(assets=["map.synthetic.missing"]), "unknown asset id"),
    (lambda h: h["sources"][0].pop("note"), "missing required field 'note'"),
    (lambda h: h["sources"][0].update(type="blog"), "invalid type 'blog'"),
    (lambda h: h["sources"].append(dict(h["sources"][0])), "duplicate source id"),
    (lambda h: h.update(asset_registry="../elsewhere.json"), "leaves the registry folder"),
    (lambda h: h.update(asset_registry="nope.json"), "asset registry not found"),
    (lambda h: h.update(registry="x"), "unknown field 'registry'"),
])
def test_history_block_errors_block_the_build(tmp_path, mutate, needle):
    doc = _fixture_doc()
    mutate(doc["history"])
    d = _project(tmp_path, doc)
    assert any(needle in e for e in _errors(d)), _errors(d)
    # the same gate build/render use refuses to render
    from argparse import Namespace
    from khordegir.cli import _lint_gate
    assert _lint_gate(Namespace(folder=str(d), skip_lint=False, force=False)) is False


def test_projects_without_history_are_unaffected(tmp_path):
    doc = _fixture_doc()
    doc.pop("history")
    assert _errors(_project(tmp_path, doc)) == []


def test_history_scene_template_hook(tmp_path, monkeypatch):
    """A template whose schema declares history_scene: true gets its slides' scene payload validated by lint."""
    tdir = tmp_path / "tpl" / "hx_scene_test"
    tdir.mkdir(parents=True)
    fields = [{"key": k, "type": "text"} for k in C.SCENE_TOP_KEYS]
    (tdir / "schema.json").write_text(json.dumps({"name": "hx_scene_test", "history_scene": True, "fields": fields}))
    (tdir / "template.js").write_text("/* test-only */")
    monkeypatch.setenv("KHORDEGIR_TEMPLATES", str(tmp_path / "tpl"))
    doc = _fixture_doc()
    good = dict(copy.deepcopy(GOOD), template="hx_scene_test", say="The route connected the cities.")
    good["source_refs"] = ["src.synthetic.fixture"]
    for coll in ("places", "edges"):
        for it in good[coll]:
            if "source_refs" in it:
                it["source_refs"] = ["src.synthetic.fixture"]
    bad = copy.deepcopy(good)
    bad["id"] = "scene.second"
    bad["places"][0]["x"] = 3
    doc["slides"] = [good, bad, dict(copy.deepcopy(good))]
    issues = [(n, lvl, m) for n, lvl, m in lint_video(_project(tmp_path, doc)) if lvl == "ERROR"]
    assert all(n != 1 for n, _, _ in issues), issues
    assert any(n == 2 and "normalised map-viewBox" in m for n, _, m in issues)
    assert any(n == 3 and "already used by slide 1" in m for n, _, m in issues)
    doc.pop("history")
    issues = _errors(_project(tmp_path, doc))
    assert any("no history: block" in m for m in issues)


# ------------------------------------------------------------------------------------------- CLI + fingerprint
def _cli(*args):
    env = dict(os.environ)
    return subprocess.run([sys.executable, "-m", "khordegir", *args], cwd=ROOT, capture_output=True, text=True,
                          env=env, timeout=100)


def test_history_cli_fingerprint_is_reproducible(tmp_path):
    shutil.copytree(FIXTURE, tmp_path / "fx", ignore=shutil.ignore_patterns("script.md", "out"))
    r1 = _cli("history", str(tmp_path / "fx"), "--json")
    r2 = _cli("history", str(tmp_path / "fx"), "--json")
    assert r1.returncode == 0, r1.stderr + r1.stdout
    a, b = json.loads(r1.stdout), json.loads(r2.stdout)
    assert a["fingerprint"] == b["fingerprint"] and len(a["fingerprint"]) == 64
    assert a["contract"] == f"hsd/{C.CONTRACT_VERSION}" and a["theme"]["name"] == "mazda-living-atlas" and a["theme"]["version"] == "1.0.0"
    assert [x["id"] for x in a["assets"]] == ["map.synthetic.open_valley"]
    assert _cli("history", str(tmp_path / "fx"), "--expect", a["fingerprint"]).returncode == 0
    assert _cli("history", str(tmp_path / "fx"), "--expect", "0" * 64).returncode == 2
    # a different copy of the same data (another folder, reordered keys) has the same fingerprint …
    doc = _fixture_doc()
    (tmp_path / "fx2").mkdir()
    (tmp_path / "fx2" / "video.yaml").write_text(yaml.safe_dump(doc, sort_keys=True), encoding="utf-8")
    assert project_report(tmp_path / "fx2")["fingerprint"] == a["fingerprint"]
    # … and any data change changes it
    doc["slides"][1]["seed"] = 18
    (tmp_path / "fx2" / "video.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    assert project_report(tmp_path / "fx2")["fingerprint"] != a["fingerprint"]


def test_history_cli_fails_on_errors(tmp_path):
    doc = _fixture_doc()
    doc["history"]["assets"] = ["map.nowhere"]
    d = _project(tmp_path, doc)
    r = _cli("history", str(d))
    assert r.returncode == 1 and "UNRESOLVED" in r.stdout and "unknown asset id 'map.nowhere'" in r.stdout
