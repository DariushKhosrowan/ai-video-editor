#!/usr/bin/env python3
"""Build examples/history-map-sequence/video.yaml (Phase 2.4 multi-beat example) from the sourced examples.

Four history_map beats on ONE map frame (natural_earth, 19–56°E × 27–43.5°N, Natural Earth basemap), joined by
``map_transition`` (each beat clears its data layers, the next one carries the base map in; every camera starts where
the previous one ended):

1. territories — Persia 539 → 525 BCE (Cambyses takes Egypt): the 2.3 states, reused from examples/history-territories;
2. route       — Alexander's march 334–331 BCE to Gaugamela: the 2.2 route, reused from examples/history-route-campaign
                 (cut at Gaugamela, its uncertain stretches and waypoints kept);
3. units       — after Gaugamela (Arrian 3.16): Darius flees through the Armenian mountains to Media, Alexander marches
                 from Arbela to Babylon (which surrenders) and in twenty days to Susa; sides / strengths reused from
                 examples/history-battle-phases (Arrian), the moves from Arrian 3.16 (new source);
4. network     — the roads of the empire: Herodotus' Royal Road Sardis–Susa (5.52–54, 111 stations) and the roads from
                 Babylon via Susa to Persepolis and from Babylon via Ecbatana (Iranica, "Achaemenid dynasty ii").

Reused features / sources are COPIED from those examples at build time (ids of colliding sources renamed), so this
example says nothing they do not; new claims cite Arrian 3.16, Herodotus 5.52–53 and Iranica. Positions, paths and
outlines are schematic (see each example's editorial note and src.editorial.sequence).

    python3 docs/historical-visual-system/tools/build_sequence_example.py          # (re)write the example
    python3 docs/historical-visual-system/tools/build_sequence_example.py --check  # exit 1 when it is stale
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from khordegir.history.cartography import to_unit_fn  # noqa: E402
from khordegir.history.projection import MapFrame  # noqa: E402

EX = ROOT / "examples"
OUT = EX / "history-map-sequence" / "video.yaml"
MAP = {"projection": "natural_earth", "bounds": [19.0, 27.0, 56.0, 43.5], "basemap": "geo.ne50m.east_med",
       "graticule_step": 5}
BASE = ["water", "land", "lakes", "rivers", "coastline", "graticule"]
# the cut views: slide k+1 starts exactly where slide k ends (consistent camera; checked by lint)
V_WIDE = {"x": 0.5, "y": 0.5, "zoom": 1}
V_EAST = {"x": 0.7, "y": 0.52, "zoom": 1.5}
# 9:16 (HSD 1.10 camera_formats): the 16:9 views show a central strip of this wide frame in a portrait frame (Egypt,
# Sardis, Susa, Persepolis cropped out). Each beat's 9:16 camera FITS its key sites into the portrait frame minus the
# fixed boxes (inset: boxes), zooming out below the cover scale where needed (min_zoom: contain → the map becomes an
# inset on a paper mat). A beat that carries in starts on the previous beat's resolved end view (portrait_views()).
P_FIT = {
    "empire": {"fit": ["cap.memphis", "cap.sardis", "cap.pasargadae", "cap.babylon"], "inset": "boxes", "padding": 72},
    "march": {"fit": ["route.alexander"], "inset": "boxes", "padding": 90},
    "after": {"fit": ["battle.gaugamela", "site.babylon", "site.susa", "site.ecbatana", "u.mac", "u.per"],
              "inset": "boxes", "padding": 80},
    "roads": {"fit": ["site.sardis", "site.babylon", "site.susa", "site.ecbatana", "site.persepolis"], "inset": "boxes",
              "padding": 120},
}
OUT_CLEAR = {"out": "clear", "duration_s": 0.8}
CARRY_CLEAR = {"in": "carry", "out": "clear", "duration_s": 0.8}
CARRY = {"in": "carry", "duration_s": 0.8}
ACCESS = "2026-12-29"


def _load(name):
    return yaml.safe_load((EX / name / "video.yaml").read_text(encoding="utf-8"))


def _uv(lon, lat):
    f = to_unit_fn(MapFrame(MAP), "lonlat")
    u, v = f(lon, lat)
    return [round(u, 4), round(v, 4)]


def _feat(slide, fid):
    return copy.deepcopy(next(f for f in slide["features"] if f["id"] == fid))


def build() -> dict:
    terr, route, battle = _load("history-territories"), _load("history-route-campaign"), _load("history-battle-phases")
    ren = {("route", "src.arrian"): "src.arrian.march", ("route", "src.britannica"): "src.britannica.alexander",
           ("battle", "src.arrian"): "src.arrian.army", ("battle", "src.britannica"): "src.britannica.gaugamela",
           ("battle", "src.livius"): "src.livius.battle", ("battle", "src.iranica"): "src.iranica.gaugamela"}

    def refs(where, ids):
        return [ren.get((where, r), r) for r in ids]

    # ------------------------------------------------------------------ slide 1: territories (reused, 2.3)
    t1 = terr["slides"][0]
    feats1 = [_feat(t1, i) for i in ("st.persia.539", "st.egypt.553", "st.persia.525", "cap.babylon", "cap.memphis",
                                     "cap.sardis", "cap.pasargadae")]
    pol = {p["id"]: copy.deepcopy(p) for p in t1["polities"]}
    s1 = {
        "template": "history_map", "say": "By 525 BCE Persia held the lands from Egypt to Iran.", "duration": 12,
        "seed": 3, "id": "scene.sequence.empire", "title": "Persia, 539–525 BCE",
        "period_label": "Cyrus and Cambyses · outlines schematic", "period": "539 BCE/525 BCE",
        "map": MAP, "layers": BASE + ["territories", "symbols", "labels", "legend"],
        "legend": {"show": True, "title": "Territories (schematic)", "position": "bottom_left"},
        "polities": [pol["pol.persia"], pol["pol.egypt"]],
        "features": feats1,
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.persia", "action": "reveal_territory", "target": "st.persia.539", "at_s": 0.9, "duration_s": 1.0,
             "date_label": "539 BCE"},
            {"id": "ev.egypt.on", "action": "reveal_territory", "target": "st.egypt.553", "at_s": 1.2, "duration_s": 1.0},
            {"id": "ev.egypt", "action": "transition_territory", "from": ["st.persia.539", "st.egypt.553"],
             "to": ["st.persia.525"], "change": "expansion", "at_s": 4.0, "duration_s": 2.2, "ease": "soft_in_out",
             "date_label": "525 BCE"},
        ],
        "camera": {"start": V_WIDE, "keyframes": []},
        "map_transition": OUT_CLEAR,
    }

    # ------------------------------------------------------------------ slide 2: route (reused, 2.2; cut at Gaugamela)
    r1 = route["slides"][0]
    rt = _feat(r1, "route.alexander")
    stop = rt["waypoints"].index("battle.gaugamela")
    cut = 25  # coordinates 0..24: Pella … Gaugamela
    rt["geometry"]["coordinates"] = rt["geometry"]["coordinates"][:cut]
    rt["segments"] = [dict(sg, source_refs=refs("route", sg["source_refs"])) for sg in rt["segments"] if sg["to"] < cut]
    rt["waypoints"] = rt["waypoints"][:stop + 1]
    rt["date"], rt["date_label"] = "334 BCE/331 BCE", "334–331 BCE"
    rt["label_at"] = [37.0, 39.6]  # in eastern Anatolia: free of the stops around Gordium and Miletus
    rt["source_refs"] = refs("route", rt["source_refs"])
    feats2 = [rt]
    for wid in rt["waypoints"]:
        f = _feat(r1, wid)
        f["source_refs"] = refs("route", f["source_refs"])
        feats2.append(f)
    s2 = {
        "template": "history_map", "say": "Two centuries later Alexander marched against that empire.", "duration": 14.4,
        "seed": 5, "id": "scene.sequence.march", "continues": True, "period": "334 BCE/331 BCE",
        # no title cartouche: the route's western stops (Pella, Granicus) sit under it at the wide view; the legend title
        # carries the period instead (as in history-route-campaign)
        "map": MAP, "layers": BASE + ["routes", "symbols", "labels", "legend"],
        "legend": {"show": True, "title": "Alexander's march, 334–331 BCE", "position": "bottom_right"},
        "features": feats2,
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.march", "action": "reveal_route", "target": "route.alexander", "at_s": 1.0, "duration_s": 9.0,
             "ease": "soft_in_out", "route_style": {"head": True, "chevrons": True, "ghost": True, "trail_px": 140}},
        ],
        "camera": {"start": V_WIDE, "keyframes": [
            {"id": "kf.east", "to": V_EAST, "at_s": 10.4, "duration_s": 1.4, "ease": "slow_in_out"}]},
        "map_transition": CARRY_CLEAR,
    }

    # ------------------------------------------------------------------ slide 3: after Gaugamela (Arrian 3.16)
    b1 = battle["slides"][0]
    sides = copy.deepcopy(b1["sides"])
    for sd in sides:
        sd["strength"]["source_refs"] = refs("battle", sd["strength"]["source_refs"])
    gaug, arbela, babylon, susa, ecb = (43.45, 36.60), (44.01, 36.19), (44.42, 32.54), (48.25, 32.19), (48.52, 34.80)
    feats3 = [
        {"id": "battle.gaugamela", "kind": "battle", "label": "Gaugamela", "priority": "primary", "certainty": "low",
         "date": "331 BCE", "source_refs": ["src.livius.gaugamela", "src.britannica.gaugamela", "src.editorial.sequence"],
         "geometry": {"type": "point", "coordinates": list(gaug)}},
        {"id": "site.arbela", "kind": "city", "label": "Arbela", "priority": "minor", "certainty": "medium",
         "source_refs": ["src.arrian.flight", "src.editorial.sequence"], "geometry": {"type": "point", "coordinates": list(arbela)}},
        {"id": "site.babylon", "kind": "capital", "label": "Babylon", "priority": "primary", "certainty": "medium",
         "source_refs": ["src.arrian.flight", "src.editorial.sequence"], "geometry": {"type": "point", "coordinates": list(babylon)}},
        {"id": "site.susa", "kind": "capital", "label": "Susa", "certainty": "medium",
         "source_refs": ["src.arrian.flight", "src.editorial.sequence"], "geometry": {"type": "point", "coordinates": list(susa)}},
        {"id": "site.ecbatana", "kind": "capital", "label": "Ecbatana (Media)", "certainty": "medium",
         "source_refs": ["src.arrian.flight", "src.editorial.sequence"], "geometry": {"type": "point", "coordinates": list(ecb)}},
    ]
    small = {"type": "line", "blocks": 2, "frontage": 0.03, "depth": 0.01}
    # army tokens stand BESIDE the sites they reach (a token on a site would hide the site's own symbol and label)
    units = [
        {"id": "u.mac", "side": "side.mac", "type": "cavalry_heavy", "label": "Alexander", "anchor": _uv(42.4, 36.1),
         "facing": "east", "formation": small, "placement": "schematic", "certainty": "high",
         "source_refs": ["src.arrian.army", "src.arrian.flight"]},
        {"id": "u.per", "side": "side.per", "type": "cavalry_heavy", "label": "Darius III", "anchor": _uv(44.7, 37.45),
         "facing": "west", "formation": small, "placement": "schematic", "certainty": "high",
         "source_refs": ["src.arrian.army", "src.arrian.flight"]},
    ]
    s3 = {
        "template": "history_map", "say": "At Gaugamela the Persian king fled; Babylon and Susa opened their gates.",
        "duration": 13, "seed": 9, "id": "scene.sequence.after", "continues": True, "title": "After Gaugamela, 331 BCE",
        "period_label": "Arrian 3.16 · positions schematic", "period": "331 BCE",
        "map": MAP, "layers": BASE + ["symbols", "labels", "legend"],
        "legend": {"show": True, "title": "October–December 331 BCE", "position": "bottom_left"},
        "unit_pack": "units.classical.achaemenid_greek",
        "sides": sides, "units": units, "features": feats3,
        "phases": [
            {"id": "ph.battle", "label": "Gaugamela: Darius flees", "caption": "Arrian 3.14–15", "at_s": 0.4,
             "duration_s": 2.8, "certainty": "disputed", "source_refs": ["src.arrian_battle", "src.livius.battle"]},
            {"id": "ph.flight", "label": "To Media; Babylon surrenders", "caption": "Arrian 3.16", "at_s": 3.2,
             "duration_s": 4.2, "certainty": "medium", "source_refs": ["src.arrian.flight"]},
            {"id": "ph.susa", "label": "Susa: 50,000 talents", "caption": "Arrian 3.16 · twenty days from Babylon",
             "at_s": 7.4, "duration_s": 3.2, "certainty": "medium", "source_refs": ["src.arrian.flight"]},
        ],
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.battle", "action": "engage", "target": "u.mac", "against": "u.per", "at_s": 0.6, "duration_s": 1.8,
             "certainty": "medium", "source_refs": ["src.arrian_battle"], "label": "Battle, 1 October 331"},
            {"id": "ev.rout", "action": "unit_state", "target": "u.per", "state": "routed", "at_s": 2.4, "duration_s": 0.6,
             "certainty": "disputed", "source_refs": ["src.arrian_battle", "src.livius.battle"],
             "note": "Arrian: Darius the first to flee; the Astronomical Diary says his troops deserted him (Livius)"},
            # move_unit carries no claim of its own: the units and phases cite Arrian 3.16 — Darius 'through the mountains
            # of Armenia towards Media' (3.16.1; path schematic); Alexander 'from Arbela … straight towards Babylon'
            # (3.16.3), then 'in twenty days … at Susa from Babylon' (3.16.7)
            {"id": "ev.flee", "action": "move_unit", "target": "u.per", "at_s": 3.4, "duration_s": 3.6,
             "path": [_uv(45.0, 37.5), _uv(46.6, 36.6), _uv(47.7, 35.6)]},
            {"id": "ev.babylon", "action": "move_unit", "target": "u.mac", "at_s": 3.6, "duration_s": 3.4,
             "path": [_uv(43.6, 35.6), _uv(43.5, 33.0)]},
            {"id": "ev.susa", "action": "move_unit", "target": "u.mac", "at_s": 7.6, "duration_s": 2.6,
             "path": [_uv(47.3, 32.9)]},
        ],
        "camera": {"start": V_EAST, "keyframes": []},
        "map_transition": CARRY_CLEAR,
    }

    # ------------------------------------------------------------------ slide 4: the roads of the empire (network)
    sites = {"site.sardis": ("Sardis", (28.04, 38.49), "city"), "site.babylon": ("Babylon", babylon, "capital"),
             "site.susa": ("Susa", susa, "capital"), "site.ecbatana": ("Ecbatana", ecb, "capital"),
             "site.persepolis": ("Persepolis", (52.89, 29.93), "capital")}
    feats4 = [{"id": k, "kind": kind, "label": lab, "certainty": "medium",
               "priority": "primary" if k in ("site.susa", "site.sardis") else "secondary",
               "source_refs": ["src.iranica.empire", "src.editorial.sequence"],
               "geometry": {"type": "point", "coordinates": list(xy)}} for k, (lab, xy, kind) in sites.items()]
    unknown_vol = {"rank": "unknown", "certainty": "unknown", "basis": "editorial",
                   "note": "No traffic figures survive: Herodotus counts stations and days, not travellers or loads."}
    hubs = [
        {"id": "hub.susa", "site": "site.susa", "importance": "major", "kind": "capital", "certainty": "high",
         "source_refs": ["src.iranica.empire", "src.herodotus.royal_road"]},
        {"id": "hub.sardis", "site": "site.sardis", "importance": "secondary", "kind": "city", "certainty": "high",
         "source_refs": ["src.herodotus.royal_road", "src.iranica.empire"]},
        {"id": "hub.babylon", "site": "site.babylon", "importance": "major", "kind": "capital", "certainty": "high",
         "source_refs": ["src.iranica.empire"]},
        {"id": "hub.ecbatana", "site": "site.ecbatana", "importance": "secondary", "kind": "capital", "certainty": "high",
         "source_refs": ["src.iranica.empire"]},
        {"id": "hub.persepolis", "site": "site.persepolis", "importance": "secondary", "kind": "capital", "certainty": "high",
         "source_refs": ["src.iranica.empire"]},
    ]
    links = [
        {"id": "link.royal_road", "from": "hub.sardis", "to": "hub.susa", "kind": "other", "direction": "both",
         "certainty": "low", "label": "Royal Road: 111 stations", "source_refs": ["src.herodotus.royal_road", "src.iranica.empire"],
         "via": [[32.0, 39.4], [35.6, 38.7], [38.6, 37.9], [42.4, 36.9], [45.6, 34.4]], "volume": dict(unknown_vol),
         "note": "Sardis to Susa through Lydia, Phrygia, the Halys, Cappadocia, Cilicia, Armenia, Matiene and Cissia "
                 "(Herodotus 5.52); the course between those regions is debated — the path is schematic"},
        {"id": "link.babylon_susa", "from": "hub.babylon", "to": "hub.susa", "kind": "other", "direction": "both",
         "certainty": "medium", "source_refs": ["src.iranica.empire"], "volume": dict(unknown_vol)},
        {"id": "link.susa_persepolis", "from": "hub.susa", "to": "hub.persepolis", "kind": "other", "direction": "both",
         "certainty": "medium", "source_refs": ["src.iranica.empire"], "volume": dict(unknown_vol), "curve": -0.15},
        {"id": "link.babylon_ecbatana", "from": "hub.babylon", "to": "hub.ecbatana", "kind": "other", "direction": "both",
         "certainty": "medium", "source_refs": ["src.iranica.empire"], "volume": dict(unknown_vol), "curve": 0.12,
         "note": "the road 'from Babylon through the Zagros Mountains and via Ecbatana to Bactria and India' (Iranica)"},
    ]
    s4 = {
        "template": "history_map", "say": "He now held the roads that had tied the empire together.", "duration": 13,
        "seed": 11, "id": "scene.sequence.roads", "continues": True, "title": "The roads of the empire",
        "period_label": "Herodotus 5.52–54 · paths schematic", "period": "500 BCE/330 BCE",
        "map": MAP, "layers": BASE + ["symbols", "labels", "legend"],
        "legend": {"show": True, "title": "Achaemenid roads", "position": "bottom_left"},
        "network": {"kind": "mixed", "paths": "schematic", "pulse": "major", "flow": True},
        "features": feats4, "hubs": hubs, "links": links,
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.roads", "action": "reveal_network", "at_s": 2.0, "duration_s": 1.6, "stagger_s": 0.6,
             "order": "listed", "ease": "soft_in_out"},
            {"id": "ev.royal", "action": "highlight_path", "path": ["hub.sardis", "hub.susa"], "at_s": 6.6, "duration_s": 3.2},
        ],
        "camera": {"start": V_EAST, "keyframes": [
            {"id": "kf.wide", "to": V_WIDE, "at_s": 0.4, "duration_s": 1.4, "ease": "slow_in_out"}]},
        "map_transition": CARRY,
    }

    portrait_views([s1, s2, s3, s4])

    # ------------------------------------------------------------------ sources (copied; colliding ids renamed)
    used = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "source_refs" and isinstance(v, list):
                    used.update(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    slides = [s1, s2, s3, s4]
    walk(slides)
    srcs = {}
    for where, doc in (("terr", terr), ("route", route), ("battle", battle)):
        for s in doc["history"]["sources"]:
            sid = ren.get((where, s["id"]), s["id"])
            if sid in used and sid not in srcs:
                srcs[sid] = dict(copy.deepcopy(s), id=sid)
    srcs["src.arrian.flight"] = {
        "id": "src.arrian.flight", "title": "Arrian, The Anabasis of Alexander 3.16, tr. E. J. Chinnock (1884) — "
        "Escape of Darius into Media; march of Alexander to Babylon and Susa", "type": "primary_source",
        "author": "Arrian (Lucius Flavius Arrianus)",
        "url": "https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_III/Chapter_XVI", "access_date": ACCESS,
        "note": "Immediately after the battle Darius marched through the mountains of Armenia towards Media; from Arbela "
                "Alexander advanced straight towards Babylon, which surrendered; in twenty days he reached Susa, where he "
                "took 50,000 talents."}
    srcs["src.herodotus.royal_road"] = {
        "id": "src.herodotus.royal_road", "title": "Herodotus, Histories 5.52–53, tr. A. D. Godley — the royal road from "
        "Sardis to Susa", "type": "primary_source", "author": "Herodotus",
        "url": "https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0126%3Abook%3D5%3Achapter%3D52",
        "access_date": ACCESS,
        "note": "Royal stations and resting places all along the road; through Lydia and Phrygia, across the Halys, "
                "Cappadocia, Cilicia, Armenia, Matiene, the Cissian land to Susa: 111 stages, 450 parasangs, ninety days."}
    srcs["src.iranica.empire"] = {
        "id": "src.iranica.empire", "title": "ACHAEMENID DYNASTY ii. The empire — Encyclopaedia Iranica",
        "type": "scholarly_source", "author": "Rüdiger Schmitt", "year": 1983,
        "url": "https://www.iranicaonline.org/articles/achaemenid-dynasty/achaemenid-dynasty-ii-the-empire/",
        "access_date": ACCESS,
        "note": "Susa the administrative capital (Ecbatana under Cyrus); royal residence by season also in Babylon and "
                "Ecbatana; Darius' roads connected Susa and Babylon with the provincial capitals; the Royal Road "
                "(Herodotus 5.52–54) Susa–Sardis, 450 parasangs, 111 post-stations; other roads from Babylon via Susa to "
                "Persepolis and from Babylon through the Zagros via Ecbatana to Bactria and India."}
    srcs["src.editorial.sequence"] = {
        "id": "src.editorial.sequence", "title": "Editorial note on the multi-beat map sequence of this example",
        "type": "editorial_note",
        "note": "Four beats on one map frame (docs/historical-visual-system/tools/build_sequence_example.py). Territory "
                "outlines, the route and the Gaugamela site are copied from the history-territories and "
                "history-route-campaign examples (schematic; see their notes). Army tokens and their paths after "
                "Gaugamela are schematic (Arrian 3.16 gives the destinations and the 'mountains of Armenia', not a "
                "track); the road paths between their end points are schematic. Site markers are rounded modern "
                "positions (Erbil for Arbela, Hamadan for Ecbatana), not gazetteer-checked here. Base map: modern "
                "coastlines and rivers (Natural Earth)."}
    supports = {}
    for s in slides:
        for coll in ("features", "hubs", "links", "units", "phases", "sides", "events"):
            for it in s.get(coll) or []:
                for r in it.get("source_refs") or []:
                    supports.setdefault(r, []).append(it["id"])
                if coll == "sides" and isinstance(it.get("strength"), dict):
                    for r in it["strength"].get("source_refs") or []:
                        supports.setdefault(r, []).append(it["id"] + ".strength")
    for sid, s in srcs.items():
        if s["type"] != "editorial_note":
            s["supports"] = sorted(set(supports.get(sid, [])))
    order = sorted(srcs, key=lambda k: (srcs[k]["type"] == "editorial_note", k))
    return {
        "title": "Persia and Alexander on one map: four beats (schematic)", "theme": "mazda-living-atlas", "seed": 41,
        "presenter": "hidden",
        "history": {"contract": "hsd/1.11.0", "asset_registry": "builtin",
                    "assets": ["geo.ne50m.east_med", "units.classical.achaemenid_greek"],
                    "formats": ["16:9", "9:16"], "sources": [srcs[k] for k in order]},
        "slides": slides,
    }


def _resolved(slide, t_end: bool):
    """The 9:16 camera of a slide at t = 0 (start) or at its end, resolved by the planner (exact floats)."""
    from khordegir.history import map_plan as MP
    w, h = 1080, 1920
    p = MP.plan(slide, w, h)
    fr = MapFrame(slide["map"])
    vp = MP.slide_viewport(MP.active_camera(slide, w, h), w, h, fr)
    c = MP._camera_fn(slide, p["track"], vp)(float(slide["duration"]) if t_end else 0.0)
    return {"x": c["x"], "y": c["y"], "zoom": c["zoom"]}


def portrait_views(slides) -> None:
    """camera_formats["9:16"] of the four beats: fit views (inset: boxes), the carried start views resolved from the
    previous beat (so every carry cut is continuous at 9:16 too; lint checks it), the same keyframe times as 16:9."""
    s1, s2, s3, s4 = slides
    cam = lambda start, kfs=(): {"min_zoom": "contain", "start": start, "keyframes": list(kfs)}  # noqa: E731
    s1["camera_formats"] = {"9:16": cam(P_FIT["empire"])}
    s3["camera_formats"] = {"9:16": cam(P_FIT["after"])}
    a1, a3 = _resolved(s1, True), _resolved(s3, False)
    s2["camera_formats"] = {"9:16": cam(a1, [
        {"id": "kf.route", "to": P_FIT["march"], "at_s": 0.4, "duration_s": 1.6, "ease": "slow_in_out"},
        {"id": "kf.east", "to": a3, "at_s": 10.4, "duration_s": 1.4, "ease": "slow_in_out"}])}
    a3e = _resolved(s3, True)
    s4["camera_formats"] = {"9:16": cam(a3e, [
        {"id": "kf.wide", "to": P_FIT["roads"], "at_s": 0.4, "duration_s": 1.6, "ease": "slow_in_out"}])}
    # 9:16 labels (HSD 1.11 label_formats): the portrait frame has less room, so the key sites of the march get short
    # names and primary priority (Granicus, Siwa); the minor ports (Miletus, Halicarnassus) still give way. Not used for
    # beat 4's "Royal Road: 111 stations": at 9:16 the link's midpoint is off the left edge at t = 0 (the carried start
    # view, a rest sample) and the placer does not know the label only appears with the road — open item.
    s2["label_formats"] = {"9:16": {"battle.granicus": {"label": "Granicus", "priority": "primary"},
                                    "site.siwa": {"label": "Siwa", "priority": "primary"}}}


HEADER = """# history-map-sequence — Phase 2.4 example of the historical documentary visual system: a MULTI-BEAT map project.
# Four history_map beats on one map frame, joined by map_transition (each beat clears its data layers, the next carries
# the base map in, and every camera starts where the previous one ended), authored for 16:9 AND 9:16
# (history.formats): territories (Persia 539 → 525 BCE), a route (Alexander 334–331 BCE), units and a battle phase
# card (after Gaugamela, Arrian 3.16) and a network (the Achaemenid roads, Herodotus 5.52–54 / Iranica).
#
# GENERATED by docs/historical-visual-system/tools/build_sequence_example.py (edit the tool, not this file); reused
# features and sources are copied from history-territories, history-route-campaign and history-battle-phases.
# Outlines, the route, army positions and road paths are SCHEMATIC (src.editorial.sequence).
#   python3 -m khordegir lint examples/history-map-sequence
#   python3 -m khordegir render examples/history-map-sequence --fps 30 -o /tmp/hist-seq            # 16:9
#   python3 -m khordegir render examples/history-map-sequence --fps 30 -f 9:16 -o /tmp/hist-seq-v  # 9:16
"""


def render_yaml() -> str:
    return HEADER + yaml.safe_dump(build(), allow_unicode=True, sort_keys=False, width=120)


def main(argv) -> int:
    text = render_yaml()
    if "--check" in argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if cur != text:
            print(f"{OUT.relative_to(ROOT)} is stale: run {Path(__file__).relative_to(ROOT)}")
            return 1
        print(f"{OUT.relative_to(ROOT)} is current")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
