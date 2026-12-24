# -*- coding: utf-8 -*-
"""A Day in Ancient Rome — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/medieval-christmas-en/process/visuals.py: one entry per beat (same order as beats.B), 1–3 shots per beat with ONE slow
eased move each so the picture changes about every 8–14 s; ambient life per scene; gentle rotating transitions; a chapter
card (with a dip to warm black) on the first beat of each chapter. All pictures and clips: img/LICENSES.md.
High-resolution versions (img/hd/, process/images.py) carry the traverses and push-ins onto details.
"""

HOMER = "img/hd/rm-reading-homer.jpg"      # Alma-Tadema, A Reading from Homer (1885), 3200 px wide
LIVIA = "img/hd/rm-livia-garden.jpg"       # garden room fresco, Villa of Livia (c. 30–20 BC)
LIVIA2 = "img/hd/rm-livia-garden-2.jpg"
BALL = "img/hd/rm-ballgame.jpg"            # Villa Romana del Casale mosaic (4th c.)
BATH = "img/hd/rm-bath-great.jpg"          # the Great Bath, Aquae Sulis (Bath)
BATH2 = "img/hd/rm-bath-2.jpg"
CARA = "img/hd/rm-caracalla.jpg"           # Alma-Tadema, The Baths of Caracalla (1899), tall
CANDLE = "img/clips/clip-candle.webm"      # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"   # Valley Forge NHP (NPS), public domain


def im(name):
    return f"img/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


