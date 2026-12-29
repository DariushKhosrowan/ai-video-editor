# -*- coding: utf-8 -*-
"""Deir el-Medina (Ep 2) — THE PICTURE (calm cinema, PRINCIPLES.md → "Calm cinema"). Same contract as
videos/day-tenochtitlan-en/process/visuals.py: one entry per beat (same order as beats.B), 2–4 shots per beat with ONE slow
eased move each so the picture changes about every 8–14 s; ambient life per scene; gentle rotating transitions; a chapter
card (with a dip to warm black) on the first beat of each chapter. All pictures and clips: img/LICENSES.md.
High-resolution versions (img/hd/, process/images.py) carry the traverses and push-ins onto details.
"""

ABS = "img/hd/dm-absence-turin.jpg"       # Turin S 9619: Necropolis Journal ostracon on workmen's absences (stand-in for BM EA 5634)
VIZIER = "img/hd/dm-vizier-report.jpg"    # Oxford HO 118: report of a vizier's visit to the gang
KISEL = "img/hd/dm-papyrus-kiseleff.jpg"  # Würzburg K 1002: papyrus from Deir el-Medina, c. 1160–1150 BC
LEIDEN = "img/hd/dm-ostraca-leiden.jpg"   # figured ostracon from Deir el-Medina, Leiden
CAT = "img/hd/dm-cat-ostracon.jpg"        # Turin S 9564: figured ostracon with a cat
AMENS = "img/hd/dm-stela-amennakht.jpg"   # Turin C 1521: stela of Amennakht to the Peak of the West (ears)
NAKHT = "img/hd/dm-stela-nakhtimen.jpg"   # Louvre N 4193: stela to Meretseger
NEFER = "img/hd/dm-neferabu.jpg"          # BM: fragmentary stela of Neferabu
AMEN = "img/hd/dm-amenhotep.jpg"          # Turin C 1372: cult statue of the deified Amenhotep I
FIELDS = "img/hd/dm-fields-iaru.jpg"      # MET facsimile: Sennedjem and Iineferti in the Fields of Iaru (TT1)
INHERK = "img/hd/dm-inherkhau.jpg"        # TT359, tomb of the foreman Inherkhau
PASHEDU = "img/hd/dm-pashedu.jpg"         # TT3, tomb of Pashedu
V16 = "img/hd/dm-village-2016.jpg"        # the village ruins, 2016
AERIAL = "img/hd/dm-village-aerial.jpg"   # the village from above, 2022
RUINS = "img/hd/dm-village-ruins.jpg"     # house walls, 2009
PIT = "img/hd/dm-great-pit.jpg"           # the great pit north of the village
HUTS = "img/hd/dm-huts-1905.jpg"          # the workmen's huts on the col, Schiaparelli 1903–05
QURN = "img/hd/dm-qurn.jpg"               # el-Qurn, the Peak, above the Valley of the Kings
QCLIFF = "img/hd/dm-qurn-cliffs.jpg"      # the cliffs of el-Qurn on the path from the village
KV = "img/hd/dm-kv-1870s.jpg"             # Valley of the Kings, Francis Frith, c. 1857
GRAN = "img/hd/dm-granary.jpg"            # the mud-brick grain stores of the Ramesseum
CANDLE = "img/clips/clip-candle.webm"     # Bautsch, CC0
FIRE = "img/clips/clip-hearth-fire.webm"  # Valley Forge NHP (NPS), public domain

def im(name):
    return f"img/{name}.jpg"


def S(pic, move, focus=(50, 50), **kw):
    d = {("video" if pic.endswith(".webm") else "photo"): pic, "move": move, "focus": [focus[0], focus[1]]}
    d.update(kw)
    return d


