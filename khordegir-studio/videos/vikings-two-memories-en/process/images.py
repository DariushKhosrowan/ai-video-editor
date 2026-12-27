# -*- coding: utf-8 -*-
"""The Vikings (One Past, Two Memories, Ep 7) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/vikings-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Real pictures only: manuscripts, coins, sculpture, artefacts, 19th-century excavation photographs, an 1876 costume design,
museum and site photographs, and photographs of a modern festival. The Gokstad and Oseberg finds were burials: only the
ships and the excavation trenches are shown, never human remains. No picture of the dead or wounded (the 1826 Clontarf
painting with the dying Brian and the Flateyjarbók page showing St Olaf's death were rejected), and no AI image.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- Lindisfarne and the English churchmen's record
    "v-lindisfarne": ("Holy Island, Lindisfarne Priory, The nave of the Priory Church - geograph.org.uk - 8137757.jpg", "cover", (50, 50), True),
    "v-alcuin": ("Raban-Maur Alcuin Otgar.jpg", "pillar", (50, 50), True),
    "v-chronicle": ("ASC Parker page.png", "pillar", (50, 40), False),
    "v-penny": ("Early Medieval silver coin, St. Eadmund memorial penny (FindID 930623).jpg", "frame", (50, 40), True),
    "v-gosforth": ("Gosforth cross from the NW.jpg", "pillar", (50, 40), True),
    # --- the Scandinavian nation-builders: ships, poets, manuscripts
    "v-gokstad-dig": ("CfL02219 013 museum no. C10384 Utgravning av Gokstadskipet (Gokstad ship excavation 1880. Kulturhistorisk museum UiO Oslo, Norway. License CC BY-SA 4.0).jpg", "cover", (50, 50), True),
    "v-gokstad": ("Gokstad Ship, late 9th cent., Viking Ship Museum, Oslo (5) (36467293805).jpg", "cover", (50, 55), True),
    "v-oseberg-dig": ("Excavation Oseberg ship 1.jpg", "cover", (50, 50), True),
    "v-oseberg": ("Oseberg ship head.jpg", "cover", (50, 45), True),
    "v-oseberg-head": ("Oseborg Ship, built ca. 820, Viking Ship Museum, Oslo (3) (36421680196).jpg", "cover", (45, 40), True),
    "v-tegner": ("Esaias Tegnér 1838.jpg", "pillar", (50, 40), False),
    "v-flatey": ("Flatey Book, Orkneyinga saga.jpg", "pillar", (50, 40), False),
    # --- horns, banners and time cars
    "v-valkyrie": ("Walküre (Waltraute) (mezosoprano), figurino di Carl Emil Doepler per Die Walküre (1876) - Archivio Storico Ricordi ICON003994.jpg", "pillar", (50, 30), True),
    "v-gjermundbu": ("Gjermundbuhjelmen (1).jpg", "pillar", (50, 45), True),
    "v-jorvik": ("Jorvik Fishermen tableau 05 May 2017.jpg", "cover", (50, 55), True),
    "v-timeride": ("Time Ride @ Jorvik Viking Centre.jpg", "pillar", (50, 50), False),
    "v-coppergate": ("Coppergate Helmet YORCM CA665-002.jpg", "pillar", (50, 40), True),
    # --- Ireland and Shetland
    "v-christchurch": ("Christchurch Cathedral, Dublin, and Chapter House from the South-East P6480.jpg", "cover", (50, 50), False),
    "v-harp": ("Trinity College harp, Dublin, Ireland, 2017.jpg", "pillar", (50, 45), True),
    "v-uha-torches": ("Lerwick Up Helly Aa Guizers in Procession.jpg", "cover", (50, 45), False),
    "v-uha-galley": ("Up Helly Aa, circle around the galley - Lerwick, Shetland, Scotland.jpg", "cover", (50, 55), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
