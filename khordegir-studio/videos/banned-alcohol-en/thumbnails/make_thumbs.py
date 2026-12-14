# -*- coding: utf-8 -*-
"""Thumbnail drafts for Alcohol Was Banned (Banned & Backfired ep. 3), English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): Capone's mugshot vs liquor going down the sewer, "IT MADE HIM RICH" (face + conflict + payoff)
    "thumb-A-made-him-rich": f"""
<div style="position:absolute;left:0;top:0;width:660px;height:720px;background:url('file://{IMG}/wm-capone-mugshot.jpg') 78% 30%/1380px auto;filter:contrast(1.25) brightness(1.02)"></div>
<div style="position:absolute;left:660px;top:0;width:620px;height:720px;background:url('file://{IMG}/wm-leach-sewer.jpg') 45% 60%/cover;filter:contrast(1.15) brightness(.8) sepia(.35)"></div>
<div style="position:absolute;left:648px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.75) 0%,rgba(9,13,22,0) 45%)"></div>
<div class="pill" style="left:40px;top:40px">USA · 1920–1933</div>
<div class="en" style="position:absolute;left:680px;right:24px;bottom:70px;text-align:center;white-space:nowrap"><div style="font-size:100px">THE BAN</div><div class="gold" style="font-size:96px">MADE HIM</div><div class="gold" style="font-size:150px">RICH</div></div>
<div class="brand" style="left:680px;right:24px;text-align:center">BANNED &amp; BACKFIRED · EP. 3</div>""",
    # B: liquor poured into the sewer, a number: "32,000 SECRET BARS"
    "thumb-B-32000-secret-bars": f"""
<div style="position:absolute;inset:0;background:#0b1018"></div>
<div style="position:absolute;left:560px;top:0;width:720px;height:720px;background:url('file://{IMG}/wm-speakeasy-dubois.jpg') -280px 0/1280px 720px no-repeat;filter:saturate(1.35) contrast(1.1)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,1) 0%,rgba(9,13,22,.9) 42%,rgba(9,13,22,0) 62%)"></div>
<div class="en" style="position:absolute;left:50px;top:120px;text-align:left"><div class="gold" style="font-size:170px">32,000</div><div style="font-size:112px">SECRET</div><div class="red" style="font-size:112px">BARS</div></div>
<div class="pill" style="left:52px;top:40px">ONE CITY · NEW YORK</div>
<div class="brand" style="left:52px">BANNED &amp; BACKFIRED · EP. 3</div>""",
    # C: the government poison: sewer photo + warning label "MORE POISON"
    "thumb-C-more-poison": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-leach-sewer.jpg');background-position:50% 55%;filter:contrast(1.2) brightness(.7)"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 70% 50%,rgba(9,13,22,0) 20%,rgba(9,13,22,.8) 80%)"></div>
<div style="position:absolute;right:60px;top:70px;transform:rotate(-6deg);border:12px solid #E11D2E;color:#E11D2E;font-family:Mo;font-size:92px;padding:6px 26px;background:rgba(255,255,255,.93);letter-spacing:3px">☠ POISON</div>
<div class="en" style="position:absolute;left:50px;bottom:90px;text-align:left"><div style="font-size:104px">THE GOVERNMENT</div><div class="red" style="font-size:132px">ADDED IT</div></div>
<div class="brand" style="left:52px">BANNED &amp; BACKFIRED · EP. 3</div>""",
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
