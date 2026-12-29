# -*- coding: utf-8 -*-
"""The Battle of Adwa (One Past, Two Memories, Ep 6) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
Battle pictures are Ethiopian paintings and 19th-century press engravings, described as what they are; no picture of the
dead or wounded is used, and no picture is shown as something it is not (see img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["a-cannon", "a-cross"], "dust"),
    2: (["a-painting", "a-celebration", "a-mussolini"], "mist"),
    3: (["a-obelisk-truck", "a-alula"], "candle"),
    4: (["a-menelik", "a-mountains"], "dust"),
    5: (["a-taytu", "a-crispi"], "mist"),
    6: (["a-crispi", "a-menelik", "a-taytu"], "dust"),
    7: (["a-mountains", "a-painting-detail"], "dust"),
    8: (["a-baratieri", "a-crispi"], "candle"),
    9: (["a-mountains", "a-painting"], "dust"),
    10: (["a-painting-detail", "a-prisoners"], "mist"),
    11: (["a-prisoners", "a-menelik"], "dust"),
    12: (["a-statue", "a-celebration"], "dust"),
    13: (["a-painting-detail", "a-cannon"], "candle"),
    14: (["a-menelik", "a-taytu"], "candle"),
    15: (["a-celebration", "a-statue"], "dust"),
    16: (["a-statue", "a-cannon"], "mist"),
    17: (["a-unia"], "dust"),
    18: (["a-baratieri", "a-petitjournal"], "dust"),
    19: (["a-crispi"], "mist"),
    20: (["a-taytu"], "candle"),
    21: (["a-prisoners"], "dust"),
    22: (["a-mussolini", "a-cross"], "candle"),
    23: (["a-cavalry", "a-mountains"], "dust"),
    24: (["a-obelisk-truck", "a-obelisk-rome"], "dust"),
    25: (["a-painting", "a-unia"], "candle"),
    26: (["a-petitjournal", "a-menelik"], "mist"),
    27: (["a-garvey", "a-unia"], "dust"),
    28: (["a-celebration", "a-obelisk-rome"], "mist"),
    29: (["a-obelisk-rome", "a-cavalry"], "dust"),
    30: (["a-mussolini", "a-cross"], "mist"),
    31: (["a-obelisk-rome", "a-mountains"], "dust"),
    32: (["a-cross", "a-cavalry"], "candle"),
    33: (["a-obelisk-axum", "a-obelisk-truck"], "dust"),
    34: (["a-painting", "a-mountains"], "mist"),
    35: (["a-prisoners", "a-mountains"], "mist"),
    36: (["a-mengesha", "a-painting-detail"], "dust"),
    37: (["a-alula", "a-statue"], "candle"),
    38: (["a-celebration", "a-menelik"], "mist"),
    39: (["a-garvey", "a-unia"], "candle"),
    40: (["a-painting", "a-prisoners"], "dust"),
    41: (["a-celebration", "a-obelisk-axum"], "mist"),
    42: (["a-cannon", "a-cross"], "candle"),
    43: (["a-mountains", "a-menelik"], "mist"),
}
PLAN = {k: v for k, v in PLAN.items() if k <= len(BT.B)}
CARDS = {1: ("I", "A cannon and a cross"), 4: ("II", "One word in Article 17"), 12: ("III", "The victory of Adwa"),
         18: ("IV", "The shame of Adua"), 25: ("V", "A beacon and a silence"),
         34: ("VI", "What fits neither story"), 40: ("VII", "What each memory needed")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
