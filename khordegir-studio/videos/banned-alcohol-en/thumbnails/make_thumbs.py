# -*- coding: utf-8 -*-
"""Thumbnail drafts for Alcohol Was Banned (Banned & Backfired ep. 3), English channel (1280x720 PNG), HTML + headless Chromium.
Run from the video folder:  python3 thumbnails/make_thumbs.py
(if Chromium libs are missing: LD_LIBRARY_PATH=/tmp/chromelibs/usr/lib/aarch64-linux-gnu)"""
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
    # A (recommended): agents pouring liquor into a sewer (B&W), "THEY POISONED IT" — the cold open in one frame
    "thumb-A-they-poisoned-it": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-sewer-pour.jpg');filter:contrast(1.25) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.05) 30%,rgba(9,13,22,.92) 75%)"></div>
<div class="en" style="position:absolute;right:46px;top:130px;font-size:132px;text-align:right">THEY<br><span class="red">POISONED</span><br>IT</div>
<div class="pill" style="left:40px;top:40px">USA · 1920s</div>
<div style="position:absolute;right:52px;top:52px;font-family:Mo;font-size:34px;color:#fff;background:rgba(0,0,0,.65);padding:6px 16px;border-radius:8px">10,000+ DEAD · EST.</div>
<div class="brand" style="right:52px">BANNED &amp; BACKFIRED · EP. 3</div>""",
    # B: the 1924 whiskey prescription, red ring, "$40M LOOPHOLE"
    "thumb-B-40m-loophole": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-prescription-1924.jpg');filter:saturate(1.1) contrast(1.15) brightness(.9)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.1) 55%)"></div>
<div style="position:absolute;left:520px;top:110px;width:520px;height:330px;border:14px solid #E11D2E;border-radius:50%;box-shadow:0 0 26px #000"></div>
<div class="en" style="position:absolute;left:50px;right:50px;bottom:70px;text-align:center"><span class="gold" style="font-size:150px">$40M</span><span style="font-size:110px;margin-left:34px">LOOPHOLE</span></div>
<div class="pill" style="left:40px;top:40px">DOCTOR'S ORDERS · 1924</div>
<div class="brand" style="left:0;right:0;text-align:center">BANNED &amp; BACKFIRED · EP. 3</div>""",
    # C: NYT 1919 front page vs the 21st Amendment, "DRY FOR 13 YEARS"
    "thumb-C-dry-13-years": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-nyt-1919.jpg') 50% 40%/cover;filter:contrast(1.2) brightness(.8)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-21st-amendment.jpg') 50% 30%/cover;filter:contrast(1.1) brightness(.75)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.85) 0%,rgba(9,13,22,0) 55%)"></div>
<div class="en" style="position:absolute;left:30px;right:30px;bottom:80px;text-align:center;white-space:nowrap"><span style="font-size:96px">DRY FOR </span><span class="gold" style="font-size:122px">13 YEARS</span></div>
<div class="pill" style="left:40px;top:40px">1919</div><div class="pill" style="right:40px;top:40px">1933</div>
<div class="brand" style="left:0;right:0;text-align:center">BANNED &amp; BACKFIRED · EP. 3</div>""",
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
