# -*- coding: utf-8 -*-
"""Thumbnail drafts for Banned Christmas, English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (Gemini's pick, refined): the 1652 woodcut, Father Christmas told "Keep out", vs a glowing modern tree.
    "thumb-A-it-was-illegal": f"""
<div style="position:absolute;left:0;top:0;width:620px;height:720px;background:#e9e1cf url('file://{IMG}/wm-vindication-father-christmas.jpg') -590px -70px/2000px auto;filter:grayscale(1) contrast(1.25) brightness(.85)"></div>
<div style="position:absolute;left:620px;top:0;width:660px;height:720px;background:url('file://{IMG}/wm-christmas-tree-square.jpg') 55% 45%/cover;filter:saturate(1.35) brightness(1.05)"></div>
<div style="position:absolute;left:606px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:linear-gradient(90deg,rgba(9,13,22,.15),rgba(9,13,22,.75))"></div>
<div class="en" style="position:absolute;right:46px;top:120px;font-size:132px;text-align:right">IT WAS<br><span class="red">ILLEGAL</span></div>
<div class="pill" style="right:50px;top:420px">CHRISTMAS · 1647</div>
<div style="position:absolute;left:360px;top:500px;width:210px;height:210px;border:20px solid #E11D2E;border-radius:50%;box-shadow:0 0 30px #000;transform:translateY(-20px)"></div>
<div style="position:absolute;left:360px;top:575px;width:210px;height:20px;background:#E11D2E;transform:rotate(-45deg)"></div>
<div class="brand" style="right:52px">ENGLISH CONVEY</div>""",
    # B: the mob football crowd, "IT BACKFIRED" — the cold open in one frame
    "thumb-B-it-backfired": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-mob-football.jpg');filter:saturate(1.3) contrast(1.1) brightness(.95)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.1) 55%)"></div>
<div style="position:absolute;left:60px;top:60px;transform:rotate(-6deg);border:10px solid #E11D2E;color:#E11D2E;font-family:Mo;font-size:84px;padding:6px 26px;background:rgba(255,255,255,.88);letter-spacing:4px">BANNED</div>
<div class="en" style="position:absolute;left:0;right:0;bottom:80px;font-size:150px;text-align:center">IT <span class="gold">BACKFIRED</span></div>
<div class="brand" style="left:0;right:0;text-align:center">ENGLISH CONVEY</div>""",
    # C: the glowing tree behind crime-scene tape, "THE FORBIDDEN TREE"
    "thumb-C-forbidden-tree": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-christmas-tree-square.jpg');background-position:40% 45%;filter:saturate(1.4) brightness(1.05)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(270deg,rgba(9,13,22,.1) 30%,rgba(9,13,22,.85) 75%)"></div>
<div style="position:absolute;left:-80px;top:470px;width:1500px;height:70px;background:#F5B700;transform:rotate(-8deg);font-family:Mo;font-size:38px;line-height:70px;color:#111;letter-spacing:5px;white-space:nowrap;box-shadow:0 10px 30px #000">&nbsp;&nbsp;BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED</div>
<div style="position:absolute;left:-80px;top:610px;width:1500px;height:70px;background:#F5B700;transform:rotate(4deg);font-family:Mo;font-size:38px;line-height:70px;color:#111;letter-spacing:5px;white-space:nowrap;box-shadow:0 10px 30px #000">&nbsp;&nbsp;DO NOT CELEBRATE &nbsp;✕&nbsp; DO NOT CELEBRATE &nbsp;✕&nbsp; DO NOT CELEBRATE</div>
<div class="en" style="position:absolute;left:50px;top:60px;font-size:118px;text-align:left">THE<br><span class="red">FORBIDDEN</span><br>TREE</div>
<div class="brand" style="left:52px">ENGLISH CONVEY</div>""",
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
