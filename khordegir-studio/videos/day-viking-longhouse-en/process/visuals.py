# -*- coding: utf-8 -*-
"""Viking longhouse in winter (Ep 4) — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/day-persepolis-en/process/visuals.py: one entry per beat (same order as beats.B), 2–3 shots per beat with ONE slow eased
move each (the picture changes about every 8–14 s), ambient life per scene (snow and hearth glow dominate this winter episode),
gentle rotating transitions, a chapter card (dip to warm black) on the first beat of each chapter. Pictures: img/LICENSES.md.
Moves are listed per shot below; the rotation never repeats a move inside a beat or across a cut (checked by gen_en.py).
Honest labels: Borg / Stöng / Hedeby / Senja are modern reconstructions; the Collingwood drawing is a 1908 illustration;
the Cotton Tiberius B i leaf (vk-orosius-2) is a real page of Ohthere's account (11th-century copy).
"""
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
CANDLE = "img/clips/clip-candle.webm"     # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"  # Valley Forge NHP (NPS), public domain


def P(n):
    """img/hd/<n>.jpg when a high-resolution version exists, else img/<n>.jpg"""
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


SNOW, DUST, MIST = A("snow", 0.45), A("dust", 0.45), A("mist", 0.4)
HEARTH = A("hearth", 0.55, (50, 64))
CAND = A("candle", 0.5, (45, 42))

