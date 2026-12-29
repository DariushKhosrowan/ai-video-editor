# -*- coding: utf-8 -*-
"""Three documentary covers for the Vietnam War (One Past, Two Memories, Ep 5): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-whose-war": {"layout": "split", "pics": [("v-wall2.jpg", 50, 55), ("v-mausoleum.jpg", 50, 50)], "lines": ["WHOSE WAR?"], "size": 96},
    "thumb-B-black-april": {"layout": "right", "pics": [("v-boatpeople.jpg", 50, 45)], "lines": ["BLACK", "APRIL"], "size": 118},
    "thumb-C-who-is-missing": {"layout": "right", "pics": [("v-wall.jpg", 45, 50)], "lines": ["WHO IS", "MISSING?"], "size": 104},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-whose-war.jpg")
