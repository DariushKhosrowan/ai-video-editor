# -*- coding: utf-8 -*-
"""Calm thumbnails for What Was a Normal Day Like in Edo, the City That Became Tokyo? (Mazda Podcast · A Day in the Ancient World, Ep 5).
1280x720 PNG, HTML + headless Chromium (same tool as videos/day-deir-el-medina-en/thumbnails/make_thumbs.py), Pillow fallback.
Run from the video folder:  python3 thumbnails/make_thumbs.py   (also writes thumbnails/preview-320.png and ../thumbnail.jpg = A)
Calm rules: warm dim real artwork, gold #D4A52A + cream on charcoal #0A0E15, <= 4 words, no arrows / shock faces / overclaim.
Same layout as the series (gold kicker + one or two lines, real artwork, crest).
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

# name: (picture in img/hd, focus x, focus y, kicker, line 1 (cream), line 2 (gold), picture on the right only?)
DRAFTS = {
    "thumb-A-dance-for-the-shogun": ("ed-audience-book.jpg", 50, 50, "Edo, 1691", "Dance for", "the shogun", True),
    "thumb-B-a-day-in-edo": ("ed-famous-places.jpg", 50, 50, "Old Tokyo", "A day", "in Edo", False),
}

BASE = f"""<style>
@font-face{{font-family:Mo;src:url('file://{FONTS}/Montserrat-800.woff2')}}
@font-face{{font-family:Mo6;src:url('file://{FONTS}/Montserrat-600.woff2')}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1280px;height:720px;overflow:hidden;background:#0A0E15;position:relative}}
.t{{font-family:Mo;color:#F3E6C4;line-height:1.0;letter-spacing:1px;text-shadow:0 4px 24px rgba(0,0,0,.85)}}
.gold{{color:#D4A52A}}
.k{{font-family:Mo6;color:#D4A52A;letter-spacing:8px;font-size:30px;text-transform:uppercase;text-shadow:0 2px 12px rgba(0,0,0,.9)}}
.logo{{position:absolute;width:64px;height:64px;left:64px;bottom:48px;background:url('file://{LOGO}') center/contain no-repeat;opacity:.9}}
.warm{{filter:sepia(.2) saturate(1.05) brightness(.82) contrast(1.05)}}
</style>"""


def html(pic, fx, fy, kick, l1, l2, right):
    box = "left:520px;top:0;width:760px;height:720px" if right else "inset:0"
    grad = ("linear-gradient(90deg,#0A0E15 0%,#0A0E15 38%,rgba(10,14,21,.5) 50%,rgba(10,14,21,0) 64%)" if right
            else "linear-gradient(90deg,rgba(10,14,21,.92) 0%,rgba(10,14,21,.6) 34%,rgba(10,14,21,0) 58%)")
    return (f"<div class='warm' style=\"position:absolute;{box};background:url('file://{IMG}/hd/{pic}') {fx}% {fy}%/cover\"></div>"
            f"<div style='position:absolute;inset:0;background:{grad}'></div>"
            f"<div class='k' style='position:absolute;left:64px;top:210px'>{kick}</div>"
            f"<div class='t' style='position:absolute;left:60px;top:266px;font-size:88px'>{l1}</div>"
            f"<div class='t gold' style='position:absolute;left:60px;top:366px;font-size:88px'>{l2}</div><div class='logo'></div>")


def finish(out):
    from PIL import Image
    sheet = Image.new("RGB", (len(DRAFTS) * 330 + 10, 200), (10, 14, 21))
    for i, name in enumerate(DRAFTS):
        sheet.paste(Image.open(out / f"{name}.png").convert("RGB").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    sheet.save(out / "preview-320.png")
    Image.open(out / f"{list(DRAFTS)[0]}.png").convert("RGB").save(V / "thumbnail.jpg", quality=90)


def chromium():
    out = V / "thumbnails"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        for name, d in DRAFTS.items():
            tmp = Path("/tmp") / f"{name}.html"
            tmp.write_text("<html><head><meta charset=utf-8>" + BASE + "</head><body>" + html(*d) + "</body></html>", encoding="utf-8")
            pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            pg.screenshot(path=str(out / f"{name}.png"))
        b.close()
    finish(out)


def pil_fallback():
    import io
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

    def font(w, size):
        b = io.BytesIO(); f = TTFont(str(FONTS / f"Montserrat-{w}.woff2")); f.flavor = None; f.save(b); b.seek(0)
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

    def grad(W, H, stops):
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
    for name, (pic, fx, fy, kick, l1, l2, right) in DRAFTS.items():
        c = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
        src = Image.open(IMG / "hd" / pic).convert("RGB")
        if right:
            c.paste(warm(cover(src, 760, 720, fx / 100, fy / 100)), (520, 0))
            c.alpha_composite(grad(1280, 720, [(0, 255), (.38, 255), (.50, 130), (.64, 0), (1, 0)]))
        else:
            c.paste(warm(cover(src, 1280, 720, fx / 100, fy / 100)), (0, 0))
            c.alpha_composite(grad(1280, 720, [(0, 235), (.34, 150), (.58, 0), (1, 0)]))
        shadow_text(c, (64, 210), "  ".join(" ".join(w) for w in kick.upper().split()), font(600, 30), GOLD)
        f = font(800, 88)
        shadow_text(c, (58, 262), l1, f, CREAM)
        shadow_text(c, (58, 362), l2, f, GOLD)
        c.alpha_composite(logo, (64, 608))
        c.convert("RGB").save(out / f"{name}.png")
    finish(out)


if __name__ == "__main__":
    try:
        if sync_playwright is None:
            raise RuntimeError("playwright not installed")
        chromium()
    except Exception as e:  # no Chromium / missing system libraries
        print("Chromium unavailable (", str(e).splitlines()[0][:80], ") -> Pillow fallback")
        pil_fallback()
