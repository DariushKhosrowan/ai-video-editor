# -*- coding: utf-8 -*-
"""Alexander (One Past, Two Memories, Ep 1) — THE PICTURE. One entry per beat (same order as beats.B): 2–3 shots per beat,
one slow eased move each, so the picture changes every ~8–14 s; ambient life; a chapter card (dip to warm black) on the
first beat of each chapter. Every picture is real (img/LICENSES.md); no circles or callouts (#22).
The fire clip (img/clips/clip-hearth-fire.webm, NPS, public domain) is atmosphere, not a depiction of Persepolis."""
from pathlib import Path

_HD = Path(__file__).resolve().parent.parent / "img" / "hd"
FIRE = "img/clips/clip-hearth-fire.webm"


def P(n):
    """the high-resolution file when there is one (traverses, push-ins), else the 1920x1080 grade"""
    return f"img/hd/{n}.jpg" if (_HD / f"{n}.jpg").is_file() else f"img/{n}.jpg"


def I(n):
    return f"img/{n}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


def A(kind, amount=0.45, at=None):
    d = {"type": kind, "amount": amount}
    if at:
        d["at"] = list(at)
    return [d]


V = {
    # I · The Great?
    1: dict(shots=[S(P("a-bust"), "push-in", (50, 32)), S(P("pp-terrace"), "traverse-right")], ambient=A("dust"), card=("I", "The Great?")),
    2: dict(shots=[S(P("pp-gate"), "pull-out", (50, 40)), S(P("pp-ruins-sepia"), "pan-left")], ambient=A("dust", 0.5), transition="dissolve"),
    3: dict(shots=[S(I("z-avesta"), "push-in"), S(P("a-mosaic"), "drift-right", (55, 40))], ambient=A("candle", 0.4, (50, 45)), transition="warm-dissolve"),
    # II · Fire on the terrace
    4: dict(shots=[S(P("a-mosaic"), "traverse-left"), S(P("a-darius-detail"), "push-in", (50, 30))], ambient=A("dust"), card=("II", "Fire on the terrace")),
    5: dict(shots=[S(P("pp-veduta"), "pan-right"), S(P("pp-apadana"), "drift-left"), S(P("pp-xerxes-palace"), "push-in", (45, 50))], ambient=A("mist", 0.4), transition="blur-dissolve"),
    6: dict(shots=[S(P("pp-hall"), "drift-right"), S(P("pp-apadana"), "push-in", (50, 40)), S(P("pp-columns"), "pan-left")], ambient=A("dust"), transition="push-dissolve"),
    7: dict(shots=[S(I("a-fire"), "tilt-down"), S(FIRE, "drift-left", start=2), S(P("pp-ruins-sepia"), "push-in", (50, 55))], ambient=A("embers", 0.5), transition="dissolve"),
    8: dict(shots=[S(I("a-fire"), "pull-out"), S(I("pp-flandin"), "pan-right")], ambient=A("embers", 0.45), transition="warm-dissolve"),
    9: dict(shots=[S(P("a-darius-detail"), "tilt-up", (50, 35)), S(I("pp-pasini"), "drift-right")], ambient=A("dust"), transition="blur-dissolve"),
    # III · The Greek memory
    10: dict(shots=[S(P("g-codex"), "push-in", (50, 45)), S(P("g-romance"), "pan-left")], ambient=A("candle", 0.4, (50, 45)), card=("III", "The Greek memory")),
    11: dict(shots=[S(P("g-herodotus"), "tilt-down", (50, 35)), S(I("g-xenophon"), "push-in")], ambient=A("dust"), transition="dissolve"),
    12: dict(shots=[S(P("g-isocrates"), "pull-out", (50, 35)), S(P("pp-apadana"), "pan-right"), S(P("a-mosaic"), "push-in", (62, 40))], ambient=A("dust"), transition="warm-dissolve"),
    13: dict(shots=[S(P("g-codex"), "drift-right", (50, 50)), S(P("g-romance"), "tilt-up")], ambient=A("candle", 0.4, (50, 45)), transition="blur-dissolve"),
    14: dict(shots=[S(P("g-thessaloniki"), "traverse-right"), S(P("a-bust"), "tilt-up", (50, 35)), S(P("g-romance"), "drift-left")], ambient=A("mist", 0.35), transition="push-dissolve"),
    # IV · The accursed
    15: dict(shots=[S(P("z-fire"), "push-in", (50, 55)), S(I("z-avesta"), "pan-right")], ambient=A("candle", 0.45, (50, 50)), card=("IV", "The accursed")),
    16: dict(shots=[S(P("pp-ruins-sepia"), "drift-left"), S(P("z-fire"), "tilt-up"), S(P("pp-veduta"), "push-in", (50, 55))], ambient=A("embers", 0.4), transition="dissolve"),
    17: dict(shots=[S(P("z-fire"), "pull-out"), S(I("a-fire"), "push-in", (50, 40))], ambient=A("embers", 0.45), transition="warm-dissolve"),
    18: dict(shots=[S(I("z-avesta"), "drift-right"), S(P("pp-hall"), "pan-left")], ambient=A("dust"), transition="blur-dissolve"),
    19: dict(shots=[S(P("pp-tachara"), "push-in", (50, 50)), S(P("pp-xerxes-palace"), "tilt-down")], ambient=A("dust"), transition="push-dissolve"),
    # V · Iskandar
    20: dict(shots=[S(P("g-romance"), "push-in", (50, 45)), S(P("n-hermit"), "pan-left")], ambient=A("candle", 0.4, (50, 45)), card=("V", "Iskandar, son of Darab")),
    21: dict(shots=[S(P("f-tomb"), "tilt-up"), S(P("s-brahmins"), "push-in", (50, 70))], ambient=A("dust"), transition="dissolve"),
    22: dict(shots=[S(I("s-dara"), "tilt-down", (50, 40)), S(P("s-funeral"), "drift-left", (50, 75))], ambient=A("candle", 0.4, (50, 45)), transition="warm-dissolve"),
    23: dict(shots=[S(P("n-enthroned"), "traverse-down"), S(I("n-philosophers"), "push-in"), S(I("s-wall"), "pan-right")], ambient=A("candle", 0.4, (50, 45)), transition="blur-dissolve"),
    24: dict(shots=[S(P("n-hermit"), "drift-left", (50, 60)), S(P("s-brahmins"), "tilt-down")], ambient=A("dust"), transition="push-dissolve"),
    25: dict(shots=[S(I("pp-flandin"), "push-in"), S(P("pp-veduta"), "pan-left")], ambient=A("mist", 0.4), transition="dissolve"),
    26: dict(shots=[S(P("pp-terrace"), "traverse-right"), S(P("pp-gate"), "push-in", (50, 40))], ambient=A("dust"), transition="warm-dissolve"),
    # VI · What the clay says
    27: dict(shots=[S(I("b-diary"), "tilt-up"), S(I("pp-pasini"), "drift-right")], ambient=A("candle", 0.4, (50, 45)), card=("VI", "What the clay says")),
    28: dict(shots=[S(I("b-diary"), "pull-out"), S(P("a-darius-detail"), "pan-left", (50, 35))], ambient=A("dust"), transition="blur-dissolve"),
    29: dict(shots=[S(I("b-diary"), "drift-right"), S(P("a-mosaic"), "push-in", (60, 40))], ambient=A("candle", 0.4, (50, 45)), transition="push-dissolve"),
    30: dict(shots=[S(P("a-bust"), "pull-out", (50, 35)), S(P("pp-apadana"), "pan-right")], ambient=A("dust"), transition="dissolve"),
    31: dict(shots=[S(P("c-tomb"), "push-in", (52, 50)), S(P("pp-ruins-sepia"), "pan-left")], ambient=A("mist", 0.4), transition="warm-dissolve"),
    # VII · One man, many memories
    32: dict(shots=[S(P("pp-hall"), "traverse-right"), S(P("a-bust"), "push-in", (50, 32))], ambient=A("dust"), card=("VII", "One man, many memories")),
    33: dict(shots=[S(P("g-codex"), "tilt-up"), S(P("n-enthroned"), "push-in", (50, 30))], ambient=A("candle", 0.4, (50, 45)), transition="blur-dissolve"),
    34: dict(shots=[S(P("pp-xerxes-palace"), "pan-left"), S(P("pp-terrace"), "pull-out")], ambient=A("mist", 0.4), transition="push-dissolve"),
    35: dict(shots=[S(I("pp-pasini"), "push-in"), S(P("c-tomb"), "drift-right")], ambient=A("dust"), transition="dissolve"),
}
