"""Image auto-placement + new project from a Master-Prompt package (stdlib + ffmpeg/ffprobe only).

* ``khordegir images videos/<name>`` lists every image file the deck expects, which are missing, and ingests
  drop-ins: a file saved with the expected name (any extension, any case) into ``img/`` or the drop folder
  (``<project>/drop`` by default) is validated (size, aspect) and safely cover-cropped to 1920×1080 JPEG in
  ``img/<expected name>``.
* ``khordegir new <name> --from package.md`` creates ``videos/<name>/`` from Gemini's answer to MASTER-PROMPT.md:
  ``video.yaml`` (the ```yaml block), ``image-prompts.txt`` (the ```images block), ``thumbnail-prompt.txt``,
  ``package.md`` (the whole answer), empty ``img/`` + ``drop/`` and a ``quest.json``.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .imageref import IMAGE_EXTS as IMG_EXT  # any picture format (tiff/heic are converted)
IMG_KEYS = {"photo", "image", "bg_image", "a_image", "b_image", "before_image", "after_image", "cutaway_image",
            "evidence_photo", "secondary_photo", "src", "icon_image", "avatar"}
TARGET = (1920, 1080)


# ------------------------------------------------------------------ expected images
def _load_yaml_text(text: str) -> Any:
    import yaml  # PyYAML is already the studio's project loader dependency
    return yaml.safe_load(text)


def collect_refs(obj: Any, out: Optional[List[str]] = None, key: str = "") -> List[str]:
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.startswith("_"):
                continue
            collect_refs(v, out, k)
    elif isinstance(obj, list):
        for v in obj:
            collect_refs(v, out, key)
    elif isinstance(obj, str):
        s = obj.strip()
        if s and not re.match(r"^(https?:|data:|blob:|/assets/|assets/)", s) and " " not in s and (
                key in IMG_KEYS or re.match(r"^photo\d$", key) or s.lower().endswith(IMG_EXT)):
            out.append(s)
    return out


def expected_images(project_dir: str | Path) -> List[str]:
    pdir = Path(project_dir)
    data = _load_yaml_text((pdir / "video.yaml").read_text(encoding="utf-8")) or {}
    seen, out = set(), []
    for r in collect_refs(data):
        name = r[4:] if r.startswith("img/") else r
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def _probe(path: Path) -> Optional[Tuple[int, int]]:
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0:s=x", str(path)], capture_output=True, text=True, timeout=30)
        w, h = r.stdout.strip().splitlines()[0].split("x")[:2]
        return int(w), int(h)
    except Exception:
        return None


def fit_1080p(src: Path, dst: Path) -> None:
    """Cover-crop (centre, slightly high for faces) + resize to 1920x1080 JPEG."""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg not found (needed to resize images)")
    W, H = TARGET
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W}:{H}:(iw-{W})/2:(ih-{H})*0.4,setsar=1")
    tmp = dst.with_name(dst.stem + ".tmp.jpg")
    subprocess.run([exe, "-y", "-v", "error", "-i", str(src), "-frames:v", "1", "-vf", vf, "-q:v", "2", str(tmp)],
                   check=True, timeout=120)
    tmp.replace(dst)


def check(dims: Optional[Tuple[int, int]]) -> List[str]:
    if not dims:
        return ["unreadable"]
    w, h = dims
    notes = []
    if w < 1280 or h < 720:
        notes.append(f"small {w}x{h} (will be upscaled — regenerate at 1920x1080 if it looks soft)")
    ar = w / h if h else 0
    if abs(ar - 16 / 9) > 0.25:
        notes.append(f"aspect {ar:.2f} ≠ 16:9 — edges cropped")
    return notes


def place_images(project_dir: str | Path, drop: Optional[str | Path] = None, fit_existing: bool = False) -> Dict[str, Any]:
    """Place drop-ins (always cropped to 1920x1080); correctly named files already in img/ are only resized with
    ``fit_existing`` (large originals are kept by default so camera push-ins stay sharp)."""
    pdir = Path(project_dir)
    img = pdir / "img"
    img.mkdir(exist_ok=True)
    drop_dir = Path(drop) if drop else pdir / "drop"
    want = expected_images(pdir)
    # drop-ins indexed by lower-case stem (any extension): the drop folder wins over img/
    def index(d: Path) -> Dict[str, Path]:
        return {f.stem.lower(): f for f in sorted(d.iterdir()) if f.is_file() and f.suffix.lower() in IMG_EXT
                and ".tmp." not in f.name} if d.is_dir() else {}
    in_drop, in_img = index(drop_dir), index(img)
    rows = []
    for name in want:
        dst = img / name
        stem = Path(name).stem.lower()
        src = in_drop.get(stem) or (dst if dst.exists() else in_img.get(stem))
        if not src:
            # also accept the studio library (khordegir/assets) — nothing to place
            from .project import resolve_asset_path
            if resolve_asset_path(pdir, name, kind="image"):
                rows.append({"name": name, "status": "library"})
            else:
                rows.append({"name": name, "status": "missing"})
            continue
        dims = _probe(src)
        notes = check(dims)
        status = "ok"
        if dims and (src != dst or (fit_existing and dims != TARGET)):
            dst.parent.mkdir(parents=True, exist_ok=True)
            fit_1080p(src, dst)
            if src != dst and src.resolve() != dst.resolve():
                src.unlink()
            status = "placed" if src != dst else "resized"
        rows.append({"name": name, "status": status, "size": f"{dims[0]}x{dims[1]}" if dims else "?", "notes": notes})
    missing = [r["name"] for r in rows if r["status"] == "missing"]
    return {"project": pdir.name, "expected": len(want), "missing": missing, "rows": rows, "drop": str(drop_dir)}


def print_report(res: Dict[str, Any]) -> None:
    for r in res["rows"]:
        mark = {"missing": "✗", "placed": "＋", "resized": "↔", "ok": "✓", "library": "·"}[r["status"]]
        extra = f"  {r.get('size', '')}" + ("  ! " + "; ".join(r["notes"]) if r.get("notes") else "")
        print(f" {mark} {r['status']:<8} img/{r['name']}{extra if r['status'] != 'missing' else ''}")
    n_miss = len(res["missing"])
    print(f"images: {res['expected']} expected · {n_miss} missing" + (
        f" — save them with these exact names into img/ or {res['drop']} and run again" if n_miss else " · all placed ✓"))


# ------------------------------------------------------------------ new project from a package
def _fenced(text: str, lang: str) -> List[str]:
    return [m.group(1) for m in re.finditer(r"```" + lang + r"[^\n]*\n(.*?)```", text, re.S)]


def parse_package(text: str) -> Dict[str, Any]:
    yblocks = [b for b in _fenced(text, "ya?ml") if re.search(r"^\s*slides\s*:", b, re.M)]
    if not yblocks and re.search(r"^\s*slides\s*:", text, re.M):
        yblocks = [text]  # a bare video.yaml
    if not yblocks:
        raise ValueError("no ```yaml block with `slides:` found — paste Gemini's whole answer (section 4. VIDEO.YAML)")
    data = _load_yaml_text(yblocks[0])
    if not isinstance(data, dict) or not isinstance(data.get("slides"), list) or not data["slides"]:
        raise ValueError("video.yaml block has no slides")
    for i, s in enumerate(data["slides"], 1):
        if not isinstance(s, dict) or not str(s.get("say") or "").strip():
            raise ValueError(f"beat {i} has no `say` narration")
    prompts: List[Tuple[str, str]] = []
    for block in _fenced(text, "images"):
        for line in block.splitlines():
            if "|" in line:
                f, p = line.split("|", 1)
                f = f.strip().strip("`")
                if f.lower().endswith(IMG_EXT):
                    prompts.append((f[4:] if f.startswith("img/") else f, p.strip()))
    thumb = (_fenced(text, "thumbnail") or [""])[0].strip()
    retention = (_fenced(text, "retention") or [""])[0].strip()
    return {"yaml": yblocks[0], "data": data, "prompts": prompts, "thumbnail": thumb, "retention": retention}


def _calm_episode(slug: str, data: Dict[str, Any], pdir: Path) -> Optional[Dict[str, Any]]:
    """The package's video.yaml with the calm cinema defaults applied, when the episode is a calm one: the package says
    `edit_style: calm`, looks like a calm-history episode (sleep bed / "Calm History" title), or its playlist is calm."""
    from . import calm as _calm
    if data.get("style"):
        return None
    calm = _calm.is_calm(data) or _calm.looks_calm(data)
    ch: Dict[str, Any] = {}
    try:
        from . import channel as _chn
        from . import playlists as _pls
        root = _chn.find_root(pdir)
        ch = _chn.load(root)
        pl = _pls.playlist_of(slug, root)
        if pl and str(pl.get("edit_style") or "") == "calm":
            calm = True
            if pl.get("calm"):
                ch = dict(ch, calm=dict(ch.get("calm") or {}, **pl["calm"]))
    except Exception:
        pass
    if not calm:
        return None
    return _calm.apply_defaults(json.loads(json.dumps(data)), ch)


def new_project(name: str, package_text: str, videos_dir: str | Path, overwrite: bool = False) -> Dict[str, Any]:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-") or "new-video"
    pkg = parse_package(package_text)
    pdir = Path(videos_dir) / slug
    if (pdir / "video.yaml").exists() and not overwrite:
        raise FileExistsError(f"{pdir}/video.yaml exists (use --force to overwrite)")
    for sub in ("img", "drop"):
        (pdir / sub).mkdir(parents=True, exist_ok=True)
    ytxt = pkg["yaml"].strip() + "\n"
    calm_doc = _calm_episode(slug, pkg["data"], pdir)
    if calm_doc is not None:  # calm cinema (PRINCIPLES.md → Calm cinema): calm defaults instead of the viral kit
        import yaml as _yaml
        ytxt = _yaml.safe_dump(calm_doc, allow_unicode=True, sort_keys=False, width=4096)
    elif not pkg["data"].get("style"):  # the master prompt's kit: lock the look even if Gemini dropped the line
        ytxt = "style: viral-v2\n" + ytxt
    (pdir / "video.yaml").write_text(ytxt, encoding="utf-8")
    (pdir / "package.md").write_text(package_text, encoding="utf-8")
    if pkg["prompts"]:
        (pdir / "image-prompts.txt").write_text("".join(f"img/{f} | {p}\n" for f, p in pkg["prompts"]), encoding="utf-8")
    if pkg.get("retention"):
        (pdir / "retention-map.txt").write_text(pkg["retention"] + "\n", encoding="utf-8")
    from .script_md import write_script
    write_script(pdir)
    if pkg["thumbnail"]:
        (pdir / "thumbnail-prompt.txt").write_text(pkg["thumbnail"] + "\n", encoding="utf-8")
    q = pdir / "quest.json"
    if not q.exists():
        q.write_text(json.dumps({"video": slug, "title": pkg["data"].get("title", ""), "done": ["topic", "package"]}, indent=1),
                     encoding="utf-8")
    want = expected_images(pdir)
    no_prompt = [w for w in want if w not in {f for f, _ in pkg["prompts"]}]
    return {"dir": str(pdir), "beats": len(pkg["data"]["slides"]), "images": want, "prompts": len(pkg["prompts"]),
            "images_without_prompt": no_prompt}


# ------------------------------------------------------------------ Creator Quest page (live_ui/quest.html)
def build_quest_html(write: bool = True) -> str:
    """quest.html = quest.src.html with MASTER-PROMPT.md embedded, so the page also works opened as a file."""
    here = Path(__file__).resolve().parent
    src = (here / "live_ui" / "quest.src.html").read_text(encoding="utf-8")
    mp = (here.parent / "MASTER-PROMPT.md").read_text(encoding="utf-8").replace("</script", "<\\/script")
    html = src.replace("@@MASTER_PROMPT@@", mp)
    if write:
        (here / "live_ui" / "quest.html").write_text(html, encoding="utf-8")
    return html
