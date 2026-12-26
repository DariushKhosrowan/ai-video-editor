# -*- coding: utf-8 -*-
"""Edo, the city that became Tokyo (Ep 5) — the pictures. Downloads each Wikimedia Commons original once (cached), makes
  img/<name>.jpg      1920x1080 (cover crop around `focus`, or a tall picture on a blurred backdrop = "pillar")
  img/hd/<name>.jpg   long side 3200 for wide paintings (traverses, push-ins onto details), when the original is big enough
graded to the channel's warm dim look (Lab mean/std transfer towards the reference picture, blended), and writes
img/licences.json (author, licence, date, URL from the Commons record) used to build img/LICENSES.md.

    cd khordegir-studio/videos/day-edo-en && python3 process/images.py [names…]   (network once; cached)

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
    'ed-audience-book': ('Dutch audience with the shogun.jpg', 'cover', (50, 50), True),
    'ed-audience-plate': ('Audience tsunayoshi 1692.jpg', 'pillar', (50, 50), False),
    'ed-kaempfer-edo-map': ('Edo Kaempfer A.jpg', 'pillar', (50, 50), False),
    'ed-kaempfer-road-map': ('Engelbert Kaempfer, Mappa Specialis Itineris Terrestris a Pago Fammamatz ad Urbem Iedo (FL37098948 2469700).jpg', 'pillar', (50, 50), True),
    'ed-frontispiece': ('Engelbert-Kaempfer-History-of-Japan-Frontispice-1727.jpg', 'pillar', (50, 50), False),
    'ed-procession': ('Edosanpu E Kaempfer 1.jpg', 'cover', (50, 50), True),
    'ed-dejima-bay': ('DejimaInNagasakiBay.jpg', 'cover', (40, 50), True),
    'ed-kaempfer-hand': ('Kaempfer handschrift.JPG', 'frame', (50, 50), False),
    'ed-kaempfer-imamura': ('Engelbert-Kaempfer-and-Imamura-Eisei.jpg', 'frame', (50, 50), False),
    'ed-famous-places': ('Famous-Places-of-Edo-1803-Kuwagata-Shoshin.jpg', 'cover', (50, 50), True),
    'ed-meireki': ('Meireki fire.JPG', 'cover', (50, 50), True),
    'ed-nihonbashi-dawn': ("Hiroshige le pont Nihonbashi à l'aube.jpg", 'frame', (50, 50), False),
    'ed-map-1844': ('Edo 1844-1848 Map.jpg', 'cover', (50, 50), True),
    'ed-sento': ('Kodakara-yu.jpg', 'cover', (50, 50), True),
    'ed-sento-bandai': ('KodakaraYuBandai.jpg', 'frame', (50, 50), False),
    'ed-wadokei': ('Le Musée Paul Dupuy - Horloge japonaise à double foliot (Wadokei) - Période Edo.jpg', 'pillar', (50, 50), True),
    'ed-fire-helmet': ("Fireman's Helmet (Kajikabuto) for a Daimyo MET DP333378.jpg", 'pillar', (50, 50), True),
    'ed-fire-gear': ('Raimund von Stillfried (attr) Equipment of Japanese firefighters 1870s.jpg', 'frame', (50, 50), False),
    'ed-dog-shelters': ('Nakano Inugoya dog shelters 1696.png', 'frame', (50, 50), False),
    'ed-fukagawa': ('Edo Fukagawa 3.JPG', 'cover', (50, 50), True),
    'ed-h-nihonbashi-snow': ('100 views edo 001.jpg', 'pillar', (50, 50), False),
    'ed-h-nihonbashi-edobashi': ('100 views edo 043.jpg', 'pillar', (50, 50), False),
    'ed-h-nihonbashi-street': ('100 views edo 044.jpg', 'pillar', (50, 50), False),
    'ed-h-cotton': ('100 views edo 007.jpg', 'pillar', (50, 50), False),
    'ed-h-silk': ('100 views edo 074.jpg', 'pillar', (50, 50), False),
    'ed-h-fireworks': ('100 views edo 098.jpg', 'pillar', (50, 50), False),
    'ed-h-bikuni-snow': ('100 views edo 114.jpg', 'pillar', (50, 50), False),
    'ed-h-moon': ('100 views edo 082.jpg', 'pillar', (50, 50), False),
    'ed-h-kanda-sunrise': ('100 views edo 010.jpg', 'pillar', (50, 50), False),
    'ed-h-lumber': ('100 views edo 106.jpg', 'pillar', (50, 50), False),
    'ed-h-tanabata': ('100 views edo 073.jpg', 'pillar', (50, 50), False),
    'ed-h-shower': ('100 views edo 058.jpg', 'pillar', (50, 50), False),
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
