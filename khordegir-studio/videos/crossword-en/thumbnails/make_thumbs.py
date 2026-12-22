# -*- coding: utf-8 -*-
"""Thumbnail drafts for The Crossword That Almost Gave Away D-Day (English Convey), 1280x720 PNG, HTML + headless Chromium.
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
    # A (recommended): Omaha Beach ('Into the Jaws of Death') + a crossword row spelling OVERLORD with a TOP SECRET stamp
    "thumb-A-overlord-grid": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/dd-jaws-full.jpg') 50% 55%/cover;filter:contrast(1.25) brightness(.8)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(9,13,22,.15) 0%,rgba(9,13,22,.55) 45%,rgba(9,13,22,.92) 100%)"></div>
<div style="position:absolute;left:56px;top:250px;display:flex;gap:10px">
  {''.join(f'<div style="width:136px;height:136px;background:#fff;border:6px solid #000;position:relative;box-shadow:0 8px 24px rgba(0,0,0,.7)"><span style="position:absolute;left:6px;top:2px;font-size:22px;color:#000">{"1" if i==0 else ""}</span><div style="font-size:104px;color:#000;text-align:center;line-height:136px">{c}</div></div>' for i,c in enumerate("OVERLORD"))}
</div>
<div style="position:absolute;right:40px;top:44px;transform:rotate(-8deg);border:10px solid #E11D2E;color:#E11D2E;font-size:64px;padding:4px 22px;letter-spacing:4px;background:rgba(255,255,255,.88)">TOP SECRET</div>
<div class="en" style="position:absolute;left:0;right:0;bottom:46px;text-align:center;font-size:112px">IN THE <span class="gold">CROSSWORD</span></div>
<div class="pill" style="left:48px;top:40px">MAY 1944</div>""",
    # B: Bletchley Park mansion + "12 MINUTES" (the 1942 Telegraph speed test that led to codebreaking jobs)
    "thumb-B-12-minutes": f"""
<div style="position:absolute;left:380px;top:0;width:900px;height:720px;background:url('file://{RAW}/bp-mansion-full.jpg') 50% 50%/cover;filter:saturate(1.3) contrast(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.97) 0%,rgba(9,13,22,.85) 45%,rgba(9,13,22,0) 78%)"></div>
<div class="en" style="position:absolute;left:46px;top:150px;text-align:left"><div class="gold" style="font-size:250px">12</div><div style="font-size:120px">MINUTES</div><div style="font-size:64px;margin-top:14px">CODEBREAKER TEST</div></div>
<div class="pill" style="left:48px;top:40px">BLETCHLEY · 1942</div>""",
    # C: Utah Beach + "THE LEAK WAS A KID?" (question mark: French's account is disputed)
    "thumb-C-schoolboy": f"""
<div style="position:absolute;inset:0;background:url('file://{RAW}/dd-utah-full.jpg') 50% 50%/cover;filter:contrast(1.25) brightness(.85)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.95) 0%,rgba(9,13,22,.2) 65%)"></div>
<div class="en" style="position:absolute;left:0;right:0;bottom:44px;text-align:center"><div style="font-size:104px">THE LEAK WAS</div><div class="gold" style="font-size:190px">A KID?</div></div>
<div class="pill" style="right:40px;top:36px">AGE 14 · 1944</div>""",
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
