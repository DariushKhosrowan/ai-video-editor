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
 ("ff-wyke-1684", "Thomas Wyke- Thames frost fair.JPG", "cover", True, "frost fair 1683-84 (Thomas Wyke)"),
 ("ff-bridge-1684", "Frost Fair on the Thames, with Old London Bridge in the distance - Google Art Project.jpg", "cover", True, "frost fair 1684 with Old London Bridge (Yale Center for British Art)"),
 ("ff-hondius-1684", "A-Frost-Fair-on-the-Thames-at-Temple-Stairs-1684.jpg", "cover", True, "Abraham Hondius, frost fair at Temple Stairs, 1684"),
 ("ff-hondius-1677", "The Frozen Thames 1677 by Abraham Hondius.jpg", "cover", False, "Abraham Hondius, the frozen Thames, 1677"),
 ("ff-print-1683", "Frost Fair of 1683.JPG", "contain", False, "engraving of the 1683-84 fair"),
 ("ff-print-1684", "Frost Fair on the Thames, 1684.jpg", "contain", False, "print of the 1684 fair"),
 ("ff-charles-iln", "Frost fair upon the Thames, in the reign of Charles II. Republished in the ILN, 3 March 1855 - BM Mid 01086246.jpg", "contain", False, "Charles II-era frost fair, republished ILN 1855"),
 ("ff-1608", "Houghton STC 11403 - Great Frost, 1608.jpg", "contain", False, "1608 pamphlet 'The Great Frost'"),
 ("ff-rotherhithe-1789", "A View of the Thames, from Rotherhithe Stairs, during the Frost in 1789 Huge 00599761 001.jpg", "cover", False, "Thames from Rotherhithe Stairs, frost of 1789"),
 ("ff-clennell-1814", "Frost Fair of 1814 by Luke Clenell.jpg", "cover", True, "Luke Clennell, the frost fair of 1814"),
 ("ff-frieze", "Southwark engraving about the River Thames frost fairs 1.jpg", "cover", False, "Richard Kindersley's frost-fair frieze, Southwark Bridge"),
 ("lb-dejongh", "Claude de Jongh - View of London Bridge - Google Art Project bridge.jpg", "cover", True, "Claude de Jongh, Old London Bridge (1630s)"),
 ("lb-visscher", "London Bridge (1616) by Claes Van Visscher.jpg", "cover", False, "Visscher panorama, Old London Bridge 1616"),
 ("lb-scott", "London Bridge before the alteration in 1757 by Samuel Scott.png", "cover", False, "Samuel Scott, Old London Bridge before 1757"),
 ("lb-opening-1831", "Clarkson Stanfield (1793-1867) - The Opening of New London Bridge, 1 August 1831 - RCIN 404711 - Royal Collection.jpg", "cover", False, "Stanfield, opening of New London Bridge, 1 Aug 1831"),
 ("lb-demolition-1832", "The Demolition of Old London Bridge, 1832, Guildhall Gallery, London.JPG", "cover", False, "painting of the demolition of Old London Bridge, 1832"),
 ("lb-havasu", "London Bridge, Lake Havasu City - 2011 (Aerial Photo).jpg", "cover", True, "the 1831 London Bridge rebuilt at Lake Havasu City, Arizona"),
 ("emb-1865", "Embankment Construction of the Thames Embankment ILN 1865.jpg", "contain", False, "building the Thames Embankment, ILN 1865"),
 ("p-evelyn", "Walker, Robert John - Evelyn.jpg", "contain", False, "John Evelyn by Robert Walker, 1648"),
 ("p-charles2", "King Charles II by John Michael Wright or studio.jpg", "contain", False, "Charles II by John Michael Wright or studio"),
 ("lia-bruegel", "Pieter Bruegel the Elder - Hunters in the Snow (Winter) - Google Art Project.jpg", "cover", False, "Bruegel, Hunters in the Snow (1565)"),
 ("lia-avercamp", "Hendrick Avercamp - Winterlandschap met ijsvermaak.jpg", "cover", False, "Avercamp, winter landscape with skaters (Dutch, c.1608)"),
 ("lon-today", "London Bridge from Cannon Street Railway Bridge.jpg", "cover", True, "the Thames at London Bridge today"),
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
