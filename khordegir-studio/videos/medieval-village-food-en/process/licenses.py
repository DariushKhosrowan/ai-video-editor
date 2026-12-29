# -*- coding: utf-8 -*-
"""Write ../img/LICENSES.md for this episode: every picture and clip in img/ with source, author, licence, date and origin.

* Pictures and clips shared with an earlier episode of the playlist are logged exactly as there (entries copied from
  `SHARED_FROM`'s img/LICENSES.md, so the wording stays one source of truth).
* New pictures come from process/image_meta.json (written by process/images.py from the Commons record), plus the
  `about` line of process/image_jobs.py (what the picture shows, its date and where it is kept).

    cd khordegir-studio/videos/<slug> && python3 process/licenses.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
IMG = VDIR / "img"
SHARED_FROM = ["medieval-christmas-en"]   # earlier episodes whose pictures this one reuses
sys.path.insert(0, str(HERE))
from image_jobs import JOBS  # noqa: E402

HEAD = """# Image licences

All files graded by Mazda Podcast (warm dim grade, 16:9 crop or blurred-backdrop pillarbox). CC BY-SA derivatives stay CC BY-SA.
Each entry: file — Commons title · author · licence · source URL, then **Date** and **Origin** (manuscript / collection / place).
Pictures shared with earlier episodes of the playlist "Calm Medieval Life | History for Bedtime" are logged as there.
Many artworks are Flemish, French or Italian (the best-preserved pictures of the period); they are used as mood pictures for
an English village and no beat claims they show England unless the narration says so.
"""


def shared_entries() -> dict:
    out = {}
    for ep in SHARED_FROM:
        f = VDIR.parent / ep / "img" / "LICENSES.md"
        if not f.is_file():
            continue
        cur = None
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^- `([^`]+)`", line)
            if m:
                cur = m.group(1)
                out.setdefault(cur, [])
                out[cur] = [line]
            elif cur and line.startswith("  ") and line.strip():
                out[cur].append(line)
            else:
                cur = None
    return out


def main() -> None:
    meta = json.loads((HERE / "image_meta.json").read_text(encoding="utf-8")) if (HERE / "image_meta.json").is_file() else {}
    shared = shared_entries()
    files = sorted(p.relative_to(IMG).as_posix() for p in IMG.rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webm"))
    L = [HEAD, "## Pictures and clips", ""]
    missing = []
    for rel in files:
        name = Path(rel).stem
        if rel in shared:
            L += shared[rel]
            continue
        if name in meta:
            m = meta[name]
            kind = {"full": "whole picture, long side up to 3200 px", "crop": "2880x1620 frame"}.get(m.get("hd", ""), "")
            what = f"high-resolution version of `{name}.jpg` ({kind}) — " if rel.startswith("hd/") else ""
            L.append(f"- `{rel}` — {what}{m['title']} · {m['author']} · {m['licence']} · {m['url']}")
            L.append(f"  - **Date:** {m.get('date') or 'see source'} · **Origin:** {JOBS.get(name, {}).get('about', '')}")
            continue
        missing.append(rel)
    if missing:
        L += ["", "## Not yet logged", ""] + [f"- `{x}`" for x in missing]
        print("NOT LOGGED:", ", ".join(missing))
    (IMG / "LICENSES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"img/LICENSES.md: {len(files) - len(missing)} files logged")


if __name__ == "__main__":
    main()
