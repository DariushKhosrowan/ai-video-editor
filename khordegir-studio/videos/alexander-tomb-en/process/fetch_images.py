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
 ("alex-bust", "Alexander the Great Ny Carlsberg Glyptotek IN574 n1.jpg", "contain", True, "portrait head of Alexander the Great, Ny Carlsberg Glyptotek, Copenhagen"),
 ("alex-mosaic", "Alexander and Bucephalus - Battle of Issus mosaic - Museo Archeologico Nazionale - Naples BW.jpg", "cover", True, "Alexander on Bucephalus, detail of the Alexander Mosaic (Pompeii), Naples"),
 ("death-piloty", "The Death of Alexander the Great after the painting by Karl von Piloty (1886).jpg", "cover", True, "The Death of Alexander the Great, after Karl von Piloty (1886)"),
 ("catafalque", "Mid-nineteenth century reconstruction of Alexander's catafalque based on the description by Diodorus.jpg", "contain", True, "19th-century reconstruction of Alexander's funeral carriage, from Diodorus' description"),
 ("iskandar-funeral", "\"The Funeral of Iskandar\", Folio from a Shahnama (Book of Kings) MET DP108581.jpg", "contain", False, "The Funeral of Iskandar (Alexander), Shahnama folio, Metropolitan Museum of Art"),
 ("ptolemy", "Ptolemy I Soter Louvre Ma849 A.jpg", "contain", True, "portrait head of Ptolemy I Soter, Louvre"),
 ("siwa", "Siwa oasis - Egypt.jpg", "cover", True, "Siwa Oasis, Egypt's Western Desert"),
 ("augustus-tomb", "Engraving by Fragonard of the painting of Augustus (Octavian) visiting Alexander's tomb in Alexandria by Sebastien Bourdon (c. 1643, Louvre).jpg", "cover", True, "Augustus at the tomb of Alexander, engraving after Sebastien Bourdon (c. 1643)"),
 ("caesar-tomb", "Gustave Courtois, César au tombeau d'Alexandre le Grand (1878).jpg", "cover", True, "Caesar at the tomb of Alexander the Great, Gustave Courtois (1878)"),
 ("caesar-tomb-print", "Figuren bij een klassiek grafmonument Caesar voor de tombe van Alexander, RP-P-1888-A-12871.jpg", "cover", False, "Caesar before the tomb of Alexander, print, Rijksmuseum"),
 ("augustus-cameo", "Cameo August BM Gem3577.jpg", "contain", False, "cameo portrait of Augustus, British Museum"),
 ("caligula-coin", "Caligula - Münzkabinett, Berlin - 5481108.jpg", "contain", False, "coin of Caligula, Münzkabinett Berlin"),
 ("severus-family", "Portrait of family of Septimius Severus - Altes Museum - Berlin - Germany 2017.jpg", "contain", False, "the Severan Tondo: Septimius Severus and family, Altes Museum, Berlin"),
 ("caracalla", "Roman - Medallion with Roman Emperor Caracalla - Walters 593 - Obverse.jpg", "contain", False, "medallion of the emperor Caracalla, Walters Art Museum"),
 ("sisoes", "Saint Sisoes facing the tomb of Alexander the Great (Byzantine museum).jpg", "cover", True, "Saint Sisoes before the bones of Alexander the Great, post-Byzantine icon"),
 ("alex-map", "Pauly-Wissowa I1 1379-Map-Alexandria.png", "contain", False, "1893 map of ancient Alexandria (Pauly-Wissowa)"),
 ("canopic", "Canopic Street Alexandria 1784 by LF Cassa.png", "cover", False, "Canopic Street, Alexandria, 1784, by L. F. Cassas"),
 ("pharos", "Alexandrie et phare.jpg", "cover", False, "Alexandria and the Pharos lighthouse (reconstruction)"),
 ("nabi-daniel", "Nabi Daniel Mosque Today.jpg", "contain", True, "the Nabi Daniel Mosque, Alexandria, today"),
 ("kasta", "Kasta tumulus - view from Amphipolis.jpg", "cover", False, "the Kasta tumulus at Amphipolis, Greece"),
 ("stmark-mosaic", "0 Venise, mosaïque extérieure de la basilique Saint-Marc.JPG", "cover", True, "facade mosaic of St Mark's Basilica, Venice"),
 ("stmark-altar", "St Mark's Basilica-high altar with St Mark's tomb.jpg", "cover", True, "the high altar of St Mark's Basilica, Venice, over St Mark's tomb"),
 ("stmark-crypt", "Crypt of St. Mark's Basilica, Venice (3).jpg", "cover", False, "the crypt of St Mark's Basilica, Venice"),
 ("nectanebo", "Saqqara, Sarcophagus of Nectanebo II (never used), British Museum.jpg", "contain", True, "the sarcophagus of Nectanebo II, British Museum"),
 ("nectanebo-hole", "A hole in a sarcophagus (6947674316).jpg", "cover", False, "drilled hole in the sarcophagus of Nectanebo II (used as a bath)"),
 ("nectanebo-plate", "Alexandrie (Alexandria). 1-7. Plan et détails des sculptures d'un sarcophage en brèche égyptienne, trouvé dans l'édifice appelée Mosque de St. Athanase; 2-4. Face extérieures; 5-7. Face (NYPL b14212718-1268208).jpg", "contain", False, "Description de l'Egypte plate: the sarcophagus found in the 'Mosque of St Athanasius' (Attarine), Alexandria"),
 ("shallalat", "Shalalat gardens.JPG", "cover", True, "Shallalat Gardens, Alexandria"),
 ("shallalat2", "Picture at the Shallalat garden.jpg", "cover", False, "Shallalat Gardens, Alexandria"),
 ("corniche", "Corniche of Alexandria.jpg", "cover", True, "the Corniche, modern Alexandria"),
 ("caesar-bust", "Gaius Iulius Caesar (Vatican Museum).jpg", "contain", False, "bust of Julius Caesar, Vatican Museums"),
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
