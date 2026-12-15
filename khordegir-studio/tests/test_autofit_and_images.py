"""Text never leaves the frame (shared stage auto-fit) + any picture format/name resolves (tolerant images)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from khordegir.imageref import find_image, resolve_image  # noqa: E402
from khordegir.lint import fit_issues, lint_video  # noqa: E402
from khordegir.project import resolve_asset_path  # noqa: E402


def _img(path: Path, color=(200, 30, 30), fmt=None) -> Path:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (64, 36), color).save(path, fmt)
    return path


# ------------------------------------------------------------------ tolerant image references
def test_reference_resolves_other_extension_and_case(tmp_path: Path) -> None:
    jpg = _img(tmp_path / "img" / "S02-Crime.jpg")
    assert find_image("s02-crime.png", [tmp_path / "img"]) == jpg
    assert find_image("img/s02-crime.jpeg", [tmp_path / "img", tmp_path]) == jpg
    assert resolve_asset_path(tmp_path, "s02-crime.webp", kind="image") == jpg
    assert find_image("nope.jpg", [tmp_path / "img"]) is None


def test_browser_format_is_preferred_over_convertible(tmp_path: Path) -> None:
    _img(tmp_path / "img" / "pic.tiff", fmt="TIFF")
    png = _img(tmp_path / "img" / "pic.png")
    assert find_image("pic.jpg", [tmp_path / "img"]) == png


def test_tiff_is_converted_to_jpg(tmp_path: Path) -> None:
    _img(tmp_path / "img" / "scan.tif", fmt="TIFF")
    got = resolve_image("scan.tif", [tmp_path / "img"])
    assert got is not None and got.suffix == ".jpg" and got.is_file()
    assert resolve_asset_path(tmp_path, "scan.png", kind="image") == got


def test_lint_missing_image_is_error_and_other_extension_is_fine(tmp_path: Path) -> None:
    vdir = tmp_path / "v"
    _img(vdir / "img" / "a.jpg")
    (vdir / "video.yaml").write_text(json.dumps({"title": "t", "slides": [
        {"template": "viral_podcast", "photo": "a.png", "say": "One two three four five six seven eight."},
        {"template": "viral_podcast", "photo": "missing.png", "say": "One two three four five six seven eight."},
    ]}), encoding="utf-8")
    issues = lint_video(vdir)
    errs = [i for i in issues if i[1] == "ERROR"]
    assert any("missing.png" in m for _, _, m in errs)
    assert not any("a.png" in m for _, _, m in errs)


def test_project_images_are_not_gitignored() -> None:
    import subprocess
    repo = ROOT.parent
    if not (repo / ".git").exists():
        pytest.skip("not a git checkout")
    for rel in ("khordegir-studio/videos/x/img/a.png", "khordegir-studio/videos/x/thumbnail.png"):
        r = subprocess.run(["git", "check-ignore", "-q", rel], cwd=repo)
        assert r.returncode == 1, f"{rel} would be ignored by git"
    r = subprocess.run(["git", "check-ignore", "-q", "khordegir-studio/videos/x/out/stills/slide-01.png"], cwd=repo)
    assert r.returncode == 0


# ------------------------------------------------------------------ lint reads the stage's auto-fit report
def test_fit_report_warns_on_big_shrink_and_ellipsis(tmp_path: Path) -> None:
    vdir = tmp_path / "v"
    vdir.mkdir()
    y = vdir / "video.yaml"
    y.write_text("title: t\nslides: []\n", encoding="utf-8")
    (vdir / "out").mkdir()
    rep = {"yaml_mtime": y.stat().st_mtime + 1, "slides": [
        {"slide": 3, "fit": [{"text": "A very long title", "scale": 0.62, "wrapped": False, "ellipsized": False, "moved": False}]},
        {"slide": 4, "fit": [{"text": "Cut", "scale": 0.6, "wrapped": True, "ellipsized": True, "moved": False}]},
        {"slide": 5, "fit": [{"text": "Nudged", "scale": 1, "wrapped": False, "ellipsized": False, "moved": True}]},
    ]}
    (vdir / "out" / "fit_report.json").write_text(json.dumps(rep), encoding="utf-8")
    got = fit_issues(vdir, y)
    assert (3, "WARN") in [(n, l) for n, l, _ in got]
    assert any(n == 4 and l == "WARN" and "…" in m for n, l, m in got)
    assert (5, "INFO") in [(n, l) for n, l, _ in got]
    # stale report (video.yaml edited after measuring) is not trusted
    time.sleep(0.01)
    os.utime(y, (time.time() + 10, time.time() + 10))
    assert all(l == "INFO" for _, l, _ in fit_issues(vdir, y))


# ------------------------------------------------------------------ importer text budgets
def test_importer_shortens_at_boundaries() -> None:
    import import_deck_package as imp
    assert imp.fit_text("A Puritan Parliament decided the feast was sinful and unbiblical.", "kinetic.text") == \
        "A Puritan Parliament decided the feast was sinful"
    out = imp.fit_text("The countries that banned Christmas and why every ban failed", "chapter.caption")
    assert len(out) <= imp.LIMITS["chapter.caption"][0] and not out.split()[-1].lower() in imp.DANGLING
    assert imp.fit_text("~50%", "cards.label") == "≈50%"          # no stray strike-through markup
    assert imp.fit_first("chapter.subtitle", "x " * 60) == ""       # optional field: dropped, never cut mid-thought
    assert imp.jpg_name("img/s02-crime.png") == "s02-crime.jpg"


# ------------------------------------------------------------------ the stage keeps text inside the frame
def _stage_fit(slide: dict) -> dict:
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import PKG_DIR
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(headless=True)
        except Exception as exc:  # browser not installed
            pytest.skip(f"chromium unavailable: {exc}")
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        page.goto((PKG_DIR / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
        info = page.evaluate("async (s) => await Stage.load(s, { theme: 'english-convey', format: '16:9', fps: 30 })", slide)
        page.evaluate("(t) => Stage.seek(t)", max(0.1, float(info.get("duration") or 6) - 0.15))   # the settled frame
        rects = page.evaluate("""() => {
          document.querySelectorAll('.cine-world,.cine-tx').forEach((c) => { c.style.transform = 'none'; });
          const out = []; const st = document.getElementById('stage').getBoundingClientRect();
          const w = document.createTreeWalker(document.querySelector('#stage .content'), NodeFilter.SHOW_TEXT); const rg = document.createRange();
          while (w.nextNode()) { if (!w.currentNode.nodeValue.trim()) continue; rg.selectNodeContents(w.currentNode);
            for (const r of rg.getClientRects()) out.push([r.left - st.left, r.top - st.top, r.right - st.left, r.bottom - st.top]); }
          return out; }""")
        b.close()
    return {"info": info, "rects": rects}


def test_stage_autofit_keeps_long_text_on_frame() -> None:
    long = "This is a far too long kinetic caption that no template could ever hold on one single line of the frame at all"
    res = _stage_fit({"template": "viral_podcast", "photo": "/assets/cafe-friends.jpg", "text": long, "text_position": "lower",
                      "say": long, "edit_style": "cinematic", "cine_letterbox": True, "act": 2})
    assert res["info"]["fit"], "auto-fit should report what it changed"
    for x0, y0, x1, y1 in res["rects"]:
        assert x0 >= -1 and x1 <= 1921 and y0 >= 117 and y1 <= 1080 - 117, (x0, y0, x1, y1)
