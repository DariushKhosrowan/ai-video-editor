# -*- coding: utf-8 -*-
"""How Medieval Peasants Got Through the Long Winter Nights — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

One entry per beat (same order as beats.B; the narration lives in beats.py and is never touched here):
    shots      2–3 pictures per beat, each with ONE slow eased camera move over its time on screen, cross-dissolving so
               the picture changes about every 8–14 s. A shot is (picture, move, focus[x%, y%], extra) where picture is
               an img/ file, an img/hd/ high-resolution version (push-ins onto details, full traverses), or an
               img/clips/ muted PD/CC video clip. focus = the detail the move pushes toward / the line a pan follows.
    ambient    the scene's quiet life: snow, dust, embers, mist, frost, hearth (glow + embers), candle (glow).
    transition from the gentle set, rotating: dissolve, warm-dissolve, blur-dissolve, push-dissolve;
               dip-warm (dip to warm black) only at chapter changes.
    card       chapter title card on the first beat of a chapter (gentle animated title, no kinetic text).

Moves: push-in, pull-out, pan-left/right, tilt-up/down, drift-left/right, traverse-left/right/up/down, hold.
Never the same move twice in a row (inside a beat or across the cut) — gen_en.py checks it, and `khordegir lint` WARNs.
All pictures and clips: img/LICENSES.md (shared pictures come from medieval-christmas-en, new ones from process/images.py).
"""

