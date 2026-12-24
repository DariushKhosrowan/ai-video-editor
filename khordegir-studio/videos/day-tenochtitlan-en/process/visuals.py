# -*- coding: utf-8 -*-
"""A Day in Tenochtitlan — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/day-ancient-rome-en/process/visuals.py: one entry per beat (same order as beats.B), 2–4 shots per beat with ONE slow
eased move each so the picture changes about every 8–14 s; ambient life per scene; gentle rotating transitions; a chapter
card (with a dip to warm black) on the first beat of each chapter. All pictures and clips: img/LICENSES.md.
High-resolution versions (img/hd/, process/images.py) carry the traverses and push-ins onto details.
Codex Mendoza f. 60r: push-ins stay on the lower rows (canoe, weaving); the punishment scenes at the top are never the focus.
"""

VISTA = "img/hd/tn-vista-1755.jpg"        # "Alt Mexico", imagined view of the island city, Leipzig 1755
DIAZ = "img/hd/tn-diaz-1632.jpg"          # title page, Historia verdadera, Madrid 1632
M47 = "img/hd/tn-mendoza-47r.jpg"         # Codex Mendoza f. 47r, Xoconochco tribute (cacao, jaguar skins, feathers)
M57 = "img/hd/tn-mendoza-57r.jpg"         # f. 57r, birth and naming
M58 = "img/hd/tn-mendoza-58r.jpg"         # f. 58r, ages 3–6, tortilla rations
M60 = "img/hd/tn-mendoza-60r.jpg"         # f. 60r, ages 11–14
M61 = "img/hd/tn-mendoza-61r.jpg"         # f. 61r, schools and a wedding
WEAVE = "img/hd/tn-weaving-60r.jpg"       # f. 60r detail, mother and daughter at the backstrap loom
SAHA = "img/hd/tn-sahagun-codex.jpg"      # the Florentine Codex open in the Laurenziana, Florence
CTREE = "img/hd/tn-cacao-tree.jpg"        # Codex Tudela, cacao tree
HERON = "img/hd/tn-xochi-heron.jpg"       # chinampa with willows, Xochimilco
CORN = "img/hd/tn-xochi-corn.jpg"         # selling corn from boats, Xochimilco
X1940 = "img/hd/tn-xochi-1940.jpg"        # Xochimilco and its chinampas from the air, 1940s
MARKET = "img/hd/tn-market-model.jpg"     # model of the Tlatelolco market, Museo Nacional de Antropología
BEANS = "img/hd/tn-cacao-beans.jpg"       # cacao beans shown as money (museum display)
TEMPLO = "img/hd/tn-templo-mayor.jpg"     # Templo Mayor ruins and the cathedral, Mexico City
CANDLE = "img/clips/clip-candle.webm"     # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"  # Valley Forge NHP (NPS), public domain


def im(name):
    return f"img/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


