# -*- coding: utf-8 -*-
"""Calm thumbnails for What Was a Normal Day Like in Ancient Rome? (Mazda Podcast · A Day in the Ancient World, Ep 1).
1280x720 PNG, HTML + headless Chromium (same tool as videos/medieval-christmas-en/thumbnails/make_thumbs.py).
Run from the video folder:  python3 thumbnails/make_thumbs.py   (also writes thumbnails/preview-320.png)
Calm rules: warm dim real artwork, gold #D4A52A + cream on charcoal #0A0E15, <= 4 words, no arrows / shock faces / overclaim.
Series look: kicker "A DAY IN" + the place, same layout every episode, a different real artwork each time.
"""
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # Pillow fallback below
    sync_playwright = None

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
.warm{{filter:sepia(.2) saturate(1.05) brightness(.82) contrast(1.05)}}
</style>"""

DRAFTS = {
    # A (recommended): Alma-Tadema, A Reading from Homer (1885): Romans listening on a sunlit marble terrace.
    "thumb-A-a-day-in-rome": f"""
<div class="warm" style="position:absolute;left:380px;top:0;width:900px;height:720px;background:url('file://{IMG}/hd/rm-reading-homer.jpg') 62% 50%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,#0A0E15 0%,#0A0E15 30%,rgba(10,14,21,.55) 44%,rgba(10,14,21,0) 62%)"></div>
<div style="position:absolute;inset:0;box-shadow:inset 0 0 160px rgba(0,0,0,.6)"></div>
<div class="k" style="position:absolute;left:64px;top:210px">A day in</div>
<div class="t" style="position:absolute;left:60px;top:258px;font-size:120px">Ancient<br><span class="gold">Rome</span></div>
<div class="logo" style="left:64px;bottom:48px"></div>""",
    # B: the Pompeii couple (Terentius Neo and his wife, 1st c. AD): real Roman faces looking back at us.
    "thumb-B-roman-faces": f"""
<div class="warm" style="position:absolute;inset:0;background:url('file://{IMG}/rm-terentius-neo.jpg') 50% 50%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(10,14,21,.92) 0%,rgba(10,14,21,.6) 30%,rgba(10,14,21,0) 50%,rgba(10,14,21,0) 70%,rgba(10,14,21,.6) 100%)"></div>
<div class="k" style="position:absolute;left:64px;top:240px">A normal day</div>
<div class="t" style="position:absolute;left:60px;top:290px;font-size:96px">in <span class="gold">Rome</span></div>
<div class="logo" style="right:48px;bottom:40px"></div>""",
}

def chromium():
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
    sheet = Image.new("RGB", (len(DRAFTS) * 330 + 10, 200), (10, 14, 21))
    for i, name in enumerate(DRAFTS):
        sheet.paste(Image.open(out / f"{name}.png").convert("RGB").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    sheet.save(out / "preview-320.png")
    Image.open(out / "thumb-A-a-day-in-rome.png").convert("RGB").save(V / "thumbnail.jpg", quality=90)
    print(out / "preview-320.png")


def pil_fallback():
    """Same two designs drawn with Pillow (for machines without Chromium's system libraries)."""
    import io
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

    def font(w, size):
        b = io.BytesIO()
        f = TTFont(str(FONTS / f"Montserrat-{w}.woff2")); f.flavor = None; f.save(b); b.seek(0)
        return ImageFont.truetype(b, size)

    def warm(im):
        im = ImageEnhance.Brightness(im).enhance(0.82)
        r, g, bl = im.split()
        return Image.merge("RGB", (r.point(lambda v: min(255, v * 1.06)), g, bl.point(lambda v: v * 0.9)))

    def cover(im, W, H, fx=.5, fy=.5):
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x = int((im.width - W) * fx); y = int((im.height - H) * fy)
        return im.crop((x, y, x + W, y + H))

    def shadow_text(base, xy, text, f, fill):
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((xy[0], xy[1] + 4), text, font=f, fill=(0, 0, 0, 220))
        base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(10)))
        ImageDraw.Draw(base).text(xy, text, font=f, fill=fill)

    def grad(W, H, stops):  # horizontal alpha gradient of charcoal: [(x_frac, alpha)]
        g = Image.new("L", (W, 1))
        for x in range(W):
            t = x / W
            for (a, va), (b2, vb) in zip(stops, stops[1:]):
                if a <= t <= b2:
                    g.putpixel((x, 0), int(va + (vb - va) * (t - a) / max(1e-6, b2 - a)))
        ov = Image.new("RGBA", (W, H), (10, 14, 21, 255)); ov.putalpha(g.resize((W, H)))
        return ov

    out = V / "thumbnails"
    logo = Image.open(LOGO).convert("RGBA").resize((64, 64))
    CREAM, GOLD = (243, 230, 196, 255), (212, 165, 42, 255)
    # A
    c = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
    c.paste(warm(cover(Image.open(IMG / "hd" / "rm-reading-homer.jpg").convert("RGB"), 900, 720, .62)), (380, 0))
    c.alpha_composite(grad(1280, 720, [(0, 255), (.30, 255), (.44, 140), (.62, 0), (1, 0)]))
    shadow_text(c, (64, 210), "A  D A Y  I N", font(600, 30), GOLD)
    shadow_text(c, (58, 258), "Ancient", font(800, 120), CREAM)
    shadow_text(c, (58, 380), "Rome", font(800, 120), GOLD)
    c.alpha_composite(logo, (64, 608))
    c.convert("RGB").save(out / "thumb-A-a-day-in-rome.png")
    # B
    c = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
    c.paste(warm(cover(Image.open(IMG / "rm-terentius-neo.jpg").convert("RGB"), 1280, 720)), (0, 0))
    c.alpha_composite(grad(1280, 720, [(0, 235), (.30, 150), (.50, 0), (.70, 0), (1, 150)]))
    shadow_text(c, (64, 240), "A  N O R M A L  D A Y", font(600, 30), GOLD)
    shadow_text(c, (58, 290), "in", font(800, 96), CREAM)
    shadow_text(c, (190, 290), "Rome", font(800, 96), GOLD)
    c.alpha_composite(logo, (1168, 616))
    c.convert("RGB").save(out / "thumb-B-roman-faces.png")
    sheet = Image.new("RGB", (2 * 330 + 10, 200), (10, 14, 21))
    for i, name in enumerate(DRAFTS):
        sheet.paste(Image.open(out / f"{name}.png").convert("RGB").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    sheet.save(out / "preview-320.png")
    Image.open(out / "thumb-A-a-day-in-rome.png").convert("RGB").save(V / "thumbnail.jpg", quality=90)


if __name__ == "__main__":
    try:
        chromium()
    except Exception as e:  # no Chromium / missing system libraries
        print("Chromium unavailable (", str(e).splitlines()[0][:80], ") -> Pillow fallback")
        pil_fallback()
