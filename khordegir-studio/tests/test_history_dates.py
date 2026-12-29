"""Historical documentary visual system — Phase 1.2: dates & uncertainty (khordegir/history/dates.py),
date / chronology / certainty checks in validate_scene and the lint gate, and the per-claim source-coverage
report of `python3 -m khordegir history <project> --json`."""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir.history import contract as C  # noqa: E402
from khordegir.history import dates as DT  # noqa: E402
from khordegir.history import project_report  # noqa: E402
from khordegir.history.coverage import source_coverage  # noqa: E402
from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file  # noqa: E402
from khordegir.history.validate import SceneContext, chronology_issues, validate_scene  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402

FIXTURE = ROOT / "examples" / "history-foundation"
P = DT.parse_temporal


# ------------------------------------------------------------------------------------------- contract
def test_contract_is_an_additive_minor_bump():
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 1, 0)  # 1.1 = dates; later minors stay additive
    assert C.compatibility("hsd/1.0.0")[0] and C.compatibility("hsd/1.1")[0]   # 1.0 projects still load
    have = C.parse_version(C.CONTRACT_VERSION)
    assert not C.compatibility(f"hsd/{have[0]}.{have[1] + 1}")[0]
    assert "chronology" in C.SCENE_COLLECTIONS and C.SCENE_COLLECTIONS["chronology"]["factual"]
    assert "date" in C.SCENE_COLLECTIONS["territories"]["optional"]
    assert {"period", "chronology_order"} <= set(C.SCENE_TOP_KEYS)


# ------------------------------------------------------------------------------------------- year 0 / astronomical
@pytest.mark.parametrize("year,era,astro", [(1, "CE", 1), (1, "BCE", 0), (2, "BCE", -1), (480, "BCE", -479),
                                            (2026, "CE", 2026)])
def test_astronomical_numbering(year, era, astro):
    assert DT.astronomical_year(year, era) == astro
    assert DT.from_astronomical(astro) == (year, era)


@pytest.mark.parametrize("bad", ["0", "0 BCE", "0 CE", "AD 0", 0, {"year": 0, "era": "BCE"}, "0s", "0th century"])
def test_year_zero_is_rejected(bad):
    with pytest.raises(DT.DateError):
        P(bad)


def test_year_zero_message_is_explicit():
    with pytest.raises(DT.DateError, match="year 0 does not exist"):
        P("0 BCE")
    with pytest.raises(DT.DateError, match="year 0 does not exist"):
        DT.HistDate(year=0, era="CE")


def test_one_bce_is_immediately_before_one_ce():
    assert P("1 BCE").sort_key() < P("1 CE").sort_key()
    assert P("1 CE").astro_year - P("1 BCE").astro_year == 1


@pytest.mark.parametrize("bad", [-480, "-480", {"year": -480}])
def test_negative_years_are_rejected_not_guessed(bad):
    with pytest.raises(DT.DateError, match="negative year"):
        P(bad)


# ------------------------------------------------------------------------------------------- BCE ordering
def test_bce_ordering_counts_down():
    texts = ["1066", "1 CE", "1 BCE", "44 BCE", "331 BCE-10-01", "331 BCE", "480 BCE", "c. 480 BCE", "480s BCE",
             "5th century BCE", "1066-10-14", "11th century"]
    got = [DT.format_temporal(d) for d in sorted((P(t) for t in texts), key=DT.sort_key)]
    assert got == ["5th century BCE", "480s BCE", "480 BCE", "c. 480 BCE", "331 BCE", "331 BCE-10-01", "44 BCE",
                   "1 BCE", "1", "11th century", "1066", "1066-10-14"]


def test_sort_is_deterministic_and_total():
    items = [P(t) for t in ["480 BCE", "480 BCE [julian]", "c. 480 BCE", "480 BCE", "479 BCE"]]
    a = sorted(items, key=DT.sort_key)
    b = sorted(reversed(items), key=DT.sort_key)
    assert [DT.format_temporal(x) for x in a] == [DT.format_temporal(x) for x in b]


