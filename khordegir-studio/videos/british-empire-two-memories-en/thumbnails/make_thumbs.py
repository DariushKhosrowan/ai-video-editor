# -*- coding: utf-8 -*-
"""Three documentary covers for British Empire (One Past, Two Memories, Ep 2): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-who-stands-here": {"layout": "split", "pics": [("i-canopy-1952.jpg", 50, 35), ("i-bose-canopy.jpg", 52, 40)], "lines": ["WHO STANDS HERE?"], "size": 84},
    "thumb-B-two-verdicts": {"layout": "right", "pics": [("i-vm-night.jpg", 55, 50)], "lines": ["TWO", "VERDICTS"], "size": 104},
    "thumb-C-1857": {"layout": "right", "pics": [("i-rani.jpg", 50, 40)], "lines": ["1857"], "kicker": "Two names", "size": 150},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-who-stands-here.jpg")
