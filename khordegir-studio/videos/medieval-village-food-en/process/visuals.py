# -*- coding: utf-8 -*-
"""What Medieval Villagers Ate Through the Year — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

One entry per beat (same order as beats.B; the narration lives in beats.py and is never touched here):
    shots      2–3 pictures per beat, each with ONE slow eased camera move over its time on screen, cross-dissolving so
               the picture changes about every 8–14 s (img/ file, img/hd/ high-resolution version, or img/clips/ PD/CC clip).
    ambient    the scene's quiet life: snow, dust, embers, mist, frost, hearth (glow + embers), candle (glow).
    transition from the gentle set, rotating; dip-warm (dip to warm black) only at chapter changes.
    card       chapter title card on the first beat of a chapter.

Never the same move twice in a row (inside a beat or across the cut) — gen_en.py checks it, and `khordegir lint` WARNs.
All pictures and clips: img/LICENSES.md (shared pictures from medieval-christmas-en, new ones from process/images.py).
"""

HV = "img/hd/bruegel-harvesters.jpg"         # Bruegel, The Harvesters, whole painting (3200 px)
H = "img/hd/wm-bruegel-hunters-full.jpg"     # Bruegel, Hunters in the Snow, whole painting (3200 px)
NOV = "img/hd/trh-november.jpg"              # Très Riches Heures, November, whole page
BAY = "img/hd/wm-bayleaf.jpg"                # Bayleaf farmstead (2880 px)
FIRE = "img/clips/clip-hearth-fire.webm"     # Valley Forge NHP (NPS), public domain
CANDLE = "img/clips/clip-candle.webm"        # Bautsch, CC0


def im(name):
    return f"img/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


