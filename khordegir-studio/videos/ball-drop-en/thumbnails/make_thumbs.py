# -*- coding: utf-8 -*-
"""Thumbnail drafts for Why New York Drops a Ball at Midnight (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): Greenwich's red time ball vs today's Times Square ball, split by a red bar; "1833" is the hook number
    "thumb-A-1833": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{RAW}/wm-gr-timeball-colonnade-full.jpg') 50% 40%/cover;filter:saturate(1.35) contrast(1.15)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{RAW}/wm-ts-nye-crowd-2025.jpg') 64% 0%/auto 150%;filter:saturate(1.2) contrast(1.1)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.9) 0%,rgba(9,13,22,0) 58%)"></div>
<div class="pill" style="left:40px;top:36px">GREENWICH</div><div class="pill" style="right:40px;top:36px">TIMES SQUARE</div>
<div class="en" style="position:absolute;left:0;right:0;bottom:56px;text-align:center"><div style="font-size:80px">SAILORS DID IT</div><div class="gold" style="font-size:200px">IN 1833</div></div>""",
    # B: Times Square ball and numerals, "DOING IT WRONG?" (question, not a claim) — pairs with A/B title #2
    "thumb-B-doing-it-wrong": f"""
<div style="position:absolute;left:700px;top:0;width:580px;height:720px;background:url('file://{RAW}/wm-ts-nye-crowd-2025.jpg') 62% 6%/auto 125%;filter:saturate(1.3) contrast(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.35) 60%,rgba(9,13,22,0) 100%)"></div>
<div style="position:absolute;left:640px;top:330px;width:640px;height:390px;background:linear-gradient(0deg,#090d16 55%,rgba(9,13,22,0))"></div>
<div class="en" style="position:absolute;left:46px;top:120px;font-size:150px;text-align:left">DOING<br>IT <span class="red">WRONG?</span></div>
<div class="pill" style="left:48px;top:40px">SINCE 1907</div>
<div class="brand" style="left:48px">ENGLISH CONVEY</div>""",
    # C: Greenwich ball against the sky, "IT FALLS AT 1 P.M." — the strange rule from the hook
    "thumb-C-falls-at-1pm": f"""
<div style="position:absolute;left:-120px;top:0;width:960px;height:720px;background:url('file://{RAW}/wm-gr-one-oclock-full.jpg') 50% 20%/cover;filter:saturate(1.4) contrast(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,0) 30%,rgba(9,13,22,.92) 75%)"></div>
<div class="en" style="position:absolute;right:46px;top:150px;font-size:118px;text-align:right">THE BALL<br>THAT FALLS<br><span class="gold">AT 1 P.M.</span></div>
<div class="brand" style="right:48px">BEFORE TIMES SQUARE</div>""",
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
