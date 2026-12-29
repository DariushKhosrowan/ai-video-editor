# -*- coding: utf-8 -*-
"""What Christmas Was Really Like for Medieval Peasants — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

One entry per beat (same order as beats.B; the narration lives in beats.py and is never touched here):
    shots      2–3 pictures per beat, each with ONE slow eased camera move over its time on screen, cross-dissolving so
               the picture changes about every 8–14 s. A shot is (picture, move, focus[x%, y%], extra) where picture is
               an img/ file, an img/hd/ high-resolution version (push-ins onto details, full traverses), or an
               img/clips/ muted PD/CC video clip. focus = the detail the move pushes toward / the line a pan follows.
    ambient    the scene's quiet life: snow, dust, embers, mist, frost, hearth (glow + embers), candle (glow).
    transition from the gentle set, rotating: dissolve, warm-dissolve, blur-dissolve, push-dissolve;
               dip-warm (dip to warm black) only at chapter changes.
    card       chapter title card on the first beat of a chapter (gentle animated title, no kinetic text).

Moves: push-in, pull-out, pan-left/right, tilt-up/down, drift-left/right, traverse-left/right/up/down (full side-to-side or
bottom-to-top journey across a wide or tall painting), hold. Never the same move twice in a row (inside a beat or across
the cut between two beats) — gen_en.py checks it, and `khordegir lint` WARNs.
All pictures and clips: img/LICENSES.md.
"""

H = "img/hd/wm-bruegel-hunters-full.jpg"     # Bruegel, Hunters in the Snow, whole painting (3200 px)
C = "img/hd/wm-bruegel-census-full.jpg"      # Bruegel, The Census at Bethlehem, whole painting (3200 px)
J = "img/hd/wm-trh-january-page.jpg"         # Très Riches Heures, January, whole page (2700 px high)
PEN = "img/hd/wm-penshurst-hall.jpg"
BAY = "img/hd/wm-bayleaf.jpg"
IVY = "img/hd/wm-ivy-frost.jpg"
FIRE = "img/clips/clip-hearth-fire.webm"     # Valley Forge NHP (NPS), public domain
CHURCH_CANDLES = "img/clips/clip-church-candles.webm"  # Pixelmaniac pictures, public domain
CANDLE = "img/clips/clip-candle.webm"        # Bautsch, CC0
SNOW = "img/clips/clip-snowfall.webm"        # Cody Logan, CC BY 3.0


def im(name):
    return f"img/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


