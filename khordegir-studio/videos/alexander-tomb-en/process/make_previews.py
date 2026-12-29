# -*- coding: utf-8 -*-
"""Assemble preview/contact-sheet.jpg and exports/alexander-tomb-en-slides.pdf from batch-rendered stills.
`khordegir stills` times out on 80 slides at once, so render in batches of ~9 into one folder first, e.g.
    python3 -m khordegir stills videos/alexander-tomb-en --slide 1,2,...,9 -o /tmp/stills_1 --no-pdf   (repeat; copy slide-*.jpg to /tmp/stills_all)
then:  python3 process/make_previews.py /tmp/stills_all
"""
import glob, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
V = Path(__file__).resolve().parent.parent
src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/stills_all"
fs = sorted(glob.glob(f"{src}/slide-*.jpg"))
cols, W, H, pad, lab = 6, 480, 270, 8, 22
rows = (len(fs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (W + pad) + pad, rows * (H + lab + pad) + pad), (18, 18, 22)); d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
except Exception:
    f = None
for i, p in enumerate(fs):
    im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
    x = pad + (i % cols) * (W + pad); y = pad + (i // cols) * (H + lab + pad)
    sheet.paste(im, (x, y)); d.text((x + 2, y + H + 2), f"{i + 1:02d}", fill=(230, 230, 230), font=f)
(V / "preview").mkdir(exist_ok=True); (V / "exports").mkdir(exist_ok=True)
sheet.save(V / "preview/contact-sheet.jpg", quality=82)
ims = [Image.open(p).convert("RGB") for p in fs]
ims[0].save(V / "exports/alexander-tomb-en-slides.pdf", save_all=True, append_images=ims[1:], resolution=96)
print(len(fs), "slides ->", V / "preview/contact-sheet.jpg", V / "exports/alexander-tomb-en-slides.pdf")