# ------------------------------------------------------------------------------------------- precision / circa
@pytest.mark.parametrize("text,prec,year,era", [
    ("480 BCE", "year", 480, "BCE"), ("480 BC", "year", 480, "BCE"), ("44 B.C.", "year", 44, "BCE"),
    ("AD 1066", "year", 1066, "CE"), ("1066 CE", "year", 1066, "CE"), ("1066", "year", 1066, "CE"),
    ("c. 480 BCE", "circa", 480, "BCE"), ("ca. 480 BCE", "circa", 480, "BCE"), ("circa 480 BCE", "circa", 480, "BCE"),
    ("~480 BCE", "circa", 480, "BCE"), ("c. 1200", "circa", 1200, "CE"),
    ("480s BCE", "decade", 480, "BCE"), ("1640s", "decade", 1640, "CE"),
    ("5th century BCE", "century", 500, "BCE"), ("11th century", "century", 1001, "CE"),
    ("1st century BCE", "century", 100, "BCE"), ("21st century", "century", 2001, "CE"),
    ("331 BCE-10", "month", 331, "BCE"), ("331 BCE-10-01", "day", 331, "BCE"), ("1066-10-14", "day", 1066, "CE"),
])
def test_parse_precision(text, prec, year, era):
    d = P(text)
    assert (d.precision, d.year, d.era, d.calendar) == (prec, year, era, "unspecified")


def test_circa_is_approximate_but_has_no_invented_width():
    d = P("c. 480 BCE")
    assert d.is_approximate and d.bounds() == ((-479, 1, 1), (-479, 12, 31))
    assert not P("480 BCE").is_approximate


@pytest.mark.parametrize("text,lo,hi", [
    ("480s BCE", (-488, 1, 1), (-479, 12, 31)),       # 489–480 BCE
    ("1640s", (1640, 1, 1), (1649, 12, 31)),
    ("5th century BCE", (-499, 1, 1), (-400, 12, 31)),  # 500–401 BCE
    ("1st century BCE", (-99, 1, 1), (0, 12, 31)),      # 100–1 BCE
    ("1st century", (1, 1, 1), (100, 12, 31)),
    ("331 BCE-02", (-330, 2, 1), (-330, 2, 28)),
    ("5 BCE-02", (-4, 2, 1), (-4, 2, 29)),              # 5 BCE = astronomical -4, a Julian leap year
])
def test_bounds(text, lo, hi):
    assert P(text).bounds() == (lo, hi)


def test_leap_rules_follow_the_written_calendar():
    assert P("1900-02-29 [julian]").day == 29
    with pytest.raises(DT.DateError, match="day must be 1-28"):
        P("1900-02-29 [gregorian]")
    assert P("2000-02-29 [gregorian]").day == 29
    assert P("1 BCE-02-29").day == 29  # astronomical year 0 is a leap year


# ------------------------------------------------------------------------------------------- calendars
def test_no_implicit_calendar_conversion():
    j, g = P("1752-09-02 [julian]"), P("1752-09-02 [gregorian]")
    assert (j.year, j.month, j.day) == (g.year, g.month, g.day) == (1752, 9, 2)  # numbers kept as written
    assert j != g and j.calendar == "julian" and g.calendar == "gregorian"
    assert P("1066-10-14").calendar == "unspecified"  # never assumed


def test_gregorian_only_from_its_introduction():
    assert P("1582-10-15 [gregorian]").day == 15
    for bad in ("1582-10-14 [gregorian]", "1066 [gregorian]", "480 BCE [gregorian]"):
        with pytest.raises(DT.DateError, match="before the Gregorian calendar"):
            P(bad)
    assert P("480 BCE [proleptic_gregorian]").calendar == "proleptic_gregorian"


def test_unknown_calendar_is_rejected():
    with pytest.raises(DT.DateError, match="no implicit conversion"):
        P("1066 [hijri]")


# ------------------------------------------------------------------------------------------- ranges
def test_ranges_string_and_object():
    r = P("480 BCE/479 BCE")
    assert isinstance(r, DT.DateRange) and r.start == P("480 BCE") and r.end == P("479 BCE")
    assert P({"start": "480 BCE", "end": "479 BCE"}) == r
    assert P("../479 BCE").start is DT.OPEN and P("c. 480 BCE/?").end is DT.UNKNOWN
    assert P({"start": "unknown", "end": "open"}) == DT.DateRange(DT.UNKNOWN, DT.OPEN)


