# -*- coding: utf-8 -*-
"""Partition (One Past, Two Memories, Ep 9) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/partition-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Real pictures only: 1940s photographs (Government of India Photo Division, Pakistan's Ministry of Information, the
British Army's No 9 Army Film & Photographic Unit via the IWM, the Dutch Nationaal Archief) and modern photographs of
monuments, museums, shrines and the border. No picture of the dead or wounded (the riot, train-massacre and Calcutta 1946
photographs on Commons were rejected), no map, no flag image on its own, no collage, no AI. Refugee photographs are
columns on the road, a camp and a museum's model train — none shows violence.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- 1947: the leaders and the hand-over
    "p-nehru-tryst": ('Jawaharlal Nehru delivering his "tryst with destiny" speech.jpg', "cover", (50, 40), True),
    "p-jinnah": ("Jinnah1945.jpg", "pillar", (50, 35), False),
    "p-gandhi-fast": ("Gandhi and Suhrawardy fasting 15 August 1947 in Calcutta 2.jpg", "frame", (50, 50), False),
    "p-jinnah-gandhi": ("Jinnah and Gandhi Bombay 1944.jpg", "cover", (50, 40), True),
    "p-lahore-1940": ("All India Muslim League Lahore Resolution Working Group March 1940.jpg", "frame", (50, 50), False),
    "p-mountbatten": ("Lord Louis Mountbatten, Bestanddeelnr 902-0486.jpg", "pillar", (50, 35), True),
    "p-mb-jinnah": ("Mountbatten Jinnah.jpg", "frame", (50, 50), False),
    "p-control": ("The Emergency Committee Conttrol Romm, Delhi, September 1947.jpg", "cover", (50, 45), True),
    # --- the people who moved (no violence shown)
    "p-columns": ("Columns of refugees from West Punjab.jpg", "frame", (50, 50), False),
    "p-kotla": ("Kotla refugee camp.jpg", "frame", (50, 50), False),
    "p-train-lahore": ("Scene of Migrants Train for Pakistan (Army Museum, Lahore).jpg", "cover", (50, 50), True),
    "p-netaji-nagar": ("Netaji Nagar Narkelbagan.jpg", "cover", (45, 55), True),
    # --- the two memories today
    "p-redfort": ("A still of Red Fort, during the 62nd Independence Day celebrations, in Delhi on August 15, 2008.jpg", "cover", (50, 45), False),
    "p-minar": ("Minar e Pakistan 2021.jpg", "pillar", (50, 40), False),
    "p-minar-night": ("Independence fireworks at Minar-e-Pakistan..jpg", "cover", (50, 45), False),
    "p-museum-amritsar": ("Overall view of the Town Hall- Partition Museum (38938332321).jpg", "cover", (50, 50), True),
    "p-wagah": ('"Lowering of the flag" ceremony @ Wagah Border @ Pakistan (14949690644).jpg', "cover", (50, 50), True),
    # --- what fits neither
    "p-nankana": ("Gurdwara Janam Asthan (151717).jpg", "cover", (50, 50), True),
    "p-kartarpur": ("Gurdwara Darbar Sahib Kartarpur 04.jpg", "cover", (50, 50), True),
    "p-manto": ("Saadat Hasan Manto.jpg", "pillar", (50, 35), False),
    "p-pritam": ("Amrita Pritam-New Delhi-Dec 1969-Pic Ravinder Ravi.jpg", "frame", (50, 50), False),
    "p-shaheed-minar": ("Shaheed Minar, Dhaka, Bangladesh.jpg", "cover", (50, 55), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
