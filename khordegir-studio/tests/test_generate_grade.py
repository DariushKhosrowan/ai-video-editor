"""generate.yaml `grade: calm` (one warm, dim look for pictures from many archives) and box crops written in the
original file's pixels while the download is a smaller rendition."""
from pathlib import Path

from PIL import Image

from khordegir.generate import _scale_box, grade_image, process_image


def _pic(path: Path, size=(400, 300), colour=(200, 200, 200)):
    Image.new("RGB", size, colour).save(path)
    return path


def test_calm_grade_is_warmer_and_dimmer(tmp_path):
    src = _pic(tmp_path / "a.png")
    out_plain, out_calm = tmp_path / "p.png", tmp_path / "c.png"
    process_image(src, out_plain, None, (160, 90))
    process_image(src, out_calm, None, (160, 90), grade="calm")
    p = Image.open(out_plain).getpixel((80, 45))
    c = Image.open(out_calm).getpixel((80, 45))
    assert sum(c) < sum(p)                 # dimmer
    assert c[0] > c[2]                     # warmer (red over blue)
    corner = Image.open(out_calm).getpixel((1, 1))
    assert sum(corner) < sum(c)            # vignette


def test_no_grade_is_identity():
    im = Image.new("RGB", (10, 10), (123, 45, 67))
    assert grade_image(im, None).getpixel((5, 5)) == (123, 45, 67)
    assert grade_image(im, "none").getpixel((5, 5)) == (123, 45, 67)


def test_box_crop_scales_to_downloaded_rendition(tmp_path):
    raw = _pic(tmp_path / "raw.png", size=(2400, 1800))
    assert _scale_box([480, 360, 4800, 2790], raw, 4800) == [240, 180, 2400, 1395]
    assert _scale_box([10, 10, 100, 100], raw, 2400) == [10, 10, 100, 100]
    assert _scale_box(0.4, raw, 4800) == 0.4