@pytest.mark.parametrize("bad,needle", [
    ("479 BCE/480 BCE", "before its start"),
    ({"start": "1066", "end": "1065"}, "before its start"),
    ({"start": "11th century", "end": "1000"}, "before its start"),
    ({"start": "480 BCE"}, "needs both start and end"),
    ({"start": "480 BCE", "end": None}, "missing"),
    ({"start": "480 BCE", "end": "479 BCE", "lane": "x"}, "unknown range field"),
    ("1/2/3", "one '/'"),
])
def test_range_errors(bad, needle):
    with pytest.raises(DT.DateError, match=needle):
        P(bad)


def test_overlapping_coarse_range_is_valid():
    r = P({"start": "5th century BCE", "end": "480 BCE"})  # end lies inside the start century
    assert DT.span(r) == ((-499, 1, 1), (-479, 12, 31))
    assert r.is_approximate


# ------------------------------------------------------------------------------------------- round trip
ROUND_TRIP = ["480 BCE", "c. 480 BCE", "480s BCE", "1640s", "5th century BCE", "11th century", "331 BCE-10",
              "331 BCE-10-01", "1066-10-14", "1066-10-14 [julian]", "1 BCE", "1", "480 BCE/479 BCE", "../479 BCE",
              "c. 480 BCE/?", "?/..", "1582-10-15 [gregorian]", "c. 480 BCE [julian]/479 BCE [proleptic_gregorian]"]


@pytest.mark.parametrize("text", ROUND_TRIP)
def test_round_trip_text_and_data(text):
    v = P(text)
    assert DT.format_temporal(v) == text  # these are already canonical
    assert P(DT.format_temporal(v)) == v
    data = DT.to_data(v)
    assert P(data) == v
    assert P(json.loads(json.dumps(data))) == v           # JSON-plain
    assert P(yaml.safe_load(yaml.safe_dump(data))) == v   # YAML-plain


@pytest.mark.parametrize("given,canonical", [("480 BC", "480 BCE"), ("AD 1066", "1066"), ("1066 CE", "1066"),
                                             ("circa  480   B.C.", "c. 480 BCE"), ("~480 BCE", "c. 480 BCE"),
                                             (1066, "1066"), ({"century": 5, "era": "BCE"}, "5th century BCE"),
                                             ({"year": 480, "era": "BC", "precision": "circa"}, "c. 480 BCE"),
                                             ("480 BCE / 479 BCE", "480 BCE/479 BCE"),
                                             ({"start": "c. 480 BCE", "end": "open"}, "c. 480 BCE/..")])
def test_canonical_form(given, canonical):
    assert DT.format_temporal(P(given)) == canonical


def test_yaml_unquoted_date_and_year():
    doc = yaml.safe_load("a: 1066-10-14\nb: 1066\nc: '331 BCE-10-01'\n")
    assert isinstance(doc["a"], dt.date)
    assert DT.format_temporal(P(doc["a"])) == "1066-10-14" and P(doc["a"]).precision == "day"
    assert DT.format_temporal(P(doc["b"])) == "1066"
    assert DT.format_temporal(P(doc["c"])) == "331 BCE-10-01"


def test_to_data_is_deterministic():
    a = json.dumps(DT.to_data(P("c. 480 BCE/?")), sort_keys=True)
    b = json.dumps(DT.to_data(P({"end": "unknown", "start": {"precision": "circa", "era": "BCE", "year": 480}})),
                   sort_keys=True)
    assert a == b


