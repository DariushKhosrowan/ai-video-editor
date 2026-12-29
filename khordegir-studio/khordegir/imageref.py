"""Tolerant image references: any picture format, any name, the extension in video.yaml need not match the disk.

Used by project loading (stills, render, live/prompter), lint and the images command, so a beat that says
``photo: s02-crime.png`` still finds ``img/s02-crime.jpg`` (or ``S02-Crime.JPEG``, ``s02-crime.heic`` …).

Lookup order for a reference, in every search folder (project root, img/, the studio assets library):
  1. the exact path, then the bare file name;
  2. the same name with different letter case;
  3. the same stem with any image extension (browser formats first: jpg, jpeg, png, webp, avif, gif, bmp, svg).
Formats a browser cannot draw (tiff, heic/heif, jfif …) are converted once to a JPEG beside the original
(``<stem>.jpg``, quality 88) and that JPEG is used; it is refreshed when the original changes.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional

# formats Chromium draws directly in <img>
BROWSER_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp", ".svg", ".ico")
# formats converted to .jpg on first use
CONVERT_EXTS = (".tif", ".tiff", ".heic", ".heif", ".jfif", ".jpe", ".pjpeg", ".pjp", ".jp2", ".tga", ".psd", ".ppm", ".pcx")
IMAGE_EXTS = BROWSER_EXTS + CONVERT_EXTS
_PREF = {e: i for i, e in enumerate(BROWSER_EXTS + CONVERT_EXTS)}
_URL = re.compile(r"^(https?:|file:|data:|blob:)", re.I)


def is_image_name(name: str) -> bool:
    return Path(str(name)).suffix.lower() in IMAGE_EXTS


def _candidates_in(base: Path, rel: str) -> Optional[Path]:
    rel = rel.lstrip("/")
    p = Path(rel)
    for cand in (base / rel, base / p.name):
        if cand.is_file():
            return cand
    folder = (base / rel).parent if (base / rel).parent.is_dir() else base
    if not folder.is_dir():
        return None
    try:
        files = [f for f in folder.iterdir() if f.is_file()]
    except OSError:
        return None
    lname, lstem = p.name.lower(), p.stem.lower()
    for f in files:                                   # same name, other case
        if f.name.lower() == lname:
            return f
    same_stem = [f for f in files if f.stem.lower() == lstem and f.suffix.lower() in IMAGE_EXTS]
    if same_stem:                                     # same picture, other format/extension
        return sorted(same_stem, key=lambda f: (_PREF.get(f.suffix.lower(), 99), f.name))[0]
    return None


def find_image(ref: str, search_dirs: Iterable[Path]) -> Optional[Path]:
    """Path of the file a reference means, or None (URLs return None: the caller keeps them as they are)."""
    s = str(ref or "").strip()
    if not s or _URL.match(s):
        return None
    p = Path(s)
    if p.is_absolute():
        if p.is_file():
            return p
        hit = _candidates_in(p.parent, p.name)
        if hit:
            return hit
    for base in search_dirs:
        if base and Path(base).is_dir():
            hit = _candidates_in(Path(base), s)
            if hit:
                return hit
    return None


def _convert_with_pil(src: Path, dst: Path) -> bool:
    try:
        from PIL import Image  # type: ignore
    except Exception:
        return False
    try:
        if src.suffix.lower() in (".heic", ".heif"):
            try:
                from pillow_heif import register_heif_opener  # type: ignore
                register_heif_opener()
            except Exception:
                pass
        with Image.open(src) as im:
            try:
                from PIL import ImageOps  # type: ignore
                im = ImageOps.exif_transpose(im)
            except Exception:
                pass
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (0, 0, 0))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            elif im.mode != "RGB":
                im = im.convert("RGB")
            tmp = dst.with_name(dst.stem + ".tmp-convert.jpg")
            im.save(tmp, "JPEG", quality=88, optimize=True)
            os.replace(tmp, dst)
        return True
    except Exception:
        return False


def _convert_with_tools(src: Path, dst: Path) -> bool:
    tools: List[List[str]] = []
    if sys.platform == "darwin" and shutil.which("sips"):
        tools.append(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "88", str(src), "--out", str(dst)])
    if shutil.which("heif-convert") and src.suffix.lower() in (".heic", ".heif"):
        tools.append(["heif-convert", "-q", "88", str(src), str(dst)])
    for exe in ("magick", "convert"):
        if shutil.which(exe):
            tools.append([exe, str(src) + "[0]", "-quality", "88", str(dst)])
            break
    if shutil.which("ffmpeg"):
        tools.append(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-frames:v", "1", "-q:v", "3", str(dst)])
    for cmd in tools:
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=120)
            if dst.is_file() and dst.stat().st_size > 0:
                return True
        except Exception:
            continue
    return False


def to_jpg(src: Path) -> Optional[Path]:
    """Convert any image to <stem>.jpg beside it (quality 88). Returns the JPEG, or None when no converter works."""
    src = Path(src)
    dst = src.with_suffix(".jpg")
    if dst == src:
        return src
    if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    if _convert_with_pil(src, dst) or _convert_with_tools(src, dst):
        return dst
    return None


def browser_ready(path: Optional[Path]) -> Optional[Path]:
    """A file the browser can draw: the path itself, or its converted JPEG (tiff/heic/…)."""
    if path is None:
        return None
    if path.suffix.lower() in CONVERT_EXTS:
        return to_jpg(path) or path
    return path


def resolve_image(ref: str, search_dirs: Iterable[Path]) -> Optional[Path]:
    return browser_ready(find_image(ref, search_dirs))
