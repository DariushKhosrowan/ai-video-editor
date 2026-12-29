#!/usr/bin/env python3
"""Build examples/history-showcase/video.yaml — a compact render-coverage showcase of feature COMBINATIONS that no
other example renders (2026-12-29 polish round; HANDOFF "Render coverage").

Two sourced history_map beats on real Natural Earth data:

1. "From the Hellespont to Issus, 334–333 BCE" — territories + an animated route + units in one scene:
   * Alexander's kingdom grows by a territory MORPH (one outline moved vertex by vertex onto the next dated outline,
     drawn with the "interpolated" legend row) while the Achaemenid outline is CROSS-FADED to its smaller successor
     (change: loss) at the same time;
   * Alexander's march Pella → Issus draws on with its waypoints (reveal_route), its stops taken from
     examples/history-route-campaign (Arrian, Britannica);
   * the two armies at the river Pinarus (Arrian 2.8) are placed as unit tokens after a camera move onto Issus.
2. "Tyre, 332 BCE" — a network + a battle in one scene: the naval contingents that came over to Alexander and
   gathered at Sidon (Arrian 2.20.1–3: Aradus, Byblos and Sidon c. 80 ships, Cyprus c. 120, Rhodes 10, Soli and Mallus
   3, Lycia 10) as a network (kind other; ordinal volume ranks with Arrian's numbers as text), then the fleet sails in
   two wings from Sidon to Tyre, the Tyrians block their harbour mouths and the Phoenician ships sink the three outer
   triremes (Arrian 2.20.6–9) as move_unit / engage / unit_state with phases.

Outlines, army and fleet positions and the network paths are SCHEMATIC (src.editorial.showcase). Coordinates of
places: Wikipedia (MediaWiki API prop=coordinates), rounded to 0.01°, not gazetteer-checked.

    python3 docs/historical-visual-system/tools/build_showcase_example.py          # (re)write the example
    python3 docs/historical-visual-system/tools/build_showcase_example.py --check  # exit 1 when it is stale
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from khordegir.history.cartography import to_unit_fn  # noqa: E402
from khordegir.history.projection import MapFrame  # noqa: E402

OUT = ROOT / "examples" / "history-showcase" / "video.yaml"
ACCESS = "2026-12-29"
BASE = ["water", "land", "lakes", "rivers", "coastline", "graticule"]
MAP1 = {"projection": "natural_earth", "bounds": [19.5, 33.0, 40.5, 43.8], "basemap": "geo.ne50m.east_med",
        "graticule_step": 5}
# north edge 38.1 (was 37.6): at the wide opening view Rhodes sat in the top-left corner and its hub ring was half under
# the title cartouche (16:9 frame 180); 0.5° more sea above puts it clear in 16:9 and 9:16 with no label dropped
MAP2 = {"projection": "natural_earth", "bounds": [27.4, 32.2, 37.4, 38.1], "basemap": "geo.ne50m.east_med",
        "graticule_step": 2}


def _uv(m, lon, lat):
    u, v = to_unit_fn(MapFrame(m), "lonlat")(lon, lat)
    return [round(u, 4), round(v, 4)]


def _pt(fid, kind, label, lon, lat, refs, **kw):
    f = {"id": fid, "kind": kind, "label": label}
    f.update(kw)
    f.setdefault("certainty", "medium")
    f["source_refs"] = refs
    f["geometry"] = {"type": "point", "coordinates": [lon, lat]}
    return f


SOURCES = [
    {"id": "src.arrian.march", "type": "primary_source", "author": "Arrian (Lucius Flavius Arrianus), tr. E. J. Chinnock (1884)",
     "title": "Arrian, The Anabasis of Alexander 1.11 (to Sestus and across the Hellespont), 1.17 (Sardis), 2.4 "
              "(Ancyra, Cappadocia to the Halys and beyond, the Cilician Gates, Tarsus)",
     "url": "https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_II/Chapter_IV", "access_date": ACCESS,
     "note": "2.4: at Ancyra the Paphlagonians offered to submit but asked him not to invade their land; in Cappadocia he "
             "'subjugated all that part of it which lies on this side of the river Halys, and much of that which lies "
             "beyond it'; through the Gates of Cilicia to Tarsus, which Arsames abandoned. 1.11: past Amphipolis to "
             "Sestus, then across the Hellespont; 1.17: Sardis surrendered.",
     "supports": ["route.alexander", "st.mac.333", "st.per.333", "site.pella", "site.sardis", "site.gordium",
                  "site.ancyra", "site.tarsus"]},
    {"id": "src.britannica.alexander", "type": "secondary_source", "author": "Frank W. Walbank",
     "title": "Alexander the Great — Encyclopaedia Britannica (F. W. Walbank)",
     "url": "https://www.britannica.com/biography/Alexander-the-Great", "access_date": ACCESS,
     "note": "Crossed the Hellespont in 334; Granicus (May/June 334); Sardis; Miletus; Halicarnassus; Lycia and Pamphylia; "
             "Gordium; Ancyra and the Cilician Gates; Issus on the Pinarus (autumn 333). Macedonia and Thrace under "
             "Alexander, Antipater left as regent in 334.",
     "supports": ["route.alexander", "st.mac.334", "st.mac.333", "st.per.334", "st.per.333", "site.pella",
                  "battle.granicus", "site.sardis", "site.gordium", "battle.issus"]},
    {"id": "src.arrian.issus", "type": "primary_source", "author": "Arrian (Lucius Flavius Arrianus), tr. E. J. Chinnock (1884)",
     "title": "Arrian, The Anabasis of Alexander 2.8 — arrangement of the armies at Issus",
     "url": "https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_II/Chapter_VIII", "access_date": ACCESS,
     "note": "Alexander came back down from the pass, opening his column into line between the mountain on the right and "
             "the sea on the left; Darius drew up his army behind the river Pinarus, 'said to number about 600,000 "
             "fighting men' (an ancient figure, not shown).",
     "supports": ["u.mac.issus", "u.per.issus", "battle.issus"]},
    {"id": "src.arrian.tyre", "type": "primary_source", "author": "Arrian (Lucius Flavius Arrianus), tr. E. J. Chinnock (1884)",
     "title": "Arrian, The Anabasis of Alexander 2.20 — Tyre besieged by sea as well as land",
     "url": "https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_II/Chapter_XX", "access_date": ACCESS,
     "note": "The kings of Aradus and Byblus came over 'accompanied by the Sidonian triremes; so that about eighty Phoenician "
             "ships joined him'; from Rhodes ten triremes, from Soli and Mallus three, from Lycia ten, from Macedonia a "
             "fifty-oared ship; the kings of Cyprus 'put into Sidon with about one hundred and twenty ships'. Alexander "
             "sailed from Sidon towards Tyre, himself on the right wing which stretched out seaward, Craterus "
             "commanding the left; the Tyrians did not put out but blocked the mouths of their harbours with triremes; "
             "the Phoenicians fell upon the three triremes moored furthest out and sank them.",
     "supports": ["site.byblos", "site.aradus", "site.salamis", "site.rhodes", "site.soli", "site.patara",
                  "hub.aradus", "hub.byblos", "hub.sidon", "hub.cyprus", "hub.rhodes", "hub.soli", "hub.lycia",
                  "link.aradus", "link.byblos", "link.cyprus", "link.rhodes", "link.soli", "link.lycia",
                  "site.tyre", "site.sidon", "u.fleet.right", "u.fleet.left", "u.tyre.harbour", "u.tyre.outer",
                  "ph.sail", "ph.block", "ph.sink", "ev.e.sink", "ev.s.sunk"]},
    {"id": "src.coords", "type": "dataset", "title": "Wikipedia coordinates (MediaWiki API prop=coordinates)",
     "url": "https://en.wikipedia.org/w/api.php?action=query&prop=coordinates&titles=Pella|Sardis|Gordion|Ankara|"
            "Tarsus,_Mersin|Issus_(Cilicia)|Battle_of_the_Granicus|Tyre,_Lebanon|Sidon|Byblos|Arwad|Salamis,_Cyprus|"
            "Rhodes_(city)|Soli_(Cilicia)|Mallus_(Cilicia)|Patara_(Lycia)",
     "access_date": ACCESS,
     "note": "Pella 40.75 N 22.52 E; Sardis 38.49 N 28.04 E; Gordion 39.65 N 31.98 E; Ankara 39.93 N 32.85 E; Tarsus 36.92 N "
             "34.90 E; Issus 36.85 N 36.16 E; Battle of the Granicus 40.32 N 27.28 E; Tyre 33.27 N 35.20 E; Sidon 33.56 N "
             "35.38 E; Byblos 34.12 N 35.65 E; Arwad 34.86 N 35.86 E; Salamis 35.18 N 33.90 E; Rhodes 36.43 N 28.22 E; "
             "Soli 36.74 N 34.54 E; Mallus 36.76 N 35.49 E; Patara 36.27 N 29.32 E. Rounded to 0.01°.",
     "supports": ["site.pella", "site.sardis", "site.gordium", "site.ancyra", "site.tarsus", "battle.issus",
                  "battle.granicus", "site.tyre", "site.sidon", "site.byblos", "site.aradus", "site.salamis",
                  "site.rhodes", "site.soli", "site.patara"]},
    {"id": "src.editorial.showcase", "type": "editorial_note",
     "title": "Editorial note on the outlines, paths and positions in this example",
     "note": "Territory outlines are SCHEMATIC hand-drawn shapes (Macedonia with Thessaly and Thrace; western and southern "
             "Asia Minor to Cappadocia and Cilicia by late 333 BCE), drawn over the sea and clipped to the land; the "
             "morph between the two Macedonian outlines is an interpolation, not a dated border. Persian outlines show "
             "only the part of the empire in the frame. The route joins the stops in Arrian's order with straight lines. "
             "Army and fleet positions are explanatory arrangements, not reconstructions; network links are straight "
             "schematic joins to the muster at Sidon. The fifty-oared ship from Macedonia (Arrian 2.20.2) is off the map "
             "and not drawn."},
]


def slide1() -> dict:
    m = MAP1
    src_m = ["src.britannica.alexander", "src.editorial.showcase"]
    # Macedonian ring: one structure, two dates. The 16 vertices of the Asian loop sit along the Hellespont shore of
    # the Thracian Chersonese in 334 (Gallipoli → Elaious) and move out over western Asia Minor by late 333.
    head = [[21.0, 39.3], [21.0, 40.6], [21.6, 41.9], [23.0, 42.4], [25.5, 42.6], [27.8, 42.3], [28.6, 41.6],
            [29.05, 41.2], [28.0, 40.98], [27.0, 40.7], [26.67, 40.42]]
    tail = [[26.17, 40.05], [25.9, 40.3], [25.0, 40.75], [24.0, 40.1], [23.0, 39.6], [22.9, 39.0], [21.0, 39.3]]
    loop333 = [[26.45, 40.15], [27.6, 40.38], [29.4, 40.25], [31.0, 40.45], [33.4, 40.25], [34.6, 39.6], [35.2, 38.4],
               [35.4, 37.3], [36.45, 37.15], [36.3, 36.45], [35.0, 35.85], [30.5, 35.85], [28.0, 36.3], [26.5, 37.2],
               [25.95, 38.8], [26.05, 39.95]]
    n = len(loop333)
    a, b = [26.64, 40.39], [26.2, 40.07]
    loop334 = [[round(a[0] + (b[0] - a[0]) * (i + 1) / (n + 1), 4), round(a[1] + (b[1] - a[1]) * (i + 1) / (n + 1), 4)]
               for i in range(n)]
    per334 = [[27.3, 40.6], [29.1, 41.1], [31.0, 41.5], [34.5, 42.2], [40.8, 41.6], [40.8, 32.8], [34.0, 32.8],
              [34.0, 35.6], [30.5, 35.7], [27.8, 36.0], [26.3, 37.0], [25.8, 38.8], [25.95, 39.9], [26.4, 40.1],
              [27.3, 40.6]]
    # Persia after the loss = the same frame minus the Macedonian loop (the shared border repeats its vertices)
    per333 = [[27.6, 40.55], [29.1, 41.1], [31.0, 41.5], [34.5, 42.2], [40.8, 41.6], [40.8, 32.8], [34.0, 32.8],
              [34.0, 35.6], [35.0, 35.85], [36.3, 36.45], [36.45, 37.15], [35.4, 37.3], [35.2, 38.4], [34.6, 39.6],
              [33.4, 40.25], [31.0, 40.45], [29.4, 40.25], [27.6, 40.38], [27.6, 40.55]]
    route = [[22.52, 40.75], [23.85, 40.82], [26.40, 40.23], [27.28, 40.32], [28.04, 38.49], [27.28, 37.53],
             [27.42, 37.04], [30.85, 36.96], [31.98, 39.65], [32.85, 39.93], [34.90, 36.92], [36.16, 36.85]]
    feats = [
        {"id": "st.mac.334", "kind": "empire", "polity": "pol.macedon", "valid": "334 BCE/334 BCE", "status": "controlled",
         "boundary": "approximate", "certainty": "medium", "source_refs": src_m,
         "geometry": {"type": "polygon", "coordinates": [head + loop334 + tail]}},
        {"id": "st.mac.333", "kind": "empire", "polity": "pol.macedon", "valid": "333 BCE/332 BCE", "status": "controlled",
         "boundary": "conjectural", "certainty": "low", "source_refs": ["src.arrian.march"] + src_m,
         "geometry": {"type": "polygon", "coordinates": [head + loop333 + tail]}},
        {"id": "st.per.334", "kind": "empire", "polity": "pol.achaemenid", "valid": "334 BCE/334 BCE", "status": "controlled",
         "boundary": "approximate", "certainty": "medium", "source_refs": src_m,
         "geometry": {"type": "polygon", "coordinates": [per334]}},
        {"id": "st.per.333", "kind": "empire", "polity": "pol.achaemenid", "valid": "333 BCE/332 BCE", "status": "controlled",
         "boundary": "conjectural", "certainty": "low", "source_refs": ["src.arrian.march"] + src_m,
         "geometry": {"type": "polygon", "coordinates": [per333]}},
        {"id": "route.alexander", "kind": "military_route", "label": "Alexander's march", "label_at": [30.6, 38.4],
         "priority": "primary", "certainty": "medium", "date": "334 BCE/333 BCE", "date_label": "334–333 BCE",
         "source_refs": ["src.arrian.march", "src.britannica.alexander", "src.editorial.showcase"],
         "geometry": {"type": "line", "coordinates": route},
         "waypoints": ["site.pella", "battle.granicus", "site.sardis", "site.gordium", "site.ancyra", "site.tarsus",
                       "battle.issus"]},
        _pt("site.pella", "capital", "Pella", 22.52, 40.75, ["src.coords", "src.britannica.alexander"], priority="primary"),
        _pt("battle.granicus", "battle", "Granicus 334", 27.28, 40.32, ["src.coords", "src.britannica.alexander"],
            date="334 BCE"),
        _pt("site.sardis", "city", "Sardis", 28.04, 38.49, ["src.coords", "src.arrian.march"]),
        _pt("site.gordium", "city", "Gordium", 31.98, 39.65, ["src.coords", "src.arrian.march"]),
        _pt("site.ancyra", "city", "Ancyra", 32.85, 39.93, ["src.coords", "src.arrian.march"], priority="minor"),
        _pt("site.tarsus", "city", "Tarsus", 34.90, 36.92, ["src.coords", "src.arrian.march"]),
        _pt("battle.issus", "battle", "Issus 333", 36.16, 36.85, ["src.coords", "src.britannica.alexander",
                                                                    "src.arrian.issus"], priority="primary",
            date="333 BCE"),
    ]
    issus = _uv(m, 36.16, 36.85)
    units = [
        # schematic: Alexander's line south of the Pinarus facing north, Darius' north of it facing south (Arrian 2.8)
        {"id": "u.mac.issus", "side": "side.mac", "type": "infantry_heavy", "label": "Alexander",
         "anchor": [round(issus[0] + 0.02, 4), round(issus[1] + 0.085, 4)], "facing": "north",
         "formation": {"type": "phalanx", "blocks": 4, "ranks": 1, "frontage": 0.034, "depth": 0.012},
         "certainty": "high", "source_refs": ["src.arrian.issus"]},
        {"id": "u.per.issus", "side": "side.per", "type": "infantry_heavy", "label": "Darius III",
         "anchor": [round(issus[0] + 0.02, 4), round(issus[1] - 0.085, 4)], "facing": "south",
         "formation": {"type": "phalanx", "blocks": 6, "ranks": 2, "frontage": 0.044, "depth": 0.018},
         "certainty": "high", "source_refs": ["src.arrian.issus"]},
    ]
    return {
        "template": "history_map",
        "say": "In two campaigning seasons Alexander took western Asia Minor, and met Darius at Issus.",
        "duration": 22, "seed": 3, "id": "scene.showcase.issus",
        # no title cartouche: the camera move onto Issus carries the western labels (Granicus) through the top-left
        # corner, where a cartouche would hide them; the legend title carries the period instead
        "period": "334 BCE/333 BCE",
        "map": m, "layers": BASE + ["territories", "routes", "symbols", "labels", "legend"],
        "legend": {"show": True, "title": "Alexander, 334–333 BCE (schematic)", "position": "bottom_left"},
        "polities": [
            # label_at sits inside the kingdom above the sides key (legend + key stack bottom-left since the
            # legend/key layout round; at [22.0, 39.6] the key hid the label at the wide view and it was dropped)
            {"id": "pol.macedon", "label": "Alexander's kingdom", "color": "atlasRust", "label_at": [22.6, 39.9],
             "priority": "primary"},
            {"id": "pol.achaemenid", "label": "Achaemenid Empire", "color": "atlasSea", "label_at": [38.6, 39.6],
             "priority": "primary"},
        ],
        "features": feats,
        "unit_pack": "units.classical.achaemenid_greek",
        "sides": [
            {"id": "side.mac", "label": "Alexander's army", "color": "atlasRust"},
            {"id": "side.per", "label": "Darius III's army", "color": "atlasSea"},
        ],
        "units": units,
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.mac", "action": "reveal_territory", "target": "st.mac.334", "at_s": 0.8, "duration_s": 1.0,
             "date_label": "334 BCE"},
            {"id": "ev.per", "action": "reveal_territory", "target": "st.per.334", "at_s": 1.0, "duration_s": 1.0},
            {"id": "ev.march", "action": "reveal_route", "target": "route.alexander", "at_s": 2.2, "duration_s": 9.0,
             "ease": "soft_in_out", "route_style": {"head": True, "chevrons": True, "ghost": True, "trail_px": 140}},
            {"id": "ev.grow", "action": "transition_territory", "from": ["st.mac.334"], "to": ["st.mac.333"],
             "change": "expansion", "mode": "morph", "at_s": 4.0, "duration_s": 6.5, "ease": "soft_in_out",
             "hold_s": 1.5, "date_label": "333 BCE"},
            {"id": "ev.shrink", "action": "transition_territory", "from": ["st.per.334"], "to": ["st.per.333"],
             "change": "replace", "mode": "crossfade", "at_s": 4.0, "duration_s": 6.5, "ease": "soft_in_out"},
            {"id": "ev.u.mac", "action": "place", "target": "u.mac.issus", "at_s": 15.6, "duration_s": 0.6,
             "ease": "gentle_settle"},
            {"id": "ev.u.per", "action": "place", "target": "u.per.issus", "at_s": 16.0, "duration_s": 0.6,
             "ease": "gentle_settle"},
        ],
        "camera": {"start": {"x": 0.5, "y": 0.5, "zoom": 1},
                   "keyframes": [{"id": "kf.issus", "to": {"focus": "battle.issus", "zoom": 2.6}, "at_s": 13.0,
                                  "duration_s": 2.6, "ease": "slow_in_out"}]},
    }


def slide2() -> dict:
    m = MAP2
    ar = ["src.arrian.tyre"]
    feats = [
        _pt("site.tyre", "port", "Tyre", 35.20, 33.27, ["src.coords"] + ar, priority="primary"),
        _pt("site.sidon", "port", "Sidon", 35.38, 33.56, ["src.coords"] + ar, priority="primary"),
        _pt("site.byblos", "port", "Byblos", 35.65, 34.12, ["src.coords"] + ar),
        _pt("site.aradus", "port", "Aradus", 35.86, 34.86, ["src.coords"] + ar),
        _pt("site.salamis", "port", "Cyprus (Salamis)", 33.90, 35.18, ["src.coords"] + ar),
        _pt("site.rhodes", "port", "Rhodes", 28.22, 36.43, ["src.coords"] + ar),
        _pt("site.soli", "port", "Soli and Mallus", 34.54, 36.74, ["src.coords"] + ar),
        _pt("site.patara", "port", "Lycia (Patara)", 29.32, 36.27, ["src.coords"] + ar, certainty="low"),
    ]
    hubs = [
        {"id": "hub.sidon", "site": "site.sidon", "importance": "major", "kind": "port", "certainty": "high",
         "source_refs": ar},
        {"id": "hub.aradus", "site": "site.aradus", "importance": "secondary", "kind": "port", "certainty": "high",
         "source_refs": ar},
        {"id": "hub.byblos", "site": "site.byblos", "importance": "secondary", "kind": "port", "certainty": "high",
         "source_refs": ar},
        {"id": "hub.cyprus", "site": "site.salamis", "importance": "secondary", "kind": "origin", "certainty": "medium",
         "source_refs": ar},
        {"id": "hub.rhodes", "site": "site.rhodes", "importance": "minor", "kind": "origin", "certainty": "high",
         "source_refs": ar},
        {"id": "hub.soli", "site": "site.soli", "importance": "minor", "kind": "origin", "certainty": "medium",
         "source_refs": ar},
        {"id": "hub.lycia", "site": "site.patara", "importance": "minor", "kind": "origin", "certainty": "low",
         "note": "Arrian names only 'Lycia'; Patara, a Lycian port, stands in for the region", "source_refs": ar},
    ]

    def link(lid, frm, rank, label, cert="high", **kw):
        d = {"id": lid, "from": frm, "to": "hub.sidon", "certainty": cert, "kind": "other", "direction": "forward",
             "volume": {"rank": rank, "certainty": "medium", "basis": "ancient_source", "label": label,
                        "source_refs": ar},
             "date": "332 BCE", "source_refs": ar}
        d.update(kw)
        return d

    links = [
        link("link.aradus", "hub.aradus", "moderate", "Arrian: c. 80 ships with Byblos and Sidon"),
        link("link.byblos", "hub.byblos", "moderate", "Arrian: counted with Aradus"),
        link("link.cyprus", "hub.cyprus", "major", "Arrian: c. 120 ships", curve=-0.12),
        link("link.soli", "hub.soli", "minor", "Arrian: 3 ships", cert="medium", curve=0.1),
        link("link.lycia", "hub.lycia", "minor", "Arrian: 10 ships", cert="medium", curve=0.08),
        link("link.rhodes", "hub.rhodes", "minor", "Arrian: 10 triremes", curve=0.06),
    ]
    sidon, tyre = _uv(m, 35.38, 33.56), _uv(m, 35.20, 33.27)

    def off(p, dx, dy):
        return [round(p[0] + dx, 4), round(p[1] + dy, 4)]

    ships = {"type": "line", "blocks": 3, "frontage": 0.009, "depth": 0.003}
    units = [
        {"id": "u.fleet.right", "side": "side.alex", "type": "ships", "label": "Right wing (Alexander)",
         "anchor": off(sidon, -0.045, 0.0), "facing": "south", "formation": ships, "certainty": "high",
         "source_refs": ar},
        {"id": "u.fleet.left", "side": "side.alex", "type": "ships", "label": "Left wing (Craterus)",
         "anchor": off(sidon, -0.02, 0.012), "facing": "south", "formation": ships, "certainty": "high",
         "source_refs": ar},
        {"id": "u.tyre.harbour", "side": "side.tyre", "type": "ships", "label": "Tyrian triremes",
         "anchor": off(tyre, -0.01, 0.006), "facing": "north",
         "formation": {"type": "line", "blocks": 2, "frontage": 0.005, "depth": 0.0025}, "certainty": "high",
         "source_refs": ar},
        {"id": "u.tyre.outer", "side": "side.tyre", "type": "ships", "label": "Three outer triremes",
         "anchor": off(tyre, -0.022, -0.012), "facing": "north",
         "formation": {"type": "single", "frontage": 0.003, "depth": 0.0025}, "certainty": "high",
         "strength": {"certainty": "medium", "value": 3, "basis": "ancient_source", "label": "Arrian: 3",
                      "source_refs": ar},
         "source_refs": ar},
    ]
    return {
        "template": "history_map",
        "say": "Phoenician and Cypriot fleets came over to Alexander at Sidon; with them he sailed against Tyre.",
        "duration": 26, "seed": 5, "id": "scene.showcase.tyre",
        "title": "Tyre, 332 BCE", "period_label": "Arrian 2.20 · paths and positions schematic",
        "period": "332 BCE",
        "map": m, "layers": BASE + ["symbols", "labels", "legend"],
        "legend": {"show": True, "title": "Legend", "position": "bottom_left"},
        "features": feats,
        "network": {"kind": "mixed", "paths": "schematic", "pulse": "major", "flow": True},
        "hubs": hubs, "links": links,
        "unit_pack": "units.classical.achaemenid_greek",
        "sides": [
            {"id": "side.alex", "label": "Alexander's fleet", "color": "atlasRust"},
            {"id": "side.tyre", "label": "Tyre", "color": "atlasSea"},
        ],
        "units": units,
        "phases": [
            {"id": "ph.sail", "label": "The fleet sails from Sidon", "caption": "Arrian 2.20.6–7", "at_s": 12.4,
             "duration_s": 4.2, "certainty": "high", "source_refs": ar},
            {"id": "ph.block", "label": "Tyre blocks its harbours", "caption": "Arrian 2.20.8", "at_s": 16.6,
             "duration_s": 2.6, "certainty": "high", "source_refs": ar},
            {"id": "ph.sink", "label": "Three triremes sunk", "caption": "Arrian 2.20.9", "at_s": 19.2,
             "duration_s": 4.0, "certainty": "high", "source_refs": ar},
        ],
        "events": [
            {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
            {"id": "ev.net", "action": "reveal_network", "at_s": 1.0, "duration_s": 1.4, "stagger_s": 0.6},
            {"id": "ev.path", "action": "highlight_path", "targets": ["link.cyprus"], "at_s": 6.8, "duration_s": 2.4},
            {"id": "ev.p.right", "action": "place", "target": "u.fleet.right", "at_s": 11.9, "duration_s": 0.6,
             "ease": "gentle_settle"},
            {"id": "ev.p.left", "action": "place", "target": "u.fleet.left", "at_s": 12.0, "duration_s": 0.6,
             "ease": "gentle_settle"},
            {"id": "ev.p.harbour", "action": "place", "target": "u.tyre.harbour", "at_s": 12.1, "duration_s": 0.6,
             "ease": "gentle_settle"},
            {"id": "ev.p.outer", "action": "place", "target": "u.tyre.outer", "at_s": 12.2, "duration_s": 0.6,
             "ease": "gentle_settle"},
            {"id": "ev.m.right", "action": "move_unit", "target": "u.fleet.right", "at_s": 12.8, "duration_s": 4.0,
             "ease": "soft_in_out", "to": off(tyre, -0.05, -0.022)},
            {"id": "ev.m.left", "action": "move_unit", "target": "u.fleet.left", "at_s": 13.0, "duration_s": 4.0,
             "ease": "soft_in_out", "to": off(tyre, -0.016, -0.034)},
            {"id": "ev.e.sink", "action": "engage", "target": "u.fleet.right", "against": "u.tyre.outer", "at_s": 19.4,
             "duration_s": 2.4, "certainty": "high", "source_refs": ar, "label": "Phoenician ships attack"},
            {"id": "ev.s.sunk", "action": "unit_state", "target": "u.tyre.outer", "state": "destroyed", "at_s": 21.4,
             "duration_s": 0.8, "certainty": "high", "source_refs": ar, "note": "sunk; the crews swam ashore (2.20.9)"},
        ],
        "camera": {"start": {"x": 0.5, "y": 0.5, "zoom": 1},
                   "keyframes": [{"id": "kf.coast", "to": {"x": round(tyre[0] - 0.03, 4),
                                                           "y": round((sidon[1] + tyre[1]) / 2, 4), "zoom": 6.0},
                                  "at_s": 9.4, "duration_s": 2.4, "ease": "slow_in_out"}]},
    }


def build() -> dict:
    return {
        "title": "Showcase: Alexander from the Hellespont to Tyre, 334–332 BCE (schematic)",
        "theme": "mazda-living-atlas", "seed": 61, "presenter": "hidden",
        "history": {"contract": "hsd/1.12.0", "asset_registry": "builtin",
                    "assets": ["geo.ne50m.east_med", "units.classical.achaemenid_greek"], "sources": SOURCES},
        "slides": [slide1(), slide2()],
    }


HEADER = """# history-showcase — render-coverage showcase of the historical documentary visual system: feature COMBINATIONS that
# no other example renders, through the real pipeline (project.py → stage.html → render.py → ffmpeg).
#   1. From the Hellespont to Issus, 334–333 BCE: a territory MORPH (Alexander's kingdom) with a simultaneous
#      cross-fade (the Achaemenid outline), an animated route with waypoints and unit tokens, camera onto Issus.
#   2. Tyre, 332 BCE: a network (the fleets that came over to Alexander at Sidon, Arrian 2.20.1–3) and a battle
#      (move_unit / engage / unit_state / phases: the sail to Tyre and the three triremes sunk, Arrian 2.20.6–9).
#
# GENERATED by docs/historical-visual-system/tools/build_showcase_example.py (edit the tool, not this file).
# Outlines, paths and positions are SCHEMATIC (src.editorial.showcase).
#   python3 -m khordegir lint examples/history-showcase
#   python3 -m khordegir render examples/history-showcase --fps 30 -o /tmp/hist-showcase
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
