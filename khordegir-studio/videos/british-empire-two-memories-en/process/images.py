# -*- coding: utf-8 -*-
"""British Empire (One Past, Two Memories, Ep 2) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/british-empire-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- India Gate, the canopy and the statues
    "i-gate": ("India Gate, New Delhi.jpg", "cover", (50, 50), True),
    "i-gate-detail": ("India Gate, detail, New Delhi.jpg", "cover", (50, 50), True),
    "i-canopy-1952": ("Statue av Kong Georg V av Storbritannia ved India Gate (1952) (16872147692).jpg", "pillar", (50, 50), True),
    "i-coronation-park": ("Emperor King F George V's statue now at Coronation Park1.JPG", "pillar", (50, 50), False),
    "i-bose-canopy": ("Statue of Netaji Subhas Chandra Bose, in India Gate Canopy, New Delhi 09.jpg", "cover", (50, 50), True),
    # --- Company and Crown
    "i-east-india-house": ("Anonymous - A View of the East-India House, Leadenhall Street, London - B1977.14.17469 - Yale Center for British Art.jpg", "cover", (50, 50), False),
    "i-plassey": ("Robert Clive and Mir Jafar after the Battle of Plassey, 1757 by Francis Hayman.jpg", "cover", (50, 45), True),
    "i-secundra": ("Felice Beato (British, born Italy - (Exterior of The Secundra Bagh) - Google Art Project.jpg", "cover", (50, 50), True),
    "i-rani": ("The Rani of Jhansi leads her troops in the siege of Jhansi.jpg", "cover", (50, 50), True),
    "i-rani-equestrian": ("Equestrian painting of Lakshmibai, the Rani of Jhansi, Central India, perhaps Jhansi, ca.1860.jpg", "pillar", (50, 50), False),
    "i-victoria": ("Queen Victoria by Bassano.jpg", "pillar", (50, 35), True),
    "i-durbar-1911": ("Delhi Durbar 1911 (1).jpg", "frame", (50, 50), False),
    "i-george-durbar": ("King George V and Queen Mary in robes for the Delhi Durbar, 1911.jpg", "pillar", (50, 50), False),
    # --- the imperial memory
    "i-macaulay": ("Thomas Babington Macaulay, Baron Macaulay by Sir Francis Grant.jpg", "pillar", (50, 35), True),
    "i-hastings-trial": ("The trial of Warren Hastings, 1788.jpg", "cover", (50, 50), False),
    "i-csmt": ("Chhatrapati Shivaji Terminus (Victoria Terminus).jpg", "cover", (50, 50), True),
    # --- the nationalist memory
    "i-naoroji": ("Dadabhai Naoroji, 1892.jpg", "frame", (50, 40), False),
    "i-jallianwala": ("Jallianwala Bagh, Amritsar 01.jpg", "cover", (50, 50), True),
    "i-jallianwala-memorial": ("Martyr's Memorial Jallianwala Bagh at Amritsar Punjab India.jpg", "pillar", (50, 50), True),
    "i-red-fort": ("Lahori Gate, Red Fort, Delhi, India - September 2014.jpg", "cover", (50, 50), True),
    # --- soldiers of the empire
    "i-cavalry": ("Indian Lancers near Vraignes 1917.jpg", "cover", (50, 50), True),
    "i-troops-burma": ("The War in the Far East- the Burma Campaign 1941-1945 IND4222.jpg", "cover", (50, 50), True),
    "i-troops-burma2": ("INDIAN TROOPS IN BURMA, 1944.jpg", "cover", (50, 50), True),
    # --- Kolkata
    "i-victoria-memorial": ("Victoria Memorial, Kolkata - West facade 01.jpg", "cover", (50, 50), True),
    "i-vm-night": ("Victoria Memorial Kolkata at night.jpg", "cover", (50, 50), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
