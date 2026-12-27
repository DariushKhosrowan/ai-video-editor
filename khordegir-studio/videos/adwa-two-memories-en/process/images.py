# -*- coding: utf-8 -*-
"""The Battle of Adwa (One Past, Two Memories, Ep 6) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/adwa-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Real pictures only: 19th-century press engravings and photographs, Ethiopian battle paintings, site photographs, monuments.
No picture of the dead or wounded is used (combat illustrations showing casualties were rejected), and no AI image.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- Adwa: the place, the cross, the cannon
    "a-cross": ("Adua Memorial, or The Folly of Imperialism (3130882917).jpg", "pillar", (50, 50), True),
    "a-mountains": ("Montagne nei dintorni di adua, sede della battaglia del 1896.jpg", "cover", (50, 55), True),
    "a-cannon": ("Musée national d'Ethiopie-Canon de la bataille d'Adwa (2).jpg", "cover", (50, 55), True),
    # --- the battle as Ethiopian painters and the European press showed it
    "a-painting": ("Bataille d'Adoua peinture éthiopienne.jpg", "cover", (45, 50), True),
    "a-painting-detail": ("Detail, \"Battle of Adwa\" (2141834582).jpg", "cover", (50, 45), True),
    "a-petitjournal": ("Menelik - Adoua.jpg", "pillar", (50, 50), True),
    "a-prisoners": ("Prisonniers italiens en Abyssinie.jpg", "pillar", (50, 50), True),
    # --- the protagonists
    "a-menelik": ("Emperor Menelik II.png", "pillar", (50, 40), True),
    "a-taytu": ("Taytu Betul.jpg", "pillar", (50, 45), True),
    "a-crispi": ("Ritratto di Francesco Crispi.jpg", "pillar", (50, 40), False),
    "a-baratieri": ("General Oreste Baratieri.png", "pillar", (50, 40), True),
    "a-alula": ("Alula Engida.jpg", "frame", (50, 50), False),
    "a-mengesha": ("Al campo di Borumieda (1899) Ras Mangascià con la pietra al collo, fa atto di sottomissione al Negus Menelik.jpg", "frame", (50, 50), False),
    # --- 1935–1937: the Fascist 'revenge'
    "a-mussolini": ("Mussolini Monument at Adua.jpg", "cover", (55, 45), True),
    "a-cavalry": ("AO-Etiopia-1936-H-Cavalleria-indigena-verso-Addis-Abeba.jpg", "cover", (50, 50), False),
    "a-obelisk-truck": ("Trasporto della stele.jpg", "cover", (50, 55), True),
    "a-obelisk-rome": ("Ethiopian obelisk in Rome 1960.jpg", "pillar", (50, 50), False),
    "a-obelisk-axum": ("AxumObelisk1.jpg", "pillar", (50, 50), True),
    # --- the pan-African memory and today's state memory
    "a-garvey": ("Marcus Garvey 1924-08-05.jpg", "pillar", (50, 35), True),
    "a-unia": ("UNIA parade in Harlem, 1920.jpg", "frame", (50, 50), False),
    "a-celebration": ("Adua Celebration in Hosanna, Ethiopia - March 2025 (Fukera and Qererto).png", "cover", (50, 45), True),
    "a-statue": ("Menelik II Addis Abeba.jpg", "frame", (50, 50), False),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
