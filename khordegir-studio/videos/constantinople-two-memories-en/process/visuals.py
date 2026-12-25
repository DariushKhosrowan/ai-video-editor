# -*- coding: utf-8 -*-
"""Constantinople 1453 (One Past, Two Memories, Ep 4) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
Siege paintings are later imaginings and are described as such in img/LICENSES.md; no picture of the dead is used."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["c-walls2", "c-mystras"], "dust"),
    2: (["c-walls", "c-constantine"], "mist"),
    3: (["c-constantine", "c-mehmed"], "candle"),
    4: (["c-walls", "c-constantine", "c-mehmed"], "dust"),
    5: (["c-tavernier", "c-walls2"], "dust"),
    6: (["c-tavernier", "c-walls"], "mist"),
    7: (["c-walls2", "c-tavernier"], "dust"),
    8: (["c-theophilos", "c-walls"], "embers"),
    9: (["c-theophilos", "c-zonaro"], "embers"),
    10: (["c-sophia-dome", "c-zonaro"], "candle"),
    11: (["c-mehmed", "c-zonaro"], "dust"),
    12: (["c-sophia-mosque", "c-mehmed-rose"], "candle"),
    13: (["c-mehmed", "c-mehmed-rose"], "candle"),
    14: (["c-walls2", "c-zonaro"], "dust"),
    15: (["c-sophia", "c-walls"], "dust"),
    16: (["c-constantine", "c-sophia-dome"], "candle"),
    17: (["c-sophia-dome", "c-walls"], "mist"),
    18: (["c-constantine-statue", "c-theophilos"], "mist"),
    19: (["c-theophilos", "c-sophia"], "dust"),
    20: (["c-mystras", "c-constantine-statue"], "dust"),
    21: (["c-sophia", "c-sophia-dome"], "dust"),
    22: (["c-sophia2", "c-sophia-mosque"], "mist"),
    23: (["c-sophia-mosque", "c-sophia"], "candle"),
    24: (["c-sophia2", "c-walls2"], "dust"),
    25: (["c-walls", "c-zonaro"], "dust"),
    26: (["c-zonaro", "c-tavernier"], "dust"),
    27: (["c-walls2", "c-sophia"], "mist"),
    28: (["c-tavernier", "c-walls"], "dust"),
    29: (["c-constantine", "c-sophia-dome"], "candle"),
    30: (["c-mehmed-rose", "c-mehmed"], "candle"),
    31: (["c-sophia-dome", "c-constantine"], "candle"),
    32: (["c-sophia", "c-mehmed"], "dust"),
    33: (["c-walls2", "c-sophia2"], "mist"),
    34: (["c-sophia2", "c-walls"], "mist"),
    35: (["c-mehmed", "c-constantine"], "dust"),
    36: (["c-zonaro", "c-tavernier"], "candle"),
    37: (["c-walls2", "c-mystras"], "dust"),
    38: (["c-sophia", "c-sophia-dome"], "mist"),
}
PLAN = {k: v for k, v in PLAN.items() if k <= len(BT.B)}
CARDS = {1: ("I", "One morning, two words"), 4: ("II", "Fifty-three days"), 11: ("III", "The conquest"),
         16: ("IV", "The fall"), 21: ("V", "One building, three lives"), 28: ("VI", "What fits neither story"),
         34: ("VII", "The city of two names")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
