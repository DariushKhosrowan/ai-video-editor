# -*- coding: utf-8 -*-
"""Thumbnail drafts for Where Is Alexander the Great's Body? (English Convey), 1280x720 PNG, HTML + headless Chromium.
Run from the video folder:  python3 thumbnails/make_thumbs.py
(if Chromium libs are missing: LD_LIBRARY_PATH=/tmp/chromelibs/usr/lib/aarch64-linux-gnu)
Also writes *-320.png previews (the size YouTube shows in search on phones) to check readability."""
from pathlib import Path

from playwright.sync_api import sync_playwright

V = Path(__file__).resolve().parent.parent
FONTS = V.parent.parent / "khordegir" / "fonts"
IMG = V / "img"
RAW = IMG  # cover-cropped 1920x1080 versions

BASE = f"""<style>
@font-face{{font-family:Mo;src:url('file://{FONTS}/Montserrat-900.woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;background:#090d16;position:relative;font-family:Mo}}
.en{{font-family:Mo;color:#fff;line-height:.95;letter-spacing:-1px;text-transform:uppercase;
     text-shadow:0 6px 0 #000,0 0 28px rgba(0,0,0,.85);-webkit-text-stroke:3px #000;paint-order:stroke fill}}
.gold{{color:#F5B700}} .red{{color:#ff3b3b}} .amber{{color:#ffb347}}
.pill{{position:absolute;font-family:Mo;font-size:34px;letter-spacing:2px;color:#fff;background:#E11D2E;padding:8px 18px;border-radius:10px}}
.brand{{position:absolute;bottom:22px;font-family:Mo;font-size:24px;letter-spacing:3px;color:#F5B700}}
</style>"""

DRAFTS = {
    # A (recommended): Alexander's face + the question the title asks
    "thumb-A-where-is-he": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{RAW}/alex-bust-full.jpg') 50% 30%/cover;filter:contrast(1.2) brightness(.95)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,0) 30%,rgba(9,13,22,.97) 58%)"></div>
<div class="en" style="position:absolute;left:590px;right:20px;top:110px;text-align:left;white-space:nowrap"><div style="font-size:112px">WHERE IS</div><div class="gold" style="font-size:118px">HIS BODY?</div></div>
<div class="en red" style="position:absolute;left:455px;top:330px;font-size:240px;opacity:.95">?</div>
<div class="pill" style="left:600px;top:400px;font-size:44px">LOST 1,600 YEARS</div>
<div class="pill" style="left:36px;top:32px;background:#111">ALEXANDER THE GREAT</div>""",
    # B: the Venice theory
    "thumb-B-venice": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/stmark-mosaic-full.jpg') 50% 40%/cover;filter:contrast(1.2) saturate(1.2) brightness(.8)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.15) 60%)"></div>
<div style="position:absolute;right:40px;top:40px;width:300px;height:300px;border-radius:50%;background:url('file://{RAW}/alex-bust-full.jpg') 50% 28%/170%;border:8px solid #F5B700;box-shadow:0 18px 40px rgba(0,0,0,.85)"></div>
<div class="en" style="position:absolute;left:40px;bottom:40px;text-align:left"><div style="font-size:100px">ALEXANDER</div><div class="gold" style="font-size:132px">IN VENICE?</div></div>""",
    # C: the icon of Saint Sisoes before Alexander's bones
    "thumb-C-lost-tomb": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/sisoes-full.jpg') 30% 70%/125%;filter:contrast(1.15) saturate(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.6) 45%,rgba(9,13,22,0) 75%)"></div>
<div class="en" style="position:absolute;left:44px;top:150px;text-align:left"><div style="font-size:120px">THE LOST</div><div class="gold" style="font-size:170px">TOMB</div></div>
<div class="pill" style="left:46px;top:40px">323 BC → 2026</div>""",
}

if __name__ == "__main__":
    out = V / "thumbnails"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        for name, body in DRAFTS.items():
            tmp = Path("/tmp") / f"{name}.html"
            tmp.write_text("<html><head><meta charset=utf-8>" + BASE + "</head><body>" + body + "</body></html>", encoding="utf-8")
            pg.goto(tmp.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(600)
            pg.screenshot(path=str(out / f"{name}.png"))
            print(out / f"{name}.png")
        b.close()
    from PIL import Image
    for name in DRAFTS:
        Image.open(out / f"{name}.png").resize((320, 180), Image.LANCZOS).save(Path("/tmp") / f"{name}-320.png")
