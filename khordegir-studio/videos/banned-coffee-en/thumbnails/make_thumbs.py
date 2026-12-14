# -*- coding: utf-8 -*-
"""Thumbnail drafts for Coffee Was Banned (Banned & Backfired ep. 2), English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): Charles II vs a pile of coffee beans struck through, "IT LASTED 10 DAYS" (the cold open in one frame)
    "thumb-A-lasted-10-days": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-charles-ii.jpg') 50% 22%/1450px auto;filter:contrast(1.15) saturate(1.15) brightness(.95)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-coffee-beans.jpg') center/cover;filter:saturate(1.2) contrast(1.1)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#E11D2E"></div>
<div style="position:absolute;left:0;top:0;width:1280px;height:720px;background:linear-gradient(0deg,rgba(9,13,22,.6) 0%,rgba(9,13,22,0) 40%)"></div>
<div style="position:absolute;left:1010px;top:40px;width:210px;height:210px;border:20px solid #E11D2E;border-radius:50%;box-shadow:0 0 30px #000"></div>
<div style="position:absolute;left:1010px;top:135px;width:210px;height:20px;background:#E11D2E;transform:rotate(-45deg)"></div>
<div class="en" style="position:absolute;left:660px;right:30px;bottom:78px;text-align:center;white-space:nowrap"><div style="font-size:92px">IT LASTED</div><div class="gold" style="font-size:142px">10 DAYS</div></div>
<div class="pill" style="left:40px;top:40px">LONDON · 1675</div>
<div class="brand" style="left:660px;right:30px;text-align:center">BANNED &amp; BACKFIRED · EP. 2</div>""",
    # B: the 17th-c coffee-house print, red ring on the talking table, "THEY FEARED THIS"
    "thumb-B-they-feared-this": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-london-coffeehouse.jpg');filter:saturate(1.25) contrast(1.1) brightness(.9)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.9) 0%,rgba(9,13,22,.15) 60%)"></div>
<div style="position:absolute;left:760px;top:250px;width:420px;height:330px;border:14px solid #E11D2E;border-radius:50%;box-shadow:0 0 26px #000"></div>
<div class="en" style="position:absolute;left:50px;top:150px;font-size:136px;text-align:left">THEY<br><span class="red">FEARED</span><br>THIS</div>
<div class="brand" style="left:52px">BANNED &amp; BACKFIRED · EP. 2</div>""",
    # C: Frederick the Great, "DRINK BEER INSTEAD"
    "thumb-C-drink-beer-instead": f"""
<div style="position:absolute;inset:0;background:url('file://{IMG}/wm-coffee-beans.jpg') center/cover;filter:brightness(.55) saturate(1.1)"></div>
<div style="position:absolute;left:0;top:0;width:620px;height:720px;background:url('file://{IMG}/wm-frederick-graff.jpg') 50% 30%/1350px auto;filter:contrast(1.1);-webkit-mask-image:linear-gradient(90deg,#000 75%,transparent)"></div>
<div style="position:absolute;right:50px;top:60px;transform:rotate(-5deg);border:10px solid #E11D2E;color:#E11D2E;font-family:Mo;font-size:66px;padding:4px 22px;background:rgba(255,255,255,.9);letter-spacing:4px">NO COFFEE</div>
<div class="en" style="position:absolute;right:50px;top:250px;font-size:120px;text-align:right">DRINK<br><span class="gold">BEER</span><br>INSTEAD</div>
<div class="brand" style="right:52px">BANNED &amp; BACKFIRED · EP. 2</div>""",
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
