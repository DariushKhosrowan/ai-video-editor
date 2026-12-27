# -*- coding: utf-8 -*-
"""Three documentary covers for the Vikings (One Past, Two Memories, Ep 7): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-no-horns": {"layout": "right", "pics": [("v-gjermundbu.jpg", 50, 22)], "lines": ["NO", "HORNS"], "size": 130},
    "thumb-B-sons-of-the-north": {"layout": "right", "pics": [("v-oseberg-head.jpg", 45, 40)], "lines": ["SONS OF", "THE NORTH"], "size": 96},
    "thumb-C-raiders": {"layout": "right", "pics": [("v-uha-galley.jpg", 50, 55)], "lines": ["RAIDERS?"], "size": 110},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-no-horns.jpg")
