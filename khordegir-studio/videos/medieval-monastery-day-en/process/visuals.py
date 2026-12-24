# -*- coding: utf-8 -*-
"""A Day Inside a Medieval Monastery — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

Modelled on videos/medieval-christmas-en/process/visuals.py. One entry per beat (same order as beats.B; the narration
lives in beats.py and is never touched here):
    shots      2–3 pictures per beat, each with ONE slow eased camera move over its time on screen, cross-dissolving so
               the picture changes about every 8–14 s. A shot is (picture, move, focus[x%, y%], extra). Pictures are the
               1920 files in img/ or the 2880 px versions in img/hd/ (push-ins onto details; the whole Girtin painting
               for the traverses). Every picture is made by `khordegir generate` from generate.yaml (licences in
               img/LICENSES.md).
    ambient    the scene's quiet life: mist, frost, dust, candle (glow), hearth (glow + embers), embers.
    transition `auto` rotates the gentle set (dissolve, warm-dissolve, blur-dissolve, push-dissolve);
               dip-warm (dip to warm black) only on the chapter cards.
    card       chapter title card on the first beat of a chapter.

Never the same camera move twice in a row (inside a beat or across the cut) — gen_en.py checks it, `khordegir lint` WARNs.
"""

GIRTIN = "img/hd/rv-girtin-full.jpg"   # Thomas Girtin, Rievaulx Abbey (c. 1798), whole painting, 3200 px


def im(name):
    return f"img/{name}.jpg"


def hd(name):
    return f"img/hd/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {"photo": pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


