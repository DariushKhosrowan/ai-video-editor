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
 ("a1-crew", "Apollo1-Crew 01.jpg", "cover", True, "Grissom, White and Chaffee in front of Launch Complex 34, Jan 1967"),
 ("a1-prime", "Apollo 1 Prime Crew - GPN-2000-001159.jpg", "cover", False, "Apollo 1 prime crew portrait, 1966"),
 ("a1-prayer", "Apollo 1 prayer.jpg", "contain", True, "the crew's 'prayer' parody portrait given to Joe Shea, Aug 1966"),
 ("a1-sim", "Apollo1 Crew im Simulator.jpg", "cover", False, "Chaffee, White and Grissom in the command module simulator, 19 Jan 1967"),
 ("a1-chamber", "Apollo 1 crew prepare to enter their spacecraft in the altitude chamber at Kennedy Space Center.jpg", "cover", False, "the crew enter their spacecraft in the KSC altitude chamber, 18 Oct 1966"),
 ("a1-arrival", "Apollo One CM arrival KSC.jpg", "cover", False, "command module 012 arrives at Kennedy Space Center, 26 Aug 1966"),
 ("a1-pad", "Saturn IB at launch complex 34.jpg", "cover", True, "a Saturn IB on Launch Complex 34"),
 ("a1-fire", "Apollo 1 fire.jpg", "cover", True, "the charred interior of the Apollo 1 command module"),
 ("a1-cm", "Apollo 1's Command Module - GPN-2003-00057.jpg", "cover", True, "the Apollo 1 command module exterior after the fire"),
 ("a1-hatch-drawing", "AS-204 - hatch.jpg", "contain", False, "the Block I hatch used on Apollo 1 (diagram)"),
 ("a1-hatch", "Apollo 1 hatch.jpg", "cover", True, "the Apollo 1 hatch on display at Kennedy Space Center (since 2017)"),
 ("a1-patch", "Apollo 1 patch.png", "contain", True, "the Apollo 1 mission patch"),
 ("a1-senate", "NASA Administration Before the Senate Regarding Apollo 1 - GPN-2002-000084.jpg", "cover", False, "Seamans, Webb, Mueller and Phillips testify before the Senate, 1967"),
 ("lc34-plaque", "Apollo1plaque.JPG", "cover", False, "the Apollo 1 plaque on the Launch Complex 34 pedestal"),
 ("lc34-today", "Apollo 1 launch site 2009.jpg", "cover", True, "Launch Complex 34 pedestal today"),
 ("lc34-benches", "LC34 memorial benches.jpg", "cover", False, "granite memorial benches at Launch Complex 34"),
 ("lb7-grissom", "Grissom Climbs into Liberty Bell 7 MSFC-6116423.jpg", "cover", False, "Grissom climbs into Liberty Bell 7, July 1961"),
 ("lb7-recovery", "Failed Attempt to Recover Liberty Bell 7 - GPN-2002-000047.jpg", "cover", True, "helicopter fails to recover the sinking Liberty Bell 7, 21 July 1961"),
 ("white-eva", "Ed White First American Spacewalker - GPN-2000-001180.jpg", "cover", True, "Ed White's spacewalk, Gemini 4, June 1965"),
 ("chaffee-console", "Roger B. Chaffee at a console in the Mission Control Center, Houston, during the Gemini-Titan 3 flight.jpg", "cover", False, "Roger Chaffee in Mission Control during Gemini 3, 1965"),
 ("kranz", "Eugene F. Kranz at his console at the NASA Mission Control Center.jpg", "cover", False, "Gene Kranz at his Mission Control console"),
 ("a7-launch", "Apollo 7 Launch - GPN-2000-001171.jpg", "cover", True, "Apollo 7 launches from Launch Complex 34, 11 Oct 1968"),
 ("a7-crew", "The Apollo 7 Prime Crew - GPN-2000-001160.jpg", "cover", False, "Apollo 7 crew: Eisele, Schirra, Cunningham"),
 ("a11-aldrin", "A Man on the Moon, AS11-40-5903 (cropped).jpg", "cover", True, "Buzz Aldrin on the Moon, Apollo 11, July 1969"),
 ("a11-boot", "Buzz Aldrin's bootprint on the Moon, AS11-40-5877.jpg", "cover", True, "Aldrin's bootprint, Apollo 11"),
 ("a11-launch", "Apollo 11 Launch - GPN-2000-000630.jpg", "cover", False, "Apollo 11 launch, 16 July 1969"),
 ("cm-interior", "Commandmoduleinterior.JPG", "cover", False, "inside an Apollo command module (museum)"),
 ("art2-launch", "Artemis II Launch (NHQ20260401 admin 0032).jpg", "cover", True, "Artemis II launches, 1 April 2026"),
 ("space-mirror", "Amf space mirror.jpg", "cover", False, "the Space Mirror Memorial, Kennedy Space Center"),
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
