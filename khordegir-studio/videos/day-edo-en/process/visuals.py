# -*- coding: utf-8 -*-
"""Edo (Ep 5) — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/day-viking-longhouse-en/process/visuals.py: one entry per beat, 2–3 shots per beat with ONE slow eased move each,
ambient life per scene, gentle rotating transitions, a chapter card on the first beat of each chapter. Pictures: img/LICENSES.md.
Kaempfer's own plates (the audience hall, the procession, his maps) are real 1727 engravings after his drawings; Hiroshige's
One Hundred Famous Views of Edo (1856–58) show the same city about 165 years later (said so on air, b31).
Most Hiroshige files on Commons are 1200 px tall, so they are shown whole ('pillar') with gentle moves; P() uses img/hd/ when it exists.
"""
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
CANDLE = "img/clips/clip-candle.webm"     # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"  # Valley Forge NHP (NPS), public domain


def P(n):
    return f"img/hd/{n}.jpg" if (VDIR / "img" / "hd" / f"{n}.jpg").is_file() else f"img/{n}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    src = pic if pic.endswith(".webm") else P(pic)
    d = {("video" if src.endswith(".webm") else "photo"): src, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


def A(kind, amount=0.5, at=None):
    d = {"type": kind, "amount": amount}
    if at:
        d["at"] = list(at)
    return [d]


DUST, MIST, SNOW = A("dust", 0.45), A("mist", 0.4), A("snow", 0.4)
CAND = A("candle", 0.5, (45, 42))
HEARTH = A("hearth", 0.5, (50, 64))

V = {
    # ------------------------------------------------------------------ I · The doctor who danced
    1: dict(shots=[S("ed-audience-plate", "push-in", (50, 55)), S("ed-audience-book", "drift-right"), S("ed-audience-plate", "tilt-up")],
            ambient=CAND, card=("I", "The doctor who danced")),
    2: dict(shots=[S("ed-frontispiece", "tilt-down"), S("ed-kaempfer-hand", "drift-left"), S("ed-map-1844", "push-in", (50, 45))],
            ambient=CAND, transition="dissolve"),
    3: dict(shots=[S("ed-h-kanda-sunrise", "tilt-up"), S("ed-h-nihonbashi-edobashi", "drift-right")], ambient=MIST, transition="warm-dissolve"),
    4: dict(shots=[S("ed-dejima-bay", "traverse-right"), S("ed-kaempfer-imamura", "push-in")], ambient=MIST, transition="blur-dissolve"),
    5: dict(shots=[S("ed-dejima-bay", "pull-out"), S("ed-kaempfer-imamura", "drift-left"), S("ed-procession", "push-in", (40, 50))],
            ambient=DUST, transition="push-dissolve"),
    # ------------------------------------------------------------------ II · The road to the Bridge of Japan
    6: dict(shots=[S("ed-procession", "traverse-left"), S("ed-kaempfer-road-map", "tilt-down")], ambient=DUST, card=("II", "The road to the Bridge of Japan")),
    7: dict(shots=[S("ed-kaempfer-imamura", "push-in"), S("ed-kaempfer-road-map", "pan-right")], ambient=DUST, transition="dissolve"),
    8: dict(shots=[S("ed-h-nihonbashi-snow", "tilt-down"), S("ed-nihonbashi-dawn", "drift-right"), S("ed-h-nihonbashi-edobashi", "push-in")],
            ambient=SNOW, transition="warm-dissolve"),
    9: dict(shots=[S("ed-h-nihonbashi-street", "tilt-up"), S("ed-famous-places", "pan-left")], ambient=DUST, transition="blur-dissolve"),
    10: dict(shots=[S("ed-h-cotton", "drift-right"), S("ed-h-silk", "tilt-down")], ambient=DUST, transition="push-dissolve"),
    11: dict(shots=[S("ed-map-1844", "push-in", (55, 50)), S("ed-famous-places", "traverse-right")], ambient=MIST, transition="dissolve"),
    # ------------------------------------------------------------------ III · A city of wood and paper
    12: dict(shots=[S("ed-fukagawa", "pan-left"), S("ed-famous-places", "push-in", (50, 55)), S("ed-fukagawa", "pull-out")],
             ambient=DUST, card=("III", "A city of wood and paper")),
    13: dict(shots=[S("ed-h-silk", "tilt-up"), S("ed-fukagawa", "drift-right")], ambient=DUST, transition="warm-dissolve"),
    14: dict(shots=[S("ed-fire-gear", "push-in"), S("ed-h-bikuni-snow", "tilt-down")], ambient=SNOW, transition="blur-dissolve"),
    15: dict(shots=[S("ed-fire-helmet", "tilt-up"), S("ed-fire-gear", "drift-left")], ambient=DUST, transition="push-dissolve"),
    16: dict(shots=[S("ed-meireki", "traverse-left"), S("ed-map-1844", "pull-out")], ambient=MIST, transition="dissolve"),
    17: dict(shots=[S("ed-fire-helmet", "push-in", (50, 35)), S("ed-h-nihonbashi-street", "drift-right")], ambient=DUST, transition="warm-dissolve"),
    18: dict(shots=[S("ed-sento", "pan-left"), S("ed-sento-bandai", "push-in")], ambient=A("mist", 0.5), transition="blur-dissolve"),
    # ------------------------------------------------------------------ IV · Hours that stretch and shrink
    19: dict(shots=[S("ed-wadokei", "tilt-down"), S("ed-h-moon", "drift-right")], ambient=CAND, card=("IV", "Hours that stretch and shrink")),
    20: dict(shots=[S("ed-wadokei", "push-in", (50, 40)), S(CANDLE, "drift-left", (40, 48), start=2)], ambient=CAND, transition="dissolve"),
    21: dict(shots=[S("ed-h-bikuni-snow", "tilt-up"), S("ed-h-shower", "drift-right")], ambient=SNOW, transition="warm-dissolve"),
    22: dict(shots=[S("ed-h-moon", "pan-left"), S("ed-audience-book", "push-in", (50, 40))], ambient=CAND, transition="blur-dissolve"),
    23: dict(shots=[S("ed-dog-shelters", "drift-right"), S("ed-map-1844", "push-in", (30, 40))], ambient=DUST, transition="push-dissolve"),
    24: dict(shots=[S("ed-h-lumber", "tilt-down"), S("ed-audience-plate", "pull-out")], ambient=DUST, transition="dissolve"),
    # ------------------------------------------------------------------ V · Behind the lattice
    25: dict(shots=[S("ed-audience-book", "push-in", (50, 50)), S("ed-audience-plate", "pan-left")], ambient=CAND, card=("V", "Behind the lattice")),
    26: dict(shots=[S("ed-audience-plate", "tilt-down"), S(CANDLE, "drift-right", (40, 48), start=2)], ambient=CAND, transition="warm-dissolve"),
    27: dict(shots=[S("ed-audience-book", "pull-out"), S("ed-audience-plate", "push-in", (50, 70))], ambient=CAND, transition="blur-dissolve"),
    28: dict(shots=[S("ed-dejima-bay", "traverse-left"), S("ed-kaempfer-imamura", "drift-right"), S("ed-dejima-bay", "push-in", (35, 50))],
             ambient=MIST, transition="push-dissolve"),
    29: dict(shots=[S("ed-kaempfer-hand", "pan-left"), S("ed-frontispiece", "tilt-up")], ambient=CAND, transition="dissolve"),
    30: dict(shots=[S("ed-frontispiece", "push-in", (50, 40)), S("ed-kaempfer-road-map", "pan-right"), S("ed-kaempfer-hand", "drift-left")],
             ambient=CAND, transition="warm-dissolve"),
    31: dict(shots=[S("ed-h-fireworks", "tilt-down"), S("ed-h-nihonbashi-snow", "drift-right")], ambient=MIST, transition="blur-dissolve"),
    32: dict(shots=[S("ed-nihonbashi-dawn", "push-in"), S("ed-h-tanabata", "tilt-up"), S(CANDLE, "drift-left", (40, 46), start=3)],
             ambient=CAND, transition="push-dissolve"),
    33: dict(shots=[S("ed-h-tanabata", "pull-out"), S(CANDLE, "drift-right", (40, 46), start=4)], ambient=CAND, transition="dissolve"),
}
