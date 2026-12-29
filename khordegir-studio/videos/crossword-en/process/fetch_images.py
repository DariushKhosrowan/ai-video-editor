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
 ("xw-first", "First crossword.png", "contain", False, "re-creation of Arthur Wynne's first 'Word-Cross', New York World, 21 Dec 1913"),
 ("xw-judge-1924", "JudgeMagazine15Nov1924.jpg", "contain", False, "Judge magazine cover, 15 Nov 1924"),
 ("xw-fanatic", "A crossword fanatic ringing up a doctor in the middle of the Wellcome V0011518 (detail).jpg", "contain", False, "1920s cartoon: a crossword fanatic phones a doctor at night (Wellcome)"),
 ("xw-mcleran", "Ralph McLaren Crossword.jpg", "contain", False, "1920s newspaper crossword shaped like San Francisco's acting mayor"),
 ("p-petherbridge", "MargaretPetherbridge1919.png", "contain", False, "Margaret Petherbridge (later Farrar), 1919"),
 ("nyw-cover", "New-York-World-cover.jpeg", "contain", False, "New York World front page"),
 ("tel-fleet-1882", "New Daily Telegraph Offices Fleet Street ILN 1882.jpg", "contain", False, "Daily Telegraph offices, Fleet Street (ILN 1882)"),
 ("tel-fleet-today", "135-141 Fleet Street, Formerly the Daily Telegraph Building (geograph 3776922).jpg", "cover", True, "the former Daily Telegraph building, Fleet Street"),
 ("bp-mansion", "Bletchley Park Mansion.jpg", "cover", True, "Bletchley Park mansion"),
 ("bp-hut6", "Hut6.jpg", "cover", False, "Hut 6, Bletchley Park"),
 ("bp-bombe", "Bombe-rebuild.jpg", "cover", False, "rebuilt Bombe codebreaking machine, Bletchley Park"),
 ("enigma", "Enigma (crittografia) - Museo scienza e tecnologia Milano.jpg", "cover", True, "Enigma machine (Milan science museum)"),
 ("dieppe", "Dieppe Raid c029878.jpg", "cover", False, "Dieppe raid aftermath, 19 Aug 1942"),
 ("dd-jaws", "Into the Jaws of Death 23-0455M edit.jpg", "cover", True, "'Into the Jaws of Death', Omaha Beach, 6 June 1944 (Robert F. Sargent, USCG)"),
 ("dd-utah", "Troops move out over the seawall on Utah Beach.jpg", "cover", True, "troops move out over the seawall, Utah Beach, 1944"),
 ("dd-mulberry", "The Mulberry artificial harbour off Arromanches in Normandy, September 1944. BU1024.jpg", "cover", True, "the Mulberry harbour off Arromanches, Sept 1944"),
 ("dd-training", "Invasion Training in England 04.jpg", "cover", False, "US troops training in England for the invasion, 1944"),
 ("dd-force", "Allied Invasion Force.jpg", "contain", False, "map of the Allied invasion force, June 1944"),
 ("dd-lci", "Lci-convoy.jpg", "cover", False, "landing-craft convoy crossing the Channel, June 1944"),
 ("dd-shaef", "Meeting of the Supreme Command, Allied Expeditionary Force, London, 1 February 1944 TR1631.jpg", "cover", False, "Eisenhower and the Supreme Command, London, 1 Feb 1944"),
 ("strand-memorial", "StrandWarMemorialWW2.jpg", "cover", False, "Strand School WWII memorial"),
 ("ph-attack", "Pearl Harbor Attack, 7 December 1941 (24374354935).jpg", "cover", False, "the attack on Pearl Harbor, 7 Dec 1941"),
 ("xw-subway", "A person works on a crossword puzzle in the subway 2008.tif", "cover", True, "solving a crossword on the New York subway, 2008"),
 ("xw-bryant", "Bryant Park Coffee and Crosswords (73780).jpg", "cover", False, "crossword solvers at Bryant Park, New York"),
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
