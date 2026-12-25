# -*- coding: utf-8 -*-
"""The Vietnam War (One Past, Two Memories, Ep 5) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
Wartime pictures are US government record photographs; no picture of the dead or wounded is used, and no picture is
shown as something it is not (see img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["v-palace", "v-wall2"], "dust"),
    2: (["v-mausoleum", "v-boatpeople"], "mist"),
    3: (["v-wall", "v-palace"], "candle"),
    4: (["v-arvn", "v-trail"], "dust"),
    5: (["v-trail", "v-arvn"], "mist"),
    6: (["v-hueys", "v-ranchhand"], "dust"),
    7: (["v-protest", "v-arvn"], "dust"),
    8: (["v-palace", "v-overboard"], "dust"),
    9: (["v-boats1975", "v-wall"], "mist"),
    10: (["v-wall", "v-wall2"], "mist"),
    11: (["v-name-1982", "v-wall2"], "dust"),
    12: (["v-dedication", "v-rubbings"], "candle"),
    13: (["v-rubbings", "v-tracing"], "candle"),
    14: (["v-tracing", "v-wall"], "mist"),
    15: (["v-protest", "v-hueys"], "dust"),
    16: (["v-ranchhand", "v-museum"], "mist"),
    17: (["v-dedication", "v-wall2"], "dust"),
    18: (["v-mausoleum", "v-palace"], "dust"),
    19: (["v-truongson", "v-trail"], "candle"),
    20: (["v-truongson", "v-plain"], "mist"),
    21: (["v-museum", "v-ranchhand"], "dust"),
    22: (["v-museum", "v-palace"], "dust"),
    23: (["v-mausoleum", "v-truongson"], "candle"),
    24: (["v-wall2", "v-mausoleum"], "dust"),
    25: (["v-palace", "v-wall"], "dust"),
    26: (["v-museum", "v-palace"], "mist"),
    27: (["v-wall", "v-boatpeople"], "mist"),
    28: (["v-arvn", "v-overboard"], "dust"),
    29: (["v-arvn", "v-truongson"], "mist"),
    30: (["v-boats1975", "v-boatpeople"], "mist"),
    31: (["v-boatpeople", "v-boats1975"], "candle"),
    32: (["v-arvn", "v-overboard"], "candle"),
    33: (["v-longtieng", "v-plain"], "dust"),
    34: (["v-plain", "v-longtieng"], "mist"),
    35: (["v-laos-memorial", "v-wall"], "candle"),
    36: (["v-museum", "v-truongson"], "mist"),
    37: (["v-palace", "v-wall2", "v-boatpeople"], "dust"),
    38: (["v-wall", "v-rubbings"], "candle"),
    39: (["v-name-1982", "v-laos-memorial"], "mist"),
    40: (["v-palace", "v-wall"], "dust"),
    41: (["v-wall2", "v-mausoleum"], "mist"),
}
PLAN = {k: v for k, v in PLAN.items() if k <= len(BT.B)}
CARDS = {1: ("I", "One day, two calendars"), 4: ("II", "Twenty years"), 10: ("III", "The Wall"),
         18: ("IV", "The Resistance War against America"), 24: ("V", "Old enemies, new partners"),
         28: ("VI", "What fits neither story"), 37: ("VII", "The war fought twice")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