# ------------------------------------------------------------------------------------------- errors
@pytest.mark.parametrize("bad,needle", [
    ("", "empty"), ("yesterday", "cannot read"), ("480 BCE x", "cannot read"), ("BCE 480 BCE", "era twice"),
    ("1066-13", "month must be 1-12"), ("1066-02-30", "day must be"), ("c. 480 BCE-10", "circa applies to a year"),
    (480.5, "whole number"), (True, "not a date"), (None, "not a date"), ([1066], "not a date"),
    (dt.datetime(2020, 1, 1, 12), "time of day"),
    ({"year": 480, "era": "BCX"}, "era must be BCE or CE"), ({"year": 480, "colour": "red"}, "unknown date field"),
    ({"era": "BCE"}, "needs a year"), ({"year": 480, "century": 5}, "either year or century"),
    ({"year": 450, "era": "BCE", "precision": "century"}, "stored by its first year"),
    ({"year": 485, "precision": "decade"}, "decade is written"),
    ({"year": 480, "precision": "fortnight"}, "precision must be"),
    ({"year": 480, "precision": "day"}, "needs a month"), ({"year": 480, "month": 2, "precision": "year"}, "cannot have a month"),
    ({"year": 480, "calendar": "mayan"}, "calendar must be"),
])
def test_parse_errors(bad, needle):
    with pytest.raises(DT.DateError, match=needle):
        P(bad)


def test_parse_date_refuses_ranges():
    with pytest.raises(DT.DateError, match="single date"):
        DT.parse_date({"start": "1", "end": "2"})


# ------------------------------------------------------------------------------------------- order relation
@pytest.mark.parametrize("a,b,rel", [
    ("480 BCE", "479 BCE", "ok"), ("480 BCE", "480 BCE", "ok"), ("479 BCE", "480 BCE", "reversed"),
    ("c. 479 BCE", "480 BCE", "uncertain"), ("5th century BCE", "480 BCE", "ok"), ("480 BCE", "5th century BCE", "ok"),
    ("401 BCE", "5th century BCE", "ok"), ("400 BCE", "5th century BCE", "reversed"),
    ("450s BCE", "c. 480 BCE/479 BCE", "reversed"),   # the range's exact end decides, not its circa start
    ("450s BCE", "480 BCE/c. 479 BCE", "uncertain"),
    ("480 BCE/..", "500 BCE", "reversed"), ("?/470 BCE", "500 BCE", "ok"),
    ("1752-09-14 [gregorian]", "1752-09-03 [julian]", "uncertain"),   # same year, different calendars
    ("1753-01-01 [gregorian]", "1752-12-31 [julian]", "reversed"),    # years differ: decidable without conversion
])
def test_order_relation(a, b, rel):
    assert DT.order_relation(P(a), P(b)) == rel


# ------------------------------------------------------------------------------------------- scene validation
def _ctx(**kw):
    base = dict(sources={"src.a", "src.b", "src.note"}, registry=load_registry_file(BUILTIN_REGISTRY),
                source_types={"src.a": "scholarly_source", "src.b": "primary_source", "src.note": "editorial_note"})
    base.update(kw)
    return SceneContext(**base)


SCENE = {
    "id": "scene.chrono", "contract": "hsd/1.1", "seed": 3, "period_label": "5th century BCE",
    "period": "5th century BCE", "chronology_order": "chronological",
    "places": [{"id": "city_a", "label": "City A", "x": 0.2, "y": 0.7, "certainty": "high", "source_refs": ["src.a"]}],
    "territories": [{"id": "region_1", "date_label": "c. 480 BCE", "date": "c. 480 BCE",
                     "geometry": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]], "certainty": "medium", "source_refs": ["src.a"]}],
    "chronology": [
        {"id": "ev_one", "label": "First change", "date": "490 BCE", "certainty": "high", "source_refs": ["src.a"]},
        {"id": "ev_two", "label": "Second change", "date": {"start": "c. 480 BCE", "end": "479 BCE"},
         "date_label": "c. 480–479 BCE", "certainty": "disputed", "source_refs": ["src.a", "src.b"], "lane": "west"},
        {"id": "ev_three", "label": "Third change", "date": "450s BCE", "certainty": "low"},
        {"id": "ev_four", "label": "Later change", "date": "c. 410 BCE", "certainty": "unknown"},
    ],
    "events": [{"id": "show_two", "action": "highlight", "target": "ev_two", "at": 0.5, "duration_s": 1.5}],
}


def _scene(fn=None):
    s = copy.deepcopy(SCENE)
    if fn:
        fn(s)
    return s


def _issues(scene, level, ctx=None):
    return [f"{p}: {m}" for lvl, p, m in validate_scene(scene, ctx or _ctx()) if lvl == level]


