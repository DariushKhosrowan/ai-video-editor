# -*- coding: utf-8 -*-
"""Thumbnail drafts for The 12 Days of Christmas myth, English channel (1280x720 PNG), HTML + headless Chromium.
Run from the video folder:  python3 thumbnails/make_thumbs.py
(if Chromium libs are missing: LD_LIBRARY_PATH=/tmp/pwlibs/usr/lib/aarch64-linux-gnu)"""
from pathlib import Path

from playwright.sync_api import sync_playwright

V = Path(__file__).resolve().parent.parent
FONTS = V.parent.parent / "khordegir" / "fonts"
IMG = V / "img"

BASE = f"""<style>
@font-face{{font-family:Vz;src:url('file://{FONTS}/Vazirmatn-Black.woff2')}}
@font-face{{font-family:VzB;src:url('file://{FONTS}/Vazirmatn-Bold.woff2')}}
@font-face{{font-family:Mo;src:url('file://{FONTS}/Montserrat-900.woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;background:#090d16;position:relative;font-family:Vz}}
.bg{{position:absolute;inset:0;background-size:cover;background-position:center}}
.fa{{direction:rtl;font-family:Vz;color:#fff;line-height:1.02;
     text-shadow:0 6px 0 #000,0 0 28px rgba(0,0,0,.85);-webkit-text-stroke:3px #000;paint-order:stroke fill}}
.en{{font-family:Mo;color:#fff;line-height:.95;letter-spacing:-1px;text-transform:uppercase;
     text-shadow:0 6px 0 #000,0 0 28px rgba(0,0,0,.85);-webkit-text-stroke:3px #000;paint-order:stroke fill}}
.gold{{color:#F5B700}} .red{{color:#ff3b3b}}
.pill{{position:absolute;font-family:Mo;font-size:30px;letter-spacing:2px;color:#fff;background:#E11D2E;padding:8px 18px;border-radius:10px}}
.brand{{position:absolute;bottom:22px;font-family:Mo;font-size:24px;letter-spacing:3px;color:#F5B700}}
</style>"""

DRAFTS = {
    # A (recommended): partridge photo + struck-through SECRET CODE
    "thumb-A-secret-code": f"""
<div class="bg" style="background:#0b1018"></div>
<div style="position:absolute;right:0;top:0;width:760px;height:720px;background:url('file://{IMG}/wm-partridge.jpg') 38% 45%/auto 900px no-repeat;filter:contrast(1.15) saturate(1.2)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,1) 0%,rgba(9,13,22,.9) 42%,rgba(9,13,22,0) 66%)"></div>
<div class="pill" style="left:50px;top:40px">12 DAYS OF CHRISTMAS</div>
<div class="en" style="position:absolute;left:50px;top:120px;text-align:left"><div class="red" style="font-size:150px;text-decoration:line-through;text-decoration-thickness:14px">SECRET</div><div class="red" style="font-size:150px;text-decoration:line-through;text-decoration-thickness:14px">CODE?</div><div class="gold" style="font-size:170px">NOPE.</div></div>
<div class="brand" style="left:52px">THE REAL STORY</div>""",
    # B: the price tag
    "thumb-B-price-tag": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-swan.jpg');background-size:1500px auto;background-position:50% 60%;filter:contrast(1.15) brightness(.6)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.6) 60%,rgba(9,13,22,.1) 100%)"></div>
<div class="pill" style="left:50px;top:40px">ALL 364 GIFTS</div>
<div class="en" style="position:absolute;left:50px;top:130px;text-align:left"><div class="gold" style="font-size:170px">$223,602</div><div style="font-size:100px">FOR A SONG?!</div></div>
<div class="brand" style="left:52px">THE 12 DAYS OF CHRISTMAS, PRICED (2026)</div>""",
    # C: the 1780 title page
    "thumb-C-1780-game": f"""
<div class="bg" style="background:#0b1018"></div>
<div style="position:absolute;right:60px;top:0;width:560px;height:720px;background:url('file://{IMG}/wm-mirth.jpg') 50% 50%/auto 760px no-repeat;filter:contrast(1.1)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,1) 0%,rgba(9,13,22,.95) 50%,rgba(9,13,22,0) 62%)"></div>
<div class="en" style="position:absolute;left:50px;top:130px;text-align:left"><div class="gold" style="font-size:190px">1780</div><div style="font-size:104px">IT WAS</div><div style="font-size:104px">A GAME</div></div>
<div class="pill" style="left:50px;top:40px">NOT A CODE</div>
<div class="brand" style="left:52px">THE REAL FIRST PRINTING</div>""",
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
