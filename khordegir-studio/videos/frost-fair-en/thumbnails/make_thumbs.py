# -*- coding: utf-8 -*-
"""Thumbnail drafts for The Thames Froze Solid. So London Threw a Party. (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): Thomas Wyke's frost fair painting full-bleed (tents and crowds on the frozen Thames) + "A PARTY ON THE ICE"
    "thumb-A-party-on-ice": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/ff-wyke-1684-full.jpg') 50% 100%/cover;filter:saturate(1.6) contrast(1.25)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(9,13,22,.9) 0%,rgba(9,13,22,.35) 42%,rgba(9,13,22,0) 62%)"></div>
<div class="en" style="position:absolute;left:0;right:0;top:40px;text-align:center"><div style="font-size:104px">A PARTY ON</div><div class="gold" style="font-size:176px">THE ICE</div></div>
<div class="pill" style="right:40px;bottom:36px">LONDON · 1684</div>""",
    # B: Clennell's 1814 fair + "AN ELEPHANT ON THE THAMES?" (a question: the elephant is reported, not photographed)
    "thumb-B-elephant": f"""
<div style="position:absolute;left:420px;top:0;width:860px;height:720px;background:url('file://{RAW}/ff-clennell-1814-full.jpg') 50% 35%/cover;filter:saturate(1.35) contrast(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.97) 0%,rgba(9,13,22,.75) 40%,rgba(9,13,22,0) 75%)"></div>
<div class="en" style="position:absolute;left:46px;top:130px;font-size:132px;text-align:left">AN<br><span class="gold">ELEPHANT</span><br>ON ICE?</div>
<div class="pill" style="left:48px;top:40px">LONDON · 1814</div>
<div class="brand" style="left:48px">ENGLISH CONVEY</div>""",
    # C: the culprit — Old London Bridge (left) vs the same river crossing's 1831 successor now in the Arizona desert (right)
    "thumb-C-blame-the-bridge": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{RAW}/lb-dejongh-full.jpg') 50% 50%/cover;filter:saturate(1.3) contrast(1.15)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{RAW}/lb-havasu-full.jpg') 50% 50%/cover;filter:saturate(1.3) contrast(1.1)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,0) 60%)"></div>
<div class="pill" style="left:40px;top:36px">LONDON</div><div class="pill" style="right:40px;top:36px">ARIZONA?!</div>
<div class="en" style="position:absolute;left:0;right:0;bottom:52px;text-align:center"><div style="font-size:96px">BLAME THE</div><div class="gold" style="font-size:200px">BRIDGE</div></div>""",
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
