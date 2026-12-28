#!/usr/bin/env python3
"""Build examples/history-territories/video.yaml (Phase 2.3 example) from hand-drawn schematic regions.

The regions below are coarse lon/lat outlines drawn by hand for this example — SCHEMATIC, not traced from a
historical atlas, and drawn loosely over the sea (history_map clips territories to the basemap's land). A territory
state is the union of the regions its sources say it held; the unions are computed here (shapely, an authoring-time
dependency only: the Studio never runs this file) and written as plain coordinates, rounded to 0.01°.

    python3 docs/historical-visual-system/tools/build_territory_example.py          # (re)write the example
    python3 docs/historical-visual-system/tools/build_territory_example.py --check  # exit 1 when it is stale
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

try:
    from shapely.geometry import Polygon, mapping
    from shapely.ops import unary_union
except ImportError:  # pragma: no cover
    sys.exit("shapely is needed to build the example: pip install --user shapely")

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "examples" / "history-territories" / "video.yaml"

# ------------------------------------------------------------------ slide 1 regions (c. 553–525 BCE)
PERSIS = [(49.6, 31.0), (51.5, 31.6), (53.5, 31.2), (58.0, 30.0), (58.0, 26.0), (53.0, 26.6), (51.0, 27.6), (50.0, 29.2)]
MEDIA = [(34.7, 42.2), (38.0, 41.6), (41.5, 41.6), (44.5, 41.3), (47.5, 40.2), (49.5, 38.6), (51.5, 37.0), (54.5, 37.2),
         (58.0, 37.5), (58.0, 30.0), (53.5, 31.2), (51.5, 31.6), (49.6, 31.0), (47.6, 32.6), (46.0, 33.8), (45.0, 35.2),
         (43.8, 36.8), (41.2, 37.6), (38.6, 38.0), (35.6, 38.5), (34.7, 39.6)]
LYDIA = [(26.15, 39.95), (26.65, 40.3), (27.5, 40.4), (29.05, 40.95), (29.15, 41.25), (31.5, 41.6), (34.7, 42.2),
         (34.7, 39.6), (35.6, 38.5), (34.2, 37.6), (32.6, 37.2), (30.6, 36.95), (29.2, 36.95), (27.6, 36.6),
         (26.9, 37.6), (26.4, 38.4), (26.6, 39.4)]
BABYLONIA = [(34.2, 31.25), (34.8, 32.6), (35.4, 34.0), (35.85, 35.4), (35.95, 36.3), (36.6, 37.0), (38.6, 38.0),
             (41.2, 37.6), (43.8, 36.8), (45.0, 35.2), (46.0, 33.8), (47.6, 32.6), (48.6, 31.0), (48.8, 29.8),
             (47.9, 29.4), (46.5, 29.2), (44.5, 29.9), (42.0, 31.6), (39.5, 32.6), (38.2, 31.4), (36.6, 29.6),
             (35.0, 29.4), (34.6, 30.4)]
EGYPT = [(29.3, 31.2), (31.0, 31.9), (32.5, 31.4), (32.6, 30.2), (32.3, 29.6), (31.4, 28.6), (31.2, 27.0), (32.2, 26.0),
         (33.1, 25.0), (33.0, 24.0), (32.6, 23.9), (32.4, 24.8), (31.6, 25.8), (30.7, 27.2), (30.5, 28.8), (30.2, 29.6),
         (29.6, 30.4)]

# ------------------------------------------------------------------ slide 2 regions (c. 303–301 BCE)
MACEDON = [(20.6, 40.9), (21.5, 41.3), (22.6, 41.4), (23.6, 41.6), (24.1, 41.1), (24.0, 40.7), (23.4, 40.2), (22.6, 40.4),
           (22.7, 39.8), (21.6, 39.6), (20.6, 40.2)]
THRACE = [(24.0, 40.7), (24.1, 41.1), (23.6, 41.6), (23.4, 42.4), (25.0, 43.6), (28.6, 44.0), (28.7, 43.4), (28.1, 42.6),
          (28.0, 41.6), (28.95, 41.05), (27.0, 40.9), (26.7, 40.45), (26.2, 40.05), (25.9, 40.7), (24.6, 40.85)]
WEST_ANATOLIA = [(26.15, 39.95), (26.65, 40.3), (27.5, 40.4), (29.05, 40.95), (29.15, 41.25), (31.5, 41.6), (33.8, 42.1),
                 (34.0, 40.6), (33.6, 39.0), (33.2, 37.9), (32.4, 37.3), (31.0, 37.2), (30.8, 36.8), (29.8, 37.1),
                 (29.0, 36.9), (27.6, 36.6), (26.9, 37.6), (26.4, 38.4), (26.6, 39.4)]
PAMPHYLIA = [(30.8, 36.8), (31.0, 37.2), (32.4, 37.3), (32.0, 36.5), (30.6, 36.2)]
LYCIA = [(29.0, 36.9), (29.8, 37.1), (30.8, 36.8), (30.6, 36.2), (29.2, 36.2)]
CILICIA = [(32.4, 37.3), (33.2, 37.9), (34.4, 37.6), (35.4, 37.6), (36.4, 37.2), (36.2, 36.6), (35.9, 36.3), (34.0, 36.1),
           (32.6, 36.1), (32.0, 36.5)]
CAPPADOCIA = [(33.8, 42.1), (36.5, 41.6), (38.5, 40.5), (38.8, 38.6), (38.0, 37.4), (36.4, 37.2), (35.4, 37.6),
              (34.4, 37.6), (33.2, 37.9), (33.6, 39.0), (34.0, 40.6)]
COELE_SYRIA = [(34.25, 31.3), (34.9, 32.6), (35.1, 33.1), (35.5, 33.9), (35.9, 34.9), (36.3, 34.7), (36.25, 34.2),
               (36.0, 33.7), (35.95, 33.2), (36.3, 32.7), (36.4, 31.6), (35.9, 30.4), (35.0, 29.6), (34.3, 30.9)]
NORTH_SYRIA = [(35.9, 34.9), (35.85, 35.5), (35.95, 36.3), (36.2, 36.6), (36.4, 37.2), (38.0, 37.4), (39.0, 36.6),
               (38.5, 36.0), (38.8, 34.6), (40.5, 33.2), (38.5, 32.6), (37.0, 32.5), (36.3, 32.7), (35.95, 33.2),
               (36.0, 33.7), (36.25, 34.2), (36.3, 34.7)]
SELEUCID_EAST = [(39.0, 36.6), (40.0, 37.1), (42.0, 37.3), (44.3, 37.1), (46.0, 36.3), (48.5, 36.3), (58.0, 37.5),
                 (58.0, 25.5), (50.5, 28.8), (48.8, 29.9), (48.0, 29.6), (47.0, 29.2), (46.0, 29.8), (43.0, 31.5),
                 (40.5, 33.2), (38.8, 34.6), (38.5, 36.0)]
SINAI_COAST = [(32.4, 31.3), (34.3, 31.4), (34.25, 31.0), (32.5, 30.7)]


def union(*regions):
    """Union of regions → GeoJSON-like polygon / multipolygon coordinates, rounded to 0.01°, rings closed."""
    g = unary_union([Polygon(r).buffer(0) for r in regions])
    m = mapping(g)
    rnd = lambda ring: [[round(x, 2), round(y, 2)] for x, y in ring]  # noqa: E731
    if m["type"] == "Polygon":
        return {"type": "polygon", "coordinates": [rnd(r) for r in m["coordinates"]]}
    return {"type": "multipolygon", "coordinates": [[rnd(r) for r in poly] for poly in m["coordinates"]]}


def state(sid, polity, valid, regions, certainty, sources, boundary=None, status=None, kind="empire"):
    f = {"id": sid, "kind": kind, "polity": polity, "valid": valid, "certainty": certainty}
    if status:
        f["status"] = status
    if boundary:
        f["boundary"] = boundary
    f["source_refs"] = sources
    f["geometry"] = union(*regions)
    return f


SOURCES = [
    {"id": "src.britannica.cyrus", "title": "Cyrus the Great — Encyclopaedia Britannica (Richard N. Frye)",
     "type": "secondary_source", "author": "Richard N. Frye", "url": "https://www.britannica.com/biography/Cyrus-the-Great",
     "access_date": "2026-12-27",
     "note": ("Cyrus born in Media or, more probably, Persis; Astyages, king of the Medes and overlord of the Persians; "
              "Astyages' army surrendered to Cyrus in 550 BCE; Croesus of Lydia (Asia Minor); Sardis captured in 547 or 546; "
              "the Ionian Greek cities, vassals of Lydia, became subject to Cyrus; Babylon fell in October 539, which "
              "delivered Mesopotamia and also Syria and Palestine; the ruler of Cilicia an ally with a special status."),
     "supports": ["st.anshan.553", "st.media.553", "st.lydia.553", "st.babylon.553", "st.persia.550", "st.persia.547",
                  "st.persia.539", "st.persia.525", "cap.pasargadae", "cap.ecbatana", "cap.sardis", "cap.babylon"]},
    {"id": "src.iranica.media", "title": "MEDIA iii. The Rise and Fall of the Media Empire — Encyclopaedia Iranica",
     "type": "scholarly_source", "author": "Inna N. Medvedskaya and Muhammad A. Dandamayev", "year": 2006,
     "url": "https://www.iranicaonline.org/articles/media/media-iii-the-rise-and-fall-of-the-media-empire",
     "access_date": "2026-12-27",
     "note": ("Babylonian sources call Cyrus 'king of Anshan'; the war began in 553 and the Nabonidus Chronicle dates "
              "the defeat of Media to 550; the Halys frontier with Lydia after the eclipse battle of 585 (Herodotus 1.74; "
              "Rollinger doubts stable Median control of Asia Minor); whether Assyria's heartland and Harran were Median "
              "or Babylonian is debated; Herzfeld's empire 'from north Mesopotamia to Bactria and India' against "
              "Sancisi-Weerdenburg's doubt that a Median empire existed at all; Cyrus did not abolish the Median kingdom "
              "but took over its royal power."),
     "supports": ["st.anshan.553", "st.media.553", "st.lydia.553", "st.persia.550", "st.persia.547", "st.persia.539",
                  "st.persia.525"]},
    {"id": "src.britannica.cambyses", "title": "Cambyses II — Encyclopaedia Britannica", "type": "secondary_source",
     "url": "https://www.britannica.com/biography/Cambyses-II", "access_date": "2026-12-27",
     "note": ("Cambyses II conquered Egypt in 525: the Battle of Pelusium in the Nile Delta, then Heliopolis and Memphis; "
              "Egypt was ruled by Psamtik III until then."),
     "supports": ["st.egypt.553", "st.persia.525", "cap.memphis"]},
    {"id": "src.livius.ipsus", "title": "The battle of Ipsus — Livius.org (Jona Lendering)", "type": "secondary_source",
     "author": "Jona Lendering", "url": "https://www.livius.org/articles/battle/ipsus/", "access_date": "2026-12-27",
     "note": ("Before Ipsus: Cassander in Macedonia and Greece, Ptolemy in Egypt, Lysimachus the ruler of Thrace, Seleucus "
              "holding the eastern satrapies, Antigonus and Demetrius in Syria and Anatolia; Lysimachus invaded Asia Minor "
              "and took Sardes and Ephesus in 302. After Ipsus (301) Antigonus' possessions were divided: Lysimachus the "
              "western part of Anatolia, Cassander's brother Pleistarchus Cilicia and Lycia, Seleucus Syria — but Coele "
              "Syria had been snatched away by Ptolemy; Ariarathes II seized Cappadocia."),
     "supports": ["st.antigonus.303", "st.lysimachus.303", "st.cassander.303", "st.seleucus.303", "st.ptolemy.303",
                  "st.lysimachus.301", "st.pleistarchus.301", "st.seleucus.301", "st.ptolemy.301", "st.seleucus.claim"]},
    {"id": "src.livius.coelesyria", "title": "Coele Syria — Livius.org (Jona Lendering)", "type": "secondary_source",
     "author": "Jona Lendering", "url": "https://www.livius.org/articles/place/coele-syria/", "access_date": "2026-12-27",
     "note": ("After Ipsus the coalition awarded most Asian possessions to Seleucus, but Ptolemy I seized the area now "
              "known as Lebanon and Israel first; Seleucus 'did not abandon his claim'. The occupied territories — the Bekaa "
              "valley, the Jordan valley and the ports up to Aradus — were called Coele Syria and contested in the "
              "Syrian Wars."),
     "supports": ["st.ptolemy.301", "st.seleucus.claim", "city.aradus"]},
    {"id": "src.britannica.ipsos", "title": "Battle of Ipsos — Encyclopaedia Britannica (Michael Kerrigan)",
     "type": "secondary_source", "author": "Michael Kerrigan", "url": "https://www.britannica.com/event/Battle-of-Ipsus",
     "access_date": "2026-12-27",
     "note": ("Antigonus' power base in Asia Minor, Syria and Palestine; the Antigonids controlled the eastern Mediterranean "
              "coast from the Hellespont south to Judea; Seleucus king across Mesopotamia, Persia and other eastern "
              "territories; Ptolemy ruler of Egypt; soon after Ipsus Seleucus and Ptolemy argued over the boundaries of "
              "their territories."),
     "supports": ["st.antigonus.303", "st.seleucus.303", "st.ptolemy.303", "st.seleucus.301", "st.seleucus.claim"]},
    {"id": "src.editorial.territories", "title": "Editorial note on the territory outlines of this example",
     "type": "editorial_note",
     "note": ("Every outline is a hand-drawn schematic union of coarse regions (docs/historical-visual-system/tools/"
              "build_territory_example.py), not traced from an atlas; it shows which regions the cited sources assign, "
              "not where a border ran. Borders are marked conjectural or approximate accordingly. Not drawn: Cilicia "
              "(Cyrus' ally), Elam/Khuzestan, Nabonidus' Arabian oases, Cyprus, Libya and Cyrene (submitted to Cambyses), "
              "everything east of 55°E; for 303–301: Greece (Demetrius), Cyprus, Cyrenaica, Bithynia, Pontus and other "
              "dynasts, Lysimachus' 302 gains in Asia Minor, Cappadocia after Ipsus (Ariarathes II). Site markers are "
              "rounded modern positions (Pasargadae, Hamadan for Ecbatana, Sardis, Babylon, Memphis, Arwad for Aradus), "
              "not gazetteer-checked here. Base map: modern coastlines (Natural Earth).")},
]

ED = "src.editorial.territories"
CY, IR, CA = "src.britannica.cyrus", "src.iranica.media", "src.britannica.cambyses"
LI, LC, BI = "src.livius.ipsus", "src.livius.coelesyria", "src.britannica.ipsos"

SLIDE1 = {
    "template": "history_map",
    "say": "Cyrus takes over the kingdom of the Medes, then Lydia and Babylon; his son Cambyses adds Egypt.",
    "duration": 24, "seed": 11, "id": "scene.persia.growth",
    "title": "Persia, 553–525 BCE", "period_label": "Cyrus and Cambyses", "period": "553 BCE/525 BCE",
    "map": {"projection": "natural_earth", "bounds": [17.0, 22.5, 55.0, 44.5], "basemap": "geo.ne50m.east_med",
            "graticule_step": 5},
    "layers": ["water", "land", "lakes", "rivers", "coastline", "graticule", "territories", "symbols", "labels", "legend"],
    "legend": {"show": True, "title": "Territories (schematic)", "position": "bottom_left"},
    "polities": [
        {"id": "pol.anshan", "label": "Anshan (Persis)", "color": "atlasNight", "label_at": [50.8, 28.4]},
        {"id": "pol.media", "label": "Media (extent disputed)", "color": "atlasOlive", "label_at": [47.0, 37.6]},
        {"id": "pol.persia", "label": "Achaemenid Persia", "color": "atlasRust", "label_at": [50.0, 34.0], "priority": "primary"},
        {"id": "pol.lydia", "label": "Lydia", "color": "atlasSea", "label_at": [32.4, 39.9]},
        {"id": "pol.babylon", "label": "Babylonia", "color": "atlasInkSoft", "label_at": [41.0, 32.6]},
        {"id": "pol.egypt", "label": "Egypt", "color": "atlasGold", "label_at": [30.4, 26.4]},
    ],
    "features": [
        state("st.anshan.553", "pol.anshan", "553 BCE/550 BCE", [PERSIS], "medium", [CY, IR, ED], "conjectural"),
        state("st.media.553", "pol.media", "553 BCE/550 BCE", [MEDIA], "disputed", [IR, CY, ED], "conjectural"),
        state("st.lydia.553", "pol.lydia", "553 BCE/c. 547 BCE", [LYDIA], "medium", [CY, IR, ED], "approximate"),
        state("st.babylon.553", "pol.babylon", "553 BCE/539 BCE", [BABYLONIA], "medium", [CY, ED], "approximate"),
        state("st.egypt.553", "pol.egypt", "553 BCE/525 BCE", [EGYPT], "medium", [CA, ED], "approximate"),
        state("st.persia.550", "pol.persia", "550 BCE/c. 547 BCE", [PERSIS, MEDIA], "disputed", [CY, IR, ED], "conjectural"),
        state("st.persia.547", "pol.persia", "c. 547 BCE/539 BCE", [PERSIS, MEDIA, LYDIA], "disputed", [CY, IR, ED], "conjectural"),
        state("st.persia.539", "pol.persia", "539 BCE/525 BCE", [PERSIS, MEDIA, LYDIA, BABYLONIA], "disputed", [CY, IR, ED],
              "conjectural"),
        state("st.persia.525", "pol.persia", "525 BCE/..", [PERSIS, MEDIA, LYDIA, BABYLONIA, EGYPT], "disputed",
              [CY, IR, CA, ED], "conjectural"),
        {"id": "cap.pasargadae", "kind": "capital", "label": "Pasargadae", "certainty": "medium", "source_refs": [CY],
         "geometry": {"type": "point", "coordinates": [53.17, 30.2]}},
        {"id": "cap.ecbatana", "kind": "city", "label": "Ecbatana", "certainty": "medium", "source_refs": [CY],
         "geometry": {"type": "point", "coordinates": [48.52, 34.8]}},
        {"id": "cap.sardis", "kind": "city", "label": "Sardis", "certainty": "medium", "source_refs": [CY],
         "geometry": {"type": "point", "coordinates": [28.04, 38.49]}},
        {"id": "cap.babylon", "kind": "city", "label": "Babylon", "certainty": "medium", "source_refs": [CY],
         "geometry": {"type": "point", "coordinates": [44.42, 32.54]}},
        {"id": "cap.memphis", "kind": "city", "label": "Memphis", "certainty": "medium", "source_refs": [CA],
         "geometry": {"type": "point", "coordinates": [31.25, 29.85]}},
    ],
    "events": [
        {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
        {"id": "ev.anshan", "action": "reveal_territory", "target": "st.anshan.553", "at_s": 0.9, "duration_s": 1.0,
         "date_label": "553 BCE"},
        {"id": "ev.media", "action": "reveal_territory", "target": "st.media.553", "at_s": 1.2, "duration_s": 1.0},
        {"id": "ev.lydia.on", "action": "reveal_territory", "target": "st.lydia.553", "at_s": 1.5, "duration_s": 1.0},
        {"id": "ev.babylon.on", "action": "reveal_territory", "target": "st.babylon.553", "at_s": 1.8, "duration_s": 1.0},
        {"id": "ev.egypt.on", "action": "reveal_territory", "target": "st.egypt.553", "at_s": 2.1, "duration_s": 1.0},
        {"id": "ev.merge", "action": "transition_territory", "from": ["st.anshan.553", "st.media.553"],
         "to": ["st.persia.550"], "change": "merge", "at_s": 4.6, "duration_s": 2.4, "ease": "soft_in_out",
         "date_label": "550 BCE"},
        {"id": "ev.lydia", "action": "transition_territory", "from": ["st.persia.550", "st.lydia.553"],
         "to": ["st.persia.547"], "change": "expansion", "at_s": 9.0, "duration_s": 2.2, "ease": "soft_in_out",
         "date_label": "547 or 546 BCE"},
        {"id": "ev.babylon", "action": "transition_territory", "from": ["st.persia.547", "st.babylon.553"],
         "to": ["st.persia.539"], "change": "expansion", "at_s": 13.4, "duration_s": 2.2, "ease": "soft_in_out",
         "date_label": "539 BCE"},
        {"id": "ev.egypt", "action": "transition_territory", "from": ["st.persia.539", "st.egypt.553"],
         "to": ["st.persia.525"], "change": "expansion", "at_s": 17.4, "duration_s": 2.2, "ease": "soft_in_out",
         "date_label": "525 BCE"},
    ],
    "camera": {"start": {"x": 0.5, "y": 0.5, "zoom": 1},
               "keyframes": [
                   {"id": "kf.lydia", "to": {"fit": ["st.lydia.553", "st.media.553"], "padding": 110}, "at_s": 7.6,
                    "duration_s": 1.4, "ease": "slow_in_out"},
                   {"id": "kf.south", "to": {"fit": ["st.persia.525"], "padding": 60}, "on": "ev.babylon",
                    "on_edge": "start", "delay_s": 0, "duration_s": 2.0, "ease": "slow_in_out"}]},
}

SLIDE2 = {
    "template": "history_map",
    "say": "At Ipsus Antigonus falls; his lands are shared out, and Seleucus' claim to Coele Syria meets Ptolemy's garrisons.",
    "duration": 18, "seed": 13, "id": "scene.ipsus.partition",
    # no title cartouche: with the date chip under it, it would cover Macedonia; the legend title carries it
    "period": "c. 303 BCE/301 BCE",
    "map": {"projection": "natural_earth", "bounds": [17.0, 25.0, 55.0, 45.0], "basemap": "geo.ne50m.east_med",
            "graticule_step": 5},
    "layers": ["water", "land", "lakes", "rivers", "coastline", "graticule", "territories", "symbols", "labels", "legend"],
    "legend": {"show": True, "title": "After Ipsus, c. 303–301 BCE", "position": "bottom_left"},
    "polities": [
        {"id": "pol.antigonus", "label": "Antigonus", "color": "atlasOlive", "label_at": [34.6, 39.4]},
        {"id": "pol.lysimachus", "label": "Lysimachus", "color": "atlasRust", "label_at": [26.0, 42.6]},
        {"id": "pol.cassander", "label": "Cassander", "color": "atlasNight", "label_at": [22.0, 40.9]},
        {"id": "pol.seleucus", "label": "Seleucus", "color": "atlasSea", "label_at": [45.6, 33.4], "priority": "primary"},
        {"id": "pol.ptolemy", "label": "Ptolemy", "color": "atlasGold", "label_at": [30.4, 26.6], "priority": "primary"},
        {"id": "pol.pleistarchus", "label": "Pleistarchus", "color": "atlasInkSoft", "label_at": [34.4, 36.4]},
    ],
    "features": [
        state("st.antigonus.303", "pol.antigonus", "c. 303 BCE/301 BCE",
              [WEST_ANATOLIA, PAMPHYLIA, LYCIA, CILICIA, CAPPADOCIA, NORTH_SYRIA, COELE_SYRIA], "medium", [LI, BI, ED],
              "conjectural"),
        state("st.lysimachus.303", "pol.lysimachus", "c. 303 BCE/301 BCE", [THRACE], "medium", [LI, ED], "conjectural"),
        state("st.cassander.303", "pol.cassander", "c. 303 BCE/..", [MACEDON], "medium", [LI, ED], "conjectural"),
        state("st.seleucus.303", "pol.seleucus", "c. 303 BCE/301 BCE", [SELEUCID_EAST], "medium", [LI, BI, ED], "conjectural"),
        state("st.ptolemy.303", "pol.ptolemy", "c. 303 BCE/301 BCE", [EGYPT, SINAI_COAST], "medium", [LI, BI, ED], "conjectural"),
        state("st.lysimachus.301", "pol.lysimachus", "301 BCE/..", [THRACE, WEST_ANATOLIA, PAMPHYLIA], "medium", [LI, ED],
              "conjectural"),
        state("st.pleistarchus.301", "pol.pleistarchus", "301 BCE/..", [CILICIA, LYCIA], "medium", [LI, ED], "conjectural"),
        state("st.seleucus.301", "pol.seleucus", "301 BCE/..", [SELEUCID_EAST, NORTH_SYRIA], "medium", [LI, BI, ED], "conjectural"),
        state("st.ptolemy.301", "pol.ptolemy", "301 BCE/..", [EGYPT, SINAI_COAST, COELE_SYRIA], "medium", [LI, LC, ED],
              "conjectural"),
        state("st.seleucus.claim", "pol.seleucus", "301 BCE/..", [COELE_SYRIA], "high", [LC, LI, BI], "conjectural",
              status="claimed", kind="province"),
        {"id": "note.claim", "kind": "annotation", "label": "Seleucus' claim (Coele Syria)",
         "geometry": {"type": "point", "coordinates": [37.6, 31.0]}},
        {"id": "city.aradus", "kind": "port", "label": "Aradus", "certainty": "medium", "source_refs": [LC],
         "geometry": {"type": "point", "coordinates": [35.86, 34.86]}},
    ],
    "events": [
        {"id": "ev.reveal", "action": "reveal", "at_s": 0, "duration_s": 0.8},
        {"id": "ev.before", "action": "reveal_territory", "target": "st.antigonus.303", "at_s": 0.9, "duration_s": 1.0,
         "date_label": "c. 303 BCE"},
        {"id": "ev.lys", "action": "reveal_territory", "target": "st.lysimachus.303", "at_s": 1.1, "duration_s": 1.0},
        {"id": "ev.cas", "action": "reveal_territory", "target": "st.cassander.303", "at_s": 1.3, "duration_s": 1.0},
        {"id": "ev.sel", "action": "reveal_territory", "target": "st.seleucus.303", "at_s": 1.5, "duration_s": 1.0},
        {"id": "ev.pto", "action": "reveal_territory", "target": "st.ptolemy.303", "at_s": 1.7, "duration_s": 1.0},
        {"id": "ev.ipsus", "action": "transition_territory",
         "from": ["st.antigonus.303", "st.lysimachus.303", "st.seleucus.303", "st.ptolemy.303"],
         "to": ["st.lysimachus.301", "st.pleistarchus.301", "st.seleucus.301", "st.ptolemy.301"],
         "change": "fragmentation", "at_s": 4.8, "duration_s": 2.6, "ease": "soft_in_out", "hold_s": 1.6,
         "date_label": "301 BCE"},
        {"id": "ev.claim", "action": "reveal_territory", "target": "st.seleucus.claim", "at_s": 10.2, "duration_s": 1.2},
        {"id": "ev.claim.note", "action": "place", "target": "note.claim", "at_s": 11.0, "duration_s": 0.8},
    ],
    "camera": {"start": {"x": 0.5, "y": 0.5, "zoom": 1},
               "keyframes": [
                   {"id": "kf.coele", "to": {"focus": "st.seleucus.claim", "zoom": 2.6}, "on": "ev.claim",
                    "on_edge": "start", "delay_s": 0, "duration_s": 1.8, "ease": "slow_in_out"},
                   {"id": "kf.out", "to": {"x": 0.5, "y": 0.5, "zoom": 1}, "at_s": 13.8, "duration_s": 1.8,
                    "ease": "slow_in_out"}]},
}

HEADER = """# history-territories — Phase 2.3 example of the historical documentary visual system: dated territory states and
# their transitions in history_map map mode (polities, reveal_territory / transition_territory, claims, uncertain
# borders, date chip), through the real pipeline (project.py → stage.html → render.py → ffmpeg).
#
# GENERATED by docs/historical-visual-system/tools/build_territory_example.py (edit the tool, not this file).
#
# Slide 1 — Persia under Cyrus and Cambyses, 553–525 BCE: Anshan (Persis) and Media MERGE under Cyrus (550; Cyrus took
#   over the Median royal power rather than abolishing the kingdom — Iranica), then EXPANSION over Lydia (Sardis taken
#   "547 or 546" — Britannica; shown as such), Babylonia with Syria and Palestine (October 539) and Egypt (525,
#   Cambyses). Media's extent is DISPUTED (Herzfeld's empire vs Sancisi-Weerdenburg's doubt; the Halys frontier rests on
#   Herodotus) — every state containing it is marked disputed with conjectural (hatched) borders.
# Slide 2 — After Ipsus, c. 303–301 BCE: Antigonus' realm is broken up (FRAGMENTATION): western Anatolia to Lysimachus,
#   Cilicia and Lycia to Pleistarchus, Syria to Seleucus — but Coele Syria (Bekaa, Jordan valley, ports to Aradus) is held by
#   Ptolemy, and Seleucus' CLAIM to it (never abandoned — Livius) is drawn hatched over Ptolemy's control.
# Outlines are SCHEMATIC hand-drawn unions of coarse regions, not traced borders (src.editorial.territories).
#   python3 -m khordegir lint examples/history-territories
#   python3 -m khordegir render examples/history-territories --fps 30 -o /tmp/hist-territories
"""


def document():
    return {"title": "Territories that change: Persia 553–525 BCE, the partition after Ipsus 301 BCE (schematic)",
            "theme": "mazda-living-atlas", "seed": 31, "presenter": "hidden",
            "history": {"contract": "hsd/1.6.0", "asset_registry": "builtin", "assets": ["geo.ne50m.east_med"],
                        "sources": SOURCES},
            "slides": [SLIDE1, SLIDE2]}


class _Dumper(yaml.SafeDumper):
    pass


def _flow_lists(dumper, data):
    # coordinate pairs and short id lists in flow style keep the file readable
    flow = all(not isinstance(x, (list, dict)) for x in data) or all(
        isinstance(x, list) and len(x) == 2 and all(isinstance(v, (int, float)) for v in x) for x in data)
    return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=flow)


_Dumper.add_representer(list, _flow_lists)


def render() -> str:
    return HEADER + yaml.dump(document(), Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=120)


def main(argv) -> int:
    text = render()
    if "--check" in argv:
        have = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if have != text:
            print(f"{OUT} is stale — run {Path(__file__).name}")
            return 1
        print("example is current")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
