# -*- coding: utf-8 -*-
"""Three documentary covers for the Battle of Adwa (One Past, Two Memories, Ep 6): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-victory-or-shame": {"layout": "split", "pics": [("a-menelik.jpg", 50, 30), ("a-baratieri.jpg", 50, 30)], "lines": ["VICTORY OR SHAME?"], "size": 92},
    "thumb-B-we-must-not-forget": {"layout": "right", "pics": [("a-cross.jpg", 50, 40)], "lines": ["WE MUST", "NOT FORGET"], "size": 80},
    "thumb-C-the-stone-came-home": {"layout": "right", "pics": [("a-obelisk-axum.jpg", 50, 40)], "lines": ["THE STONE", "CAME HOME"], "size": 100},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-victory-or-shame.jpg")
