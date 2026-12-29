# -*- coding: utf-8 -*-
"""Thumbnail drafts for Auld Lang Syne, English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): Burns' portrait vs his own manuscript: "WHO REALLY WROTE IT?"
    "thumb-A-who-really-wrote-it": f"""
<div style="position:absolute;left:0;top:0;width:520px;height:720px;background:url('file://{IMG}/wm-burns.jpg') 50% 18%/1500px auto;filter:contrast(1.15) brightness(1.0) sepia(.2)"></div>
<div style="position:absolute;left:520px;top:0;width:760px;height:720px;background:url('file://{IMG}/wm-ms.jpg') 50% 50%/1500px auto;filter:contrast(1.1) brightness(.5)"></div>
<div style="position:absolute;left:508px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div class="pill" style="left:40px;top:40px">AULD LANG SYNE</div>
<div class="en" style="position:absolute;left:560px;right:20px;top:120px;text-align:center;white-space:nowrap"><div style="font-size:92px">WHO REALLY</div><div class="gold" style="font-size:120px">WROTE IT?</div></div>
<div class="brand" style="left:560px;right:20px;text-align:center">THE SONG YOU SING AT MIDNIGHT</div>""",
    # B: sheet music, red cross: "THE WRONG TUNE"
    "thumb-B-tune-after-death": f"""
<div style="position:absolute;inset:0;background:#0b1018"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-sheet.jpg') 50% 50%/1500px auto;filter:contrast(1.2) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,1) 0%,rgba(9,13,22,.95) 48%,rgba(9,13,22,0) 62%)"></div>
<div class="en" style="position:absolute;left:50px;top:150px;text-align:left"><div style="font-size:96px">THE TUNE WAS</div><div class="red" style="font-size:112px">ADDED AFTER</div><div class="gold" style="font-size:130px">HE DIED</div></div>
<div class="pill" style="left:52px;top:40px">AULD LANG SYNE</div>
<div class="brand" style="left:52px">BURNS · AULD LANG SYNE · 1799</div>""",
    # C: Lombardo + cigars: "SPONSORED BY CIGARS"
    "thumb-C-cigars": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-timessq.jpg');background-size:1700px auto;background-position:50% 50%;filter:contrast(1.15) brightness(.5)"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 75% 40%,rgba(9,13,22,0) 20%,rgba(9,13,22,.85) 85%)"></div>
<div style="position:absolute;right:60px;top:50px;width:320px;height:320px;border-radius:50%;border:10px solid #F5B700;background:url('file://{IMG}/wm-lombardo.jpg') 50% 20%/520px auto;filter:contrast(1.15)"></div>
<div class="en" style="position:absolute;left:50px;bottom:90px;text-align:left"><div style="font-size:112px">NEW YEAR'S</div><div class="gold" style="font-size:120px">SPONSORED</div><div style="font-size:120px">BY CIGARS</div></div>
<div class="brand" style="left:52px">THE REAL STORY OF AULD LANG SYNE</div>""",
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