V = {
    # ------------------------------------------------------------------ I · A market heard a league away
    1: dict(shots=[S(MARKET, "pan-right", (50, 50)), S(im("tn-spirulina"), "push-in", (50, 50)),
                   S(BEANS, "pan-left", (55, 50)), S(DIAZ, "tilt-down", (50, 40))],
            ambient=[{"type": "dust", "amount": 0.6}], card=("I", "A market heard a league away")),
    2: dict(shots=[S(VISTA, "traverse-left", (50, 50)), S(im("tn-xochi-canal"), "push-in", (55, 50)),
                   S(X1940, "pull-out", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="dissolve"),
    3: dict(shots=[S(DIAZ, "tilt-up", (50, 50)), S(im("tn-map-1524"), "drift-right", (50, 50)),
                   S(DIAZ, "push-in", (50, 35), zoom=1.2)],
            ambient=[{"type": "candle", "at": [50, 42], "amount": 0.5}], transition="warm-dissolve"),
    4: dict(shots=[S(im("tn-mendoza-2r"), "tilt-down", (50, 45)), S(M57, "pan-right", (50, 30)),
                   S(im("tn-mendoza-2r"), "push-in", (50, 42))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    # ------------------------------------------------------------------ II · Morning on the lake
    5: dict(shots=[S(im("tn-xochi-canal"), "drift-left", (50, 50)), S(HERON, "traverse-right", (50, 50)),
                   S(X1940, "pull-out", (45, 50))],
            ambient=[{"type": "mist", "amount": 0.7}], card=("II", "Morning on the lake")),
    6: dict(shots=[S(im("tn-map-1524"), "push-in", (62, 45)), S(VISTA, "pan-left", (50, 55)),
                   S(im("tn-map-1524"), "drift-right", (35, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    7: dict(shots=[S(HERON, "push-in", (50, 50)), S(im("tn-xochi-canal"), "pan-left", (50, 50)),
                   S(X1940, "tilt-down", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="dissolve"),
    8: dict(shots=[S(im("tn-xochi-canal"), "pull-out", (60, 50)), S(HERON, "traverse-left", (50, 50)),
                   S(CORN, "drift-right", (45, 50))],
            ambient=[{"type": "mist", "amount": 0.4}], transition="warm-dissolve"),
    9: dict(shots=[S(im("tn-blowing-maize"), "push-in", (50, 50)), S(SAHA, "pan-left", (50, 50)),
                   S(WEAVE, "pull-out", (30, 25))],
            ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.4}], transition="blur-dissolve"),
    10: dict(shots=[S(im("tn-spirulina"), "drift-left", (50, 50)), S(X1940, "push-in", (55, 45)),
                    S(im("tn-xochi-canal"), "pan-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ III · The great market
    11: dict(shots=[S(MARKET, "pan-left", (50, 50)), S(im("tn-tlatelolco"), "push-in", (50, 55)),
                    S(MARKET, "pan-right", (65, 50))],
             ambient=[{"type": "dust", "amount": 0.6}], card=("III", "The great market")),
    12: dict(shots=[S(im("tn-tamal-seller"), "pull-out", (50, 50)), S(MARKET, "push-in", (30, 60), zoom=1.4)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    13: dict(shots=[S(im("tn-map-1524"), "drift-left", (45, 50)), S(MARKET, "pull-out", (70, 55)),
                    S(im("tn-map-1524"), "tilt-up", (60, 55))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    14: dict(shots=[S(BEANS, "pan-right", (50, 50)), S(M47, "traverse-down", (50, 50)),
                    S(BEANS, "push-in", (55, 55), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    15: dict(shots=[S(MARKET, "pull-out", (50, 50)), S(im("tn-tlatelolco"), "drift-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    16: dict(shots=[S(VISTA, "push-in", (50, 55), zoom=1.3), S(MARKET, "pan-right", (50, 50)),
                    S(VISTA, "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}], transition="dissolve"),
    # ------------------------------------------------------------------ IV · A child of the lake
    17: dict(shots=[S(M57, "traverse-down", (50, 50)), S(im("tn-mendoza-2r"), "push-in", (50, 40)),
                    S(M61, "pull-out", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.4}], card=("IV", "A child of the lake")),
    18: dict(shots=[S(M57, "push-in", (40, 22), zoom=1.2), S(M57, "pan-left", (55, 30)),
                    S(M57, "pull-out", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    19: dict(shots=[S(M58, "traverse-down", (50, 50)), S(M58, "push-in", (35, 18), zoom=1.25),
                    S(M60, "tilt-up", (50, 80))],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.4}], transition="blur-dissolve"),
    20: dict(shots=[S(M58, "pan-right", (50, 60)), S(im("tn-tamal-seller"), "push-in", (45, 50)),
                    S(M58, "pull-out", (50, 85))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    21: dict(shots=[S(WEAVE, "traverse-left", (50, 50)), S(M60, "push-in", (50, 82), zoom=1.25),
                    S(WEAVE, "pull-out", (60, 50))],
             ambient=[{"type": "dust", "amount": 0.4}], transition="dissolve"),
    22: dict(shots=[S(M61, "tilt-up", (50, 50)), S(M61, "push-in", (50, 80), zoom=1.25),
                    S(M61, "drift-left", (50, 25))],
             ambient=[{"type": "candle", "at": [50, 60], "amount": 0.5}], transition="warm-dissolve"),
    23: dict(shots=[S(M60, "pull-out", (50, 75)), S(im("tn-mendoza-2r"), "pan-right", (50, 50)),
                    S(M58, "tilt-down", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    # ------------------------------------------------------------------ V · Evening, and what remains
    24: dict(shots=[S(im("tn-shared-meal"), "push-in", (50, 55)), S(FIRE, "drift-right", (50, 50), start=2)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.6}], card=("V", "Evening, and what remains")),
    25: dict(shots=[S(im("tn-chocolate-tudela"), "tilt-up", (50, 50)), S(CTREE, "pan-left", (50, 55))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}], transition="push-dissolve"),
    26: dict(shots=[S(VISTA, "traverse-right", (50, 50)), S(im("tn-map-1524"), "pull-out", (50, 50)),
                    S(VISTA, "push-in", (60, 50), zoom=1.3)],
             ambient=[{"type": "mist", "amount": 0.5}], transition="dissolve"),
    27: dict(shots=[S(TEMPLO, "traverse-left", (50, 50)), S(TEMPLO, "push-in", (45, 62), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.4}], transition="warm-dissolve"),
    28: dict(shots=[S(CORN, "pan-right", (50, 50)), S(im("tn-xochi-canal"), "drift-left", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}], transition="blur-dissolve"),
    29: dict(shots=[S(im("tn-xochi-canal"), "push-in", (50, 50)), S(CANDLE, "drift-right", (40, 48), start=2),
                    S(X1940, "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    30: dict(shots=[S(M60, "tilt-down", (50, 70)), S(CANDLE, "pull-out", (40, 46), start=4)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="dissolve"),
}
