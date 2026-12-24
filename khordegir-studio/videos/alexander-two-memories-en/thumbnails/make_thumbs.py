# -*- coding: utf-8 -*-
"""Three documentary covers for Alexander (One Past, Two Memories, Ep 1): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-two-legacies": {"layout": "split", "pics": [("a-bust.jpg", 50, 30), ("pp-columns.jpg", 40, 45)], "lines": ["TWO LEGACIES"], "size": 92},
    "thumb-B-that-man": {"layout": "right", "pics": [("a-bust.jpg", 50, 28)], "lines": ["THAT", "MAN"], "kicker": "Persepolis remembers", "size": 120},
    "thumb-C-iskandar": {"layout": "right", "pics": [("n-enthroned.jpg", 50, 22)], "lines": ["ISKANDAR"], "kicker": "The Persian Alexander", "size": 104},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-two-legacies.jpg")
