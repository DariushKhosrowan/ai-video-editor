# -*- coding: utf-8 -*-
"""Persepolis, the pay slips of the palace (Ep 3) — the pictures. Downloads each Wikimedia Commons original once (cached), makes
  img/<name>.jpg      1920x1080 (cover crop around `focus`, or a tall picture on a blurred backdrop = "pillar")
  img/hd/<name>.jpg   long side 3200 for wide paintings (traverses, push-ins onto details), when the original is big enough
graded to the channel's warm dim look (Lab mean/std transfer towards the reference picture, blended), and writes
img/licences.json (author, licence, date, URL from the Commons record) used to build img/LICENSES.md.

    cd khordegir-studio/videos/day-persepolis-en && python3 process/images.py [names…]   (network once; cached)

Kinds: "cover" = 16:9 crop around `focus`; "pillar" = tall page on a blurred backdrop; "frame" = a small or wide
picture shown whole (at most 1.25x its own pixels) on a blurred backdrop, so codex vignettes stay sharp.
"""
from __future__ import annotations

import json, re, sys, time, urllib.parse, urllib.request, html
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
VDIR = HERE.parent
IMG = VDIR / "img"
HD = IMG / "hd"
CACHE = Path.home() / ".cache" / "khordegir-commons"
UA = {"User-Agent": "KhordegirStudio/1.0 (https://github.com/DariushKhosrowan/ai-video-editor; Mazda Podcast)"}
REF = VDIR.parent / "medieval-christmas-en" / "img" / "wm-bodley-feast.jpg"   # the channel's warm dim grade
GRADE = 0.6   # how far to move towards the reference grade (frescoes keep some of their own colour)

# name: (Commons title, kind, focus (x%, y%) for the cover crop, hd)
JOBS = {
    # --- the tablets (real Persepolis Fortification / Achaemenid Elamite tablets; PF 1224, 1318, 2067, 1795 themselves have no free photo)
    "pp-tablet-oi": ("Persepolis clay tablet.jpg", "frame", (50, 50), False),
    "pp-tablet-2": ("Persepolis tablet.jpg", "frame", (50, 50), False),
    "pp-tablet-seal": ("PTF 1208-101.jpg", "pillar", (50, 50), False),
    "pp-tablet-marq": ("Tablilla con inscripción cuneiforme en lengua elamita. Período aqueménida (559-331 a. C.) - MARQ.jpg", "cover", (50, 50), True),
    "pp-tablet-box": ("Persepolis Fortification Archive Tablets.jpg", "cover", (50, 50), True),
    "pp-daric": ("Monnaie - Darique, Or, Sardes, Lydie - btv1b84790906 (1 of 2).jpg", "frame", (50, 50), False),
    # --- the reliefs
    "pp-apadana-1880s": ("View 12 - Persépolis. Relief de l'Apadana.jpg", "cover", (50, 50), True),
    "pp-apadana-view14": ("View 14 - Persepolis. Relief of Apadana.jpg", "cover", (50, 50), True),
    "pp-procession-met": ("Processione sulla facciata della grande scala MET DP163257.jpg", "cover", (50, 50), True),
    "pp-guards": ("Persepolis apadana stairs guards.jpg", "cover", (50, 45), True),
    "pp-tree": ("Persepolis apadana stairs tree.jpg", "pillar", (50, 50), True),
    "pp-delegates": ("Persepolis stairs of the Apadana relief02.JPG", "cover", (50, 45), True),
    "pp-bearers": ("Persépolis, Irán, 2016-09-24, DD 43.jpg", "cover", (50, 50), True),
    "pp-rows": ("Persépolis, Irán, 2016-09-24, DD 49.jpg", "cover", (50, 50), True),
    "pp-face": ("Persépolis, Irán, 2016-09-24, DD 52.jpg", "pillar", (50, 50), True),
    "pp-horse": ("Persépolis, Irán, 2016-09-24, DD 22.jpg", "pillar", (50, 50), True),
    "pp-guards-two": ("Persépolis, Irán, 2016-09-24, DD 20.jpg", "pillar", (50, 50), True),
    "pp-lionbull": ("Persépolis, Irán, 2016-09-24, DD 23.jpg", "cover", (50, 50), True),
    "pp-hadish": ("Hadish stairs, Persepolis 046 (8497544575).jpg", "cover", (50, 55), True),
    # --- the place
    "pp-terrace": ("Persépolis, Irán, 2016-09-24, DD 01.jpg", "cover", (50, 55), True),
    "pp-columns": ("Persépolis, Irán, 2016-09-24, DD 26.jpg", "cover", (50, 50), True),
    "pp-hall": ("Persépolis, Irán, 2016-09-24, DD 37.jpg", "cover", (50, 50), True),
    "pp-griffin": ("Persépolis, Irán, 2016-09-24, DD 30.jpg", "cover", (50, 45), True),
    "pp-tachara": ("2018-09-21 Iran, Persepolis, Tachara (from the southeast).jpg", "cover", (50, 50), True),
    "pp-xerxes-palace": ("Palace of Xerxes, Persepolis.jpg", "cover", (50, 50), True),
    "pp-gate": ("Gate of All Nations, Persepolis, Iran.jpg", "cover", (50, 45), True),
    "pp-plain": ("Persepolis (16757774537).jpg", "cover", (50, 50), True),
    # --- the old views
    "pp-gate-met": ("(15) -Gate of all Nations, Persepolis, Fars- MET DP203042.jpg", "cover", (50, 50), True),
    "pp-veduta-met": ("Veduta generale di Persepolis presa dalla Montagna MET DP163279.jpg", "cover", (50, 55), True),
    "pp-ruins-sepia": ("Ruins of Persepolis (10466472433).jpg", "cover", (50, 50), True),
    "pp-schwarzenbach": ("CH-NB - Persien, Persepolis- Ruinen - Annemarie Schwarzenbach - SLA-Schwarzenbach-A-5-04-218.jpg", "cover", (50, 50), True),
    "pp-flandin-4": ("Persepolis , view the ruins 4 by Eugène Flandin.jpg", "frame", (50, 50), False),
    "pp-flandin-5": ("Persepolis , view the ruins 5 by Eugène Flandin.jpg", "frame", (50, 50), False),
    "pp-chipiez": ("Persepolis T Chipiez.jpg", "cover", (50, 50), True),
    "pp-pasini": ("Alberto PASINI Persepolis 1856.jpg", "frame", (50, 50), False),
}


