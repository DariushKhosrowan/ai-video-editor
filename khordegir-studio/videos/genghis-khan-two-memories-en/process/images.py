# -*- coding: utf-8 -*-
"""Genghis Khan (One Past, Two Memories, Ep 8) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/genghis-khan-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Real pictures only: a 14th-century court portrait, Persian manuscript paintings (14th–15th century), a Ming-tradition
printed page of the Secret History, a Yuan-period iron passport, an 1818 oil portrait, and photographs of monuments,
museums and sites. No picture of the dead or wounded (the battle and massacre miniatures of the Jami' al-tawarikh and the
16th-century Russian chronicle miniature of the Ugra stand-off were rejected), no map, no flag, no banknote image, no AI.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- the man and the record
    "g-portrait": ("YuanEmperorAlbumGenghisPortrait.jpg", "pillar", (50, 40), True),
    "g-enthroned": ("Temüjin proclaimed as Genghis Khan in 1206 Jami' al-tawarikh manuscript.jpg", "pillar", (50, 40), True),
    "g-kublai": ("YuanEmperorAlbumKhubilaiPortrait.jpg", "pillar", (50, 40), True),
    "g-secret": ("Secret history.jpg", "pillar", (50, 40), False),
    "g-birthplace": ("Delun-Boldog 2.JPG", "pillar", (50, 50), True),
    # --- the Mongolian memory today
    "g-statue": ("Genghis Khan Equestrian Statue.jpg", "cover", (50, 45), True),
    "g-steppe": ("Genghis Khan and Mongolian steppe.jpg", "cover", (60, 55), True),
    "g-palace": ("Monument to Genghis Khan.jpg", "cover", (50, 50), True),
    "g-airport": ("Chinggis Khaan International Airport from carpark.jpg", "cover", (50, 50), True),
    "g-museum-ub": ("Chinggis Khaan National Museum 2023.jpg", "cover", (50, 45), True),
    # --- the Chinese memory
    "g-mausoleum": ("成吉思汗陵2021.jpg", "cover", (50, 55), True),
    "g-mausoleum-hall": ("伊金霍洛 成吉思汗陵景区之陵宫 01.jpg", "cover", (50, 50), True),
    "g-hohhot": ("Inner Mongolia Museum 2017 A.jpg", "cover", (50, 50), True),
    "g-paiza": ("八思巴文鐡牌-Safe Conduct Pass (Paiza) with Inscription in Phakpa Script MET DT7051.jpg", "pillar", (50, 50), True),
    # --- Persian and Russian memories
    "g-juvayni": ("Ata-Malik Juvayni.jpg", "pillar", (50, 50), False),
    "g-bukhara": ("Genghis Khan's sermon to the people of Bukhara.jpg", "pillar", (50, 50), True),
    "g-merchants": ("Genghis Khan with Persian merchants. (Bibliothèque nationale de France, Supplément Persan 1443 f.76v).jpg", "pillar", (50, 50), False),
    "g-merv": ("Mausoleum of Sultan Sanjar with Camel (42400295421).jpg", "cover", (55, 55), True),
    "g-rashid-book": ("Presentation of the book, folio 6 (Bibliothèque nationale de France, Supplément Persan 1113).jpg", "frame", (50, 50), False),
    "g-quriltay": ("Folio 20 verso. The quriltay of Mongol princes prior to the Russian campaign of 634 (1236 CE).jpg", "frame", (50, 50), False),
    "g-karamzin": ("Karamzin by Tropinin (1818, Tretyakov gallery).jpg", "pillar", (50, 35), False),
    # --- Nantes
    "g-nantes": ("Le château de Nantes sous la neige.jpg", "cover", (50, 45), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