def test_valid_dated_scene_is_clean():
    assert validate_scene(_scene(), _ctx()) == []


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["chronology"][0].update(date="0 BCE"), "year 0 does not exist"),
    (lambda s: s["chronology"][0].update(date="480 BCE/490 BCE"), "before its start"),
    (lambda s: s["chronology"][0].update(date="sometime"), "cannot read date"),
    (lambda s: s["territories"][0].update(date="-480"), "negative year"),
    (lambda s: s.update(period="nope"), "invalid date"),
    (lambda s: s["chronology"][0].update(date="400 BCE"), "is listed after"),
    (lambda s: s.update(chronology_order="sorted"), "invalid chronology_order"),
    (lambda s: s["chronology"][0].pop("date"), "missing required field 'date'"),
    (lambda s: s["chronology"][0].update(source_refs=[]), "without source_refs"),
    (lambda s: s["chronology"][0].update(lane="West Lane"), "lane must be a slug"),
    (lambda s: s["chronology"][0].update(when="490 BCE"), "unknown field 'when'"),
    (lambda s: s.update(contract="hsd/1.0"), "needs contract hsd/1.1"),
])
def test_dated_scene_errors(mutate, needle):
    errs = _issues(_scene(mutate), "ERROR")
    assert any(needle in e for e in errs), errs


def test_reversed_chronology_names_both_items():
    s = _scene(lambda s: s["chronology"].reverse())
    errs = _issues(s, "ERROR")
    assert any(e.startswith("chronology[3].date") and "'490 BCE' is listed after '450s BCE' (chronology[1].date)" in e
               for e in errs), errs
    assert any(e.startswith("chronology[2].date") and "is listed after '450s BCE'" in e for e in errs), errs
    warns = _issues(s, "WARN")  # c. 410 BCE before 450s BCE: circa, so only "may be out of order"
    assert any(w.startswith("chronology[1].date") and "may be out of order" in w for w in warns), warns


def test_editorial_or_absent_order_is_not_checked():
    for order in ("editorial", None):
        def mut(s, order=order):
            s["chronology"].reverse()
            if order is None:
                s.pop("chronology_order")
            else:
                s["chronology_order"] = order
        assert _issues(_scene(mut), "ERROR") == []


def test_approximate_overlap_in_order_is_a_warning_not_an_error():
    s = _scene(lambda s: s["chronology"].insert(1, {"id": "ev_x", "label": "X", "date": "c. 495 BCE",
                                                    "certainty": "low"}))
    assert _issues(s, "ERROR") == []
    assert any("may be out of order" in w for w in _issues(s, "WARN"))


def test_mixed_calendars_same_year_warn():
    s = _scene(lambda s: s.update(period=None, period_label=None, chronology=[
        {"id": "a1", "label": "A", "date": "1752-09-14 [gregorian]", "certainty": "low"},
        {"id": "a2", "label": "B", "date": "1752-09-03 [julian]", "certainty": "low"}], events=[]))
    s.pop("period"), s.pop("period_label")
    s["territories"][0].pop("date")
    assert _issues(s, "ERROR") == [] and any("different calendars" in w for w in _issues(s, "WARN"))


def test_chronology_issues_helper_is_deterministic():
    items = [("c[0]", P("480 BCE")), ("c[1]", P("490 BCE")), ("c[2]", P("c. 495 BCE"))]
    assert chronology_issues(items) == chronology_issues(list(items))
    assert [lvl for lvl, _, _ in chronology_issues(items)] == ["ERROR", "WARN"]  # circa → undecidable


@pytest.mark.parametrize("mutate,needle", [
    (lambda s: s["territories"][0].update(date_label="480 BCE"), "uncertain fact shown as exact"),
    (lambda s: s["territories"][0].update(date_label="470 BCE", date="470s BCE"), "uncertain fact shown as exact"),
    (lambda s: s["territories"][0].update(date_label="481 BCE", date="480 BCE"), "does not match"),
    (lambda s: s.update(period_label="4th century BCE"), "does not match"),
    (lambda s: s["chronology"][2].update(date="350s BCE"), "outside the scene period"),
    (lambda s: s["chronology"][0].update(source_refs=["src.note"]), "cites only editorial notes"),
    (lambda s: s["chronology"][1].update(source_refs=["src.a"]), "single source"),
    (lambda s: s.pop("chronology"), "no chronology items"),
])
def test_dated_scene_warnings(mutate, needle):
    s = _scene(mutate)
    if "chronology" not in s:
        s["events"] = []
    warns = _issues(s, "WARN")
    assert any(needle in w for w in warns), warns


