# -*- coding: utf-8 -*-
"""Thumbnail drafts for The 4,000-Year-Old Promise You'll Break in January, English Convey (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): the cold open in one frame. Babylon's walls, a red hand print, "SLAPPED FOR NEW YEAR"
    "thumb-A-slapped-for-new-year": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-babylon-street.jpg');filter:saturate(1.3) contrast(1.15) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.55) 48%,rgba(9,13,22,0) 75%)"></div>
<svg style="position:absolute;right:40px;top:230px;transform:rotate(14deg);filter:drop-shadow(0 0 18px #000)" width="300" height="360" viewBox="0 0 100 120">
 <path fill="#E11D2E" fill-opacity=".92" d="M30 118 C14 112 8 92 10 74 L6 46 C5 40 13 38 15 44 L21 66 L19 18 C19 11 28 11 28 18 L31 58 L33 8 C33 0 43 0 43 8 L43 58 L48 12 C49 5 58 6 57 13 L54 60 L62 26 C64 19 72 21 70 28 L62 72 C60 90 56 108 46 116 Z"/>
</svg>
<div class="en" style="position:absolute;left:52px;top:150px;text-align:left"><div class="red" style="font-size:168px">SLAPPED</div><div style="font-size:92px;margin-top:10px">FOR NEW</div><div class="gold" style="font-size:92px">YEAR</div></div>
<div class="pill" style="left:52px;top:52px">BABYLON · AKITU</div>
<div class="brand" style="left:54px">ENGLISH CONVEY · HISTORY</div>""",
    # B: Caesar's head + "THE 445-DAY YEAR"
    "thumb-B-445-day-year": f"""
<div style="position:absolute;inset:0;background:radial-gradient(circle at 30% 45%,#3a2a12 0%,#090d16 70%)"></div>
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-caesar-tusculum.jpg') 50% 40%/1500px auto;filter:contrast(1.25) brightness(1.05);-webkit-mask-image:linear-gradient(90deg,#000 70%,transparent)"></div>
<div class="en" style="position:absolute;right:50px;top:120px;text-align:right"><div style="font-size:96px">THE</div><div class="gold" style="font-size:230px;line-height:.9">445</div><div style="font-size:96px">DAY YEAR</div></div>
<div class="pill" style="right:52px;top:44px">46 B.C.</div>
<div class="brand" style="right:54px">ENGLISH CONVEY · HISTORY</div>""",
    # C: the Feast of the Pheasant painting, "200 KNIGHTS · 0 CRUSADES"
    "thumb-C-200-knights-0-crusades": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-voeu-du-faisan.jpg');filter:saturate(1.3) contrast(1.15) brightness(.7)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.2) 70%)"></div>
<div class="en" style="position:absolute;left:0;right:0;bottom:90px;text-align:center"><div style="font-size:124px">200 KNIGHTS</div><div class="red" style="font-size:150px">0 CRUSADES</div></div>
<div class="pill" style="left:40px;top:40px">LILLE · 1454</div>
<div class="brand" style="left:0;right:0;text-align:center">ENGLISH CONVEY · HISTORY</div>""",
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
