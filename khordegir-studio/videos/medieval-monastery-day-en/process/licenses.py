# -*- coding: utf-8 -*-
"""Complete ../img/LICENSES.md: the table written by `khordegir generate` (managed block, from generate.yaml) stays as it
is; this script (re)writes the section after it for the high-resolution versions in img/hd/ (process/images.py,
image_meta.json) and the muted PD/CC clips in img/clips/ (shared with medieval-christmas-en, logged exactly as there).

    cd khordegir-studio/videos/medieval-monastery-day-en && python3 process/licenses.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
SHARED_FROM = HERE.parent.parent / "medieval-christmas-en" / "img" / "LICENSES.md"
MARK = "\n## High-resolution versions and clips (process/licenses.py)\n"
sys.path.insert(0, str(HERE))
from image_jobs import JOBS  # noqa: E402


def shared() -> dict:
    out, cur = {}, None
    for line in SHARED_FROM.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- `([^`]+)`", line)
        if m:
            cur = m.group(1)
            out[cur] = [line]
        elif cur and line.startswith("  ") and line.strip():
            out[cur].append(line)
        else:
            cur = None
    return out


def main() -> None:
    lic = IMG / "LICENSES.md"
    base = lic.read_text(encoding="utf-8").split(MARK)[0].rstrip() + "\n"
    meta = json.loads((HERE / "image_meta.json").read_text(encoding="utf-8"))
    sh = shared()
    L = [MARK.strip(), "",
         "Larger copies of pictures already listed above, for the calm cinema's push-ins and traverses (same Commons files,"
         " same licences), and the four muted clips shared with episode 1.", ""]
    for p in sorted((IMG / "hd").glob("*.jpg")):
        m = meta[p.stem]
        L.append(f"- `hd/{p.name}` — high-resolution version of `{p.stem}.jpg` · {m['title']} · {m['author']} · {m['licence']} · {m['url']}")
        L.append(f"  - **Date / origin:** {m.get('date') or 'see source'} · {JOBS.get(p.stem, {}).get('about', '')}")
    for p in sorted((IMG / "clips").glob("*.webm")):
        L += sh[f"clips/{p.name}"]
    lic.write_text(base + "\n" + "\n".join(L) + "\n", encoding="utf-8")
    print("img/LICENSES.md: hd", len(list((IMG / 'hd').glob('*.jpg'))), "clips", len(list((IMG / 'clips').glob('*.webm'))))


if __name__ == "__main__":
    main()
