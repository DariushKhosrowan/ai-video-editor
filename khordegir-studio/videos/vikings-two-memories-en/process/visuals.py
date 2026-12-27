# -*- coding: utf-8 -*-
"""The Vikings (One Past, Two Memories, Ep 7) — THE PICTURE: which real pictures carry each beat; the series kit's
auto_visuals builds the shots (2–3 per beat, one slow move each, no repeats), chapter cards and transitions.
Raids and battles are carried by manuscripts, coins, artefacts and sites, never by battle pictures; the Gokstad and Oseberg
burials are shown only as ships and excavation trenches; no picture of the dead or wounded is used, and no picture is shown
as something it is not (see img/LICENSES.md)."""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_visuals as AV  # noqa: E402
import beats as BT  # noqa: E402

PLAN = {
    1: (["v-lindisfarne", "v-alcuin", "v-uha-galley"], "dust"),
    2: (["v-chronicle", "v-oseberg", "v-uha-torches"], "mist"),
    3: (["v-alcuin", "v-gosforth"], "candle"),
    4: (["v-lindisfarne", "v-chronicle"], "dust"),
    5: (["v-chronicle", "v-penny"], "mist"),
    6: (["v-gosforth", "v-lindisfarne"], "dust"),
    7: (["v-gosforth", "v-chronicle", "v-penny"], "candle"),
    8: (["v-jorvik", "v-gosforth"], "dust"),
    9: (["v-christchurch", "v-harp"], "mist"),
    10: (["v-lindisfarne", "v-alcuin"], "candle"),
    11: (["v-chronicle", "v-lindisfarne"], "dust"),
    12: (["v-alcuin", "v-chronicle"], "candle"),
    13: (["v-alcuin", "v-lindisfarne"], "mist"),
    14: (["v-penny", "v-chronicle"], "dust"),
    15: (["v-penny", "v-lindisfarne"], "candle"),
    16: (["v-oseberg-head", "v-tegner"], "mist"),
    17: (["v-tegner", "v-flatey"], "candle"),
    18: (["v-tegner", "v-valkyrie"], "dust"),
    19: (["v-gokstad-dig", "v-gokstad"], "dust"),
    20: (["v-oseberg-dig", "v-oseberg"], "mist"),
    21: (["v-flatey", "v-oseberg-head"], "candle"),
    22: (["v-flatey", "v-gokstad"], "candle"),
    23: (["v-oseberg", "v-gokstad", "v-oseberg-head"], "dust"),
    24: (["v-tegner", "v-gokstad"], "mist"),
    25: (["v-flatey", "v-oseberg-head"], "candle"),
    26: (["v-valkyrie", "v-oseberg"], "dust"),
    27: (["v-gjermundbu", "v-valkyrie"], "mist"),
    28: (["v-valkyrie", "v-gjermundbu"], "candle"),
    29: (["v-flatey", "v-oseberg-dig"], "dust"),
    30: (["v-oseberg-dig", "v-gokstad-dig"], "mist"),
    31: (["v-jorvik", "v-timeride", "v-coppergate"], "dust"),
    32: (["v-coppergate", "v-jorvik"], "candle"),
    33: (["v-christchurch", "v-harp"], "mist"),
    34: (["v-harp", "v-christchurch"], "candle"),
    35: (["v-christchurch", "v-harp"], "dust"),
    36: (["v-christchurch", "v-jorvik"], "mist"),
    37: (["v-penny", "v-gosforth"], "candle"),
    38: (["v-gosforth", "v-penny", "v-jorvik"], "dust"),
    39: (["v-uha-torches", "v-uha-galley"], "mist"),
    40: (["v-uha-torches", "v-oseberg-head"], "dust"),
    41: (["v-gosforth", "v-penny"], "candle"),
    42: (["v-valkyrie", "v-gjermundbu", "v-coppergate"], "mist"),
    43: (["v-alcuin", "v-uha-galley"], "candle"),
    44: (["v-uha-galley", "v-lindisfarne"], "mist"),
}
PLAN = {k: v for k, v in PLAN.items() if k <= len(BT.B)}
CARDS = {1: ("I", "A terror from the sea"), 4: ("II", "What the record shows"), 10: ("III", "Heathen men"),
         16: ("IV", "Sons of the North"), 24: ("V", "Horns, banners and time cars"),
         33: ("VI", "What fits neither story"), 41: ("VII", "Raiders and settlers")}
V = AV.build(VDIR, BT.B, PLAN, CARDS)
