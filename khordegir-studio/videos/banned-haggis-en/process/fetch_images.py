# -*- coding: utf-8 -*-
"""Download the deck's Wikimedia Commons images, record licences (img/licenses.json), fit to 1920x1080.
cover = centre cover-crop; contain = whole image on a blurred, darkened copy of itself. Also writes <name>-full.jpg (cover crop) when full=True.
    python3 process/fetch_images.py
"""
import json, time, urllib.request, urllib.parse, re, io, sys
from pathlib import Path
from PIL import Image, ImageFilter, ImageEnhance

V = Path(__file__).resolve().parent.parent
IMG = V / "img"
UA = {"User-Agent": "EnglishConvey-research/1.0 (hark@users.noreply.github.com)"}
LIST = [
 # name, commons title, mode, full, note
 ("haggis-cooked", "Haggis cooked.jpg", "cover", True, "a cooked haggis"),
 ("haggis-content", "Haggis content.jpg", "cover", True, "a haggis cut open"),
 ("haggis-raw", "Haggis uncooked.jpg", "cover", True, "an uncooked haggis in its casing"),
 ("haggis-neeps", "Haggis neeps and tatties.jpg", "cover", True, "haggis, neeps and tatties"),
 ("haggis-happy", "Happy Haggis.jpg", "contain", True, "a haggis on a plate"),
 ("address", "Bob Purdie addressing haggis 20040124.jpg", "contain", True, "a man addressing the haggis at a Burns supper, 24 Jan 2004"),
 ("wild-haggis", "Wild haggis.jpg", "cover", True, "a joke 'wild haggis' model"),
 ("haggis-scoticus", "Haggis scoticus.jpg", "cover", True, "the 'Haggis scoticus' joke display, Kelvingrove, Glasgow"),
 ("burns", "1794 Robert Burns portrait after A. Nasmyth by J. Beugo.jpg", "contain", True, "Robert Burns, engraving by John Beugo after Alexander Nasmyth"),
 ("burns-raeburn", "Robert Burns, by Henry Raeburn, after Alexander Nasmyth, 1803.jpg", "contain", False, "Robert Burns, by Henry Raeburn after Nasmyth, 1803"),
 ("burns-cottage", "Burns Cottage - Alloway.jpg", "cover", True, "Burns Cottage, Alloway, Ayrshire"),
 ("burns-mausoleum", "Burns Mausoleum, Dumfries & Galloway. 1890 engraving.jpg", "cover", True, "Burns Mausoleum, Dumfries, 1890 engraving"),
 ("markham", "Gervase Markham NPG D27906.png", "contain", False, "Gervase Markham (c. 1568-1637), author of The English Huswife"),
 ("smollett", "Tobias Smollett c 1770.jpg", "contain", False, "Tobias Smollett, c. 1770"),
 ("longship", "Osebergskipet 2016.jpg", "cover", True, "the Oseberg Viking ship, Oslo"),
 ("piper", "Bagpiper march in Edinburgh - geograph.org.uk - 8282339.jpg", "cover", True, "bagpipers marching in Edinburgh"),
 ("tartan-army", "Tartan Army at Gillette Stadium.jpg", "cover", True, "Scotland fans (the Tartan Army) at Gillette Stadium, Massachusetts"),
 ("statehouse", "Massachusetts State House Boston November 2016.jpg", "cover", True, "Massachusetts State House, Boston"),
 ("healey", "Maura Healey, official portrait, governor (cropped).jpg", "contain", False, "Maura Healey, Governor of Massachusetts (official portrait)"),
 ("sheep", "Richard Ansdell - Collecting the sheep for clipping in the highlands (1881).jpg", "cover", True, "Richard Ansdell, Collecting the Sheep for Clipping in the Highlands, 1881"),
 ("highlands", "Friedrich Wilhelm Keyl - The highlands of Scotland (1853).jpg", "cover", True, "F. W. Keyl, The Highlands of Scotland, 1853"),
 ("healey-photo", "Maura Healey official photo.jpg", "contain", False, "Maura Healey official photo"),
]

def api(params):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e:
            print("retry", e); time.sleep(5 * (i + 1))
    raise SystemExit("api failed")

def get(url):
    for i in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as e:
            print("retry", e); time.sleep(5 * (i + 1))
    raise SystemExit("download failed " + url)

def strip(h): return re.sub(r"<[^>]+>", "", h or "").strip()

def cover(im, W=1920, H=1080):
    r = max(W / im.width, H / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x = (im.width - W) // 2; y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))

def contain(im, W=1920, H=1080):
    bg = ImageEnhance.Brightness(cover(im).filter(ImageFilter.GaussianBlur(40))).enhance(0.45)
    r = min(W / im.width, H / im.height) * 0.96; fg = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2)); return bg

lic = json.loads((IMG / "licenses.json").read_text()) if (IMG / "licenses.json").exists() else {}
for name, title, mode, full, note in LIST:
    if name in lic and (IMG / f"{name}.jpg").exists():
        continue
    r = api({"action": "query", "titles": "File:" + title, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 2400})
    p = list(r["query"]["pages"].values())[0]
    if "imageinfo" not in p:
        print("MISSING", title); continue
    ii = p["imageinfo"][0]; md = ii.get("extmetadata", {})
    raw = get(ii.get("thumburl") or ii["url"])
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    landscape = im.width / im.height >= 1.3
    out = cover(im) if (mode == "cover" and landscape) else contain(im)
    out.save(IMG / f"{name}.jpg", quality=86)
    if full:
        cover(im).save(IMG / f"{name}-full.jpg", quality=88)
    lic[name] = {"title": title, "author": strip(md.get("Artist", {}).get("value")), "license": strip(md.get("LicenseShortName", {}).get("value")),
                 "source": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(title.replace(" ", "_")),
                 "orig": [ii.get("width"), ii.get("height")], "mode": mode if landscape or mode == "contain" else "contain", "note": note}
    print(name, lic[name]["license"], "|", lic[name]["author"][:60], im.size)
    (IMG / "licenses.json").write_text(json.dumps(lic, indent=1, ensure_ascii=False))
    time.sleep(1.5)