def test_free_text_labels_are_not_compared():
    s = _scene(lambda s: s["territories"][0].update(date_label="Late period"))
    assert validate_scene(s, _ctx()) == []


def test_source_supports_must_list_the_claim():
    ctx = _ctx(source_supports={"src.a": ("city_a", "region_1", "ev_one")})
    s = _scene()
    warns = _issues(s, "WARN", ctx)
    assert any("ev_two" in w and "source 'src.a' lists what it supports" in w for w in warns), warns
    assert not any(w.startswith("chronology[0]") for w in warns)


def test_contract_1_0_scene_without_new_fields_still_valid():
    s = _scene(lambda s: [s.pop(k) for k in ("period", "chronology_order", "chronology")])
    s["contract"] = "hsd/1.0"
    s["territories"][0].pop("date")
    s["events"] = []
    assert _issues(s, "ERROR") == []


def test_project_contract_1_0_blocks_new_fields_when_scene_does_not_declare():
    s = _scene(lambda s: s.pop("contract"))
    errs = _issues(s, "ERROR", _ctx(contract=(1, 0, 0)))
    assert any("'chronology' needs contract hsd/1.1" in e for e in errs)
    assert any("territories[0].date" in e and "needs contract" in e for e in errs)
    assert _issues(s, "ERROR", _ctx(contract=(1, 1, 0))) == []


def test_validation_with_dates_is_deterministic():
    bad = _scene(lambda s: (s["chronology"].reverse(), s["territories"][0].update(date="0")))
    assert validate_scene(copy.deepcopy(bad), _ctx()) == validate_scene(copy.deepcopy(bad), _ctx())


# ------------------------------------------------------------------------------------------- project / lint / CLI
def _fixture_doc() -> dict:
    return yaml.safe_load((FIXTURE / "video.yaml").read_text(encoding="utf-8"))


