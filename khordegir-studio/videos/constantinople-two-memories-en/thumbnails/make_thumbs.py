# -*- coding: utf-8 -*-
"""Three documentary covers for Constantinople 1453 (One Past, Two Memories, Ep 4): 1280x720 JPG via the series kit (Pillow).
    python3 thumbnails/make_thumbs.py      (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)
Series bible §4: one or two authentic elements, cinematic and restrained, 0–4 words that do not repeat the title; no flags,
maps, arrows or collages; no AI."""
import sys
from pathlib import Path

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

DRAFTS = {
    "thumb-A-conquest-or-fall": {"layout": "split", "pics": [("c-mehmed.jpg", 50, 38), ("c-constantine.jpg", 50, 35)], "lines": ["CONQUEST OR FALL?"], "size": 80},
    "thumb-B-three-lives": {"layout": "right", "pics": [("c-sophia.jpg", 55, 50)], "lines": ["THREE", "LIVES"], "size": 110},
    "thumb-C-29-may": {"layout": "right", "pics": [("c-theophilos.jpg", 50, 45)], "lines": ["29 MAY"], "kicker": "1453", "size": 130},
}

if __name__ == "__main__":
    K.make_thumbnails(V, DRAFTS, "thumb-A-conquest-or-fall.jpg")