V = {
    # ------------------------------------------------------------------ I · A man from the far north
    1: dict(shots=[S("vk-orosius-2", "push-in", (50, 40)), S("vk-alfred-penny", "drift-right"), S("vk-reindeer", "pull-out")],
            ambient=CAND, card=("I", "A man from the far north")),
    2: dict(shots=[S("vk-orosius", "tilt-down"), S("vk-thorpe", "drift-left"), S("vk-orosius-2", "push-in", (50, 60))],
            ambient=CAND, transition="dissolve"),
    3: dict(shots=[S("vk-tromso-dark", "pan-right"), S(FIRE, "drift-left", (50, 50), start=2)], ambient=SNOW, transition="warm-dissolve"),
    4: dict(shots=[S("vk-polar", "traverse-right"), S("vk-lavvu", "push-in", (50, 50))], ambient=SNOW, transition="blur-dissolve"),
    5: dict(shots=[S("vk-reindeer", "pan-left"), S("vk-lavvu", "drift-right"), S("vk-walrus", "pull-out")], ambient=SNOW, transition="push-dissolve"),
    # ------------------------------------------------------------------ II · The day that never dawns
    6: dict(shots=[S("vk-tromso-dark", "push-in", (50, 45)), S("vk-polar", "pan-left")], ambient=SNOW, card=("II", "The day that never dawns")),
    7: dict(shots=[S("vk-borg-long", "traverse-right"), S("vk-borg-roof", "push-in", (50, 50))], ambient=MIST, transition="dissolve"),
    8: dict(shots=[S("vk-borg-hill", "pan-left"), S("vk-borg-long", "pull-out"), S("vk-borg-door", "drift-right")], ambient=MIST, transition="warm-dissolve"),
    9: dict(shots=[S("vk-borg-door", "push-in", (50, 55)), S("vk-hall", "tilt-down")], ambient=HEARTH, transition="blur-dissolve"),
    10: dict(shots=[S("vk-hall", "pan-right"), S(FIRE, "drift-left", (50, 50), start=4)], ambient=HEARTH, transition="push-dissolve"),
    11: dict(shots=[S("vk-stong", "push-in", (40, 55)), S("vk-thjod", "traverse-left")], ambient=SNOW, transition="dissolve"),
    # ------------------------------------------------------------------ III · Fire, food and the loom
    12: dict(shots=[S("vk-senja-hall", "pull-out"), S(CANDLE, "drift-right", (40, 48), start=2)], ambient=CAND, card=("III", "Fire, food and the loom")),
    13: dict(shots=[S("vk-thjod", "traverse-right"), S("vk-stong", "pan-left")], ambient=SNOW, transition="warm-dissolve"),
    14: dict(shots=[S("vk-stong", "pull-out"), S("vk-dahl", "drift-right")], ambient=MIST, transition="blur-dissolve"),
    15: dict(shots=[S("vk-loom", "tilt-down"), S("vk-loom-drawing", "push-in")], ambient=HEARTH, transition="push-dissolve"),
    16: dict(shots=[S("vk-tafl", "pan-right"), S("vk-clothes", "push-in", (50, 45))], ambient=CAND, transition="dissolve"),
    17: dict(shots=[S("vk-drink-stone", "tilt-up"), S("vk-smiss", "drift-left")], ambient=HEARTH, transition="warm-dissolve"),
    18: dict(shots=[S("vk-borg-roof", "pan-right"), S("vk-borg-door", "push-in", (50, 60))], ambient=SNOW, transition="blur-dissolve"),
    # ------------------------------------------------------------------ IV · The stranger at the door
    19: dict(shots=[S("vk-stranger", "tilt-down"), S("vk-codex", "drift-right")], ambient=SNOW, card=("IV", "The stranger at the door")),
    20: dict(shots=[S("vk-stranger", "push-in", (50, 40)), S(FIRE, "drift-left", (50, 50), start=2)], ambient=HEARTH, transition="dissolve"),
    21: dict(shots=[S("vk-hall", "pull-out"), S("vk-drink-stone", "pan-right")], ambient=HEARTH, transition="warm-dissolve"),
    22: dict(shots=[S("vk-senja-hall", "push-in", (50, 50)), S(CANDLE, "drift-left", (40, 48), start=3)], ambient=CAND, transition="blur-dissolve"),
    23: dict(shots=[S("vk-ibn-ms", "tilt-down"), S("vk-clothes", "pan-right"), S("vk-ibn-ms", "push-in", (50, 70))], ambient=DUST, transition="push-dissolve"),
    24: dict(shots=[S("vk-clothes", "pull-out"), S("vk-smiss", "drift-right")], ambient=DUST, transition="dissolve"),
    # ------------------------------------------------------------------ V · Words that never die
    25: dict(shots=[S("vk-codex", "push-in", (50, 50)), S("vk-stranger", "pan-left")], ambient=CAND, card=("V", "Words that never die")),
    26: dict(shots=[S("vk-codex", "drift-right"), S(FIRE, "pull-out", (50, 50), start=2), S("vk-codex", "pan-left")], ambient=HEARTH, transition="warm-dissolve"),
    27: dict(shots=[S("vk-orosius-2", "tilt-down"), S("vk-thorpe", "drift-right")], ambient=CAND, transition="blur-dissolve"),
    28: dict(shots=[S("vk-alfred-penny", "push-in"), S("vk-orosius", "pan-left"), S("vk-alfred-penny", "pull-out")], ambient=CAND, transition="push-dissolve"),
    29: dict(shots=[S("vk-polar", "traverse-left"), S("vk-walrus", "push-in", (50, 50))], ambient=SNOW, transition="dissolve"),
    30: dict(shots=[S("vk-walrus", "pan-right"), S("vk-walrus-teeth", "push-in", (45, 50)), S("vk-alfred-penny", "drift-left")], ambient=SNOW, transition="warm-dissolve"),
    31: dict(shots=[S("vk-borg-long", "pull-out"), S("vk-dahl", "pan-right")], ambient=MIST, transition="blur-dissolve"),
    32: dict(shots=[S("vk-dahl", "push-in", (50, 50)), S(FIRE, "drift-right", (50, 50), start=3), S("vk-reindeer", "pull-out")],
             ambient=HEARTH, transition="push-dissolve"),
    33: dict(shots=[S("vk-borg-roof", "pan-left"), S(CANDLE, "drift-right", (40, 46), start=4)], ambient=CAND, transition="dissolve"),
}