V = {
    # ------------------------------------------------------------------ welcome + I · Daily bread
    1: dict(shots=[S(FIRE, "push-in", (50, 52), start=0.5), S(im("wm-trh-february-full"), "pan-right", (20, 68)), S(im("wm-luttrell-table"), "pull-out", (50, 60))],
            ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}, "dust"]),
    2: dict(shots=[S(BAY, "drift-left", (42, 45), zoom=1.3), S(HV, "push-in", (68, 72), zoom=1.6)],
            ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    3: dict(shots=[S(im("wm-luttrell-threshing"), "pan-right", (50, 55)), S(HV, "traverse-left", (50, 60))],
            ambient=[{"type": "dust", "amount": 0.7}], transition="warm-dissolve"),
    4: dict(shots=[S(im("lut-mill"), "push-in", (45, 80)), S(im("wm-bruegel-mill"), "pull-out", (45, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    5: dict(shots=[S(im("lut-mill"), "pan-left", (50, 82)), S(im("wm-luttrell-threshing"), "push-in", (30, 45))],
            ambient=[{"type": "dust", "amount": 0.6}], transition="push-dissolve"),
    6: dict(shots=[S(im("wm-bruegel-mill"), "drift-right", (50, 50)), S(HV, "push-in", (20, 40), zoom=1.7)],
            ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    7: dict(shots=[S(FIRE, "pull-out", (50, 50), start=3), S(im("wm-trh-february"), "pan-left", (28, 62))],
            ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ II · The pottage pot
    8: dict(shots=[S(im("wm-bruegel-fire"), "push-in", (46, 42)), S(FIRE, "drift-right", (50, 55), start=6)],
            ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.8}], card=("II", "The pottage pot")),
    9: dict(shots=[S(im("tac-leeks"), "tilt-down", (50, 45)), S(FIRE, "push-in", (50, 52), start=2)],
            ambient=[{"type": "hearth", "at": [50, 66], "amount": 0.5}, "dust"], transition="blur-dissolve"),
    10: dict(shots=[S(im("wm-luttrell-table"), "pan-right", (50, 58)), S(im("wm-luttrell-threshing"), "pull-out", (60, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    11: dict(shots=[S(im("tac-cabbage"), "push-in", (50, 45)), S(im("tac-garlic"), "tilt-up", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.4}, {"type": "mist", "amount": 0.3}], transition="dissolve"),
    12: dict(shots=[S(im("tac-onions"), "pull-out", (50, 45)), S(im("tac-leeks"), "push-in", (45, 40))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    13: dict(shots=[S(im("tac-garlic"), "pan-right", (50, 50)), S(im("wm-grimani-february"), "push-in", (50, 55))],
             ambient=[{"type": "hearth", "at": [50, 70], "amount": 0.4}, "dust"], transition="blur-dissolve"),
    14: dict(shots=[S(im("tac-cabbage"), "pull-out", (50, 50)), S(HV, "drift-left", (85, 30), zoom=1.6)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ III · A cup of ale
    15: dict(shots=[S(im("wm-bodley-feast"), "push-in", (38, 42)), S(CANDLE, "drift-right", (40, 46), start=1)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], card=("III", "A cup of ale")),
    16: dict(shots=[S(im("wm-bruegel-mill"), "pan-left", (50, 50)), S(H, "push-in", (11, 54), zoom=1.8)],
             ambient=[{"type": "snow", "amount": 0.4}], transition="dissolve"),
    17: dict(shots=[S(im("wm-trh-february-full"), "tilt-up", (40, 55)), S(FIRE, "push-in", (50, 50), start=8)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.6}], transition="warm-dissolve"),
    18: dict(shots=[S(im("wm-bruegel-town"), "pull-out", (55, 50)), S(H, "drift-right", (40, 30), zoom=1.6)],
             ambient=[{"type": "snow", "amount": 0.4}], transition="blur-dissolve"),
    19: dict(shots=[S(im("wm-luttrell-table"), "push-in", (60, 58)), S(CANDLE, "pan-left", (40, 46), start=3)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.5}, "dust"], transition="push-dissolve"),
    20: dict(shots=[S(im("wm-bodley-feast"), "pull-out", (52, 45)), S(im("wm-luttrell-table"), "drift-right", (40, 60))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="dissolve"),
    # ------------------------------------------------------------------ IV · Fish days and harvest
    21: dict(shots=[S(im("tac-fish"), "push-in", (50, 45)), S(CANDLE, "drift-left", (40, 46), start=5)],
             ambient=[{"type": "mist", "amount": 0.5}], card=("IV", "Fish days and harvest")),
    22: dict(shots=[S(im("tac-fish"), "pull-out", (50, 50)), S(im("wm-grimani-february"), "tilt-down", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}, "dust"], transition="warm-dissolve"),
    23: dict(shots=[S(im("wm-trh-march"), "pan-right", (50, 60)), S(im("wm-golfbook-plough"), "push-in", (50, 56))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    24: dict(shots=[S(HV, "traverse-right", (50, 60)), S(im("trh-july"), "pull-out", (50, 55))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="push-dissolve"),
    25: dict(shots=[S(HV, "push-in", (64, 76), zoom=1.8), S(im("bruegel-harvesters"), "pan-left", (55, 70))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="dissolve"),
    26: dict(shots=[S(im("tac-fish"), "tilt-up", (50, 50)), S(HV, "drift-right", (72, 78), zoom=1.7)],
             ambient=[{"type": "dust", "amount": 0.6}], transition="warm-dissolve"),
    27: dict(shots=[S(im("trh-july"), "push-in", (50, 60)), S(HV, "pan-left", (40, 55), zoom=1.4)],
             ambient=[{"type": "dust", "amount": 0.7}], transition="blur-dissolve"),
    28: dict(shots=[S(HV, "pull-out", (66, 74), zoom=1.6), S(im("bruegel-harvesters"), "push-in", (60, 72))],
             ambient=[{"type": "dust", "amount": 0.6}, {"type": "mist", "amount": 0.3}], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · Martinmas
    29: dict(shots=[S(NOV, "traverse-up", (50, 50)), S(im("trh-november"), "push-in", (50, 62))],
             ambient=[{"type": "mist", "amount": 0.6}], card=("V", "Martinmas")),
    30: dict(shots=[S(im("grimani-december"), "pull-out", (50, 55)), S(H, "drift-left", (30, 40), zoom=1.6)],
             ambient=[{"type": "snow", "amount": 0.4}], transition="dissolve"),
    31: dict(shots=[S(im("wm-grimani-february"), "push-in", (50, 50)), S(FIRE, "drift-right", (50, 52), start=4)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}], transition="warm-dissolve"),
    32: dict(shots=[S(BAY, "pull-out", (42, 45), zoom=1.3), S(im("wm-trh-february"), "pan-left", (30, 60))],
             ambient=[{"type": "dust", "amount": 0.5}, {"type": "hearth", "at": [25, 70], "amount": 0.3}], transition="blur-dissolve"),
    33: dict(shots=[S(H, "traverse-right", (50, 55)), S(FIRE, "push-in", (50, 50), start=7)],
             ambient=[{"type": "snow", "amount": 0.5}], transition="push-dissolve"),
    34: dict(shots=[S(im("wm-trh-february-full"), "pull-out", (22, 66)), S(im("wm-bruegel-town"), "drift-left", (55, 50))],
             ambient=[{"type": "snow", "amount": 0.4}, {"type": "hearth", "at": [22, 72], "amount": 0.4}], transition="dissolve"),
}
