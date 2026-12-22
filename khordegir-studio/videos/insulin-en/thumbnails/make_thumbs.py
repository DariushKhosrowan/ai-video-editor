# -*- coding: utf-8 -*-
"""Thumbnail drafts for Diabetes Was a Death Sentence. Then Came the $1 Patent (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): the first patient's face + the $1 hook the title promises
    "thumb-A-sold-for-1": f"""
<div style="position:absolute;left:0;top:0;width:620px;height:720px;background:url('file://{RAW}/thompson-orig.jpg') 52% 16%/230%;filter:contrast(1.25) brightness(.95) sepia(.25)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,0) 28%,rgba(9,13,22,.97) 55%)"></div>
<div class="en" style="position:absolute;left:600px;right:20px;top:70px;text-align:left"><div style="font-size:104px">SOLD FOR</div><div class="gold" style="font-size:300px;line-height:.9">$1</div></div>
<div class="pill" style="left:610px;top:520px;font-size:46px">THE INSULIN PATENT</div>
<div class="pill" style="left:36px;top:32px;background:#111">TORONTO · 1922</div>""",
    # B: the quote that has no evidence
    "thumb-B-never-said-it": f"""
<div style="position:absolute;right:0;top:0;width:640px;height:720px;background:url('file://{RAW}/banting-orig.jpg') 50% 20%/cover;filter:contrast(1.2) brightness(.9)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(270deg,rgba(9,13,22,0) 30%,rgba(9,13,22,.97) 58%)"></div>
<div class="en" style="position:absolute;left:44px;top:120px;text-align:left"><div style="font-size:120px">HE NEVER</div><div class="gold" style="font-size:150px">SAID IT?</div></div>
<div class="pill" style="left:46px;top:450px;font-size:44px">THE FAMOUS QUOTE</div>""",
    # C: the 1921 dog photo + what colleagues called the first extract
    "thumb-C-brown-muck": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/banting-best-orig.jpg') 50% 20%/cover;filter:contrast(1.2) brightness(.8) sepia(.3)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.96) 0%,rgba(9,13,22,.1) 62%)"></div>
<div class="en" style="position:absolute;left:40px;bottom:40px;text-align:left"><div style="font-size:110px">THICK BROWN</div><div class="gold" style="font-size:190px">MUCK</div></div>
<div class="pill" style="left:40px;top:36px">THE FIRST INSULIN · 1921</div>""",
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
