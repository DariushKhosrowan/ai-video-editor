# -*- coding: utf-8 -*-
"""A Quiet Day Inside a Medieval Monastery — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema").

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
All pictures and clips: img/LICENSES.md (generate.yaml pictures, img/hd/ from process/images.py, clips shared with episode 1).
"""

GIR = "img/hd/rv-girtin.jpg"        # Girtin's watercolour of Rievaulx, whole picture (3200 px)
TUR = "img/hd/rv-turner.jpg"        # Turner, Liber Studiorum plate (2309 px)
GRE = "img/hd/rv-greater-1908.jpg"  # Rievaulx valley painting, 1908 (2608 px)
PEN = "img/hd/pm-rievaulx.jpg"      # Penny Magazine engraving, 1836
TER = "img/hd/rv-terrace.jpg"       # Rievaulx from the Terrace (2880 px)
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


V = {
    # ------------------------------------------------------------------ welcome + I · The valley
    1: dict(shots=[S(GIR, "traverse-right", (50, 55)), S(CHURCH_CANDLES, "push-in", (50, 45), start=1), S(im("hx-night-stair"), "tilt-up", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.6}, {"type": "candle", "at": [50, 40], "amount": 0.4}]),
    2: dict(shots=[S(im("rv-ruins-sky"), "pan-left", (50, 50)), S(CANDLE, "push-in", (40, 46), start=2)],
            ambient=[{"type": "candle", "at": [40, 42], "amount": 0.5}, {"type": "mist", "amount": 0.4}], transition="dissolve"),
    3: dict(shots=[S(TER, "drift-right", (50, 50), zoom=1.3), S(GRE, "push-in", (45, 55), zoom=1.3)],
            ambient=[{"type": "mist", "amount": 0.6}], transition="warm-dissolve"),
    4: dict(shots=[S(im("ms-citeaux-r"), "pull-out", (50, 45)), S(im("ms-moralia-170"), "tilt-down", (50, 50))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    5: dict(shots=[S(TUR, "pan-left", (50, 55)), S(im("rv-terrace"), "push-in", (52, 55)), S(GIR, "drift-left", (55, 60), zoom=1.5)],
            ambient=[{"type": "mist", "amount": 0.5}, {"type": "dust", "amount": 0.3}], transition="push-dissolve"),
    # ------------------------------------------------------------------ II · Before the dawn
    6: dict(shots=[S(im("fa-arch-sky"), "tilt-up", (50, 50)), S(CANDLE, "push-in", (40, 46), start=4), S(im("sv-room"), "pan-right", (50, 50))],
            ambient=[{"type": "candle", "at": [45, 40], "amount": 0.6}, {"type": "dust", "amount": 0.4}], card=("II", "Before the dawn")),
    7: dict(shots=[S(GRE, "drift-right", (50, 50), zoom=1.25), S(SNOW, "push-in", (50, 45))],
            ambient=[{"type": "snow", "amount": 0.4}, {"type": "mist", "amount": 0.4}], transition="dissolve"),
    8: dict(shots=[S(CHURCH_CANDLES, "drift-left", (50, 50), start=3), S(im("hx-night-stair"), "tilt-down", (50, 45)), S(im("hx-quire"), "push-in", (50, 55))],
            ambient=[{"type": "candle", "at": [50, 35], "amount": 0.6}], transition="warm-dissolve"),
    9: dict(shots=[S(im("hx-quire"), "pull-out", (50, 50)), S(CHURCH_CANDLES, "push-in", (50, 45), start=6)],
            ambient=[{"type": "candle", "at": [50, 35], "amount": 0.7}, {"type": "dust", "amount": 0.4}], transition="blur-dissolve"),
    10: dict(shots=[S(im("ms-eadwine-psalter"), "tilt-down", (50, 40)), S(im("rv-presbytery"), "drift-right", (50, 50)), S(CANDLE, "push-in", (40, 46), start=6)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}, {"type": "dust", "amount": 0.4}], transition="push-dissolve"),
    11: dict(shots=[S(im("rv-presbytery"), "pull-out", (50, 45)), S(PEN, "tilt-up", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="dissolve"),
    # ------------------------------------------------------------------ III · Morning in the cloister
    12: dict(shots=[S(im("rv-arches"), "pan-right", (50, 50)), S(im("rv-south"), "push-in", (50, 50)), S(GIR, "drift-left", (45, 50), zoom=1.6)],
             ambient=[{"type": "mist", "amount": 0.5}, {"type": "dust", "amount": 0.3}], card=("III", "Morning in the cloister")),
    13: dict(shots=[S(im("rv-chapter-1"), "push-in", (50, 55)), S(im("fa-chapter-arcade"), "pan-left", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    14: dict(shots=[S(im("fa-chapter-arcade"), "pull-out", (50, 50)), S(im("gl-cloister"), "drift-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    15: dict(shots=[S(im("rv-chapter-2"), "push-in", (50, 50)), S(im("rv-chapter-1"), "pan-left", (40, 55))],
             ambient=[{"type": "dust", "amount": 0.4}, {"type": "mist", "amount": 0.3}], transition="push-dissolve"),
    16: dict(shots=[S(im("gl-cloister"), "pull-out", (50, 50)), S(CANDLE, "drift-right", (40, 46), start=1)],
             ambient=[{"type": "dust", "amount": 0.6}], transition="dissolve"),
    17: dict(shots=[S(im("ms-moralia-page"), "push-in", (50, 45)), S(im("ms-moralia-170"), "tilt-up", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 30], "amount": 0.5}, {"type": "dust", "amount": 0.4}], transition="warm-dissolve"),
    18: dict(shots=[S(im("ms-citeaux-work"), "pan-right", (50, 50)), S(im("sv-room"), "push-in", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.6}], transition="blur-dissolve"),
    19: dict(shots=[S(im("ms-eadwine-scribe"), "pull-out", (50, 45)), S(CANDLE, "drift-left", (40, 46), start=5)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="push-dissolve"),
    20: dict(shots=[S(im("lt-threshing"), "pan-right", (50, 55)), S(im("rv-fields"), "push-in", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.7}], transition="dissolve"),
    21: dict(shots=[S(TER, "traverse-left", (50, 50)), S(im("rv-fields"), "drift-right", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.6}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ IV · Fire and bread
    22: dict(shots=[S(im("se-calefactory"), "push-in", (50, 50)), S(FIRE, "pull-out", (50, 52), start=1)],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.8}], card=("IV", "Fire and bread")),
    23: dict(shots=[S(FIRE, "push-in", (50, 50), start=6), S(im("fa-ruins"), "pan-left", (50, 50)), S(im("se-calefactory"), "drift-right", (45, 55))],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.6}, {"type": "embers", "amount": 0.4}], transition="blur-dissolve"),
    24: dict(shots=[S(im("rv-refectory"), "pull-out", (50, 50)), S(im("rv-south"), "tilt-up", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    25: dict(shots=[S(im("gl-lavatorium"), "pan-right", (50, 50)), S(im("rv-refectory"), "push-in", (50, 45))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    26: dict(shots=[S(im("lt-table"), "pan-left", (50, 55)), S(CANDLE, "push-in", (40, 46), start=7), S(im("lt-table"), "drift-right", (60, 60))],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.4}, {"type": "dust", "amount": 0.4}], transition="warm-dissolve"),
    27: dict(shots=[S(im("ch-pulpit"), "push-in", (50, 45)), S(im("rv-refectory"), "pan-left", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    28: dict(shots=[S(im("ms-tiberius"), "tilt-down", (50, 45)), S(CANDLE, "push-in", (40, 46), start=8), S(im("ms-eadwine-psalter"), "pull-out", (50, 50))],
             ambient=[{"type": "candle", "at": [45, 40], "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · The quiet hours
    29: dict(shots=[S(im("rv-warren"), "pan-right", (50, 50)), S(CHURCH_CANDLES, "push-in", (50, 45), start=2)],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}, {"type": "mist", "amount": 0.4}], card=("V", "The quiet hours")),
    30: dict(shots=[S(im("sv-room"), "pull-out", (50, 50)), S(CANDLE, "drift-left", (40, 46), start=3)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="dissolve"),
    31: dict(shots=[S(PEN, "push-in", (50, 50)), S(im("fa-arch-sky"), "tilt-up", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}, {"type": "candle", "at": [50, 30], "amount": 0.3}], transition="warm-dissolve"),
    32: dict(shots=[S(im("rv-winter"), "pan-left", (50, 50)), S(SNOW, "push-in", (50, 45))],
             ambient=[{"type": "frost"}, {"type": "snow", "amount": 0.4}], transition="blur-dissolve"),
    33: dict(shots=[S(GRE, "pull-out", (50, 50), zoom=1.3), S(im("rv-south"), "drift-right", (50, 50)), S(TER, "push-in", (52, 52), zoom=1.3)],
             ambient=[{"type": "mist", "amount": 0.6}], transition="push-dissolve"),
    34: dict(shots=[S(GIR, "traverse-left", (50, 55)), S(im("rv-girtin"), "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.5}, {"type": "frost", "amount": 0.4}], transition="dissolve"),
}
