# -*- coding: utf-8 -*-
"""World War II (One Past, Two Memories, Ep 3) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/ww2-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
No photograph of the dead or of atrocity victims is used: memorials, documents, places and portraits only.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- the end, and the beginnings
    "w-keitel": ("Field Marshal Keitel signs German surrender terms in Berlin 8 May 1945 - Restoration.jpg", "cover", (50, 45), True),
    "w-instrument": ("German Instrument of Surrender (May 8, 1945) - page 1.jpg", "pillar", (50, 30), False),
    "w-westerplatte": ("Westerplatte Monument, Gdańsk, Pomerania.jpg", "pillar", (50, 40), True),
    "w-marco-polo": ("Marcopolobridge.jpg", "cover", (50, 55), True),
    "w-missouri": ("Japanese Foreign Minister Mamoru Shigemitsu signs the Japanese surrender document aboard USS Missouri (BB-63) in Tokyo Bay on 2 September 1945.jpg", "frame", (50, 50), False),
    # --- the Patriotic War
    "w-motherland": ("The Motherland Calls, 2019.jpg", "cover", (50, 40), True),
    "w-immortal": ("Immortal Regiment in Moscow (2019) 07.jpg", "frame", (50, 50), False),
    "w-pact": ("MolotovRibbentropStalin.jpg", "pillar", (50, 40), True),
    # --- the Good War
    "w-normandy": ("Cimetiere americain Colleville-sur-Mer.jpg", "cover", (50, 55), True),
    "w-churchill": ("Sir Winston Churchill - 19086236948.jpg", "pillar", (50, 35), True),
    # --- guilt, grief and glory
    "w-pieta": ("Pietà (Neue Wache) 2021.jpg", "pillar", (50, 45), True),
    "w-weizsacker": ("Bundesarchiv Bild 146-1991-039-11, Richard v. Weizsäcker.jpg", "frame", (50, 40), False),
    "w-genbaku": ("Hiroshima Peace Memorial (Genbaku Dome), 20240817 1036 4219.jpg", "cover", (50, 45), True),
    "w-yasukuni": ("Haiden, Yasukuni Shrine - Tokyo, Japan - DSC06095.jpg", "cover", (50, 50), True),
    "w-nanjing": ("Nanjing Massacre Memorial Hall, outside 1.jpg", "cover", (50, 50), True),
    # --- what every memory leaves out
    "w-katyn": ("Memorial Katyn' 05.jpg", "cover", (50, 50), True),
    "w-enola": ("Enola Gay at the Steven F. Udvar-Hazy Center.jpg", "cover", (50, 50), True),
    "w-india-burma": ("INDIAN TROOPS IN BURMA, 1944.jpg", "cover", (50, 50), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
