# -*- coding: utf-8 -*-
"""Thumbnail drafts for The Emu War (English Convey), 1280x720 PNG, HTML + headless Chromium (Montserrat 800).
    python3 thumbnails/make_thumbs.py      (from the video folder)
Also writes thumbnails/check-320.png (all three at 320x180) for the small-size readability check.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
T = Path(__file__).resolve().parent; IMG = T.parent / "img"; FONT = T.parent.parent.parent / "khordegir/fonts/Montserrat-800.woff2"
CSS = f"""@font-face{{font-family:M;src:url('file://{FONT}')}}*{{margin:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;background:#111;font-family:M,sans-serif;font-weight:800;position:relative}}
.t{{position:absolute;color:#fff;font-size:118px;line-height:.95;text-transform:uppercase;letter-spacing:-2px;
-webkit-text-stroke:3px #000;text-shadow:0 6px 0 #000,0 0 30px rgba(0,0,0,.8)}}.y{{color:#ffd400}}
.pill{{position:absolute;background:#e0262b;color:#fff;font-size:34px;padding:8px 20px;border-radius:10px;letter-spacing:1px}}"""
TH = {
 "thumb-A-emus-won": f"""<div style="position:absolute;inset:0;background:url('file://{IMG}/lewis-gun-full.jpg') 50% 50%/cover;filter:grayscale(1) contrast(1.2) brightness(.55)"></div>
 <div style="position:absolute;right:-40px;top:0;width:760px;height:720px;background:url('file://{IMG}/emu-run-full.jpg') 55% 50%/cover;-webkit-mask-image:linear-gradient(90deg,transparent,#000 22%)"></div>
 <div class="t" style="left:40px;top:250px">THE EMUS<br><span class="y">WON?</span></div><div class="pill" style="left:44px;top:60px">AUSTRALIA · 1932</div>""",
 "thumb-B-10-bullets": f"""<div style="position:absolute;inset:0;background:url('file://{IMG}/lewis-gun-full.jpg') 50% 50%/cover;filter:grayscale(1) contrast(1.25) brightness(.6)"></div>
 <div class="t" style="right:50px;top:150px;text-align:right;font-size:150px"><span class="y" style="color:#ff3b30">10</span> BULLETS<br>PER BIRD</div><div class="pill" style="right:54px;top:520px">THE 1932 REPORT</div>""",
 "thumb-C-army-vs-emus": f"""<div style="position:absolute;left:0;top:0;width:640px;height:720px;background:url('file://{IMG}/gunners-full.jpg') 50% 50%/cover;filter:grayscale(1) contrast(1.2) brightness(.7)"></div>
 <div style="position:absolute;right:0;top:0;width:640px;height:720px;background:url('file://{IMG}/emu-run2-full.jpg') 50% 50%/cover"></div>
 <div class="t" style="left:0;right:0;top:270px;text-align:center">ARMY <span class="y">vs</span> EMUS</div>""",
}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 720})
    for n, h in TH.items():
        f = Path("/tmp") / f"{n}.html"; f.write_text(f"<html><head><style>{CSS}</style></head><body>{h}</body></html>")
        pg.goto(f"file://{f}"); pg.wait_for_timeout(600)
        pg.screenshot(path=str(T / f"{n}.png"))
    b.close()
sheet = Image.new("RGB", (3 * 330, 190), "white")
for i, n in enumerate(TH):
    sheet.paste(Image.open(T / f"{n}.png").resize((320, 180), Image.LANCZOS), (5 + i * 330, 5))
sheet.save(T / "check-320.png"); print("ok")
