# -*- coding: utf-8 -*-
"""Higher-resolution versions of the episode's pictures for the calm cinema camera (push-ins, traverses).

The 1920x1080 files in ../img/ go soft past ~1.1x zoom, so the calm rig (stage/calm.js) caps their zoom by their own
resolution. For the beats that push in onto a detail or traverse a whole painting, this script rebuilds the picture
from the Wikimedia Commons original (same files as img/LICENSES.md, plus Bruegel's Census at Bethlehem) at a larger
size into ../img/hd/, and matches the colour to the episode's warm dim grade (mean/std transfer in Lab from the graded
1920 file, or from a named reference for new pictures).

    cd khordegir-studio/videos/medieval-christmas-en && python3 process/hd_images.py      (needs network once; cached)
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
OUT = IMG / "hd"
CACHE = Path.home() / ".cache" / "khordegir-commons"
UA = {"User-Agent": "KhordegirStudio/1.0 (Mazda Podcast; dariushkhosrovan@gmail.com)"}

# name: (Commons title, request width or 0 = original, kind, grade reference in img/, options)
#   kind full   = whole picture, long side ~3200 (traverses / push-ins)
#   kind pillar = tall manuscript page on a 2880x1620 blurred backdrop (like the 1920 files). Not used now: the
#                 Très Riches Heures miniatures on Commons are only ~1000–1400 px high, so the 1920 files already show
#                 them at native size; those beats keep a modest zoom instead.
#   kind crop   = 2880x1620 crop matched to the framing of the existing 1920 file
JOBS = {
    "wm-bruegel-hunters-full": ("Pieter Bruegel the Elder - Hunters in the Snow (Winter) - Google Art Project.jpg", 3840, "full", "wm-bruegel-hunters.jpg", {}),
    "wm-bruegel-census-full": ("Pieter Bruegel the Elder - The Numbering at Bethlehem - Google Art Project.jpg", 3840, "full", "wm-bruegel-hunters.jpg", {}),
    "wm-trh-january-page": ("Les Très Riches Heures du duc de Berry Janvier-2.jpg", 0, "full", "wm-trh-january.jpg", {"long": 2700}),
    "wm-penshurst-hall": ("In the Baron's Hall at Penshurst Place - geograph.org.uk - 5460448.jpg", 0, "crop", "wm-penshurst-hall.jpg", {}),
    "wm-ivy-frost": ("Hedera helix mit Reif Pernegg 20170128 01.jpg", 3840, "crop", "wm-ivy-frost.jpg", {}),
    "wm-bayleaf": ("Bayleaf Farmstead, Weald ^ Downland Museum - geograph.org.uk - 7005028.jpg", 0, "crop", "wm-bayleaf.jpg", {}),
}


def fetch(title: str, width: int) -> Image.Image:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (urllib.parse.quote(title, safe="")[:150] + f"-{width}.jpg")
    if not key.is_file():
        q = {"action": "query", "prop": "imageinfo", "iiprop": "url|size", "titles": "File:" + title, "format": "json"}
        if width:
            q["iiurlwidth"] = width
        req = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q), headers=UA)
        ii = list(json.load(urllib.request.urlopen(req, timeout=60))["query"]["pages"].values())[0]["imageinfo"][0]
        url = ii.get("thumburl") if width else ii["url"]
        key.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read())
    return Image.open(key).convert("RGB")


def _to_lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _from_lab(lab: np.ndarray) -> np.ndarray:
    fy = (lab[..., 0] + 16) / 116
    fx, fz = fy + lab[..., 1] / 500, fy - lab[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = xyz @ M.T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255.0, 0, 255)


def lab_stats(im: Image.Image):
    small = im.copy()
    small.thumbnail((640, 640))
    a = _to_lab(np.asarray(small, dtype=np.float64)).reshape(-1, 3)
    return a.mean(0), a.std(0) + 1e-6


def grade_like(src: Image.Image, ref: Image.Image, region=None, ref_region=None) -> Image.Image:
    """Reinhard colour transfer in Lab: src takes ref's mean/std (the episode's warm dim grade)."""
    sm, ss = lab_stats(src if region is None else src.crop(region))
    rm, rs = lab_stats(ref if ref_region is None else ref.crop(ref_region))
    out = np.empty((src.height, src.width, 3), dtype=np.uint8)
    arr = np.asarray(src, dtype=np.float64)
    for y in range(0, src.height, 256):  # in strips (big pictures)
        lab = (_to_lab(arr[y:y + 256]) - sm) / ss * rs + rm
        out[y:y + 256] = _from_lab(lab).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def match_crop(orig: Image.Image, ref: Image.Image) -> tuple[int, int, int, int]:
    """Where the reference picture sits in the original (coarse SSD search over scale and position)."""
    gw = 96
    ar = ref.width / ref.height
    r = np.asarray(ref.convert("L").resize((gw, round(gw / ar))), dtype=np.float64)
    r = (r - r.mean()) / (r.std() + 1e-6)
    best = (1e18, None)
    W, H = orig.size
    for frac in np.linspace(0.55, 1.0, 19):  # crop width as a fraction of the original width
        cw = W * frac
        ch = cw / ar
        if ch > H:
            continue
        sc = gw / cw
        small = np.asarray(orig.convert("L").resize((max(gw, int(W * sc)), max(1, int(H * sc)))), dtype=np.float64)
        hh, ww = r.shape
        for y in range(0, small.shape[0] - hh + 1, 1):
            for x in range(0, small.shape[1] - ww + 1, 1):
                p = small[y:y + hh, x:x + ww]
                p = (p - p.mean()) / (p.std() + 1e-6)
                d = float(((p - r) ** 2).mean())
                if d < best[0]:
                    best = (d, (int(x / sc), int(y / sc), int(x / sc + cw), int(y / sc + ch)))
    return best[1]


def build(name: str) -> Path:
    title, width, kind, refname, opt = JOBS[name]
    orig = fetch(title, width)
    ref = Image.open(IMG / refname).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    if kind == "full":
        long = opt.get("long", 3200)
        s = long / max(orig.size)
        im = orig.resize((round(orig.width * s), round(orig.height * s)), Image.LANCZOS)
        out = grade_like(im, ref)
    elif kind == "pillar":
        W, H = 2880, 1620
        # the 1920 file shows the page's miniature at 1080 px high: find that framing in the original
        g = np.asarray(ref.convert("L"), dtype=np.float64)
        cols = np.where(np.abs(np.diff(g, axis=1)).mean(0) > 2.2)[0]
        c0, c1 = (int(cols[0]), int(cols[-1]) + 1) if len(cols) else (ref.width // 4, 3 * ref.width // 4)
        orig = orig.crop(match_crop(orig, ref.crop((c0, 0, c1, ref.height))))
        s = H / orig.height
        page = orig.resize((round(orig.width * s), H), Image.LANCZOS)
        cs = max(W / orig.width, H / orig.height)
        back = orig.resize((round(orig.width * cs), round(orig.height * cs)), Image.LANCZOS)
        bx, by = (back.width - W) // 2, (back.height - H) // 2
        back = back.crop((bx, by, bx + W, by + H)).filter(ImageFilter.GaussianBlur(48))
        back = Image.eval(back, lambda v: int(v * 0.42))
        back.paste(page, ((W - page.width) // 2, 0))
        x0 = (W - page.width) // 2
        out = grade_like(back, ref, region=(x0, 0, x0 + page.width, H), ref_region=(c0 + 8, 8, c1 - 8, ref.height - 8))
    else:
        box = match_crop(orig, ref)
        im = orig.crop(box).resize((2880, 1620), Image.LANCZOS)
        out = grade_like(im, ref)
    dst = OUT / f"{name}.jpg"
    out.save(dst, quality=86, optimize=True, progressive=True)
    return dst


if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    for n in names:
        p = build(n)
        print(p.relative_to(HERE.parent), Image.open(p).size, f"{p.stat().st_size // 1024} KB")