def api(params):
    q = urllib.parse.urlencode({**params, "format": "json"})
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA), timeout=60))
        except Exception:
            time.sleep(4 + 4 * i)
    raise SystemExit("Commons API unreachable")


def info(title):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (urllib.parse.quote(title, safe="")[:150] + ".info.json")
    if key.is_file():
        return json.loads(key.read_text())
    p = list(api({"action": "query", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 3600, "titles": "File:" + title})["query"]["pages"].values())[0]
    if "imageinfo" not in p:
        raise SystemExit(f"missing on Commons: {title}")
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    clean = lambda k: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", md.get(k, {}).get("value", "")))).strip()
    d = {"title": title, "url": ii["url"], "thumb": ii.get("thumburl") or ii["url"], "w": ii["width"], "h": ii["height"],
         "page": ii.get("descriptionurl"), "artist": clean("Artist")[:160], "licence": clean("LicenseShortName"),
         "date": clean("DateTimeOriginal")[:80], "credit": clean("Credit")[:160], "desc": clean("ImageDescription")[:300]}
    key.write_text(json.dumps(d))
    time.sleep(1)
    return d


def fetch(d):
    key = CACHE / (urllib.parse.quote(d["title"], safe="")[:150] + ".src.jpg")
    if not key.is_file():
        url = d["thumb"] if d["w"] > 3600 else d["url"]
        for i in range(6):
            try:
                key.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()); break
            except Exception:
                time.sleep(5 + 5 * i)
        time.sleep(1)
    return Image.open(key).convert("RGB")


def _to_lab(rgb):
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _from_lab(lab):
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = xyz @ M.T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255.0, 0, 255)


def stats(im):
    s = im.copy(); s.thumbnail((640, 640))
    a = _to_lab(np.asarray(s, dtype=np.float64)).reshape(-1, 3)
    return a.mean(0), a.std(0) + 1e-6


REF_STATS = None


def grade(im):
    global REF_STATS
    if REF_STATS is None:
        REF_STATS = stats(Image.open(REF).convert("RGB"))
    sm, ss = stats(im)
    rm, rs = REF_STATS
    tm, ts = sm + (rm - sm) * GRADE, ss + (rs - ss) * GRADE
    arr = np.asarray(im, dtype=np.float64)
    out = np.empty_like(arr, dtype=np.uint8)
    for y in range(0, im.height, 256):
        out[y:y + 256] = _from_lab((_to_lab(arr[y:y + 256]) - sm) / ss * ts + tm).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def cover(im, W, H, focus):
    s = max(W / im.width, H / im.height)
    r = im.resize((max(W, round(im.width * s)), max(H, round(im.height * s))), Image.LANCZOS)
    x = min(max(0, round(r.width * focus[0] / 100 - W / 2)), r.width - W)
    y = min(max(0, round(r.height * focus[1] / 100 - H / 2)), r.height - H)
    return r.crop((x, y, x + W, y + H))


def pillar(im, W, H):
    s = H / im.height
    page = im.resize((round(im.width * s), H), Image.LANCZOS)
    if page.width > W:
        return cover(im, W, H, (50, 50))
    back = cover(im, W, H, (50, 50)).filter(ImageFilter.GaussianBlur(48))
    back = Image.eval(back, lambda v: int(v * 0.42))
    back.paste(page, ((W - page.width) // 2, 0))
    return back


def frame(im, W, H, maxup=1.25):
    s = min(W / im.width, H / im.height, maxup)
    page = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    back = cover(im, W, H, (50, 50)).filter(ImageFilter.GaussianBlur(48))
    back = Image.eval(back, lambda v: int(v * 0.42))
    back.paste(page, ((W - page.width) // 2, (H - page.height) // 2))
    return back


def build(name):
    title, kind, focus, hd = JOBS[name]
    d = info(title)
    src = fetch(d)
    g = grade(src)
    (pillar(g, 1920, 1080) if kind == "pillar" else frame(g, 1920, 1080) if kind == "frame" else cover(g, 1920, 1080, focus)).save(IMG / f"{name}.jpg", quality=88, optimize=True, progressive=True)
    made_hd = False
    if hd and max(src.size) >= 2400:
        HD.mkdir(parents=True, exist_ok=True)
        s = min(1.0, 3200 / max(src.size))
        g.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS).save(HD / f"{name}.jpg", quality=80, optimize=True, progressive=True)
        made_hd = True
    return {**d, "name": name, "kind": kind, "hd": made_hd, "src_size": list(src.size)}


if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    lic = json.loads((IMG / "licences.json").read_text()) if (IMG / "licences.json").is_file() else {}
    for n in names:
        r = build(n)
        lic[n] = r
        print(f"{n:22s} {r['src_size']} hd={r['hd']} · {r['licence']} · {r['artist'][:50]} · {r['date'][:30]}", flush=True)
        (IMG / "licences.json").write_text(json.dumps(lic, indent=1, ensure_ascii=False))
