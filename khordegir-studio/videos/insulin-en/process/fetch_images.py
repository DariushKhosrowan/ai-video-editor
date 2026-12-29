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
 ("banting-best", "Banting and Best.jpg", "contain", True, "Charles Best and Frederick Banting with a dog on the roof of the University of Toronto Medical Building, 1921"),
 ("thompson", "Leonard Thomson patient Insulin P10046 0001.jpg", "contain", True, "Leonard Thompson, the first person treated with insulin (Toronto, 1922)"),
 ("banting", "F. G. Banting 1923.jpg", "contain", True, "Frederick Banting, 1923"),
 ("banting-polya", "Portrait of Dr. Frederick Grant Banting by Tibor Polya, 1925.jpg", "contain", False, "portrait of Frederick Banting by Tibor Polya, 1925"),
 ("best-banting-24", "C. H. Best and F. G. Banting ca. 1924 Insulin P10103 0001.jpg", "contain", True, "Charles Best and Frederick Banting, c. 1924"),
 ("best", "Dr. Charles H. Best (cropped).jpg", "contain", False, "Charles H. Best"),
 ("collip", "Dr. J. B. Collip by M. Lyonde, Literary Digest (1923-12-08), p21.jpg", "contain", False, "James Bertram Collip, Literary Digest, 8 Dec 1923"),
 ("collip-lab", "Photograph of J. B. Collip in a laboratory ca. 1927 (12309172716).jpg", "contain", True, "James Collip in a laboratory, c. 1927"),
 ("macleod", "J.J.R. Macleod ca. 1928.png", "contain", False, "J. J. R. Macleod, c. 1928"),
 ("tgh", "Btorontogeneralh00torouoft 0009.jpg", "contain", True, "Toronto General Hospital, early 20th century"),
 ("ryder", "Teddy Ryder 1922.jpg", "contain", True, "Teddy Ryder, one of the first children treated with insulin, 1922"),
 ("hughes", "Elizabeth Hughes Gossett (cut).jpg", "contain", False, "Elizabeth Hughes (later Gossett)"),
 ("hughes-chart", "Chart for Elizabeth Hughes (12308739143).jpg", "contain", True, "Elizabeth Hughes's patient chart, 1922 (University of Toronto)"),
 ("ce-hughes", "Charles Evans Hughes cph.3b15401 (cropped).jpg", "contain", False, "Charles Evans Hughes, US Secretary of State"),
 ("time-1923", "TIMEMagazine27Aug1923.jpg", "contain", False, "TIME magazine cover, 27 Aug 1923 (Banting)"),
 ("nobel-testamur", "Banting & Macleod-(1923 Nobel Prize in Physiology or Medicine)-(Testamur).tif", "contain", False, "the 1923 Nobel Prize diploma for Banting and Macleod"),
 ("nobel-medal", "Nobel prize medal for medicine, Sweden, 1945, to Sir Alexander Fleming (1881-1955) who discovered Penicillin. On display at the National Museum of Scotland.jpg", "contain", False, "a Nobel Prize medal for Physiology or Medicine (Fleming's, 1945), shown as an example medal"),
 ("minkowski", "Minkowski.JPG", "contain", False, "Oskar Minkowski"),
 ("mering", "Josef von Mering 2.jpg", "contain", False, "Joseph von Mering"),
 ("islet", "Langerhanssche Insel.jpg", "cover", True, "an islet of Langerhans in pancreas tissue (micrograph)"),
 ("pancreas", "Gray1102.png", "contain", False, "the pancreas, Gray's Anatomy plate 1102"),
 ("lilly-hq", "Eli Lilly and Company Headquarters ca1919 b1007511 003 tif zs25x9459.png", "cover", True, "Eli Lilly and Company headquarters, Indianapolis, c. 1919"),
 ("insulin-vial", "Inzulín.jpg", "cover", True, "modern insulin vial"),
 ("insulin-pen", "Insulin pen.JPG", "cover", True, "modern insulin pen"),
 ("insulin-inject", "Insulin Application.jpg", "cover", True, "a person injecting insulin today"),
 ("insulin-pump", "Insulin pump with infusion set.jpg", "cover", False, "modern insulin pump"),
 ("insulin-struct", "Insulin struct.png", "contain", False, "structure of the insulin molecule"),
 ("paulescu", "Nicolae Paulescu.jpg", "contain", False, "Nicolae Paulescu, Romanian physiologist"),
 ("willis", "Thomas Willis ODNB.jpg", "contain", False, "Thomas Willis (1621-1675)"),
 ("banting-young", "Frederick and Thompson Banting c. 1900.jpg", "contain", False, "Frederick Banting as a boy with his brother Thompson, c. 1900"),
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
