# -*- coding: utf-8 -*-
"""Thumbnail drafts for Why America Banned Haggis (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): the dish itself + the one-word promise of the title
    "thumb-A-banned-since-1971": f"""
<div style="position:absolute;left:0;top:0;width:700px;height:720px;background:url('file://{RAW}/haggis-content-full.jpg') 40% 50%/cover;filter:contrast(1.2) saturate(1.2)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,0) 34%,rgba(9,13,22,.97) 58%)"></div>
<div class="en" style="position:absolute;left:610px;right:24px;top:90px;text-align:left"><div class="red" style="font-size:126px;transform:rotate(-4deg)">BANNED</div><div style="font-size:80px;margin-top:22px">IN THE USA</div></div>
<div class="pill" style="left:620px;top:470px;font-size:54px">SINCE 1971</div>
<div class="pill" style="left:36px;top:32px;background:#111">SCOTLAND'S NATIONAL DISH</div>""",
    # B: the governor's joke order
    "thumb-B-legal-joke": f"""
<div style="position:absolute;right:0;top:0;width:620px;height:720px;background:url('file://{IMG}/healey.jpg') 50% 30%/cover;filter:contrast(1.1)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(270deg,rgba(9,13,22,0) 32%,rgba(9,13,22,.97) 58%)"></div>
<div class="en" style="position:absolute;left:44px;top:110px;text-align:left"><div style="font-size:118px">HAGGIS</div><div class="gold" style="font-size:150px">LEGAL?</div></div>
<div class="pill" style="left:46px;top:470px;font-size:48px">IT WAS A JOKE</div>""",
    # C: the wild haggis gag
    "thumb-C-is-it-an-animal": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/wild-haggis-full.jpg') 50% 45%/cover;filter:contrast(1.15) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.96) 0%,rgba(9,13,22,.05) 60%)"></div>
<div class="en" style="position:absolute;left:40px;bottom:40px;text-align:left"><div style="font-size:100px">IS HAGGIS</div><div class="gold" style="font-size:160px">AN ANIMAL?</div></div>
<div class="pill" style="left:40px;top:36px">BANNED IN THE USA</div>""",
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
