# -*- coding: utf-8 -*-
"""Inside a Medieval Peasant Cottage — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

One entry per beat (same order as beats.B; the narration lives in beats.py and is never touched here):
    shots      2–3 pictures per beat, each with ONE slow eased camera move over its time on screen, cross-dissolving so
               the picture changes about every 8–14 s (img/ file, img/hd/ high-resolution version, or img/clips/ PD/CC clip).
    ambient    the scene's quiet life: snow, dust, embers, mist, frost, hearth (glow + embers), candle (glow).
    transition from the gentle set, rotating; dip-warm (dip to warm black) only at chapter changes.
    card       chapter title card on the first beat of a chapter.

Never the same move twice in a row (inside a beat or across the cut) — gen_en.py checks it, and `khordegir lint` WARNs.
All pictures and clips: img/LICENSES.md (shared pictures from medieval-christmas-en, new ones from process/images.py).
"""

H = "img/hd/wm-bruegel-hunters-full.jpg"     # Bruegel, Hunters in the Snow, whole painting (3200 px)
C = "img/hd/wm-bruegel-census-full.jpg"      # Bruegel, The Census at Bethlehem, whole painting (3200 px)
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
    # ------------------------------------------------------------------ welcome + I · A house in its yard
    1: dict(shots=[S(im("wm-trh-february-full"), "push-in", (22, 66)), S(FIRE, "drift-right", (50, 52), start=1)],
            ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.6}, "dust"]),
    2: dict(shots=[S(BAY, "pan-left", (45, 45), zoom=1.3), S(C, "push-in", (30, 55), zoom=1.7)],
            ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    3: dict(shots=[S(im("wp-village"), "pull-out", (50, 50)), S(im("key"), "drift-left", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="warm-dissolve"),
    4: dict(shots=[S(im("wp-church-pond"), "tilt-up", (50, 50)), S(im("wm-wharram-church"), "push-in", (50, 50)), S(im("wp-village"), "pan-right", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    5: dict(shots=[S(im("wp-cattle"), "drift-left", (50, 50)), S(C, "traverse-right", (50, 60))],
            ambient=[{"type": "mist", "amount": 0.4}, {"type": "dust", "amount": 0.3}], transition="push-dissolve"),
    6: dict(shots=[S(im("key"), "push-in", (40, 45)), S(C, "pull-out", (60, 40), zoom=1.6)],
            ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    # ------------------------------------------------------------------ II · Timber, clay and thatch
    7: dict(shots=[S(im("cruck-cottage"), "pan-left", (50, 45)), S(BAY, "push-in", (40, 40), zoom=1.3)],
            ambient=[{"type": "dust", "amount": 0.5}], card=("II", "Timber, clay and thatch")),
    8: dict(shots=[S(BAY, "pull-out", (42, 45), zoom=1.3), S(im("wm-bruegel-mill"), "drift-right", (45, 50))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    9: dict(shots=[S(im("cruck-cottage"), "push-in", (45, 40)), S(C, "drift-left", (70, 50), zoom=1.7)],
            ambient=[{"type": "dust", "amount": 0.6}], transition="blur-dissolve"),
    10: dict(shots=[S(im("wm-bruegel-mill"), "pan-right", (50, 50)), S(H, "push-in", (20, 40), zoom=1.7)],
             ambient=[{"type": "snow", "amount": 0.4}], transition="push-dissolve"),
    11: dict(shots=[S(im("wattle"), "pull-out", (50, 50)), S(im("wattle"), "pan-left", (40, 50)), S(im("cruck-cottage"), "push-in", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="dissolve"),
    12: dict(shots=[S(H, "traverse-right", (50, 40)), S(im("wm-bruegel-town"), "pull-out", (55, 50))],
             ambient=[{"type": "snow", "amount": 0.5}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ III · The hall and the chamber
    13: dict(shots=[S(im("wm-trh-february-full"), "tilt-up", (22, 66)), S(FIRE, "push-in", (50, 52), start=3)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}], card=("III", "The hall and the chamber")),
    14: dict(shots=[S(im("wm-bruegel-fire"), "pan-left", (46, 40)), S(FIRE, "drift-right", (50, 55), start=7)],
             ambient=[{"type": "embers", "amount": 0.5}, {"type": "hearth", "at": [50, 64], "amount": 0.5}], transition="blur-dissolve"),
    15: dict(shots=[S(im("ht-platform"), "tilt-up", (50, 55)), S(BAY, "push-in", (60, 50), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    16: dict(shots=[S(im("key"), "pull-out", (50, 50)), S(CANDLE, "drift-left", (40, 46), start=2)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.5}], transition="dissolve"),
    17: dict(shots=[S(im("wm-trh-february"), "push-in", (28, 62)), S(FIRE, "pan-right", (50, 50), start=5)],
             ambient=[{"type": "hearth", "at": [40, 66], "amount": 0.6}], transition="warm-dissolve"),
    18: dict(shots=[S(im("jug"), "pull-out", (50, 50)), S(im("wm-luttrell-table"), "drift-left", (50, 58))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    19: dict(shots=[S(im("wp-church-pond"), "push-in", (50, 60)), S(im("wm-bruegel-games"), "pan-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ IV · The animals
    20: dict(shots=[S(im("sheep-pen"), "pan-left", (40, 50)), S(C, "push-in", (78, 70), zoom=1.8), S(im("wp-cattle"), "drift-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}], card=("IV", "The animals")),
    21: dict(shots=[S(im("ht-platform"), "pull-out", (50, 50)), S(H, "push-in", (62, 55), zoom=1.7)],
             ambient=[{"type": "mist", "amount": 0.5}], transition="dissolve"),
    22: dict(shots=[S(im("sheep-pen"), "pan-right", (45, 50)), S(C, "drift-left", (45, 75), zoom=1.7)],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    23: dict(shots=[S(im("wm-luttrell-threshing"), "push-in", (30, 45)), S(im("wm-trh-march"), "pan-left", (50, 62))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="blur-dissolve"),
    24: dict(shots=[S(im("wm-golfbook-plough"), "pull-out", (50, 56)), S(C, "traverse-left", (50, 50)), S(im("wm-frost-sunrise"), "push-in", (58, 40))],
             ambient=[{"type": "mist", "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · Evening at home
    25: dict(shots=[S(im("wm-bruegel-fire"), "pull-out", (46, 42)), S(FIRE, "push-in", (50, 50), start=2)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.8}], card=("V", "Evening at home")),
    26: dict(shots=[S(im("whorl"), "pan-left", (50, 50)), S(CANDLE, "drift-right", (40, 46), start=4)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="dissolve"),
    27: dict(shots=[S(im("wm-bruegel-games"), "push-in", (50, 55)), S(H, "pan-left", (60, 62), zoom=1.5)],
             ambient=[{"type": "snow", "amount": 0.4}], transition="warm-dissolve"),
    28: dict(shots=[S(H, "drift-right", (35, 65), zoom=1.7), S(FIRE, "pull-out", (50, 52), start=8)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.6}], transition="blur-dissolve"),
    29: dict(shots=[S(im("wp-village"), "pan-left", (50, 50)), S(im("wp-church-pond"), "push-in", (50, 55))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="push-dissolve"),
    30: dict(shots=[S(BAY, "pull-out", (42, 45), zoom=1.3), S(CANDLE, "drift-left", (40, 46), start=6)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.4}, {"type": "dust", "amount": 0.4}], transition="dissolve"),
    31: dict(shots=[S(H, "traverse-left", (50, 55)), S(im("wm-trh-february"), "push-in", (25, 64))],
             ambient=[{"type": "snow", "amount": 0.4}, {"type": "hearth", "at": [25, 70], "amount": 0.4}], transition="warm-dissolve"),
}
