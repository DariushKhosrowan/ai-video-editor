"""zoom_to_detail callouts land on the subject (khordegir/focus.py): cover-crop mapping, subject detection that
ignores lamps/candles, the typed-focus policy (keep / move / drop the ring / focus_lock), and camera paths of other
templates are never rewritten (lint only warns)."""
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageDraw  # noqa: E402

from khordegir import focus as F  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402
from khordegir.project import load_project  # noqa: E402


def _scene(path: Path, obj=(0.72, 0.38), lamp=None, size=(1600, 900), flat=False):
    """Dark painted wall with soft noise; a detailed, colourful object; optionally a small blown-out lamp."""
    rnd = random.Random(7)
    w, h = size
    im = Image.new("RGB", size, (34, 30, 28))
    d = ImageDraw.Draw(im)
    for _ in range(900):  # wall texture: low contrast, everywhere
        x, y = rnd.randrange(w), rnd.randrange(h)
        c = 30 + rnd.randrange(10)
        d.rectangle([x, y, x + 6, y + 6], fill=(c, c - 3, c - 5))
    if not flat:
        cx, cy = int(obj[0] * w), int(obj[1] * h)
        r = int(0.11 * h)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(150, 40, 45))
        for k in range(14):  # stripes = detail
            d.line([cx - r, cy - r + k * r // 7, cx + r, cy - r + k * r // 7], fill=(230, 200, 60), width=4)
    if lamp:
        lx, ly = int(lamp[0] * w), int(lamp[1] * h)
        for rr, col in ((40, (120, 80, 30)), (22, (230, 170, 70)), (10, (255, 250, 230))):
            d.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=col)
    im.save(path)
    return path


def test_cover_crop_mapping_for_portrait_and_wide_images():
    # portrait 1570×1920 shown cover in 16:9: only the middle band is visible
    x, y = F.image_to_frame(1570, 1920, 50, 50)
    assert (round(x), round(y)) == (50, 50)
    _, y_top = F.image_to_frame(1570, 1920, 50, 40)
    assert y_top < 40 - 5  # 40 % of the image is higher than 40 % of the frame
    # 16:9 images map 1:1
    assert F.image_to_frame(1920, 1080, 30, 70) == pytest.approx((30, 70))


def test_detector_finds_the_object_not_the_lamp(tmp_path):
    p = _scene(tmp_path / "a.jpg", obj=(0.68, 0.40), lamp=(0.22, 0.30))
    sub = F.analyse(p)
    assert sub["clear"]
    assert abs(sub["x"] - 68) < 10 and abs(sub["y"] - 40) < 12, sub


def test_policy_keep_move_drop_and_lock(tmp_path):
    p = _scene(tmp_path / "b.jpg", obj=(0.65, 0.42))
    cache = F.FocusCache(tmp_path)
    on = F.resolve_callout({"focus": {"x": 65, "y": 42}}, p, cache)
    assert on["ring"] and on["x"] == pytest.approx(65, abs=0.5) and "on something" in on["reason"]
    off = F.resolve_callout({"focus": {"x": 15, "y": 80}}, p, cache)
    assert off["ring"] and abs(off["x"] - 65) < 10 and "moved" in off["reason"]
    locked = F.resolve_callout({"focus": {"x": 15, "y": 80}, "focus_lock": True}, p, cache)
    assert locked["ring"] and locked["x"] == pytest.approx(15, abs=0.5) and locked["reason"] == "locked"
    auto = F.resolve_callout({"focus": "auto"}, p, cache)
    assert auto["ring"] and abs(auto["x"] - 65) < 10
    flat = _scene(tmp_path / "flat.jpg", flat=True)
    none = F.resolve_callout({}, flat, cache)
    assert none["ring"] is False
    cache.save()
    assert (tmp_path / ".khordegir-cache" / "focus.json").is_file()


def test_loader_injects_callout_and_never_rewrites_camera_paths(tmp_path):
    (tmp_path / "img").mkdir()
    _scene(tmp_path / "img" / "obj.jpg", obj=(0.66, 0.40))
    _scene(tmp_path / "img" / "wall.jpg", flat=True)
    shot = {"from": {"x": 50, "y": 50, "z": 1.0}, "to": {"x": 20, "y": 80, "z": 2.0}}
    (tmp_path / "video.yaml").write_text(
        "title: t\nslides:\n"
        "  - {template: zoom_to_detail, image: obj.jpg, focus: {x: 12, y: 85}, label: The *thing*, say: look at the thing}\n"
        "  - {template: zoom_to_detail, image: wall.jpg, focus: auto, say: an empty wall}\n"
        "  - template: viral_podcast\n    photo: obj.jpg\n    say: the camera pushes into the wall\n"
        "    shot: {from: {x: 50, y: 50, z: 1.0}, to: {x: 20, y: 80, z: 2.0}}\n", encoding="utf-8")
    proj = load_project(tmp_path, auto_lipsync=False)
    a, b, c = proj["slides"]
    assert a["_callout"]["ring"] and abs(a["_callout"]["x"] - 66) < 10
    assert b["_callout"]["ring"] is False
    assert c["shot"] == shot and "_callout" not in c
    msgs = [(i, lvl, m) for i, lvl, m in lint_video(tmp_path)]
    assert any(i == 1 and "empty part of the picture" in m for i, _, m in msgs)
    assert any(i == 3 and lvl == "WARN" and "camera path is kept" in m for i, lvl, m in msgs)
