# -*- coding: utf-8 -*-
"""Constantinople 1453 (One Past, Two Memories, Ep 4) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/constantinople-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Paintings of the siege are later imaginings (15th-century French miniatures; Zonaro c. 1900; Theophilos 20th c.), labelled as such.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- the walls and the siege
    "c-walls": ("Theodosian Walls of Constantinople, Istanbul (1991).jpg", "cover", (50, 50), True),
    "c-walls2": ("Theodosian Walls of Constantinople, Istanbul (37874293302).jpg", "cover", (50, 50), True),
    "c-tavernier": ("Le siège de Constantinople (1453) by Jean Le Tavernier after 1455.jpg", "pillar", (50, 45), True),
    # --- the two rulers
    "c-mehmed": ("Bellini, Gentile - Portrait of Mehmed II - National Gallery, London.jpg", "pillar", (50, 40), True),
    "c-mehmed-rose": ("Bust Portrait of Sultan Mehmed II, polychrome painting, ca. 1478–81. Bifolio fols. 144r–145v (TSMK, H. 2153).jpg", "pillar", (50, 45), False),
    "c-constantine": ("Constantine XI Palaiologos miniature (color corrected).png", "frame", (50, 40), False),
    "c-constantine-statue": ("Constantine Palaeologos.JPG", "frame", (50, 40), False),
    # --- later imaginings
    "c-zonaro": ("Zonaro GatesofConst.jpg", "pillar", (50, 45), False),
    "c-theophilos": ("Theophilos Hatzimihail Constantine Palaeologus 1929.jpg", "cover", (50, 50), True),
    # --- Hagia Sophia
    "c-sophia": ("Hagia Sophia Mars 2013.jpg", "cover", (50, 50), True),
    "c-sophia2": ("Hagia Sophia February 2013 02.jpg", "cover", (50, 50), True),
    "c-sophia-dome": ("Hagia Sophia Interior Panorama.jpg", "cover", (50, 45), True),
    "c-sophia-mosque": ("IMG Hagia Sophia interior more Muslim elements.jpg", "pillar", (50, 50), True),
    # --- Mystras
    "c-mystras": ("View of the hillside of Mystras from the modern town on May 15, 2019.jpg", "cover", (50, 50), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
