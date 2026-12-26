# -*- coding: utf-8 -*-
"""Calm thumbnails for What Was Life Like for the Workers Who Built Egypt's Royal Tombs? (Mazda Podcast · A Day in the Ancient World, Ep 2).
1280x720 PNG, HTML + headless Chromium (same tool as videos/medieval-christmas-en/thumbnails/make_thumbs.py).
Run from the video folder:  python3 thumbnails/make_thumbs.py   (also writes thumbnails/preview-320.png)
Calm rules: warm dim real artwork, gold #D4A52A + cream on charcoal #0A0E15, <= 4 words, no arrows / shock faces / overclaim.
Same layout as the series (gold kicker + one line, real artwork, crest). This episode leads with the cold-open line.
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
    # A (recommended): the cold-open line on a real absence ostracon from the village (Turin S 9619).
    "thumb-A-scorpion-stung-him": f"""
<div class="warm" style="position:absolute;left:520px;top:0;width:760px;height:720px;background:url('file://{IMG}/hd/dm-absence-turin.jpg') 50% 40%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,#0A0E15 0%,#0A0E15 38%,rgba(10,14,21,.5) 50%,rgba(10,14,21,0) 64%)"></div>
<div class="k" style="position:absolute;left:64px;top:220px">The scorpion</div>
<div class="t" style="position:absolute;left:60px;top:278px;font-size:96px">stung <span class="gold">him</span></div>
<div class="logo" style="left:64px;bottom:48px"></div>""",
    # B: the strikers' words over the Ramesseum's mud-brick grain stores.
    "thumb-B-we-are-hungry": f"""
<div class="warm" style="position:absolute;inset:0;background:url('file://{IMG}/hd/dm-granary.jpg') 50% 50%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(10,14,21,.92) 0%,rgba(10,14,21,.6) 34%,rgba(10,14,21,0) 55%)"></div>
<div class="k" style="position:absolute;left:64px;top:240px">We are</div>
<div class="t" style="position:absolute;left:60px;top:290px;font-size:104px"><span class="gold">hungry</span></div>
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
    Image.open(out / "thumb-A-scorpion-stung-him.png").convert("RGB").save(V / "thumbnail.jpg", quality=90)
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
    c.paste(warm(cover(Image.open(IMG / "hd" / "dm-absence-turin.jpg").convert("RGB"), 760, 720, .5, .4)), (520, 0))
    c.alpha_composite(grad(1280, 720, [(0, 255), (.38, 255), (.50, 130), (.64, 0), (1, 0)]))
    shadow_text(c, (64, 220), "T H E  S C O R P I O N", font(600, 30), GOLD)
    shadow_text(c, (58, 272), "stung", font(800, 96), CREAM)
    shadow_text(c, (368, 272), "him", font(800, 96), GOLD)
    c.alpha_composite(logo, (64, 608))
    c.convert("RGB").save(out / "thumb-A-scorpion-stung-him.png")
    # B
    c = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
    c.paste(warm(cover(Image.open(IMG / "hd" / "dm-granary.jpg").convert("RGB"), 1280, 720)), (0, 0))
    c.alpha_composite(grad(1280, 720, [(0, 235), (.34, 150), (.55, 0), (1, 0)]))
    shadow_text(c, (64, 240), "W E  A R E", font(600, 30), GOLD)
    shadow_text(c, (58, 290), "hungry", font(800, 104), GOLD)
    c.alpha_composite(logo, (1168, 616))
    c.convert("RGB").save(out / "thumb-B-we-are-hungry.png")
    sheet = Image.new("RGB", (2 * 330 + 10, 200), (10, 14, 21))
    for i, name in enumerate(DRAFTS):
        sheet.paste(Image.open(out / f"{name}.png").convert("RGB").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    sheet.save(out / "preview-320.png")
    Image.open(out / "thumb-A-scorpion-stung-him.png").convert("RGB").save(V / "thumbnail.jpg", quality=90)


if __name__ == "__main__":
    try:
        chromium()
    except Exception as e:  # no Chromium / missing system libraries
        print("Chromium unavailable (", str(e).splitlines()[0][:80], ") -> Pillow fallback")
        pil_fallback()