V = {
    # ------------------------------------------------------------------ I · The first hour
    1: dict(shots=[S(CANDLE, "push-in", (40, 46)), S(im("rm-carriage"), "pan-right", (50, 50)), S(HOMER, "traverse-left", (50, 55)), S(HOMER, "push-in", (78, 40), zoom=1.5)],
            ambient=[{"type": "dust", "amount": 0.6}], card=("I", "The first hour")),
    2: dict(shots=[S(im("rm-pliny-como"), "tilt-up", (50, 55)), S(im("rm-tablet-stylus"), "pan-right", (45, 45)),
                   S(im("rm-pliny-como"), "push-in", (50, 35))],
            ambient=["dust"], transition="dissolve"),
    3: dict(shots=[S(im("rm-tablet-stylus"), "pan-left", (30, 20)), S(im("rm-sappho"), "pull-out", (50, 45)),
                   S(CANDLE, "drift-left", (40, 50), start=1)],
            ambient=[{"type": "candle", "at": [40, 42], "amount": 0.5}], transition="warm-dissolve"),
    4: dict(shots=[S(im("rm-tiber-valley"), "pan-left", (50, 50)), S(LIVIA, "traverse-right", (50, 50)),
                   S(im("rm-tiber-valley"), "push-in", (55, 45))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    5: dict(shots=[S(im("rm-sundial"), "tilt-up", (50, 50)), S(im("rm-tiber-valley"), "drift-right", (50, 40)),
                   S(im("rm-sundial"), "pull-out", (45, 45))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    6: dict(shots=[S(im("rm-terentius-neo"), "push-in", (50, 40)), S(LIVIA2, "traverse-left", (50, 50)),
                   S(FIRE, "drift-right", (50, 50), start=2)],
            ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.5}], transition="dissolve"),
    7: dict(shots=[S(im("rm-lararium"), "tilt-down", (50, 45)), S(im("rm-lararium-bazzani"), "push-in", (50, 40))],
            ambient=[{"type": "candle", "at": [50, 60], "amount": 0.5}, "dust"], transition="warm-dissolve"),
    # ------------------------------------------------------------------ II · A room kept dark
    8: dict(shots=[S(CANDLE, "drift-right", (40, 46)), S(im("rm-oil-lamp"), "drift-left", (50, 50))],
            ambient=[{"type": "candle", "at": [45, 40], "amount": 0.7}], card=("II", "A room kept dark")),
    9: dict(shots=[S(im("rm-sappho"), "push-in", (50, 40)), S(im("rm-tablet-stylus"), "pan-left", (50, 40))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    10: dict(shots=[S(im("rm-tablet-stylus"), "pull-out", (35, 70)), S(HOMER, "drift-right", (25, 55), zoom=1.3)],
             ambient=["dust"], transition="dissolve"),
    11: dict(shots=[S(im("rm-oil-lamp"), "push-in", (55, 45)), S(CANDLE, "drift-left", (40, 50), start=4),
                    S(im("rm-sappho"), "pull-out", (50, 45))],
             ambient=[{"type": "candle", "at": [45, 40], "amount": 0.6}], transition="warm-dissolve"),
    12: dict(shots=[S(im("rm-carriage"), "pan-right", (50, 50)), S(im("rm-tablet-stylus"), "push-in", (60, 60)),
                    S(im("rm-vesuvius"), "drift-left", (55, 45))],
             ambient=[{"type": "embers", "amount": 0.4}], transition="push-dissolve"),
    13: dict(shots=[S(CARA, "traverse-down", (50, 50)), S(im("rm-banquet"), "pan-left", (50, 45)),
                    S(CARA, "push-in", (40, 70))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="blur-dissolve"),
    14: dict(shots=[S(HOMER, "pan-left", (50, 50)), S(im("rm-terentius-neo"), "push-in", (60, 45)),
                    S(im("rm-tiber-valley"), "pull-out", (50, 50))],
             ambient=["dust"], transition="dissolve"),
    # ------------------------------------------------------------------ III · The middle of the day
    15: dict(shots=[S(im("rm-godward-terrace"), "drift-right", (50, 50)), S(LIVIA, "push-in", (40, 45), zoom=1.4)],
             ambient=[{"type": "dust", "amount": 0.5}], card=("III", "The middle of the day")),
    16: dict(shots=[S(im("rm-carriage"), "pan-left", (45, 50)), S(im("rm-tiber-valley"), "pan-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    17: dict(shots=[S(LIVIA, "traverse-left", (50, 50)), S(im("rm-godward-terrace"), "push-in", (30, 50)),
                    S(LIVIA2, "drift-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}], transition="dissolve"),
    18: dict(shots=[S(LIVIA2, "push-in", (60, 45)), S(im("rm-banquet"), "pan-left", (55, 60))],
             ambient=["dust"], transition="blur-dissolve"),
    19: dict(shots=[S(HOMER, "push-in", (62, 45), zoom=1.6), S(HOMER, "traverse-left", (50, 55)),
                    S(im("rm-sappho"), "pull-out", (50, 45))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    20: dict(shots=[S(im("rm-carriage"), "pan-left", (50, 50)), S(im("rm-tiber-valley"), "push-in", (40, 50)),
                    S(LIVIA, "drift-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ IV · The baths
    21: dict(shots=[S(BATH, "tilt-up", (50, 50)), S(CARA, "push-in", (50, 35))],
             ambient=[{"type": "mist", "amount": 0.6}], card=("IV", "The baths")),
    22: dict(shots=[S(BALL, "traverse-right", (50, 40)), S(BALL, "push-in", (60, 30), zoom=1.5)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    23: dict(shots=[S(im("rm-strigil"), "pan-right", (50, 50)), S(BATH2, "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    24: dict(shots=[S(BATH2, "drift-left", (50, 50)), S(BATH, "push-in", (50, 70), zoom=1.3)],
             ambient=[{"type": "mist", "amount": 0.7}], transition="warm-dissolve"),
    25: dict(shots=[S(CARA, "traverse-up", (50, 50)), S(BATH, "pan-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="push-dissolve"),
    26: dict(shots=[S(im("rm-strigil"), "push-in", (40, 50)), S(BATH2, "pull-out", (50, 50)), S(CANDLE, "drift-left", (40, 48), start=1)],
             ambient=[{"type": "mist", "amount": 0.4}], transition="dissolve"),
    # ------------------------------------------------------------------ V · Dinner and dusk
    27: dict(shots=[S(im("rm-banquet"), "pan-right", (50, 50)), S(im("rm-banquet"), "push-in", (35, 40))],
             ambient=[{"type": "candle", "at": [50, 35], "amount": 0.5}], card=("V", "Dinner and dusk")),
    28: dict(shots=[S(HOMER, "pull-out", (14, 62), zoom=1.6), S(CANDLE, "drift-right", (40, 48), start=2)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="warm-dissolve"),
    29: dict(shots=[S(im("rm-terentius-neo"), "pull-out", (50, 45)), S(HOMER, "drift-left", (20, 55), zoom=1.3)],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.4}], transition="blur-dissolve"),
    30: dict(shots=[S(LIVIA2, "traverse-right", (50, 50)), S(im("rm-godward-terrace"), "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="dissolve"),
    31: dict(shots=[S(im("rm-tiber-valley"), "drift-left", (50, 50)), S(im("rm-tablet-stylus"), "push-in", (45, 30)),
                    S(LIVIA, "pan-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    32: dict(shots=[S(HOMER, "traverse-left", (50, 55)), S(im("rm-tiber-valley"), "pull-out", (50, 45)),
                    S(CANDLE, "push-in", (40, 46), start=3)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="warm-dissolve"),
    33: dict(shots=[S(im("rm-oil-lamp"), "drift-right", (50, 50)), S(FIRE, "pull-out", (50, 50), start=6)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.6}], transition="blur-dissolve"),
}
