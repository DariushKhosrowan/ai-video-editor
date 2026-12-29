# -*- coding: utf-8 -*-
"""Alexander (One Past, Two Memories, Ep 1) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/alexander-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- Alexander and Darius
    "a-bust": ("Alexander the Great Ny Carlsberg Glyptotek IN574 n1.jpg", "pillar", (50, 40), True),
    "a-mosaic": ("Alexander and Bucephalus - Battle of Issus mosaic - Museo Archeologico Nazionale - Naples BW.jpg", "cover", (50, 40), True),
    "a-darius-detail": ("Detail of Darius from the Alexander Mosaic.jpg", "cover", (50, 35), True),
    "a-fire": ("Georges-Antoine Rochegrosse Incendie de Persepolis 1890.jpg", "pillar", (50, 50), False),
    # --- Persepolis and Pasargadae
    "pp-terrace": ("Persépolis, Irán, 2016-09-24, DD 01.jpg", "cover", (50, 55), True),
    "pp-columns": ("Persépolis, Irán, 2016-09-24, DD 26.jpg", "cover", (50, 50), True),
    "pp-hall": ("Persépolis, Irán, 2016-09-24, DD 37.jpg", "cover", (50, 50), True),
    "pp-gate": ("Gate of All Nations, Persepolis, Iran.jpg", "cover", (50, 45), True),
    "pp-xerxes-palace": ("Palace of Xerxes, Persepolis.jpg", "cover", (50, 50), True),
    "pp-tachara": ("2018-09-21 Iran, Persepolis, Tachara (from the southeast).jpg", "cover", (50, 50), True),
    "pp-apadana": ("View 14 - Persepolis. Relief of Apadana.jpg", "cover", (50, 50), True),
    "pp-ruins-sepia": ("Ruins of Persepolis (10466472433).jpg", "cover", (50, 50), True),
    "pp-veduta": ("Veduta generale di Persepolis presa dalla Montagna MET DP163279.jpg", "cover", (50, 55), True),
    "pp-flandin": ("Persepolis , view the ruins 5 by Eugène Flandin.jpg", "frame", (50, 50), False),
    "pp-pasini": ("Alberto PASINI Persepolis 1856.jpg", "frame", (50, 50), False),
    "c-tomb": ("Pasargadae, Irán, 2016-09-24, DD 01.jpg", "cover", (50, 55), True),
    # --- Greek writers and the Greek memory
    "g-herodotus": ("Bust of Herodotus in Palazzo Massimo (Rome).JPG", "pillar", (50, 40), True),
    "g-isocrates": ("Antieke buste van Isocrates, RP-P-OB-41.692.jpg", "pillar", (50, 40), True),
    "g-xenophon": ("Xenophon bust.jpg", "frame", (50, 40), False),
    "g-romance": ("Byzantine Alexander Romance Vraka.JPG", "pillar", (50, 50), True),
    "g-codex": ("Byzantine Greek Alexander Manuscript 171.JPG", "pillar", (50, 50), True),
    "g-thessaloniki": ("Equestrian statue of Alexander the Great in Thessaloniki.jpg", "cover", (50, 45), True),
    # --- the Zoroastrian priests
    "z-avesta": ("Bodleian J2 fol 175 Y 28 1.jpg", "frame", (50, 50), False),
    "z-fire": ("Templo zoroastrista, Yazd, Irán, 2016-09-21, DD 45.jpg", "cover", (50, 50), True),
    # --- Iskandar of the poets
    "s-dara": ("The Murder of Dara by his Viziers, folio from a manuscript of The Book of Kings (Shahnameh) of Firdausi, Iran, Shiraz, dated 1494.jpg", "pillar", (50, 50), False),
    "s-brahmins": ("\"Iskandar in the Presence of the Brahmins\", Folio from a Shahnama (Book of Kings) of Firdausi MET DP108579.jpg", "pillar", (50, 50), True),
    "s-funeral": ("\"The Funeral of Iskandar\", Folio from a Shahnama (Book of Kings) MET DP108581.jpg", "pillar", (50, 50), True),
    "s-wall": ("Iskandar Builds a Wall against Gog and Magog. Inscribed Ali Asghar. Qazvin, Shahnama of Firdawsi 1576-77.jpg", "pillar", (50, 50), False),
    "n-enthroned": ("Nizami Ganjavi - Alexander the Great Enthroned at Persepolis - Google Art Project crop.jpg", "pillar", (50, 40), True),
    "n-hermit": ("Alexander and the Hermit, from Nizami's Iskandarnama, 1494-95, by Behzad. British Library OR.6810 Folio 273R.jpg", "pillar", (50, 50), True),
    "n-philosophers": ("Nizami Ganjavi - Alexander the Great and the Seven Philosophers - Walters W610345A - miniature.jpg", "frame", (50, 50), False),
    "f-tomb": ("Tomb of Ferdowsi Tus, Iran.jpg", "cover", (50, 50), True),
    # --- the Babylonian witness
    "b-diary": ("Astronomical Diary 331 330 BC BM 36761.jpg", "pillar", (50, 50), False),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
