# -*- coding: utf-8 -*-
"""Inside the Scroll: One Day in Song Dynasty Kaifeng — THE PICTURE (calm cinema, PRINCIPLES.md -> "Calm cinema").

One entry per beat (same order as beats.B; the narration lives in beats.py). shots = 2-4 pictures per beat, each with ONE slow
eased camera move, cross-dissolving so the picture changes about every 8-14 s: (picture, move, focus[x%, y%]).
Pictures are img/hd/ (2880 px crops of the Palace Museum scroll, for push-ins), img/panoN.jpg (a whole section of the scroll,
for a full traverse) and ordinary 1920 files. ambient = the scene's quiet life; transition from the gentle set; card = chapter card.
Never the same move twice in a row (inside a beat or across the cut) - gen_en.py checks it, and `khordegir lint` WARNs.
All pictures: img/LICENSES.md (from generate.yaml).
"""


def hd(n):
    return f"img/hd/{n}.jpg"


def im(n):
    return f"img/{n}.jpg"


def S(pic, move, focus=(50, 50)):
    return {"photo": pic, "move": move, "focus": [focus[0], focus[1]]}


A = lambda t, a=0.4: [{"type": t, "amount": a}]

V = {
    # ------------------------------------------------------------------ I · The scroll
    1: dict(shots=[S(hd("qm-mast"), "push-in", (52, 50)), S(hd("qm-crowd"), "drift-left", (50, 40)), S(hd("qm-bridge"), "pull-out", (50, 45))],
            ambient=A("dust", 0.4), card=("I", "The scroll")),
    2: dict(shots=[S(hd("qm-gate"), "pan-right", (60, 40)), S(im("pano1"), "traverse-right")], ambient=A("dust", 0.35), transition="warm-dissolve"),
    3: dict(shots=[S(hd("qm-seals"), "push-in", (60, 45)), S(im("pano4"), "traverse-left"), S(hd("qm-pines"), "drift-right", (45, 40))],
            ambient=A("dust", 0.4), transition="dissolve"),
    4: dict(shots=[S(im("pano2"), "traverse-right"), S(hd("qm-shop"), "push-in", (45, 45)), S(hd("qm-arrivals"), "pan-left", (50, 50))],
            ambient=A("mist", 0.3), transition="blur-dissolve"),
    5: dict(shots=[S(hd("qm-street"), "pull-out", (50, 45)), S(hd("qm-inn"), "drift-left", (50, 40)), S(hd("qm-teahouses"), "tilt-up", (50, 55)),
                   S(im("pano1"), "traverse-left")],
            ambient=A("candle", 0.4), transition="push-dissolve"),
    # ------------------------------------------------------------------ II · Before dawn
    6: dict(shots=[S(hd("pagoda-temple"), "push-in", (62, 35)), S(hd("qm-gate"), "drift-right", (35, 40)), S(hd("pagoda-tall"), "tilt-up", (50, 60))],
            ambient=A("mist", 0.5), card=("II", "Before dawn")),
    7: dict(shots=[S(hd("qm-shop"), "pull-out", (40, 50)), S(hd("qm-teahouses"), "pan-right", (50, 45)), S(hd("qm-inn"), "push-in", (45, 50))],
            ambient=A("candle", 0.5), transition="warm-dissolve"),
    8: dict(shots=[S(hd("qm-carts"), "drift-left", (45, 50)), S(hd("qm-street"), "push-in", (50, 50)), S(hd("qm-willows"), "pan-left", (50, 50))],
            ambient=A("mist", 0.4), transition="dissolve"),
    9: dict(shots=[S(im("peddler"), "traverse-right"), S(hd("qm-gate"), "tilt-down", (55, 35)), S(hd("qm-scaffold"), "drift-left", (50, 50))],
            ambient=A("dust", 0.4), transition="blur-dissolve"),
    # ------------------------------------------------------------------ III · The Rainbow Bridge
    10: dict(shots=[S(im("pano4"), "traverse-right"), S(hd("qm-boats"), "push-in", (40, 55))],
             ambient=A("mist", 0.45), card=("III", "The Rainbow Bridge")),
    11: dict(shots=[S(hd("qm-bridge"), "pull-out", (50, 40)), S(hd("model"), "drift-right", (55, 55)), S(im("pano3"), "traverse-left")],
             ambient=A("dust", 0.35), transition="push-dissolve"),
    12: dict(shots=[S(hd("qm-crowd"), "push-in", (60, 25)), S(hd("qm-mast"), "drift-left", (55, 45)), S(hd("qm-willows"), "pull-out", (45, 50))],
             ambient=A("dust", 0.35), transition="warm-dissolve"),
    13: dict(shots=[S(hd("qm-scaffold"), "tilt-down", (50, 50)), S(hd("qm-carts"), "pan-right", (50, 50))],
             ambient=A("dust", 0.4), transition="dissolve"),
    # ------------------------------------------------------------------ IV · Tea, smoke and stories
    14: dict(shots=[S(hd("qm-inn"), "push-in", (50, 40)), S(hd("tea"), "drift-right", (50, 50)), S(hd("qm-shop"), "pan-left", (50, 50))],
             ambient=A("hearth", 0.45), card=("IV", "Tea, smoke and stories")),
    15: dict(shots=[S(hd("qm-teahouses"), "push-in", (55, 40)), S(hd("qm-street"), "tilt-up", (50, 50))],
             ambient=A("hearth", 0.4), transition="warm-dissolve"),
    16: dict(shots=[S(im("peddler"), "traverse-left"), S(im("pano1"), "traverse-right"), S(hd("qm-umbrellas"), "push-in", (50, 50))],
             ambient=A("dust", 0.4), transition="blur-dissolve"),
    17: dict(shots=[S(im("qin"), "pan-right", (45, 55)), S(hd("jinming"), "drift-left", (50, 50)), S(hd("qm-inn"), "pull-out", (50, 45))],
             ambient=A("candle", 0.4), transition="push-dissolve"),
    18: dict(shots=[S(hd("qm-pines"), "tilt-up", (50, 50)), S(hd("qm-arrivals"), "pan-right", (50, 50)), S(hd("qm-willows"), "push-in", (40, 40))],
             ambient=A("mist", 0.4), transition="dissolve"),
    # ------------------------------------------------------------------ V · The third watch
    19: dict(shots=[S(hd("qm-umbrellas"), "pull-out", (50, 50)), S(hd("qm-bridge"), "drift-right", (50, 45)), S(im("pano3"), "traverse-right")],
             ambient=A("candle", 0.55), card=("V", "The third watch")),
    20: dict(shots=[S(hd("qm-shop"), "drift-left", (50, 50)), S(hd("qm-pines"), "pull-out", (50, 50))],
             ambient=A("frost", 0.5), transition="blur-dissolve"),
    21: dict(shots=[S(hd("qm-gate"), "push-in", (80, 25)), S(im("pano2"), "traverse-left"), S(hd("qm-scaffold"), "pan-right", (35, 40))],
             ambient=A("candle", 0.5), transition="warm-dissolve"),
    22: dict(shots=[S(im("clock"), "push-in", (50, 40)), S(im("star1"), "drift-right", (50, 50)), S(im("star2"), "pull-out", (50, 50))],
             ambient=A("candle", 0.35), transition="dissolve"),
    23: dict(shots=[S(im("portrait"), "tilt-down", (50, 30)), S(hd("parakeet"), "pan-right", (35, 50)), S(im("finches"), "drift-left", (50, 50))],
             ambient=A("dust", 0.3), transition="push-dissolve"),
    24: dict(shots=[S(im("wall-brick"), "push-in", (50, 50)), S(hd("qm-boats"), "pull-out", (50, 50)), S(hd("qm-willows"), "tilt-down", (50, 45))],
             ambient=A("mist", 0.5), transition="blur-dissolve"),
    25: dict(shots=[S(im("eave-tiles"), "drift-right", (50, 50)), S(im("lion-mold"), "push-in", (45, 45)), S(hd("qm-bridge"), "pan-left", (50, 40))],
             ambient=A("dust", 0.35), transition="dissolve"),
    26: dict(shots=[S(hd("qm-arrivals"), "pull-out", (50, 50)), S(hd("qm-street"), "pan-left", (50, 45)), S(hd("qm-pines"), "drift-right", (50, 50))],
             ambient=A("candle", 0.4), transition="warm-dissolve"),
    27: dict(shots=[S(hd("pagoda-tall"), "tilt-up", (50, 55)), S(im("glaze-brick"), "push-in", (50, 50))],
             ambient=A("mist", 0.4), transition="push-dissolve"),
    28: dict(shots=[S(im("pano3"), "traverse-left"), S(hd("qm-mast"), "pull-out", (52, 50)), S(hd("qm-seals"), "drift-right", (50, 50))],
             ambient=A("dust", 0.3), transition="dissolve"),
}