H = "img/hd/wm-bruegel-hunters-full.jpg"     # Bruegel, Hunters in the Snow, whole painting (3200 px)
J = "img/hd/wm-trh-january-page.jpg"         # Très Riches Heures, January, whole page (2700 px high)
BAY = "img/hd/wm-bayleaf.jpg"                # Bayleaf farmstead (2880 px)
IVY = "img/hd/wm-ivy-frost.jpg"              # ivy with rime (2880 px)
HT = "img/hd/ht-snow.jpg"                    # Hound Tor in snow (2880 px)
MOR = "img/hd/morris.jpg"                    # merrills board cut in stone (2880 px)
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
    # ------------------------------------------------------------------ welcome + I · The early dark
    1: dict(shots=[S(H, "traverse-right", (50, 60)), S(SNOW, "push-in", (50, 45)), S(im("wm-trh-february"), "pull-out", (20, 70))],
            ambient=["snow"]),
    2: dict(shots=[S(HT, "pan-left", (50, 55)), S(im("wm-bruegel-town"), "push-in", (55, 50)), S(H, "drift-right", (75, 40), zoom=1.5)],
            ambient=[{"type": "snow", "amount": 0.7}], transition="dissolve"),
    3: dict(shots=[S(im("wm-bruegel-mill"), "pull-out", (45, 50)), S(H, "push-in", (12, 52), zoom=1.8)],
            ambient=["snow"], transition="warm-dissolve"),
    4: dict(shots=[S(im("wm-frost-sunrise"), "drift-left", (58, 40)), S(IVY, "push-in", (50, 46), zoom=1.3)],
            ambient=[{"type": "frost"}, {"type": "mist", "amount": 0.5}], transition="blur-dissolve"),
    5: dict(shots=[S(BAY, "pull-out", (42, 42), zoom=1.3), S(im("wm-trh-february"), "pan-right", (30, 60)), S(FIRE, "push-in", (50, 52), start=1)],
            ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.6}, "dust"], transition="push-dissolve"),
    6: dict(shots=[S(im("ht-platform"), "tilt-up", (50, 55)), S(HT, "drift-left", (40, 55), zoom=1.3), S(im("wm-luttrell-table"), "push-in", (55, 60))],
            ambient=[{"type": "mist", "amount": 0.6}], transition="dissolve"),
    7: dict(shots=[S(im("ht-drain"), "pull-out", (50, 60)), S(HT, "traverse-right", (50, 60)), S(im("ht-platform"), "push-in", (50, 40))],
            ambient=[{"type": "snow", "amount": 0.4}, {"type": "mist", "amount": 0.4}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ II · Fire and light
    8: dict(shots=[S(FIRE, "drift-right", (50, 50), start=0.5), S(im("wm-bruegel-fire"), "pan-left", (46, 42))],
            ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.8}], card=("II", "Fire and light")),
    9: dict(shots=[S(im("wm-bruegel-mill"), "push-in", (40, 50)), S(H, "drift-left", (30, 30), zoom=1.6), S(IVY, "pull-out", (50, 50), zoom=1.3)],
            ambient=[{"type": "snow", "amount": 0.6}], transition="blur-dissolve"),
    10: dict(shots=[S(IVY, "push-in", (60, 40), zoom=1.35), S(H, "traverse-left", (50, 38)), S(im("wm-grimani-february"), "tilt-down", (50, 50))],
             ambient=["frost", {"type": "snow", "amount": 0.4}], transition="push-dissolve"),
    11: dict(shots=[S(CHURCH_CANDLES, "drift-right", (50, 50), start=2), S(J, "traverse-up", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.6}, {"type": "dust", "amount": 0.5}], transition="dissolve"),
    12: dict(shots=[S(im("rush-holder"), "push-in", (50, 38)), S(CANDLE, "drift-left", (40, 48))],
             ambient=[{"type": "candle", "at": [50, 30], "amount": 0.7}], transition="warm-dissolve"),
    13: dict(shots=[S(im("wm-trh-february"), "pan-right", (25, 62)), S(CANDLE, "push-in", (40, 46), start=3)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}, {"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    14: dict(shots=[S(im("wm-bruegel-town"), "pull-out", (52, 48)), S(im("wm-bruegel-fire"), "push-in", (46, 40)), S(FIRE, "drift-right", (50, 55), start=8)],
             ambient=[{"type": "embers", "amount": 0.6}, {"type": "hearth", "at": [50, 64], "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ III · Work by the hearth
    15: dict(shots=[S(FIRE, "pull-out", (50, 50), start=4), S(im("tac-wool"), "push-in", (50, 46))],
             ambient=[{"type": "hearth", "at": [50, 66], "amount": 0.6}], card=("III", "Work by the hearth")),
    16: dict(shots=[S(im("wm-trh-february"), "pan-left", (35, 60)), S(im("wm-trh-february-full"), "push-in", (24, 66))],
             ambient=[{"type": "hearth", "at": [24, 70], "amount": 0.5}, "dust"], transition="dissolve"),
    17: dict(shots=[S(BAY, "drift-right", (40, 50), zoom=1.3), S(im("wm-bruegel-games"), "pull-out", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="warm-dissolve"),
    18: dict(shots=[S(im("tac-wool"), "tilt-up", (50, 55)), S(CANDLE, "push-in", (40, 46), start=1), S(im("wm-luttrell-table"), "pan-right", (50, 60))],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.5}, {"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    19: dict(shots=[S(im("wm-luttrell-table"), "push-in", (60, 58)), S(FIRE, "drift-left", (50, 50), start=5)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.5}], transition="push-dissolve"),
    20: dict(shots=[S(im("wm-luttrell-threshing"), "pan-right", (50, 55)), S(im("tac-thresh"), "push-in", (50, 45))],
             ambient=[{"type": "dust", "amount": 0.8}], transition="dissolve"),
    21: dict(shots=[S(im("wm-grimani-february"), "tilt-down", (50, 50)), S(FIRE, "push-in", (50, 55), start=7)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.7}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ IV · Stories and games
    22: dict(shots=[S(im("wm-bruegel-games"), "pan-left", (50, 50)), S(FIRE, "push-in", (52, 50), start=3)],
             ambient=[{"type": "hearth", "at": [52, 62], "amount": 0.6}], card=("IV", "Stories and games")),
    23: dict(shots=[S(im("piers"), "tilt-down", (50, 40)), S(H, "drift-right", (62, 55), zoom=1.7)],
             ambient=[{"type": "candle", "at": [50, 35], "amount": 0.5}, {"type": "dust", "amount": 0.4}], transition="blur-dissolve"),
    24: dict(shots=[S(H, "traverse-left", (50, 45)), S(CANDLE, "push-in", (40, 46), start=6)],
             ambient=[{"type": "snow", "amount": 0.5}], transition="push-dissolve"),
    25: dict(shots=[S(im("exeter"), "pull-out", (50, 50)), S(im("icicles-thatch"), "push-in", (55, 60)), S(IVY, "drift-left", (50, 50), zoom=1.25)],
             ambient=["frost", {"type": "dust", "amount": 0.4}], transition="dissolve"),
    26: dict(shots=[S(MOR, "push-in", (50, 50), zoom=1.3), S(im("wm-bruegel-games"), "pan-right", (45, 55)), S(MOR, "pull-out", (60, 45), zoom=1.3)],
             ambient=[{"type": "dust", "amount": 0.6}], transition="warm-dissolve"),
    27: dict(shots=[S(MOR, "drift-left", (45, 55), zoom=1.3), S(FIRE, "push-in", (50, 50), start=9)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.6}], transition="blur-dissolve"),
    28: dict(shots=[S(im("wm-trh-february-full"), "pull-out", (24, 66)), S(J, "traverse-up", (50, 50))],
             ambient=[{"type": "hearth", "at": [22, 72], "amount": 0.5}, {"type": "dust", "amount": 0.4}], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · Toward the light
    29: dict(shots=[S(im("icicles-thatch"), "pan-left", (50, 45)), S(SNOW, "push-in", (50, 45))],
             ambient=["frost", {"type": "snow", "amount": 0.5}], card=("V", "Toward the light")),
    30: dict(shots=[S(im("wm-frost-sunrise"), "pull-out", (58, 40)), S(im("wm-luttrell-threshing"), "drift-right", (40, 50))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="dissolve"),
    31: dict(shots=[S(CHURCH_CANDLES, "push-in", (50, 45), start=1), S(im("wm-trh-march"), "pan-right", (50, 62))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}, {"type": "mist", "amount": 0.4}], transition="warm-dissolve"),
    32: dict(shots=[S(im("wm-golfbook-plough"), "pull-out", (50, 56)), S(im("wm-bruegel-town"), "push-in", (55, 50)),
                    S(H, "drift-left", (50, 55), zoom=1.4)],
             ambient=[{"type": "snow", "amount": 0.5}, {"type": "hearth", "at": [50, 70], "amount": 0.3}], transition="blur-dissolve"),
}