V = {
    # ------------------------------------------------------------------ I · The valley
    1: dict(shots=[S(GIRTIN, "traverse-right", (50, 55)), S(GIRTIN, "push-in", (46, 44), zoom=1.5)],
            ambient=[{"type": "mist", "amount": 0.6}], card=("I", "The valley")),
    2: dict(shots=[S(hd("rv-ruins-sky"), "pull-out", (50, 45)), S(hd("rv-north"), "drift-left", (50, 50))],
            ambient=["mist"]),
    3: dict(shots=[S(im("ms-citeaux-r"), "push-in", (50, 42)), S(im("ms-citeaux-work"), "drift-right", (50, 50))],
            ambient=[{"type": "dust", "amount": 0.6}]),
    4: dict(shots=[S(hd("rv-terrace"), "pan-left", (50, 50)), S(im("rv-greater-1908"), "push-in", (50, 45)),
                   S(hd("rv-south"), "drift-right", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.5}]),
    5: dict(shots=[S(im("rv-turner"), "pull-out", (50, 45)), S(im("pm-rievaulx"), "drift-left", (50, 50))],
            ambient=["mist"]),
    # ------------------------------------------------------------------ II · Before the dawn
    6: dict(shots=[S(im("fa-arch-sky"), "push-in", (50, 40)), S(hd("fa-vaulted-walk"), "tilt-up", (50, 50))],
            ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}, {"type": "dust", "amount": 0.5}],
            card=("II", "Before the dawn")),
    7: dict(shots=[S(im("rv-greater-1908"), "pan-right", (50, 50)), S(hd("rv-ruins-sky"), "pull-out", (40, 50))],
            ambient=["frost", {"type": "mist", "amount": 0.5}]),
    8: dict(shots=[S(hd("fa-vaulted-walk"), "push-in", (50, 50), zoom=1.3), S(im("hx-night-stair"), "tilt-up", (50, 50)),
                   S(im("hx-night-stair"), "push-in", (45, 40))],
            ambient=[{"type": "candle", "at": [45, 40], "amount": 0.6}]),
    9: dict(shots=[S(hd("hx-quire"), "drift-right", (50, 50)), S(hd("rv-presbytery"), "pull-out", (50, 45))],
            ambient=[{"type": "candle", "at": [50, 45], "amount": 0.6}, {"type": "dust", "amount": 0.5}]),
    10: dict(shots=[S(im("ms-eadwine-psalter"), "push-in", (50, 45)), S(hd("rv-presbytery-2"), "tilt-up", (50, 50)),
                    S(hd("hx-quire"), "push-in", (50, 55), zoom=1.3)],
             ambient=[{"type": "candle", "at": [50, 50], "amount": 0.6}]),
    11: dict(shots=[S(hd("rv-presbytery"), "drift-left", (50, 50)), S(hd("rv-north"), "push-in", (55, 45), zoom=1.25)],
             ambient=[{"type": "mist", "amount": 0.5}]),
    # ------------------------------------------------------------------ III · Morning in the cloister
    12: dict(shots=[S(hd("rv-arches"), "tilt-up", (50, 50)), S(hd("rv-cloister"), "pan-right", (50, 50)),
                    S(hd("rv-south"), "push-in", (50, 45), zoom=1.25)],
             ambient=[{"type": "dust", "amount": 0.6}], card=("III", "Morning in the cloister")),
    13: dict(shots=[S(hd("rv-chapter-1"), "pull-out", (50, 50)), S(hd("rv-chapter-3"), "drift-left", (50, 50))],
             ambient=["dust"]),
    14: dict(shots=[S(hd("fa-chapter-arcade"), "pan-right", (50, 50)), S(hd("rv-chapter-1"), "push-in", (45, 50), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.6}]),
    15: dict(shots=[S(im("rv-chapter-2"), "pull-out", (50, 50)), S(hd("rv-chapter-3"), "tilt-up", (50, 50))],
             ambient=["dust"]),
    16: dict(shots=[S(hd("gl-cloister"), "drift-right", (50, 50)), S(hd("rv-cloister"), "push-in", (50, 50), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.6}]),
    17: dict(shots=[S(im("ms-moralia-page"), "pull-out", (50, 45)), S(im("ms-eadwine-psalter"), "drift-left", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 45], "amount": 0.4}]),
    18: dict(shots=[S(im("ms-moralia-170"), "push-in", (50, 45)), S(hd("gl-cloister"), "pan-left", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}]),
    19: dict(shots=[S(im("ms-citeaux-work"), "pan-right", (50, 50)), S(hd("fa-cellarium"), "push-in", (50, 50), zoom=1.25)],
             ambient=["dust"]),
    20: dict(shots=[S(im("ms-eadwine-scribe"), "pull-out", (50, 45)), S(im("ms-moralia-170"), "drift-right", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 45], "amount": 0.5}]),
    21: dict(shots=[S(im("lt-threshing"), "pan-left", (50, 50)), S(hd("fa-cellarium"), "pull-out", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}]),
    22: dict(shots=[S(hd("rv-fields"), "push-in", (50, 50), zoom=1.2), S(hd("rv-terrace"), "drift-right", (50, 45))],
             ambient=[{"type": "mist", "amount": 0.6}]),
    # ------------------------------------------------------------------ IV · Fire and bread
    23: dict(shots=[S(hd("se-calefactory"), "push-in", (50, 55), zoom=1.3), S(hd("fa-cellarium-2"), "drift-left", (50, 50))],
             ambient=[{"type": "hearth", "at": [50, 65], "amount": 0.7}], card=("IV", "Fire and bread")),
    24: dict(shots=[S(im("fa-ruins"), "pull-out", (50, 50)), S(hd("se-calefactory"), "pan-right", (50, 55))],
             ambient=[{"type": "hearth", "at": [55, 65], "amount": 0.6}, "embers"]),
    25: dict(shots=[S(hd("rv-refectory"), "tilt-up", (50, 50)), S(hd("fa-cellarium-2"), "push-in", (50, 50), zoom=1.25)],
             ambient=[{"type": "dust", "amount": 0.6}]),
    26: dict(shots=[S(hd("gl-lavatorium"), "drift-right", (50, 50)), S(hd("gl-lavatorium"), "push-in", (40, 60), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.5}]),
    27: dict(shots=[S(im("lt-table"), "pan-left", (50, 50)), S(hd("rv-refectory"), "pull-out", (50, 50)),
                    S(im("lt-table"), "push-in", (60, 55))],
             ambient=[{"type": "candle", "at": [55, 45], "amount": 0.5}]),
    28: dict(shots=[S(im("ch-pulpit"), "tilt-up", (50, 50)), S(hd("fa-cellarium-2"), "pan-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}]),
    29: dict(shots=[S(im("ms-tiberius"), "push-in", (50, 45)), S(im("ms-tiberius"), "drift-left", (50, 50)),
                    S(im("lt-table"), "pull-out", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 45], "amount": 0.5}]),
    # ------------------------------------------------------------------ V · The quiet hours
    30: dict(shots=[S(im("rv-warren"), "push-in", (50, 45)), S(im("rv-winter"), "drift-right", (50, 50))],
             ambient=["mist", {"type": "frost", "amount": 0.5}], card=("V", "The quiet hours")),
    31: dict(shots=[S(hd("sv-room"), "push-in", (50, 50), zoom=1.25), S(hd("hx-quire"), "pan-left", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 50], "amount": 0.6}]),
    32: dict(shots=[S(im("pm-rievaulx"), "push-in", (50, 45)), S(im("fa-arch-sky"), "pull-out", (50, 45))],
             ambient=[{"type": "mist", "amount": 0.6}]),
    33: dict(shots=[S(im("rv-winter"), "pan-left", (50, 50)), S(hd("rv-presbytery-3"), "drift-right", (50, 50))],
             ambient=["frost", {"type": "mist", "amount": 0.5}]),
    34: dict(shots=[S(hd("rv-late"), "push-in", (50, 50), zoom=1.2), S(hd("rv-south"), "pan-right", (50, 50)),
                    S(GIRTIN, "traverse-left", (50, 55))],
             ambient=[{"type": "mist", "amount": 0.6}]),
}
