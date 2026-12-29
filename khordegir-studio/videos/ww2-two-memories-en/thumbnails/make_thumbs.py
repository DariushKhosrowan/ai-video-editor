# -*- coding: utf-8 -*-
"""Three documentary covers for World War II (One Past, Two Memories, Ep 3): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = B)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-when-did-it-start": {"layout": "split", "pics": [("w-westerplatte.jpg", 50, 35), ("w-motherland.jpg", 47, 40)], "lines": ["WHEN DID IT START?"], "size": 80},
    "thumb-B-8-may-9-may": {"layout": "right", "pics": [("w-keitel.jpg", 60, 45)], "lines": ["8 MAY", "9 MAY"], "size": 118},
    "thumb-C-whose-memory": {"layout": "right", "pics": [("w-genbaku.jpg", 62, 45)], "lines": ["WHOSE", "MEMORY?"], "size": 104},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-B-8-may-9-may.jpg")