def _project(tmp_path: Path, doc: dict, name="proj") -> Path:
    d = tmp_path / name
    d.mkdir(exist_ok=True)
    (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return d


def test_source_year_is_a_validated_date(tmp_path):
    doc = _fixture_doc()
    doc["history"]["sources"][0]["year"] = 1999
    assert [m for _, lvl, m in lint_video(_project(tmp_path, doc)) if lvl == "ERROR"] == []
    doc["history"]["sources"][0]["year"] = "0 BCE"
    errs = [m for _, lvl, m in lint_video(_project(tmp_path, doc)) if lvl == "ERROR"]
    assert any("invalid publication date" in m and "year 0" in m for m in errs), errs


@pytest.fixture
def scene_template(tmp_path, monkeypatch):
    tdir = tmp_path / "tpl" / "hx_scene_test"
    tdir.mkdir(parents=True)
    fields = [{"key": k, "type": "text"} for k in C.SCENE_TOP_KEYS]
    (tdir / "schema.json").write_text(json.dumps({"name": "hx_scene_test", "history_scene": True, "fields": fields}))
    (tdir / "template.js").write_text("/* test-only */")
    monkeypatch.setenv("KHORDEGIR_TEMPLATES", str(tmp_path / "tpl"))
    return "hx_scene_test"


def _dated_doc(template: str) -> dict:
    doc = _fixture_doc()
    doc["history"]["contract"] = "hsd/1.1.0"
    doc["history"]["sources"] = [
        {"id": "src.a", "title": "Synthetic study", "type": "scholarly_source", "note": "fixture", "year": 2001},
        {"id": "src.b", "title": "Synthetic record", "type": "primary_source", "note": "fixture",
         "supports": ["ev_two", "ev_missing"]},
        {"id": "src.unused", "title": "Never cited", "type": "dataset", "note": "fixture"},
    ]
    scene = dict(_scene(), template=template, say="A sequence of dated changes.")
    scene.pop("contract")
    doc["slides"] = [scene]
    return doc


def test_dated_scene_lints_clean_and_blocks_on_reversed_order(tmp_path, scene_template):
    doc = _dated_doc(scene_template)
    issues = [(n, lvl, m) for n, lvl, m in lint_video(_project(tmp_path, doc)) if lvl in ("ERROR", "WARN")]
    assert [i for i in issues if i[1] == "ERROR"] == [], issues
    doc["slides"][0]["chronology"].reverse()
    errs = [(n, m) for n, lvl, m in lint_video(_project(tmp_path, doc)) if lvl == "ERROR"]
    assert any(n == 1 and "chronology_order is chronological" in m for n, m in errs), errs
    from argparse import Namespace
    from khordegir.cli import _lint_gate
    assert _lint_gate(Namespace(folder=str(_project(tmp_path, doc)), skip_lint=False, force=False)) is False


def test_source_coverage_report(tmp_path, scene_template):
    d = _project(tmp_path, _dated_doc(scene_template))
    cov = project_report(d)["source_coverage"]
    assert cov["scenes"] == 1
    by = {c["id"]: c for c in cov["claims"]}
    assert set(by) == {"city_a", "region_1", "ev_one", "ev_two", "ev_three", "ev_four"}
    assert by["ev_two"]["status"] == "sourced" and by["ev_two"]["source_refs"] == ["src.a", "src.b"]
    assert by["ev_two"]["date"] == "c. 480 BCE/479 BCE" and by["ev_two"]["claim"] == "scene.chrono/ev_two"
    assert by["ev_three"]["status"] == "uncertain" and by["ev_three"]["date"] == "450s BCE"
    assert by["city_a"]["date"] is None
    src = {s["id"]: s for s in cov["sources"]}
    assert src["src.a"]["cited_by"] == sorted(["scene.chrono/city_a", "scene.chrono/region_1", "scene.chrono/ev_one",
                                               "scene.chrono/ev_two"])
    assert src["src.b"]["supports_uncited"] == ["ev_missing"]
    s = cov["summary"]
    assert (s["claims"], s["sourced"], s["uncertain"], s["unsupported"], s["unresolved"]) == (6, 4, 2, 0, 0)
    assert s["unused_sources"] == ["src.unused"] and s["covered"] is True


def test_source_coverage_flags_unsupported_and_unresolved():
    doc = {"history": {"sources": [{"id": "src.a", "title": "t", "type": "dataset", "note": "n"}]}}
    slide = {"id": "s1", "places": [
        {"id": "p1", "label": "P", "x": 0, "y": 0, "certainty": "high"},
        {"id": "p2", "label": "P", "x": 0, "y": 0, "certainty": "medium", "source_refs": ["src.zzz"]},
        {"id": "p3", "label": "P", "x": 0, "y": 0, "certainty": "sure"}]}
    cov = source_coverage(doc, [(1, slide)])
    assert [c["status"] for c in cov["claims"]] == ["unsupported", "unresolved", "invalid"]
    assert cov["summary"]["covered"] is False


def test_history_cli_json_has_coverage_and_is_reproducible(tmp_path, scene_template):
    d = _project(tmp_path, _dated_doc(scene_template))
    env = dict(os.environ)
    run = lambda *a: subprocess.run([sys.executable, "-m", "khordegir", "history", str(d), *a], cwd=ROOT,
                                    capture_output=True, text=True, env=env, timeout=100)
    r1, r2 = run("--json"), run("--json")
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert r1.stdout == r2.stdout
    rep = json.loads(r1.stdout)
    assert rep["contract"] == f"hsd/{C.CONTRACT_VERSION}" and rep["declared_contract"] == "hsd/1.1.0" and rep["source_coverage"]["summary"]["claims"] == 6
    txt = run()
    assert txt.returncode == 0 and "claims 6 · sourced 4 · uncertain 2" in txt.stdout and "unused sources src.unused" in txt.stdout


def test_fixture_report_has_empty_coverage():
    cov = project_report(FIXTURE)["source_coverage"]
    assert cov["scenes"] == 0 and cov["claims"] == [] and cov["summary"]["unused_sources"] == ["src.synthetic.fixture"]
