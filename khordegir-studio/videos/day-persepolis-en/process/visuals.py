# -*- coding: utf-8 -*-
"""Persepolis (Ep 3) — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/day-deir-el-medina-en/process/visuals.py: one entry per beat (same order as beats.B), 2–3 shots per beat with ONE slow
eased move each so the picture changes about every 8–14 s; ambient life per scene; gentle rotating transitions; a chapter
card (with a dip to warm black) on the first beat of each chapter. All pictures and clips: img/LICENSES.md.
High-resolution versions (img/hd/, process/images.py) carry the traverses and push-ins onto details.
Stand-ins: the tablets on screen are real Persepolis / Achaemenid Elamite tablets, never the specific tablets quoted
(PF 1224, 849, 2067, 1318, 1795 have no free photos); no circles or callouts on them (#22).
"""

def H(n):
    return f"img/hd/{n}.jpg"


def im(n):
    return f"img/{n}.jpg"


CANDLE = "img/clips/clip-candle.webm"     # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"  # Valley Forge NHP (NPS), public domain


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


def A(kind, amount=0.5, at=None):
    d = {"type": kind, "amount": amount}
    if at:
        d["at"] = list(at)
    return [d]


V = {
    # ------------------------------------------------------------------ I · Twenty-three mothers
    1: dict(shots=[S(im("pp-tablet-oi"), "push-in", (50, 50)), S(H("pp-tablet-box"), "drift-right"), S(im("pp-tablet-2"), "pull-out")],
            ambient=A("candle", 0.5, (50, 42)), card=("I", "Twenty-three mothers")),
    2: dict(shots=[S(im("pp-tablet-2"), "pan-left"), S(H("pp-tablet-marq"), "push-in", (50, 45)), S(H("pp-bearers"), "traverse-right")],
            ambient=A("candle", 0.4, (50, 40)), transition="dissolve"),
    3: dict(shots=[S(H("pp-terrace"), "traverse-left"), S(H("pp-plain"), "push-in", (50, 50)), S(im("pp-pasini"), "drift-right")],
            ambient=A("mist", 0.4), transition="warm-dissolve"),
    4: dict(shots=[S(H("pp-schwarzenbach"), "push-in", (45, 55)), S(H("pp-ruins-sepia"), "pan-right")],
            ambient=A("dust", 0.5), transition="blur-dissolve"),
    5: dict(shots=[S(H("pp-tablet-box"), "pull-out"), S(H("pp-tablet-marq"), "pan-left"), S(im("pp-tablet-oi"), "push-in")],
            ambient=A("candle", 0.4, (50, 42)), transition="push-dissolve"),
    6: dict(shots=[S(im("pp-tablet-seal"), "tilt-down"), S(H("pp-tablet-box"), "drift-left")],
            ambient=A("candle", 0.4, (50, 40)), transition="dissolve"),
    # ------------------------------------------------------------------ II · The terrace at first light
    7: dict(shots=[S(H("pp-veduta-met"), "pan-right"), S(H("pp-chipiez"), "push-in", (50, 55))],
            ambient=A("mist", 0.45), card=("II", "The terrace at first light")),
    8: dict(shots=[S(H("pp-bearers"), "pan-left"), S(H("pp-rows"), "traverse-right"), S(H("pp-apadana-1880s"), "push-in", (50, 40))],
            ambient=A("dust", 0.5), transition="warm-dissolve"),
    9: dict(shots=[S(im("pp-tablet-seal"), "pull-out"), S(H("pp-tablet-marq"), "drift-right"), S(H("pp-procession-met"), "pan-left")],
            ambient=A("candle", 0.4, (50, 42)), transition="blur-dissolve"),
    10: dict(shots=[S(H("pp-hadish"), "push-in", (50, 55)), S(FIRE, "drift-left", (50, 50), start=2)],
             ambient=A("hearth", 0.5, (50, 64)), transition="push-dissolve"),
    11: dict(shots=[S(H("pp-procession-met"), "pan-left"), S(H("pp-delegates"), "push-in", (50, 40)), S(H("pp-rows"), "pan-right")],
             ambient=A("dust", 0.5), transition="dissolve"),
    12: dict(shots=[S(H("pp-guards"), "drift-left"), S(H("pp-guards-two"), "tilt-down")],
             ambient=A("dust", 0.5), transition="warm-dissolve"),
    # ------------------------------------------------------------------ III · The man with the seal
    13: dict(shots=[S(H("pp-face"), "push-in", (50, 40)), S(H("pp-tachara"), "pan-right")],
             ambient=A("dust", 0.5), card=("III", "The man with the seal")),
    14: dict(shots=[S(H("pp-tachara"), "pull-out"), S(H("pp-xerxes-palace"), "drift-left"), S(H("pp-hadish"), "pan-right")],
             ambient=A("dust", 0.5), transition="blur-dissolve"),
    15: dict(shots=[S(im("pp-tablet-seal"), "push-in", (50, 50)), S(CANDLE, "drift-right", (40, 48), start=2), S(im("pp-tablet-oi"), "pan-left")],
             ambient=A("candle", 0.6, (40, 42)), transition="push-dissolve"),
    16: dict(shots=[S(H("pp-griffin"), "tilt-up"), S(H("pp-lionbull"), "push-in", (50, 45))],
             ambient=A("dust", 0.5), transition="dissolve"),
    17: dict(shots=[S(H("pp-tablet-marq"), "pull-out"), S(im("pp-tablet-2"), "drift-left"), S(H("pp-tablet-box"), "push-in", (50, 50))],
             ambient=A("candle", 0.4, (50, 42)), transition="warm-dissolve"),
    18: dict(shots=[S(H("pp-xerxes-palace"), "pan-left"), S(H("pp-columns"), "pull-out")],
             ambient=A("dust", 0.4), transition="blur-dissolve"),
    # ------------------------------------------------------------------ IV · On the king's road
    19: dict(shots=[S(H("pp-plain"), "traverse-right"), S(im("pp-flandin-4"), "push-in")],
             ambient=A("mist", 0.4), card=("IV", "On the king's road")),
    20: dict(shots=[S(H("pp-horse"), "tilt-down"), S(H("pp-delegates"), "pan-left"), S(H("pp-horse"), "push-in", (50, 60))],
             ambient=A("dust", 0.5), transition="push-dissolve"),
    21: dict(shots=[S(H("pp-rows"), "traverse-left"), S(H("pp-apadana-view14"), "push-in", (50, 45))],
             ambient=A("dust", 0.5), transition="dissolve"),
    22: dict(shots=[S(H("pp-gate-met"), "pull-out"), S(H("pp-gate"), "pan-right")],
             ambient=A("dust", 0.4), transition="warm-dissolve"),
    23: dict(shots=[S(H("pp-gate"), "push-in", (50, 40)), S(H("pp-veduta-met"), "drift-left")],
             ambient=A("mist", 0.4), transition="blur-dissolve"),
    # ------------------------------------------------------------------ V · The women of the tablets
    24: dict(shots=[S(H("pp-columns"), "pan-right"), S(H("pp-procession-met"), "push-in", (50, 45)), S(im("pp-tablet-seal"), "drift-left")],
             ambient=A("dust", 0.5), card=("V", "The women of the tablets")),
    25: dict(shots=[S(im("pp-daric"), "push-in"), S(H("pp-tachara"), "traverse-left"), S(H("pp-hall"), "pan-right")],
             ambient=A("dust", 0.4), transition="dissolve"),
    26: dict(shots=[S(im("pp-tablet-oi"), "pull-out"), S(H("pp-tablet-box"), "pan-left"), S(im("pp-tablet-2"), "push-in")],
             ambient=A("candle", 0.5, (50, 42)), transition="warm-dissolve"),
    27: dict(shots=[S(H("pp-tree"), "tilt-up"), S(H("pp-bearers"), "drift-right")],
             ambient=A("dust", 0.4), transition="blur-dissolve"),
    28: dict(shots=[S(H("pp-apadana-view14"), "pan-left"), S(H("pp-apadana-1880s"), "push-in", (50, 50))],
             ambient=A("dust", 0.4), transition="push-dissolve"),
    29: dict(shots=[S(H("pp-ruins-sepia"), "pull-out"), S(H("pp-schwarzenbach"), "pan-right")],
             ambient=A("dust", 0.5), transition="dissolve"),
    30: dict(shots=[S(H("pp-hall"), "traverse-left"), S(H("pp-terrace"), "push-in", (50, 50)), S(im("pp-pasini"), "drift-right")],
             ambient=A("mist", 0.4), transition="warm-dissolve"),
    31: dict(shots=[S(im("pp-flandin-5"), "pan-left"), S(H("pp-columns"), "push-in", (50, 40)), S(CANDLE, "drift-right", (40, 48), start=2)],
             ambient=A("candle", 0.5, (40, 42)), transition="blur-dissolve"),
    32: dict(shots=[S(H("pp-chipiez"), "pan-right"), S(CANDLE, "pull-out", (40, 46), start=4)],
             ambient=A("candle", 0.6, (40, 42)), transition="push-dissolve"),
}
