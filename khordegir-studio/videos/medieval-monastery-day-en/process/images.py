# -*- coding: utf-8 -*-
"""Pictures for this episode (Mazda Podcast, calm history): fetch the Wikimedia Commons originals listed in
process/image_jobs.py, crop / pillarbox them to 1920x1080 (and a high-resolution copy in img/hd/ for push-ins and
traverses), give them the series' warm dim grade, and write process/image_meta.json (author, licence, date, URL), from
which img/LICENSES.md is written.

The grade is a Reinhard colour transfer in Lab towards a graded picture of the series (img/<ref>), mixed at `GRADE_MIX`,
so every episode of "Calm Medieval Life" shares one warm, dim look (same method as medieval-christmas-en/process/hd_images.py).

    cd khordegir-studio/videos/<slug> && python3 process/images.py          (needs network once; cached in ~/.cache)
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
IMG = VDIR / "img"
HD = IMG / "hd"
CACHE = Path.home() / ".cache" / "khordegir-commons"
UA = {"User-Agent": "KhordegirStudio/1.0 (https://github.com/DariushKhosrowan/ai-video-editor; Mazda Podcast)"}
GRADE_MIX = 0.75
sys.path.insert(0, str(HERE))
from image_jobs import JOBS  # noqa: E402  name: dict(title, mode, focus, ref, hd, box)


def _get(url: str, binary: bool = False, timeout: int = 120):
    for k in range(7):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
            return data if binary else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                time.sleep(8 * (k + 1))
                continue
            raise
    raise RuntimeError(f"rate-limited: {url}")


def info(title: str, width: int) -> dict:
    q = {"action": "query", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "titles": "File:" + title,
         "format": "json", "iiurlwidth": width}
    p = list(_get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q))["query"]["pages"].values())[0]
    if "imageinfo" not in p:
        raise FileNotFoundError(title)
    return p["imageinfo"][0]


def fetch(title: str, width: int = 3840) -> tuple[Image.Image, dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (urllib.parse.quote(title, safe="")[:150] + f"-{width}")
    meta_f = key.with_suffix(".json")
    if not (key.is_file() and meta_f.is_file()):
        ii = info(title, width)
        url = ii.get("thumburl") if ii.get("width", 0) > width else ii["url"]
        key.write_bytes(_get(url, binary=True, timeout=240))
        meta_f.write_text(json.dumps(ii), encoding="utf-8")
        time.sleep(1.5)
    return Image.open(key).convert("RGB"), json.loads(meta_f.read_text(encoding="utf-8"))


def _to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _from_lab(lab):
    fy = (lab[..., 0] + 16) / 116
    fx, fz = fy + lab[..., 1] / 500, fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = xyz @ M.T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255.0, 0, 255)


def _stats(im):
    s = im.copy()
    s.thumbnail((640, 640))
    a = _to_lab(np.asarray(s, dtype=np.float64)).reshape(-1, 3)
    return a.mean(0), a.std(0) + 1e-6


def grade(src: Image.Image, ref: Image.Image, mix: float = GRADE_MIX) -> Image.Image:
    sm, ss = _stats(src)
    rm, rs = _stats(ref)
    tm, ts = sm + (rm - sm) * mix, ss + (rs - ss) * mix
    arr = np.asarray(src, dtype=np.float64)
    out = np.empty(arr.shape, dtype=np.uint8)
    for y in range(0, src.height, 256):
        out[y:y + 256] = _from_lab((_to_lab(arr[y:y + 256]) - sm) / ss * ts + tm).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def frame(im: Image.Image, W: int, H: int, mode: str, focus=(0.5, 0.45)) -> Image.Image:
    """crop = fill the 16:9 frame around focus (x, y in 0..1); blur = whole picture on a blurred copy of itself."""
    w, h = im.size
    if mode == "blur":
        s = max(W / w, H / h)
        bg = im.resize((int(w * s) + 1, int(h * s) + 1), Image.LANCZOS)
        l, t = (bg.width - W) // 2, (bg.height - H) // 2
        bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(30))
        bg = Image.blend(bg, Image.new("RGB", (W, H), (10, 14, 21)), 0.35)
        f = min(min(W / w, H / h) * 0.94, 1.25)   # never blow a small file up past 1.25x
        fg = im.resize((int(w * f), int(h * f)), Image.LANCZOS)
        bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        return bg
    ar = W / H
    if w / h > ar:
        cw, ch = int(h * ar), h
    else:
        cw, ch = w, int(w / ar)
    l = int(min(max(focus[0] * w - cw / 2, 0), w - cw))
    t = int(min(max(focus[1] * h - ch / 2, 0), h - ch))
    return im.crop((l, t, l + cw, t + ch)).resize((W, H), Image.LANCZOS)


def strip(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def build(name: str, job: dict, meta: dict) -> None:
    im, ii = fetch(job["title"], job.get("width", 3840))
    if job.get("box"):
        im = im.crop(tuple(int(v * (im.width if i % 2 == 0 else im.height)) for i, v in enumerate(job["box"])))
    ref = Image.open(IMG / job.get("ref", "ref-manuscript.jpg") if (IMG / job.get("ref", "")).is_file() else HERE / "grade-refs" / job["ref"]).convert("RGB")
    g = grade(im, ref, job.get("mix", GRADE_MIX))
    mode, focus = job.get("mode", "crop"), tuple(job.get("focus", (0.5, 0.45)))
    if not job.get("hd_only"):
        frame(g, 1920, 1080, mode, focus).save(IMG / f"{name}.jpg", quality=88, optimize=True)
    if job.get("hd") == "full":     # whole picture, long side 3200 (traverses, deep push-ins)
        HD.mkdir(exist_ok=True)
        s = min(1.0, 3200 / max(g.size))
        g.resize((int(g.width * s), int(g.height * s)), Image.LANCZOS).save(HD / f"{name}.jpg", quality=86, optimize=True)
    elif job.get("hd") == "crop":   # 2880x1620 frame (push-ins onto details)
        HD.mkdir(exist_ok=True)
        frame(g, 2880, 1620, mode, focus).save(HD / f"{name}.jpg", quality=86, optimize=True)
    m = ii.get("extmetadata", {})
    meta[name] = {
        "title": job["title"], "url": ii.get("descriptionurl") or "https://commons.wikimedia.org/wiki/File:" + job["title"].replace(" ", "_"),
        "author": strip(m.get("Artist", {}).get("value", "")) or "unknown",
        "licence": strip(m.get("LicenseShortName", {}).get("value", "")) or "?",
        "date": strip(m.get("DateTimeOriginal", {}).get("value", "")),
        "size": [ii.get("width"), ii.get("height")], "hd": job.get("hd", ""), "about": job.get("about", ""),
    }
    print(f"  {name}: {ii.get('width')}x{ii.get('height')} · {meta[name]['licence']} · {meta[name]['author'][:60]}")


if __name__ == "__main__":
    only = set(sys.argv[1:])
    mf = HERE / "image_meta.json"
    meta = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else {}
    for n, j in JOBS.items():
        if only and n not in only:
            continue
        if not only and n in meta and (IMG / f"{n}.jpg").is_file() and (not j.get("hd") or (HD / f"{n}.jpg").is_file()):
            continue  # resumable: finished pictures are kept
        try:
            build(n, j, meta)
        except Exception as e:  # noqa: BLE001
            print(f"  {n}: FAILED {type(e).__name__}: {e}")
        mf.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
