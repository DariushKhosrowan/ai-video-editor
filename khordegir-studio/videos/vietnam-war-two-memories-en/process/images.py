# -*- coding: utf-8 -*-
"""The Vietnam War (One Past, Two Memories, Ep 5) — the pictures: Wikimedia Commons originals, graded by the series kit
(playlists/one-past-two-memories-kit/series_kit.py) into img/ (1920x1080) and img/hd/ (traverses, push-ins).

    cd khordegir-studio/videos/vietnam-war-two-memories-en && python3 process/images.py [names…]   (network once; cached)

Kinds: cover = 16:9 crop around focus; pillar = tall page on a blurred backdrop; frame = small picture shown whole.
Wartime pictures are US government record photographs (public domain); no picture of the dead or wounded is used.
"""
import sys
from pathlib import Path

VDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(VDIR.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

JOBS = {
    # --- the Wall, Washington
    "v-wall": ("Vietnam Veterans Memorial reflection.jpg", "cover", (50, 50), True),
    "v-wall2": ("Vietnam Veterans Memorial at National Mall & Memorial Parks (54538f0b-3c52-4dcc-ae2a-5f10be9ec39c).jpg", "cover", (50, 50), True),
    "v-rubbings": ("US Navy 030616-N-9593R-145 Visitors to the Vietnam Veterans Memorial Wall, take rubbings of names.jpg", "cover", (50, 45), False),
    "v-dedication": ("Dedication of Vietnam Veterans Memorial 1982 DF-ST-84-11922.JPEG", "cover", (50, 45), True),
    "v-name-1982": ("Visitors photograph a name engraved on the face of the Vietnam Veterans Memorial on the day before its dedication - DPLA - 93667ae2b864da12b7ea7fa4a8dfefe7.jpeg", "cover", (50, 45), True),
    "v-tracing": ("Ceremony honoring Vietnam War veterans at the Vietnam Veterans Memorial in Washington, March 29, 2025 - 3.jpg", "cover", (50, 40), True),
    # --- the war, in record photographs
    "v-hueys": ("UH-1D helicopters in Vietnam 1966.jpg", "cover", (50, 50), True),
    "v-ranchhand": ("Defoliation agent spraying.jpg", "cover", (50, 50), True),
    "v-arvn": ("An ARVN outpost on the My Chanh Line, May 1972.jpg", "cover", (50, 45), False),
    "v-protest": ("Vietnam War protestors at the March on the Pentagon.jpg", "pillar", (50, 45), True),
    "v-trail": ("HoChiMinhTrail002.jpg", "frame", (50, 50), False),
    # --- 30 April 1975 and after
    "v-overboard": ("RVNAF UH-1 is pushed overboard from USS Blue Ridge.jpg", "cover", (50, 50), False),
    "v-boats1975": ("Boatloads of Vietnamese refugees approach the US fleet.jpg", "cover", (50, 50), False),
    "v-boatpeople": ("35 Vietnamese boat people.JPEG", "pillar", (50, 50), True),
    "v-palace": ("20190923 Independence Palace-1.jpg", "cover", (50, 55), True),
    # --- the Vietnamese state's memory
    "v-mausoleum": ("2012.01.25 Hanoi, Ho Chi Minh-Mausoleum.jpg", "cover", (50, 50), True),
    "v-truongson": ("Truong Son National Cemetery - panoramio.jpg", "cover", (50, 50), False),
    "v-museum": ("Bảo tàng chứng tích chiến tranh, tp Ho chi minh vietnam, vo Van tan - panoramio.jpg", "cover", (50, 50), True),
    # --- Laos and the Hmong
    "v-longtieng": ("Landing view of LS-20A airfield at Long Tieng, Laos, circa in 1970 (230108-F-IO108-003).JPG", "frame", (50, 50), False),
    "v-plain": ("Plain of jars (12847458614).jpg", "cover", (50, 50), True),
    "v-laos-memorial": ("A ceremony honoring Hmong and Lao combat veterans at the memorial tree and plaque in Arlington National Cemetery (17068944694).jpg", "cover", (50, 45), True),
}

if __name__ == "__main__":
    K.build_images(VDIR, JOBS, sys.argv[1:] or None)
