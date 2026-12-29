# -*- coding: utf-8 -*-
"""Thumbnail drafts for Blue Monday Was Invented by a Travel Agency (Banned & Backfired ep. 4), English channel (1280x720 PNG), HTML + headless Chromium.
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
    # A (recommended): grey rain vs sunny Canary seafront, "IT'S A HOLIDAY AD" — the whole twist in one frame
    "thumb-A-holiday-ad": f"""
<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-rain-window.jpg') center/cover;filter:grayscale(.6) brightness(.7) contrast(1.1)"></div>
<div style="position:absolute;left:640px;top:0;width:640px;height:720px;background:url('file://{IMG}/wm-puerto-cruz.jpg') center/cover;filter:saturate(1.5) brightness(1.05)"></div>
<div style="position:absolute;left:628px;top:0;width:24px;height:720px;background:#F5B700"></div>
<div style="position:absolute;inset:0;background:linear-gradient(0deg,rgba(9,13,22,.88) 0%,rgba(9,13,22,0) 52%)"></div>
<div class="pill" style="left:40px;top:40px;background:#1d4ed8">SADDEST DAY?</div>
<div style="position:absolute;right:40px;top:40px;transform:rotate(6deg);border:8px solid #E11D2E;color:#E11D2E;font-family:Mo;font-size:52px;padding:2px 18px;background:rgba(255,255,255,.92);letter-spacing:3px">BOOK NOW</div>
<div class="en" style="position:absolute;left:30px;right:30px;bottom:74px;text-align:center;white-space:nowrap"><span style="font-size:104px">IT'S A </span><span class="gold" style="font-size:124px">HOLIDAY AD</span></div>
<div class="brand" style="left:0;right:0;text-align:center">BANNED &amp; BACKFIRED · EP. 4</div>""",
    # B: the blackboard, red ring, "FAKE MATHS" + "÷ 0 = ∞"
    "thumb-B-fake-maths": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-blackboard.jpg');filter:brightness(.75) contrast(1.15)"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,13,22,.92) 0%,rgba(9,13,22,.2) 65%)"></div>
<div style="position:absolute;left:770px;top:200px;width:400px;height:320px;border:14px solid #E11D2E;border-radius:50%;box-shadow:0 0 26px #000"></div>
<div class="en" style="position:absolute;left:820px;top:300px;font-size:110px">÷0=∞</div>
<div class="en" style="position:absolute;left:50px;top:170px;font-size:150px;text-align:left">FAKE<br><span class="red">MATHS</span></div>
<div class="pill" style="left:52px;top:44px;background:#1d4ed8">BLUE MONDAY</div>
<div class="brand" style="left:52px">BANNED &amp; BACKFIRED · EP. 4</div>""",
    # C: rain on the window, a blue calendar-ish card "MON 18 JAN", "SADDEST DAY?" with a big question mark
    "thumb-C-saddest-day": f"""
<div class="bg" style="background-image:url('file://{IMG}/wm-rain-window.jpg');filter:hue-rotate(10deg) saturate(1.3) brightness(.65)"></div>
<div style="position:absolute;inset:0;background:radial-gradient(circle at 30% 50%,rgba(29,78,216,.35),rgba(9,13,22,.85))"></div>
<div style="position:absolute;left:70px;top:150px;width:360px;height:400px;background:#fff;border-radius:24px;box-shadow:0 12px 40px #000;overflow:hidden">
 <div style="height:110px;background:#1d4ed8;color:#fff;font-family:Mo;font-size:64px;text-align:center;line-height:110px">JAN</div>
 <div style="font-family:Mo;font-size:200px;color:#111;text-align:center;line-height:250px">18</div></div>
<div class="en" style="position:absolute;right:50px;top:180px;font-size:130px;text-align:right">SADDEST<br><span class="gold">DAY?</span></div>
<div class="pill" style="right:52px;top:60px">IT'S A PR STUNT</div>
<div class="brand" style="right:52px">BANNED &amp; BACKFIRED · EP. 4</div>""",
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