# beat number (1-based) -> visuals
V = {
    # ------------------------------------------------------------------ welcome + I · The longest night
    1: dict(shots=[S(H, "traverse-right", (50, 62)), S(H, "push-in", (24, 72), zoom=1.7)], ambient=["snow"]),
    2: dict(shots=[S(im("wm-bruegel-town"), "pan-left", (50, 58)), S(C, "traverse-right", (50, 52))], ambient=["snow"], transition="dissolve"),
    3: dict(shots=[S(im("wm-bruegel-fire"), "push-in", (46, 42)), S(im("wm-frost-sunrise"), "pull-out", (60, 38))],
            ambient=[{"type": "snow", "amount": 0.6}], card=("I", "The longest night")),
    4: dict(shots=[S(BAY, "drift-right", (42, 42)), S(PEN, "push-in", (32, 80), zoom=1.35)], ambient=["dust"], transition="warm-dissolve"),
    5: dict(shots=[S(im("wm-trh-february"), "pull-out", (16, 72)), S(FIRE, "push-in", (52, 50), start=0.5)],
            ambient=[{"type": "hearth", "at": [52, 62], "amount": 0.8}, "dust"], transition="blur-dissolve"),
    6: dict(shots=[S(im("wm-wharram-church"), "tilt-up", (50, 50)), S(CHURCH_CANDLES, "drift-left", (50, 50))],
            ambient=["dust"], transition="push-dissolve"),
    7: dict(shots=[S(im("wm-trh-shepherds"), "push-in", (58, 52)), S(im("wm-luttrell-table"), "pan-right", (52, 62))],
            ambient=[{"type": "dust", "amount": 0.6}], transition="dissolve"),
    8: dict(shots=[S(im("wm-bruegel-mill"), "pan-left", (50, 55)), S(H, "push-in", (11, 54), zoom=1.8)],
            ambient=["snow"], transition="warm-dissolve"),
    # ------------------------------------------------------------------ II · Getting the house ready
    9: dict(shots=[S(im("wm-holly-snow"), "pull-out", (28, 58)), S(SNOW, "push-in", (50, 45))],
            ambient=[{"type": "snow", "amount": 0.5}], card=("II", "Getting the house ready")),
    10: dict(shots=[S(IVY, "drift-left", (50, 48)), S(C, "push-in", (62, 36), zoom=1.6)],
             ambient=["frost", {"type": "snow", "amount": 0.4}], transition="warm-dissolve"),
    11: dict(shots=[S(im("wm-bodley-dance"), "pan-left", (48, 52)), S(im("wm-holly-snow"), "drift-right", (70, 42))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="blur-dissolve"),
    12: dict(shots=[S(im("wm-bruegel-fire"), "pan-right", (50, 50)), S(FIRE, "push-in", (50, 52), start=6)],
             ambient=[{"type": "hearth", "at": [50, 62]}], transition="dissolve"),
    13: dict(shots=[S(PEN, "pull-out", (32, 80), zoom=1.4), S(H, "traverse-left", (50, 36))],
             ambient=["dust"], transition="push-dissolve"),
    14: dict(shots=[S(im("wm-luttrell-threshing"), "pan-right", (50, 55)), S(im("wm-bodley-feast"), "push-in", (38, 42))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="warm-dissolve"),
    15: dict(shots=[S(im("wm-grimani-february"), "tilt-down", (50, 50)), S(FIRE, "drift-right", (50, 50), start=2)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}], transition="blur-dissolve"),
    # ------------------------------------------------------------------ III · Christmas Day
    16: dict(shots=[S(CHURCH_CANDLES, "push-in", (50, 45), start=0.5), S(im("wm-trh-christmas-mass"), "tilt-up", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 40]}, {"type": "dust", "amount": 0.6}], card=("III", "Christmas Day")),
    17: dict(shots=[S(im("wm-trh-nativity"), "push-in", (46, 62)), S(CANDLE, "drift-left", (40, 50))],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.7}], transition="warm-dissolve"),
    18: dict(shots=[S(im("wm-trh-february"), "pan-left", (32, 62)), S(im("wm-luttrell-table"), "push-in", (56, 60)),
                    S(im("wm-grimani-february"), "pull-out", (45, 62))],
             ambient=[{"type": "hearth", "at": [22, 72], "amount": 0.5}], transition="dissolve"),
    19: dict(shots=[S(PEN, "pan-right", (50, 55)), S(im("wm-bodley-feast"), "pan-left", (50, 50))],
             ambient=["dust"], transition="push-dissolve"),
    20: dict(shots=[S(im("wm-luttrell-table"), "push-in", (48, 58)), S(C, "drift-right", (40, 74), zoom=1.7),
                    S(im("wm-trh-february"), "push-in", (15, 72))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="blur-dissolve"),
    21: dict(shots=[S(im("wm-bodley-feast"), "pull-out", (52, 45)), S(CANDLE, "push-in", (40, 46))],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="dissolve"),
    22: dict(shots=[S(PEN, "tilt-up", (50, 50)), S(C, "traverse-left", (50, 58))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ IV · Twelve days of rest
    23: dict(shots=[S(im("wm-bruegel-games"), "pan-right", (50, 50)), S(H, "push-in", (62, 55), zoom=1.7)],
             ambient=["snow"], card=("IV", "Twelve days of rest")),
    24: dict(shots=[S(im("wm-bruegel-mill"), "pull-out", (40, 50)), S(im("wm-frost-sunrise"), "drift-left", (50, 45))],
             ambient=["mist", {"type": "snow", "amount": 0.4}], transition="push-dissolve"),
    25: dict(shots=[S(im("wm-bodley-dance"), "pan-right", (50, 50)), S(im("wm-bodley-dance"), "push-in", (80, 40)),
                    S(im("wm-bruegel-games"), "pull-out", (45, 55))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="blur-dissolve"),
    26: dict(shots=[S(im("wm-bodley-mummers"), "push-in", (45, 45)), S(C, "traverse-right", (50, 46))],
             ambient=[{"type": "snow", "amount": 0.5}], transition="dissolve"),
    27: dict(shots=[S(J, "traverse-up", (50, 50)), S(im("wm-trh-january"), "push-in", (58, 40))],
             ambient=[{"type": "candle", "at": [55, 30], "amount": 0.5}, {"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    28: dict(shots=[S(C, "pull-out", (22, 70), zoom=1.7), S(H, "drift-right", (50, 52))],
             ambient=["snow"], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · Back to the plough
    29: dict(shots=[S(im("wm-trh-magi"), "push-in", (50, 45)), S(CANDLE, "drift-right", (40, 48), start=3)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], card=("V", "Back to the plough")),
    30: dict(shots=[S(im("wm-trh-march"), "pan-right", (50, 62)), S(im("wm-luttrell-threshing"), "push-in", (28, 42))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="blur-dissolve"),
    31: dict(shots=[S(CHURCH_CANDLES, "drift-left", (50, 50), start=6), S(im("wm-golfbook-plough"), "push-in", (50, 56))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="dissolve"),
    32: dict(shots=[S(im("wm-frost-sunrise"), "pull-out", (58, 40)), S(im("wm-trh-march"), "push-in", (30, 80))],
             ambient=["mist"], transition="warm-dissolve"),
    33: dict(shots=[S(CHURCH_CANDLES, "drift-right", (50, 50), start=2), S(im("wm-bruegel-town"), "push-in", (55, 50)),
                    S(H, "pull-out", (50, 55), zoom=1.4)],
             ambient=[{"type": "snow", "amount": 0.6}], transition="push-dissolve"),
}
