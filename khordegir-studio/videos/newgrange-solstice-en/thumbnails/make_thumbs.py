# -*- coding: utf-8 -*-
"""Calm thumbnails for Newgrange and the Winter Sun (Mazda Podcast, calm history).
1280x720 PNG, HTML + headless Chromium (same tool as the other video/* packages).
Run from the video folder:  python3 thumbnails/make_thumbs.py
Also writes thumbnails/preview-320.png (all three at 320x180, the size YouTube shows on phones) to check readability.

Calm rules (PRINCIPLES.md, Mazda Podcast 2026-12-21): warm, dim pictures; brand gold #D4A52A on charcoal #0A0E15;
few words (<= 4); no red pills, no arrows, no shock faces, no outlines; no overclaim (the words match the video).
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

V = Path(__file__).resolve().parent.parent
FONTS = V.parent.parent / "khordegir" / "fonts"
LOGO = V.parent.parent / "khordegir" / "assets" / "logos" / "mazda-media-256.png"
IMG = V / "img"

BASE = f"""<style>
@font-face{{font-family:Mo;src:url('file://{FONTS}/Montserrat-800.woff2')}}
@font-face{{font-family:Mo6;src:url('file://{FONTS}/Montserrat-600.woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;background:#0A0E15;position:relative}}
.t{{font-family:Mo;color:#F3E6C4;line-height:1.0;letter-spacing:1px;text-shadow:0 4px 24px rgba(0,0,0,.85)}}
.gold{{color:#D4A52A}}
.k{{font-family:Mo6;color:#D4A52A;letter-spacing:8px;font-size:30px;text-transform:uppercase;text-shadow:0 2px 12px rgba(0,0,0,.9)}}
.logo{{position:absolute;width:64px;height:64px;background:url('file://{LOGO}') center/contain no-repeat;opacity:.9}}
.warm{{filter:sepia(.25) saturate(1.05) brightness(.78) contrast(1.05)}}
</style>"""

DRAFTS = {
    # A (recommended): the lit passage (Commons "2013 Solstice Newgrange"), warm and dim; "The Winter Sun".
    "thumb-A-the-winter-sun": f"""
<div class="warm" style="position:absolute;left:0;top:0;width:1280px;height:720px;background:url('file://{IMG}/wm-newgrange-passage.jpg') 50% 50%/cover;filter:blur(18px) brightness(.5)"></div>
<div class="warm" style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-solstice2013.jpg') 50% 50%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,#0A0E15 0%,#0A0E15 38%,rgba(10,14,21,.6) 52%,rgba(10,14,21,0) 66%)"></div>
<div style="position:absolute;inset:0;box-shadow:inset 0 0 160px rgba(0,0,0,.6)"></div>
<div class="k" style="position:absolute;left:64px;top:210px">Newgrange</div>
<div class="t" style="position:absolute;left:60px;top:260px;font-size:104px">The<br><span class="gold">Winter Sun</span></div>
<div class="logo" style="left:64px;bottom:48px"></div>""",
    # B: the white-fronted mound under a winter sky, two quiet words.
    "thumb-B-oldest-sunrise": f"""
<div class="warm" style="position:absolute;inset:0;background:url('file://{IMG}/wm-newgrange-mound.jpg') 50% 50%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,14,21,.82) 0%,rgba(10,14,21,.2) 48%,rgba(10,14,21,.1) 70%,rgba(10,14,21,.55) 100%)"></div>
<div class="t" style="position:absolute;left:0;right:0;top:54px;text-align:center;font-size:96px">A <span class="gold">5,000-Year</span> Sunrise</div>
<div class="logo" style="right:48px;bottom:40px"></div>""",
    # C: Duncan's Riders of the Sidhe (1911) + dawn: the legend of the Brú.
    "thumb-C-palace-of-light": f"""
<div class="warm" style="position:absolute;inset:0;background:url('file://{IMG}/wm-dingle-dawn.jpg') 50% 50%/cover"></div>
<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 70% 50%,rgba(10,14,21,.1) 0%,rgba(10,14,21,.8) 80%)"></div>
<div style="position:absolute;left:56px;top:70px;width:500px;height:326px;border:3px solid #D4A52A;background:url('file://{IMG}/wm-sidhe.jpg') 50% 50%/cover;filter:sepia(.15) brightness(.85);box-shadow:0 10px 40px rgba(0,0,0,.7)"></div>
<div class="t" style="position:absolute;left:60px;top:430px;font-size:88px">Palace <span class="gold">of Light</span></div>
<div class="logo" style="right:48px;bottom:40px"></div>""",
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
    sheet = Image.new("RGB", (3 * 320 + 4 * 10, 200), (10, 14, 21))
    for i, name in enumerate(DRAFTS):
        sheet.paste(Image.open(out / f"{name}.png").convert("RGB").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    sheet.save(out / "preview-320.png")
    print(out / "preview-320.png")
