# -*- coding: utf-8 -*-
"""Thumbnail drafts for Banned & Backfired: Tobacco, English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): one day apart. Left = can buy for life (green), right = never (red)
    "thumb-A-one-day-apart": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-sign.jpg') 50% 50%/1300px auto;filter:contrast(1.1) brightness(.45) saturate(.6)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-sign.jpg') 20% 50%/1300px auto;filter:contrast(1.2) brightness(.35) hue-rotate(-30deg)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:640px;background:#F5B700"></div>
<div class="pill" style="left:40px;top:36px">BANNED & BACKFIRED</div>
<div class="en" style="position:absolute;left:20px;width:600px;top:170px;text-align:center"><div style="font-size:60px">31 DEC 2008</div><div style="font-size:150px;color:#35e06a;line-height:1">YES</div></div>
<div class="en" style="position:absolute;left:660px;width:600px;top:170px;text-align:center"><div style="font-size:60px">1 JAN 2009</div><div class="red" style="font-size:150px;line-height:1">NEVER</div></div>
<div class="brand" style="left:0;right:0;text-align:center">BUYING CIGARETTES, FROM 1 JAN 2027</div>""",
    # B: the sultan
    "thumb-B-sultan": f"""
<div style="position:absolute;inset:0;background:#0b1018"></div>
<div style="position:absolute;left:720px;top:0;width:560px;height:720px;background:url('file://{IMG}/wm-murad.jpg') 50% 20%/1100px auto;filter:contrast(1.15) saturate(1.1)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,1) 0%,rgba(9,13,22,.95) 52%,rgba(9,13,22,0) 66%)"></div>
<div class="pill" style="left:52px;top:40px">BANNED & BACKFIRED</div>
<div class="en" style="position:absolute;left:50px;top:150px;text-align:left"><div style="font-size:92px">HE BANNED</div><div class="red" style="font-size:150px">SMOKING</div><div class="gold" style="font-size:92px">OR ELSE</div></div>
<div class="brand" style="left:52px">THE SULTAN · 1633</div>""",
    # C: the king and the 40x tax
    "thumb-C-king-tax": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-counter.jpg');background-size:1300px auto;background-position:50% 30%;filter:contrast(1.2) brightness(.45)"></div>
<div style="position:absolute;right:50px;top:40px;width:360px;height:420px;border:10px solid #F5B700;background:url('file://{IMG}/wm-james.jpg') 50% 8%/auto 800px"></div>
<div class="en" style="position:absolute;left:50px;top:90px;text-align:left"><div class="gold" style="font-size:230px;line-height:.9">40X</div><div style="font-size:90px">TAX HIKE</div><div class="red" style="font-size:90px">STILL SMOKED</div></div>
<div class="pill" style="left:52px;bottom:70px">KING JAMES · 1604</div>""",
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
