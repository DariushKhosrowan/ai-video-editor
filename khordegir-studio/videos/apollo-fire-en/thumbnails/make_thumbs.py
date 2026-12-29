# -*- coding: utf-8 -*-
"""Thumbnail drafts for The Fire That Got Us to the Moon (Apollo 1) (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): the crew in front of Pad 34 (left) vs their mission patch lying on the lunar surface (right)
    "thumb-A-patch-on-moon": f"""
<div style="position:absolute;left:0;top:0;width:720px;height:720px;background:url('file://{RAW}/a1-crew-full.jpg') 50% 50%/auto 100%;filter:contrast(1.15) saturate(1.1)"></div>
<div style="position:absolute;left:720px;top:0;width:560px;height:720px;background:url('file://{RAW}/a11-boot-full.jpg') 50% 50%/cover;filter:contrast(1.2) brightness(.9)"></div>
<div style="position:absolute;left:712px;top:0;width:16px;height:720px;background:#F5B700"></div>
<div style="position:absolute;left:820px;top:130px;width:360px;height:360px;border-radius:50%;background:url('file://{RAW}/a1-patch-full.jpg') 50% 50%/112%;box-shadow:0 18px 40px rgba(0,0,0,.85);transform:rotate(-10deg)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(9,13,22,0) 55%,rgba(9,13,22,.92) 100%)"></div>
<div class="en" style="position:absolute;left:0;width:720px;bottom:44px;text-align:center;font-size:96px">NEVER<br>FLEW</div>
<div class="en" style="position:absolute;left:720px;width:560px;bottom:44px;text-align:center;font-size:96px"><span class="gold">ON THE<br>MOON</span></div>
<div class="pill" style="left:40px;top:36px">APOLLO 1</div>""",
    # B: the charred cabin + "15 SECONDS"
    "thumb-B-15-seconds": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/a1-fire-full.jpg') 50% 50%/cover;filter:contrast(1.3) saturate(1.3) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.96) 0%,rgba(9,13,22,.75) 42%,rgba(9,13,22,0) 75%)"></div>
<div class="en" style="position:absolute;left:46px;top:120px;text-align:left"><div class="red" style="font-size:280px">15</div><div style="font-size:120px">SECONDS</div></div>
<div class="pill" style="left:48px;top:40px">27 JAN 1967</div>""",
    # C: the Apollo 1 hatch + "THE DOOR WOULDN'T OPEN"
    "thumb-C-door": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/a1-hatch-full.jpg') 50% 50%/cover;filter:contrast(1.25) brightness(.8)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.2) 62%)"></div>
<div class="en" style="position:absolute;left:0;right:0;bottom:44px;text-align:center"><div style="font-size:110px">THE DOOR</div><div class="gold" style="font-size:150px">WOULDN'T OPEN</div></div>
<div class="pill" style="right:40px;top:36px">APOLLO 1 · 1967</div>""",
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