V = {
    # ------------------------------------------------------------------ I · The day Seba stayed home
    1: dict(shots=[S(ABS, "push-in", (50, 40)), S(im("dm-scorpion-report"), "drift-right", (50, 50)), S(ABS, "tilt-down", (50, 50))],
            ambient=[{"type": "candle", "at": [50, 42], "amount": 0.5}], card=("I", "The day Seba stayed home")),
    2: dict(shots=[S(LEIDEN, "pan-left", (50, 50)), S(PASHEDU, "push-in", (50, 40)), S(FIELDS, "traverse-right", (50, 50)),
                   S(QURN, "pull-out", (50, 45))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    3: dict(shots=[S(AERIAL, "push-in", (55, 55)), S(V16, "pan-right", (50, 50))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    4: dict(shots=[S(PIT, "pull-out", (50, 55)), S(LEIDEN, "drift-left", (50, 50))],
            ambient=[{"type": "dust", "amount": 0.6}], transition="blur-dissolve"),
    5: dict(shots=[S(LEIDEN, "push-in", (40, 50)), S(ABS, "traverse-down", (50, 50))],
            ambient=[{"type": "candle", "at": [50, 40], "amount": 0.4}], transition="push-dissolve"),
    # ------------------------------------------------------------------ II · Over the hill to the king's tomb
    6: dict(shots=[S(V16, "pan-left", (50, 50)), S(RUINS, "push-in", (50, 55))],
            ambient=[{"type": "dust", "amount": 0.6}], card=("II", "Over the hill to the king's tomb")),
    7: dict(shots=[S(im("dm-village-nile"), "drift-right", (50, 50)), S(AERIAL, "pull-out", (50, 50))],
            ambient=[{"type": "mist", "amount": 0.4}], transition="dissolve"),
    8: dict(shots=[S(QURN, "push-in", (50, 35)), S(KV, "pan-left", (50, 50))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    9: dict(shots=[S(HUTS, "traverse-down", (50, 50)), S(QCLIFF, "pan-right", (50, 50)), S(HUTS, "push-in", (50, 65))],
            ambient=[{"type": "dust", "amount": 0.5}], transition="blur-dissolve"),
    10: dict(shots=[S(PASHEDU, "pull-out", (50, 45)), S(INHERK, "pan-left", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 45], "amount": 0.5}], transition="push-dissolve"),
    11: dict(shots=[S(INHERK, "push-in", (40, 50)), S(CANDLE, "drift-right", (40, 48), start=2)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="dissolve"),
    12: dict(shots=[S(AMENS, "tilt-down", (50, 50)), S(NEFER, "traverse-left", (50, 50)), S(QURN, "push-in", (50, 30))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    # ------------------------------------------------------------------ III · The scribe and his papers
    13: dict(shots=[S(VIZIER, "tilt-down", (50, 50)), S(im("dm-letter-mose"), "push-in", (50, 50)), S(ABS, "pan-right", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 42], "amount": 0.5}], card=("III", "The scribe and his papers")),
    14: dict(shots=[S(im("dm-letter-mose"), "drift-left", (50, 50)), S(VIZIER, "push-in", (50, 30))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}], transition="blur-dissolve"),
    15: dict(shots=[S(ABS, "pull-out", (50, 50)), S(im("dm-scorpion-report"), "pan-right", (50, 50)), S(ABS, "push-in", (50, 65))],
             ambient=[{"type": "candle", "at": [50, 42], "amount": 0.4}], transition="push-dissolve"),
    16: dict(shots=[S(im("dm-rations-ostracon"), "drift-left", (50, 50)), S(LEIDEN, "tilt-up", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    17: dict(shots=[S(KISEL, "traverse-down", (50, 50)), S(PIT, "drift-right", (50, 50)), S(KISEL, "push-in", (50, 35))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}], transition="warm-dissolve"),
    18: dict(shots=[S(im("dm-cat-geese"), "drift-left", (50, 50)), S(CAT, "push-in", (50, 45)), S(CAT, "pull-out", (50, 50))],
             ambient=[{"type": "candle", "at": [50, 45], "amount": 0.5}], transition="blur-dissolve"),
    19: dict(shots=[S(KISEL, "tilt-up", (50, 50)), S(VIZIER, "drift-right", (50, 50)), S(KISEL, "push-in", (50, 70))],
             ambient=[{"type": "candle", "at": [50, 42], "amount": 0.4}], transition="push-dissolve"),
    20: dict(shots=[S(AMEN, "tilt-down", (50, 50)), S(INHERK, "pan-right", (50, 50)), S(AMEN, "push-in", (50, 25))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.5}], transition="dissolve"),
    # ------------------------------------------------------------------ IV · Paid in bread and beer
    21: dict(shots=[S(im("dm-rations-ostracon"), "pan-left", (50, 50)), S(im("dm-sennedjem-harvest"), "drift-right", (50, 50)),
                    S(GRAN, "push-in", (50, 55))],
             ambient=[{"type": "hearth", "at": [50, 64], "amount": 0.4}], card=("IV", "Paid in bread and beer")),
    22: dict(shots=[S(im("dm-sennedjem-harvest"), "pull-out", (50, 50)), S(FIRE, "drift-right", (50, 50), start=2)],
             ambient=[{"type": "hearth", "at": [50, 62], "amount": 0.6}], transition="warm-dissolve"),
    23: dict(shots=[S(FIELDS, "traverse-left", (50, 50)), S(im("dm-harper"), "push-in", (50, 45)), S(FIELDS, "pan-right", (30, 45))],
             ambient=[{"type": "dust", "amount": 0.4}], transition="blur-dissolve"),
    24: dict(shots=[S(RUINS, "pull-out", (50, 50)), S(AERIAL, "drift-left", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="push-dissolve"),
    # ------------------------------------------------------------------ V · We are hungry
    25: dict(shots=[S(KISEL, "tilt-down", (50, 50)), S(im("dm-ramesseum"), "push-in", (50, 50)), S(KISEL, "pan-right", (50, 40))],
             ambient=[{"type": "candle", "at": [50, 42], "amount": 0.5}], card=("V", "We are hungry")),
    26: dict(shots=[S(GRAN, "traverse-right", (50, 50)), S(im("dm-ramesseum"), "pull-out", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    27: dict(shots=[S(GRAN, "push-in", (50, 55)), S(KV, "pan-left", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="warm-dissolve"),
    28: dict(shots=[S(KV, "pull-out", (50, 50)), S(QCLIFF, "drift-right", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.4}], transition="blur-dissolve"),
    29: dict(shots=[S(NAKHT, "tilt-down", (50, 50)), S(GRAN, "pan-left", (50, 50)), S(NAKHT, "push-in", (50, 30))],
             ambient=[{"type": "candle", "at": [50, 40], "amount": 0.4}], transition="push-dissolve"),
    30: dict(shots=[S(V16, "traverse-left", (50, 50)), S(PIT, "pull-out", (50, 50))],
             ambient=[{"type": "dust", "amount": 0.5}], transition="dissolve"),
    31: dict(shots=[S(QURN, "pan-right", (50, 45)), S(ABS, "push-in", (50, 40)), S(CANDLE, "drift-left", (40, 48), start=2),
                    S(QCLIFF, "pull-out", (50, 50))],
             ambient=[{"type": "mist", "amount": 0.4}], transition="warm-dissolve"),
    32: dict(shots=[S(NEFER, "traverse-right", (50, 50)), S(CANDLE, "pull-out", (40, 46), start=4)],
             ambient=[{"type": "candle", "at": [40, 42], "amount": 0.6}], transition="blur-dissolve"),
}
