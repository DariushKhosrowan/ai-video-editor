# -*- coding: utf-8 -*-
"""Three documentary covers for Genghis Khan (One Past, Two Memories, Ep 8): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI. A is a landscape composition (Ep 6: portrait split; Ep 7: single object)."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-whose-hero": {"layout": "right", "pics": [("g-statue.jpg", 8, 35)], "lines": ["WHOSE", "HERO?"], "size": 130},
    "thumb-B-emperor-taizu": {"layout": "right", "pics": [("g-mausoleum.jpg", 50, 45)], "lines": ["EMPEROR", "TAIZU"], "size": 104},
    "thumb-C-punishment-of-god": {"layout": "right", "pics": [("g-juvayni.jpg", 50, 40)], "lines": ["PUNISHMENT", "OF GOD"], "size": 84},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-whose-hero.jpg")
