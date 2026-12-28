# -*- coding: utf-8 -*-
"""Three 1280x720 covers for Inside the Scroll (Ep 8): real picture, restrained, <= 4 words, no AI.
    python3 thumbnails/make_thumbs.py     (from the video folder; writes thumbnails/*.jpg, preview-320.jpg, ../thumbnail.jpg = A)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

V = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(V.parent.parent / "playlists" / "one-past-two-memories-kit"))
import series_kit as K  # noqa: E402

GOLD = (233, 188, 83)
W, H = 1280, 720


def cover(src, box, lines, size, out, anchor="bl"):
    im = Image.open(V / src).convert("RGB")
    l, t, r, b = box
    w, h = im.size
    im = im.crop((int(l * w), int(t * h), int(r * w), int(b * h))).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Color(im).enhance(1.1)
    # dark gradient at the bottom for the words
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(max(0, (y - H * 0.45) / (H * 0.55)) ** 1.4 * 215))
    shade = Image.new("RGB", (W, H), (8, 6, 4))
    im = Image.composite(shade, im, grad.resize((W, H)))
    d = ImageDraw.Draw(im)
    f = K._font(800, size)
    y = H - 70 - size * len(lines) * 1.05
    for ln in lines:
        d.text((62 + 3, y + 4), ln, font=f, fill=(0, 0, 0), anchor="la")
        d.text((62, y), ln, font=f, fill=GOLD, anchor="la")
        y += size * 1.05
    im.save(V / "thumbnails" / out, quality=92)
    return im


if __name__ == "__main__":
    a = cover("img/hd/qm-crowd.jpg", (0.28, 0.12, 1.0, 0.82), ["ABOUT TO", "CRASH"], 118, "thumb-A-about-to-crash.jpg")
    cover("img/hd/qm-street.jpg", (0.0, 0.0, 1.0, 1.0), ["814 PEOPLE"], 128, "thumb-B-814-people.jpg")
    cover("img/hd/pagoda-tall.jpg", (0.0, 0.0, 1.0, 1.0), ["STILL", "STANDING"], 118, "thumb-C-still-standing.jpg")
    a.save(V / "thumbnail.jpg", quality=92)
    strip = Image.new("RGB", (320 * 3 + 20, 180), "black")
    for i, n in enumerate(["thumb-A-about-to-crash", "thumb-B-814-people", "thumb-C-still-standing"]):
        strip.paste(Image.open(V / "thumbnails" / f"{n}.jpg").resize((320, 180)), (i * 330, 0))
    strip.save(V / "thumbnails" / "preview-320.jpg", quality=88)
    print("ok")
