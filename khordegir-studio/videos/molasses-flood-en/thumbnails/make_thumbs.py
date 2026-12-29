# -*- coding: utf-8 -*-
"""Thumbnail drafts for The Great Molasses Flood (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): the 1919 aftermath photo, tinted molasses-brown, huge "WAVE OF MOLASSES", red pill BOSTON 1919
    "thumb-A-wave-of-molasses": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/wm-aftermath-bpl.jpg') center 40%/cover;filter:sepia(1) saturate(2.2) hue-rotate(-12deg) contrast(1.25) brightness(.8)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(9,13,22,.15) 0%,rgba(40,18,4,.35) 45%,rgba(9,13,22,.92) 100%)"></div>
<div class="pill" style="left:40px;top:36px">BOSTON · 1919</div>
<div class="en" style="position:absolute;left:40px;right:40px;bottom:70px;text-align:left">
  <div style="font-size:96px">A WAVE OF</div><div class="amber" style="font-size:176px;letter-spacing:-3px">MOLASSES</div></div>
<div class="brand" style="right:40px">ENGLISH CONVEY</div>""",
    # B: syrup macro vs aftermath, "35 MPH" — the paradox (slow syrup, deadly speed)
    "thumb-B-35-mph": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{RAW}/wm-blackstrap.jpg') center/cover;filter:saturate(1.3) contrast(1.15)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{RAW}/wm-bera-054.jpg') center/cover;filter:contrast(1.2) brightness(.85)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.85) 0%,rgba(9,13,22,0) 55%)"></div>
<div class="en" style="position:absolute;left:0;right:0;bottom:60px;text-align:center"><div style="font-size:84px">SYRUP AT</div><div class="gold" style="font-size:190px">35 MPH</div></div>
<div class="pill" style="left:40px;top:36px">BOSTON · 1919</div>""",
    # C: the tank before the disaster with a red ring, "THEY HID THE LEAKS"
    "thumb-C-they-hid-the-leaks": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/wm-tank-before-full.jpg') center/cover;filter:contrast(1.3) brightness(.9) sepia(.35)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.2) 62%)"></div>
<div style="position:absolute;left:690px;top:100px;width:540px;height:340px;border:16px solid #E11D2E;border-radius:50%;box-shadow:0 0 26px #000"></div>
<div class="en" style="position:absolute;left:46px;top:130px;font-size:132px;text-align:left">THEY<br><span class="red">HID</span> THE<br>LEAKS</div>
<div class="brand" style="left:48px">THE GREAT MOLASSES FLOOD · 1919</div>""",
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
