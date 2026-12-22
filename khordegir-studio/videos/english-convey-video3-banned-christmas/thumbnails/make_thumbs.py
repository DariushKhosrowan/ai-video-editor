# -*- coding: utf-8 -*-
"""Thumbnail drafts for Video #3 (1280x720 PNG), rendered with HTML + headless Chromium so Persian is shaped/RTL-correct.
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
.gold{{color:#F5B700}} .red{{color:#ff3b3b}}
.pill{{position:absolute;font-family:Mo;font-size:30px;letter-spacing:2px;color:#fff;background:#E11D2E;padding:8px 18px;border-radius:10px}}
.brand{{position:absolute;bottom:22px;font-family:Mo;font-size:24px;letter-spacing:3px;color:#F5B700}}
</style>"""

DRAFTS = {
    # A — the stern Puritan face vs the glowing tree, a red "banned" stamp: emotion = defiance / outrage
    "thumb-A-cromwell-vs-tree": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-christmas-tree-square.jpg');filter:brightness(.9) saturate(1.25)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.0) 35%,rgba(9,13,22,.88) 70%)"></div>
<div style="position:absolute;left:0;top:0;width:560px;height:720px;background:url('file://{IMG}/wm-cromwell-cooper.jpg') 50% 30%/cover;
  -webkit-mask-image:linear-gradient(90deg,#000 70%,transparent);filter:contrast(1.15) brightness(1.05)"></div>
<div style="position:absolute;left:470px;top:400px;width:230px;height:230px;border:20px solid #E11D2E;border-radius:50%;box-shadow:0 0 30px #000"></div>
<div style="position:absolute;left:470px;top:505px;width:230px;height:20px;background:#E11D2E;transform:rotate(-45deg)"></div>
<div class="fa" style="position:absolute;right:48px;top:150px;font-size:150px;text-align:right">کریسمس<br><span class="red">ممنوع!</span></div>
<div class="pill" style="right:52px;top:500px">BANNED · 1647</div>
<div class="brand" style="right:52px">ENGLISH CONVEY</div>""",
    # B — then vs now: the 1652 woodcut (rejected Father Christmas) vs the glowing tree, «چرا برگشت؟»
    "thumb-B-then-vs-now": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:#e9e1cf url('file://{IMG}/wm-vindication-father-christmas.jpg') 50% 40%/cover;filter:grayscale(1) contrast(1.2) brightness(.8)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-christmas-tree-square.jpg') 55% 50%/cover;filter:saturate(1.35)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#F5B700"></div>
<div class="pill" style="left:40px;top:40px;background:#111;border:3px solid #fff;font-family:VzB;direction:rtl">ممنوع · ۱۶۴۷</div>
<div class="pill" style="right:40px;top:40px;background:#E11D2E">2026</div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,0) 48%)"></div>
<div class="fa" style="position:absolute;left:0;right:0;bottom:70px;font-size:170px;text-align:center">چرا <span class="gold">برگشت؟</span></div>
<div class="brand" style="left:0;right:0;text-align:center">ENGLISH CONVEY</div>""",
    # C — Gemini's pick: the glowing tree behind crime-scene tape, «درختِ ممنوعه!»
    "thumb-C-forbidden-tree": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-christmas-tree-square.jpg');background-position:55% 45%;filter:saturate(1.4) brightness(1.05)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.1) 30%,rgba(9,13,22,.85) 75%)"></div>
<div style="position:absolute;left:-80px;top:300px;width:1500px;height:70px;background:#F5B700;transform:rotate(-8deg);font-family:Mo;font-size:38px;line-height:70px;color:#111;letter-spacing:5px;white-space:nowrap;box-shadow:0 10px 30px #000">&nbsp;&nbsp;BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED &nbsp;✕&nbsp; BANNED</div>
<div style="position:absolute;left:-80px;top:470px;width:1500px;height:70px;background:#F5B700;transform:rotate(5deg);font-family:Mo;font-size:38px;line-height:70px;color:#111;letter-spacing:5px;white-space:nowrap;box-shadow:0 10px 30px #000">&nbsp;&nbsp;DO NOT CELEBRATE &nbsp;✕&nbsp; DO NOT CELEBRATE &nbsp;✕&nbsp; DO NOT CELEBRATE</div>
<div class="fa" style="position:absolute;right:50px;top:60px;font-size:140px;text-align:right">درختِ<br><span class="red">ممنوعه!</span></div>
<div class="brand" style="right:52px">ENGLISH CONVEY</div>""",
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
