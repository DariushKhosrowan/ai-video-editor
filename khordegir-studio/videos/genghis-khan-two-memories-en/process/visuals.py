# -*- coding: utf-8 -*-
"""Genghis Khan (One Past, Two Memories, Ep 8) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
The conquests and massacres are carried by manuscripts, a ruined city and a mausoleum that survived, never by battle
pictures; no picture of the dead or wounded is used, and no picture is shown as something it is not (see img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["g-statue", "g-portrait", "g-mausoleum"], "dust"),
    2: (["g-palace", "g-statue", "g-juvayni"], "mist"),
    3: (["g-secret", "g-mausoleum-hall", "g-nantes"], "candle"),
    4: (["g-steppe", "g-birthplace"], "dust"),
    5: (["g-enthroned", "g-portrait"], "mist"),
    6: (["g-bukhara", "g-merv"], "candle"),
    7: (["g-birthplace", "g-steppe"], "dust"),
    8: (["g-kublai", "g-paiza"], "mist"),
    9: (["g-secret", "g-steppe"], "candle"),
    10: (["g-birthplace", "g-secret"], "dust"),
    11: (["g-mausoleum-hall", "g-portrait"], "mist"),
    12: (["g-portrait", "g-steppe"], "candle"),
    13: (["g-birthplace", "g-palace"], "dust"),
    14: (["g-palace", "g-steppe"], "mist"),
    15: (["g-palace", "g-museum-ub"], "candle"),
    16: (["g-airport", "g-museum-ub"], "dust"),
    17: (["g-statue", "g-steppe", "g-palace"], "mist"),
    18: (["g-kublai", "g-portrait"], "candle"),
    19: (["g-paiza", "g-kublai"], "dust"),
    20: (["g-portrait", "g-mausoleum"], "mist"),
    21: (["g-mausoleum-hall", "g-portrait"], "candle"),
    22: (["g-mausoleum", "g-mausoleum-hall"], "dust"),
    23: (["g-mausoleum-hall", "g-mausoleum"], "mist"),
    24: (["g-mausoleum", "g-hohhot", "g-kublai"], "candle"),
    25: (["g-juvayni", "g-rashid-book"], "dust"),
    26: (["g-bukhara", "g-juvayni"], "mist"),
    27: (["g-merv", "g-juvayni"], "candle"),
    28: (["g-rashid-book", "g-enthroned"], "dust"),
    29: (["g-karamzin", "g-quriltay"], "mist"),
    30: (["g-merchants", "g-paiza", "g-statue"], "candle"),
    31: (["g-secret", "g-kublai"], "dust"),
    32: (["g-mausoleum-hall", "g-birthplace"], "mist"),
    33: (["g-quriltay", "g-karamzin"], "candle"),
    34: (["g-steppe", "g-portrait"], "dust"),
    35: (["g-nantes", "g-hohhot"], "mist"),
    36: (["g-hohhot", "g-nantes"], "candle"),
    37: (["g-palace", "g-statue"], "dust"),
    38: (["g-statue", "g-steppe"], "mist"),
    39: (["g-mausoleum", "g-kublai"], "candle"),
    40: (["g-secret", "g-merv", "g-birthplace"], "dust"),
    41: (["g-birthplace", "g-mausoleum"], "candle"),
    42: (["g-statue", "g-steppe"], "mist"),
}
PLAN = {k: v for k, v in PLAN.items() if k <= len(BT.B)}
CARDS = {1: ("I", "Two birthdays"), 4: ("II", "What the record shows"), 9: ("III", "The wolf's descendants"),
         18: ("IV", "Emperor Taizu"), 25: ("V", "The punishment of God"),
         31: ("VI", "What fits neither story"), 38: ("VII", "One man, many ancestors")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
