# -*- coding: utf-8 -*-
"""World War II (One Past, Two Memories, Ep 3) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
No photograph of the dead or of atrocity victims is used: memorials, documents, places and portraits only (img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["w-keitel", "w-instrument"], "dust"),
    2: (["w-westerplatte", "w-motherland", "w-marco-polo"], "dust"),
    3: (["w-genbaku", "w-normandy"], "mist"),
    4: (["w-instrument", "w-keitel"], "candle"),
    5: (["w-marco-polo", "w-westerplatte"], "dust"),
    6: (["w-pact", "w-normandy"], "dust"),
    7: (["w-genbaku", "w-missouri"], "mist"),
    8: (["w-motherland", "w-immortal"], "dust"),
    9: (["w-motherland", "w-pieta"], "mist"),
    10: (["w-motherland", "w-immortal"], "candle"),
    11: (["w-immortal", "w-motherland"], "dust"),
    12: (["w-pact", "w-westerplatte"], "candle"),
    13: (["w-pact", "w-katyn"], "dust"),
    14: (["w-normandy", "w-churchill"], "dust"),
    15: (["w-normandy", "w-missouri"], "mist"),
    16: (["w-normandy", "w-enola"], "dust"),
    17: (["w-churchill", "w-normandy"], "candle"),
    18: (["w-churchill", "w-pieta"], "dust"),
    19: (["w-keitel", "w-motherland"], "dust"),
    20: (["w-normandy", "w-motherland"], "mist"),
    21: (["w-pieta", "w-keitel"], "candle"),
    22: (["w-weizsacker", "w-pieta"], "candle"),
    23: (["w-weizsacker", "w-instrument"], "dust"),
    24: (["w-genbaku", "w-missouri"], "mist"),
    25: (["w-genbaku", "w-nanjing"], "dust"),
    26: (["w-yasukuni", "w-genbaku"], "dust"),
    27: (["w-nanjing", "w-marco-polo"], "mist"),
    28: (["w-nanjing", "w-marco-polo"], "dust"),
    29: (["w-motherland", "w-westerplatte"], "dust"),
    30: (["w-katyn", "w-pact"], "mist"),
    31: (["w-pieta", "w-instrument"], "candle"),
    32: (["w-enola", "w-genbaku"], "dust"),
    33: (["w-yasukuni", "w-nanjing"], "dust"),
    34: (["w-india-burma", "w-normandy"], "dust"),
    35: (["w-katyn", "w-genbaku"], "mist"),
    36: (["w-westerplatte", "w-motherland", "w-genbaku"], "dust"),
    37: (["w-immortal", "w-normandy"], "dust"),
    38: (["w-keitel", "w-instrument"], "candle"),
    39: (["w-weizsacker", "w-pieta"], "candle"),
    40: (["w-genbaku", "w-motherland"], "mist"),
}
CARDS = {1: ("I", "One war, two last days"), 4: ("II", "What happened"), 8: ("III", "The Patriotic War"),
         14: ("IV", "The Good War"), 21: ("V", "Guilt, grief and glory"), 30: ("VI", "What every memory leaves out"),
         36: ("VII", "Different feelings")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
