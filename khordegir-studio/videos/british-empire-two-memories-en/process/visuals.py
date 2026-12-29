# -*- coding: utf-8 -*-
"""British Empire (One Past, Two Memories, Ep 2) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
No picture of famine victims or of the dead is used; the 1857 photographs show buildings only (img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["i-canopy-1952", "i-gate"], "dust"),
    2: (["i-bose-canopy", "i-gate-detail"], "dust"),
    3: (["i-secundra", "i-csmt"], "mist"),
    4: (["i-east-india-house", "i-plassey"], "dust"),
    5: (["i-plassey", "i-east-india-house"], "dust"),
    6: (["i-secundra", "i-rani"], "embers"),
    7: (["i-victoria", "i-durbar-1911"], "dust"),
    8: (["i-victoria", "i-george-durbar"], "candle"),
    9: (["i-macaulay", "i-east-india-house"], "candle"),
    10: (["i-macaulay", "i-csmt"], "dust"),
    11: (["i-csmt", "i-victoria-memorial"], "dust"),
    12: (["i-east-india-house", "i-macaulay"], "candle"),
    13: (["i-hastings-trial", "i-plassey"], "candle"),
    14: (["i-vm-night", "i-gate"], "mist"),
    15: (["i-naoroji", "i-red-fort"], "dust"),
    16: (["i-naoroji", "i-csmt"], "dust"),
    17: (["i-jallianwala", "i-jallianwala-memorial"], "dust"),
    18: (["i-jallianwala-memorial", "i-jallianwala"], "mist"),
    19: (["i-vm-night", "i-red-fort"], "mist"),
    20: (["i-red-fort", "i-victoria-memorial"], "dust"),
    21: (["i-red-fort", "i-bose-canopy"], "dust"),
    22: (["i-rani", "i-secundra"], "embers"),
    23: (["i-rani-equestrian", "i-rani"], "candle"),
    24: (["i-hastings-trial", "i-vm-night"], "candle"),
    25: (["i-gate", "i-victoria-memorial"], "dust"),
    26: (["i-coronation-park", "i-durbar-1911"], "dust"),
    27: (["i-bose-canopy", "i-gate-detail"], "dust"),
    28: (["i-secundra", "i-rani-equestrian"], "mist"),
    29: (["i-gate-detail", "i-cavalry"], "dust"),
    30: (["i-troops-burma", "i-troops-burma2"], "dust"),
    31: (["i-george-durbar", "i-coronation-park"], "candle"),
    32: (["i-jallianwala", "i-gate"], "mist"),
    33: (["i-victoria-memorial", "i-vm-night"], "dust"),
    34: (["i-csmt", "i-jallianwala-memorial"], "dust"),
    35: (["i-macaulay", "i-naoroji"], "candle"),
    36: (["i-csmt", "i-troops-burma2"], "dust"),
    37: (["i-canopy-1952", "i-bose-canopy"], "mist"),
    38: (["i-gate", "i-victoria-memorial"], "dust"),
}
CARDS = {1: ("I", "The empty canopy"), 4: ("II", "From Company to Crown"), 9: ("III", "The imperial memory"),
         15: ("IV", "The nationalist memory"), 22: ("V", "How the memories were made"), 29: ("VI", "What fits neither story"),
         34: ("VII", "One empire, many endings")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
