"""Project / video generation on the step engine (steps.py): pictures, AI illustrations, licences, a spoken guide
track, lint and build — every beat checkpointed and cached by content, so a resume redoes only what is missing or
changed.

    python3 -m khordegir generate videos/<slug>            # resume (default) · --restart · --only img-b002-…
    python3 -m khordegir generate videos/<slug> --build stills|render|none --tts

The plan is ``<project>/generate.yaml`` (every key optional)::

    size: [1920, 1080]          # pictures are cropped + resized to this (JPEG/PNG by the file's extension)
    quality: 88
    grade: calm                 # optional colour grade for every picture: calm (warm + dim, the calm night-time edit) ·
                                # none (default); a picture can override it with its own `grade:`
    images:
      - file: b002-riemann.jpg  # written to img/<file>
        beat: 2                 # shown in the job panel ("beat 2")
        subject: Bernhard Riemann, portrait
        commons: "File:Portrait of Bernhard Riemann.jpg"   # Wikimedia Commons: URL + licence from the API
        crop: 0.3               # focus-y 0..1 · [x0, y0, x1, y1] box in source pixels · blur (whole picture on a blurred copy)
      - file: b003-laptop.jpg
        ai: a laptop on a desk at night, cinematic, no logos   # AI illustration (symbolic beats only)
      - file: b010-chart.png
        url: https://example.org/chart.png
        licence: {name: CC BY 4.0, author: Jane Doe, source: https://example.org/chart}
      - file: b011-scan.jpg
        local: raw/scan.jpg     # a file next to the project (path relative to the project)
        licence: {name: Public domain, source: https://…}
    tts: {beats: all, rate: 1.0}  # offline spoken guide per beat → audio/guide/beat-NNN.wav + audio/guide-track.wav
    lint: true
    build: stills               # stills (contact sheet + PDF) · render (slide clips) · none

Steps (DAG): ``lic-*`` (Commons licence + URL) → ``img-*`` (download, resumable, + crop) · ``ai-*`` (AI picture, or a
drop-in ``drop/<file>``) · ``tts-NNN`` → ``guide`` · ``licences`` (img/LICENSES.md, a managed block) → ``lint`` →
``build``. A failed picture blocks only lint/build; the other pictures still finish. Re-running (or Resume in the
Studio) keeps every beat whose source, crop and output file are unchanged; an edited beat reruns alone.

The job id is ``generate-<slug>`` and its manifest lives in ``<project>/.khordegir-jobs/`` (paths in it are by role, never
absolute), so a scheduled build on a claim branch continues from the manifest on another checkout (see ``autobuild``).
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import steps as stp

PLAN_FILE = "generate.yaml"
UA = {"User-Agent": "KhordegirStudio/1.0 (https://github.com/DariushKhosrowan/ai-video-editor; video research)"}
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
BEGIN = "<!-- khordegir generate: begin (managed block — edit generate.yaml, not this table) -->"
END = "<!-- khordegir generate: end -->"
DEFAULT_SIZE = (1920, 1080)


# ------------------------------------------------------------------ plan
def load_plan(pdir: Path) -> Dict[str, Any]:
    import yaml
    f = pdir / PLAN_FILE
    data = yaml.safe_load(f.read_text(encoding="utf-8")) if f.is_file() else {}
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError(f"{PLAN_FILE} must be a mapping")
    imgs = data.get("images") or []
    if not isinstance(imgs, list):
        raise ValueError(f"{PLAN_FILE}: images must be a list")
    seen = set()
    for i, it in enumerate(imgs, 1):
        if not isinstance(it, dict) or not it.get("file"):
            raise ValueError(f"{PLAN_FILE}: image #{i} needs a file")
        kinds = [k for k in ("commons", "url", "local", "ai") if it.get(k)]
        if len(kinds) != 1:
            raise ValueError(f"{PLAN_FILE}: {it['file']} needs exactly one of commons / url / local / ai")
        if it["file"] in seen:
            raise ValueError(f"{PLAN_FILE}: {it['file']} is listed twice")
        seen.add(it["file"])
    return data


def slug_key(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", Path(name).stem).strip("-")[:60] or "x"


def _beats(pdir: Path) -> List[Dict[str, Any]]:
    import yaml
    y = next((pdir / n for n in ("video.yaml", "video.yml") if (pdir / n).is_file()), None)
    data = yaml.safe_load(y.read_text(encoding="utf-8")) if y else {}
    return [s for s in (data or {}).get("slides") or [] if isinstance(s, dict)]


# ------------------------------------------------------------------ sources (patched in tests)
def commons_info(title: str, width: int = 2400) -> Dict[str, Any]:
    """URL + licence of a Wikimedia Commons file (one API call)."""
    t = title if title.startswith("File:") else "File:" + title
    q = urllib.parse.urlencode(dict(action="query", titles=t, prop="imageinfo", iiprop="url|size|extmetadata",
                                    iiurlwidth=width, format="json"))
    from . import net  # idempotent GET: retried on a weak line (backoff + jitter), slow answers waited for
    data = net.get_json(f"{COMMONS_API}?{q}", dict(UA), what="Wikimedia Commons")
    pages = list((data.get("query") or {}).get("pages", {}).values())
    if not pages or "imageinfo" not in pages[0]:
        raise FileNotFoundError(f"Commons has no file {t!r} — check the title (copy it from the file page)")
    ii = pages[0]["imageinfo"][0]
    m = ii.get("extmetadata") or {}

    def g(k: str) -> str:
        import html
        v = str((m.get(k) or {}).get("value") or "")
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", v))).strip()
    return {"title": t, "url": ii.get("thumburl") or ii["url"], "original": ii["url"], "page": ii.get("descriptionurl", ""),
            "width": ii.get("width"), "height": ii.get("height"), "licence": g("LicenseShortName"),
            "licence_url": g("LicenseUrl"), "author": g("Artist")[:160], "credit": g("Credit")[:200]}


def ai_backend() -> str:
    if os.environ.get("KHORDEGIR_AI_IMAGE_CMD"):
        return "cmd"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini:" + os.environ.get("KHORDEGIR_AI_IMAGE_MODEL", "gemini-2.5-flash-image")
    return ""


def ai_generate(prompt: str, out: Path, size: tuple) -> Dict[str, Any]:
    """Make one AI picture into ``out``. ``KHORDEGIR_AI_IMAGE_CMD`` ("my-gen --prompt {prompt} --out {out}") wins; else
    Gemini with GEMINI_API_KEY. HTTP 429/5xx are transient (the engine retries with backoff)."""
    be = ai_backend()
    if be == "cmd":
        cmd = [a.replace("{prompt}", prompt).replace("{out}", str(out)).replace("{w}", str(size[0])).replace("{h}", str(size[1]))
               for a in shlex.split(os.environ["KHORDEGIR_AI_IMAGE_CMD"])]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if r.returncode != 0 or not out.is_file():
            raise RuntimeError(f"AI image command failed ({r.returncode}): {(r.stderr or r.stdout).strip()[-300:]}")
        return {"backend": "cmd"}
    if be.startswith("gemini:"):
        model = be.split(":", 1)[1]
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        body = json.dumps({"contents": [{"parts": [{"text": prompt + f" — wide 16:9 picture, {size[0]}x{size[1]}, no text, no logos"}]}],
                           "generationConfig": {"responseModalities": ["IMAGE"]}}).encode()
        from . import net
        # generating a picture has no side effect, so the POST is safe to retry (drops, 429, 5xx: backoff + jitter)
        resp = net.request("POST", f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                           {"Content-Type": "application/json", "x-goog-api-key": key or ""}, body, idempotent=True,
                           stall=300, what="Gemini")
        if resp.status >= 400:
            if resp.status in (429, 500, 502, 503, 504):
                raise stp.TransientError(f"Gemini: HTTP {resp.status}")
            raise RuntimeError(f"Gemini: HTTP {resp.status} {resp.body[:300]!r}")
        data = resp.json()
        for c in data.get("candidates") or []:
            for p in (c.get("content") or {}).get("parts") or []:
                inl = p.get("inlineData") or p.get("inline_data")
                if inl and inl.get("data"):
                    out.write_bytes(base64.b64decode(inl["data"]))
                    return {"backend": be}
        raise RuntimeError("the AI model returned no picture (blocked prompt?) — reword the prompt in generate.yaml")
    raise stp.StepFailed("ai", "no AI picture generator is set up",
                         "set GEMINI_API_KEY (or KHORDEGIR_AI_IMAGE_CMD), or save the picture as drop/<file> in the project, then press Resume")


def synth(text: str, rate: float) -> bytes:
    from . import offline_tts
    wav, _ = offline_tts.synth(text, rate, use_cache=True, engine=offline_tts.pick_engine(download=False))
    return wav


def tts_engine() -> str:
    try:
        from . import offline_tts
        return offline_tts.pick_engine(download=False)
    except Exception:
        return "none"


# ------------------------------------------------------------------ picture processing
GRADES = {
    # name: (brightness, contrast, saturation, (r, g, b) channel gains, vignette strength 0..1)
    "calm": (0.84, 0.94, 0.82, (1.05, 1.0, 0.90), 0.32),   # warm, dim, soft: the calm night-time edit
}


def grade_image(im, grade: Optional[str]):
    """A consistent colour grade so pictures from many archives look like one film (`grade: calm`). None/'none' = as is."""
    g = GRADES.get(str(grade or "").strip().lower())
    if not g:
        return im
    from PIL import Image, ImageEnhance, ImageDraw, ImageFilter
    b, c, sat, gains, vig = g
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(c)
    im = ImageEnhance.Brightness(im).enhance(b)
    r, gg, bb = im.split()
    r = r.point(lambda v: min(255, int(v * gains[0])))
    gg = gg.point(lambda v: min(255, int(v * gains[1])))
    bb = bb.point(lambda v: min(255, int(v * gains[2])))
    im = Image.merge("RGB", (r, gg, bb))
    if vig > 0:
        W, H = im.size
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).ellipse((-W * 0.15, -H * 0.2, W * 1.15, H * 1.2), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(min(W, H) * 0.18))
        dark = ImageEnhance.Brightness(im).enhance(1 - vig)
        im = Image.composite(im, dark, mask)
    return im


def process_image(src: Path, dst: Path, crop: Any = None, size: tuple = DEFAULT_SIZE, quality: int = 88,
                  grade: Optional[str] = None) -> Dict[str, Any]:
    """Crop to the target aspect (focus-y, a box, or the whole picture on a blurred copy of itself), resize, grade."""
    from PIL import Image, ImageFilter, ImageEnhance
    with Image.open(src) as im0:
        im = im0.convert("RGB")
    W, H = int(size[0]), int(size[1])
    w, h = im.size
    if isinstance(crop, (list, tuple)) and len(crop) == 4:
        im = im.crop(tuple(int(v) for v in crop))
        w, h = im.size
    mode = "cover"
    if crop == "blur" or (isinstance(crop, (list, tuple)) and abs(w / max(1, h) - W / H) > 0.35):
        mode = "blur"
    if mode == "blur":
        bg = im.copy()
        s = max(W / w, H / h)
        bg = bg.resize((max(W, int(w * s + 1)), max(H, int(h * s + 1))), Image.LANCZOS)
        l, t = (bg.width - W) // 2, (bg.height - H) // 2
        bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(28))
        bg = ImageEnhance.Brightness(bg).enhance(0.55)
        f = min(W / w, H / h)
        fg = im.resize((max(1, int(w * f)), max(1, int(h * f))), Image.LANCZOS)
        bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
        out = bg
    else:
        fy = float(crop) if isinstance(crop, (int, float)) else 0.42
        if w / h > W / H:   # too wide: centre horizontally
            tw = round(h * W / H)
            left = (w - tw) // 2
            im = im.crop((left, 0, left + tw, h))
        else:               # too tall: around the focus line
            th = round(w * H / W)
            top = int(max(0, min(h - th, h * fy - th / 2)))
            im = im.crop((0, top, w, top + th))
        out = im.resize((W, H), Image.LANCZOS)
    out = grade_image(out, grade)
    fmt = "PNG" if dst.suffix.lower() == ".png" else "WEBP" if dst.suffix.lower() == ".webp" else "JPEG"
    kw = {"quality": int(quality), "optimize": True} if fmt == "JPEG" else {}
    out.save(dst, fmt, **kw)
    return {"source_size": [w, h], "mode": mode, "lowres": min(w, h * W / H) < W * 0.57}


def _fetch_url(ctx: stp.Ctx, url: str) -> Path:
    ext = (Path(urllib.parse.urlparse(url).path).suffix or ".img").lower()[:6]
    dst = ctx.checkpoint_dir("dl") / (hashlib.sha1(url.encode()).hexdigest()[:16] + ext)
    stp.download(url, dst, headers=UA, log=ctx.log,
                 progress=lambda d, t=None, *a: ctx.progress(d, t, "B", a[0] if a else None, "B/s", ctx.step.label))
    return dst


# ------------------------------------------------------------------ licences block
def licences_markdown(rows: List[Dict[str, Any]], title: str) -> str:
    out = [BEGIN, "", f"## Pictures made by `khordegir generate` ({len(rows)})", "",
           "| File | Beat | Subject | Author / credit | Licence | Source |", "|---|---|---|---|---|---|"]
    for r in rows:
        cell = lambda s: str(s or "").replace("|", "\\|").replace("\n", " ").strip()  # noqa: E731
        out.append(f"| {cell(r['file'])} | {cell(r.get('beat'))} | {cell(r.get('subject'))} | {cell(r.get('author'))} | "
                   f"{cell(r.get('licence'))} | {cell(r.get('source'))} |")
    out += ["", END]
    return "\n".join(out) + "\n"


def merge_block(existing: str, block: str, title: str) -> str:
    if BEGIN in existing and END in existing:
        a = existing.index(BEGIN)
        b = existing.index(END) + len(END)
        rest = existing[b:]
        return existing[:a] + block.rstrip("\n") + ("\n" + rest.lstrip("\n") if rest.strip() else "\n")
    if existing.strip():
        return existing.rstrip("\n") + "\n\n" + block
    return f"# Image licences — {title}\n\n" + block


# ------------------------------------------------------------------ the job
def build_job(project: str | Path, *, build: Optional[str] = None, tts: Optional[bool] = None, lint: Optional[bool] = None,
              log: Optional[Callable[[str], None]] = None, progress: Optional[Callable[[Dict[str, Any]], None]] = None,
              argv: Optional[List[str]] = None, parallel: int = 4) -> stp.Job:
    pdir = Path(project).resolve()
    if not any((pdir / n).is_file() for n in ("video.yaml", "video.yml")):
        raise FileNotFoundError(f"{pdir} has no video.yaml")
    plan = load_plan(pdir)
    size = tuple(int(x) for x in (plan.get("size") or DEFAULT_SIZE))
    quality = int(plan.get("quality") or 88)
    beats = _beats(pdir)
    title = pdir.name
    try:
        import yaml
        title = str((yaml.safe_load((pdir / "video.yaml").read_text(encoding="utf-8")) or {}).get("title") or pdir.name)
    except Exception:
        pass
    build = build if build is not None else str(plan.get("build", "stills") or "none")
    if build not in ("stills", "render", "none"):
        raise ValueError(f"build must be stills, render or none (not {build!r})")
    job = stp.Job(f"generate-{pdir.name}", pdir, kind="generate", title=f"Generate · {pdir.name}", log=log, progress=progress,
                  argv=argv, parallel=parallel, meta={"project": str(pdir)})
    img_dir = pdir / "img"
    pic_steps: List[str] = []
    rows: List[Dict[str, Any]] = []

    for it in plan.get("images") or []:
        fname = str(it["file"])
        target = pdir / fname if "/" in fname else img_dir / fname
        key = slug_key(fname)
        crop = it.get("crop")
        grade = it.get("grade", plan.get("grade"))
        grade = None if str(grade or "none").lower() == "none" else str(grade)
        gopt = {"grade": grade} if grade else {}   # only when set, so finished steps of older plans stay valid
        isz = tuple(int(x) for x in (it.get("size") or size))
        beat = it.get("beat")
        where = f" · beat {beat}" if beat else ""
        row = {"file": target.relative_to(pdir).as_posix() if target.is_relative_to(pdir) else fname, "beat": beat,
               "subject": it.get("subject", ""), "step": None}
        if it.get("commons"):
            lic = f"lic-{key}"
            job.add(stp.Step(lic, (lambda ctx, t=it["commons"]: _lic_step(ctx, t)), label=f"Licence {fname}{where}",
                             outputs={"json": pdir / "gen" / "licences" / f"{key}.json"}, final=("json",),
                             options={"commons": it["commons"], "w": max(isz[0], 2400)}, cache=True, retries=3, weight=0.2))
            name = f"img-{key}"
            job.add(stp.Step(name, (lambda ctx, lic=lic, crop=crop, isz=isz, g=grade: _commons_img(ctx, lic, crop, isz, quality, g)),
                             label=f"Picture {fname}{where}", deps=[lic], outputs={"img": target}, final=("img",),
                             options={"crop": crop, "size": isz, "q": quality, **gopt,
                                      **({"from": "original"} if isinstance(crop, (list, tuple)) and len(crop) == 4 else {})},
                             cache=True, retries=3, weight=0.6))
            row.update(lic_step=lic)
        elif it.get("url"):
            name = f"img-{key}"
            job.add(stp.Step(name, (lambda ctx, u=it["url"], crop=crop, isz=isz, g=grade: _url_img(ctx, u, crop, isz, quality, g)),
                             label=f"Picture {fname}{where}", outputs={"img": target}, final=("img",),
                             options={"url": it["url"], "crop": crop, "size": isz, "q": quality, **gopt}, cache=True, retries=3, weight=0.6))
        elif it.get("local"):
            src = (pdir / str(it["local"])).resolve()
            name = f"img-{key}"
            job.add(stp.Step(name, (lambda ctx, s=src, crop=crop, isz=isz, g=grade: _local_img(ctx, s, crop, isz, quality, g)),
                             label=f"Picture {fname}{where}", outputs={"img": target}, final=("img",), inputs=[src],
                             options={"crop": crop, "size": isz, "q": quality, **gopt}, cache=True, retries=0, weight=0.3))
        else:
            name = f"ai-{key}"
            drop = _drop_in(pdir, fname)
            job.add(stp.Step(name, (lambda ctx, p=str(it["ai"]), crop=crop, isz=isz, f=fname, g=grade: _ai_img(ctx, pdir, f, p, crop, isz, quality, g)),
                             label=f"AI picture {fname}{where}", outputs={"img": target}, final=("img",),
                             inputs=[drop] if drop else [],
                             options={"prompt": str(it["ai"]), "backend": ai_backend() if not drop else "drop-in", "crop": crop,
                                      "size": isz, "q": quality, **gopt}, cache=not drop, retries=3, weight=2.0))
            row.update(author="AI illustration (" + (ai_backend() or "drop-in") + ")", licence="AI-generated (no copyright claimed)",
                       source=f"prompt: {str(it['ai'])[:120]}")
        if it.get("licence"):
            L = it["licence"] if isinstance(it["licence"], dict) else {"name": str(it["licence"])}
            row.update(author=L.get("author", ""), licence=L.get("name", ""), source=L.get("source", it.get("url", "")))
        row["step"] = name
        pic_steps.append(name)
        rows.append(row)

    deps_for_lint = list(pic_steps)
    if rows:
        job.add(stp.Step("licences", lambda ctx: _licences(ctx, pdir, rows, title), label="Licences (img/LICENSES.md)",
                         deps=list(dict.fromkeys(pic_steps + [r["lic_step"] for r in rows if r.get("lic_step")])),
                         outputs={"md": img_dir / "LICENSES.md"}, final=("md",), options={"rows": [{k: v for k, v in r.items()} for r in rows]},
                         retries=0, weight=0.1))
        deps_for_lint.append("licences")

    want_tts = bool(plan.get("tts")) if tts is None else tts
    if want_tts:
        tcfg = plan.get("tts") if isinstance(plan.get("tts"), dict) else {}
        sel = tcfg.get("beats", "all")
        rate = float(tcfg.get("rate", 1.0) or 1.0)
        engine = tts_engine()
        tts_steps = []
        for i, s in enumerate(beats, 1):
            text = " ".join(str(s.get("say") or "").split())
            if not text or (sel != "all" and i not in set(int(x) for x in sel or [])):
                continue
            n = f"tts-{i:03d}"
            job.add(stp.Step(n, (lambda ctx, t=text: ctx.out("wav").write_bytes(synth(t, rate))), label=f"Voice guide · beat {i}",
                             outputs={"wav": pdir / "audio" / "guide" / f"beat-{i:03d}.wav"}, final=("wav",),
                             options={"text": text, "rate": rate, "engine": engine}, cache=True, retries=1, weight=0.5))
            tts_steps.append(n)
        if tts_steps:
            job.add(stp.Step("guide", lambda ctx: _join_guide(ctx, tts_steps), label="Voice guide track (audio/guide-track.wav)",
                             deps=tts_steps, outputs={"wav": pdir / "audio" / "guide-track.wav"}, final=("wav",), retries=0, weight=0.3))

    want_lint = plan.get("lint", True) if lint is None else lint
    yml = next(pdir / n for n in ("video.yaml", "video.yml") if (pdir / n).is_file())
    if want_lint:
        job.add(stp.Step("lint", lambda ctx: _lint(ctx, pdir), label="Check the project (lint)", deps=deps_for_lint,
                         inputs=[yml, *[p for p in (pdir / "metadata.json",) if p.is_file()]],
                         outputs={"report": pdir / "out" / "generate-lint.json"}, final=("report",), retries=0, weight=0.3))
    if build != "none":
        bdeps = ["lint"] if want_lint else deps_for_lint
        if build == "stills":
            job.add(stp.Step("build", lambda ctx: _build_stills(ctx, pdir), label="Build: stills, contact sheet + PDF", deps=bdeps,
                             inputs=[yml], outputs={"sheet": pdir / "out" / "stills" / "contact-sheet.png"}, final=("sheet",),
                             options={"build": "stills"}, retries=1, weight=6.0))
        else:
            job.add(stp.Step("build", lambda ctx: _build_render(ctx, pdir), label="Build: slide clips", deps=bdeps, inputs=[yml],
                             options={"build": "render"}, retries=1, weight=20.0))
    if not job.steps:
        raise ValueError(f"nothing to do: add images to {PLAN_FILE}, or use --tts / --build stills")
    return job


def _drop_in(pdir: Path, fname: str) -> Optional[Path]:
    d = pdir / "drop"
    if not d.is_dir():
        return None
    stem = Path(fname).stem.lower()
    for f in sorted(d.iterdir()):
        if f.is_file() and f.stem.lower() == stem:
            return f
    return None


def _lic_step(ctx: stp.Ctx, title: str) -> Dict[str, Any]:
    info = commons_info(title, int(ctx.step.options.get("w") or 2400))
    stp.atomic_write_json(ctx.out("json"), info)
    return {"licence": info.get("licence"), "url": info.get("url")}


def _commons_img(ctx: stp.Ctx, lic: str, crop: Any, size: tuple, q: int, grade: Optional[str] = None) -> Dict[str, Any]:
    info = json.loads(ctx.output(lic, "json").read_text(encoding="utf-8"))
    # a box crop is written in the ORIGINAL file's pixels: cut it from the original, not from the 3840 px rendition
    # (a detail of a big scroll or painting would otherwise be enlarged and soft)
    box = isinstance(crop, (list, tuple)) and len(crop) == 4
    raw = _fetch_url(ctx, (info.get("original") if box and info.get("original") else None) or info["url"])
    return process_image(raw, ctx.out("img"), _scale_box(crop, raw, info.get("width")), size, q, **_g(grade))


def _g(grade: Optional[str]) -> Dict[str, Any]:
    """Pass `grade` only when one is set (keeps the process_image call shape of ungraded plans)."""
    return {"grade": grade} if grade else {}


def _scale_box(crop: Any, raw: Path, source_width: Any) -> Any:
    """A box crop is written in the ORIGINAL file's pixels (what Commons shows); the download may be a smaller
    rendition (`w` in the licence step), so scale the box to the downloaded picture."""
    if not (isinstance(crop, (list, tuple)) and len(crop) == 4 and source_width):
        return crop
    try:
        from PIL import Image
        with Image.open(raw) as im:
            f = im.size[0] / float(source_width)
    except Exception:
        return crop
    return crop if abs(f - 1) < 1e-3 else [round(float(v) * f) for v in crop]


def _url_img(ctx: stp.Ctx, url: str, crop: Any, size: tuple, q: int, grade: Optional[str] = None) -> Dict[str, Any]:
    return process_image(_fetch_url(ctx, url), ctx.out("img"), crop, size, q, **_g(grade))


def _local_img(ctx: stp.Ctx, src: Path, crop: Any, size: tuple, q: int, grade: Optional[str] = None) -> Dict[str, Any]:
    if not src.is_file():
        raise FileNotFoundError(f"{src} (local: in generate.yaml)")
    return process_image(src, ctx.out("img"), crop, size, q, **_g(grade))


def _ai_img(ctx: stp.Ctx, pdir: Path, fname: str, prompt: str, crop: Any, size: tuple, q: int, grade: Optional[str] = None) -> Dict[str, Any]:
    drop = _drop_in(pdir, fname)
    if drop:
        ctx.log(f"  ↳ {fname}: using your drop-in {drop.name}")
        r = process_image(drop, ctx.out("img"), crop, size, q, **_g(grade))
        r["backend"] = "drop-in"
        return r
    raw = ctx.checkpoint_dir("ai") / (hashlib.sha1(json.dumps([prompt, list(size), ai_backend()]).encode()).hexdigest()[:16] + ".img")
    if not (raw.is_file() and raw.stat().st_size > 0):  # a generated picture survives a crash before the crop
        tmp = raw.with_name(".part-" + raw.name)
        meta = ai_generate(prompt, tmp, size)
        os.replace(tmp, raw)
    else:
        meta = {"backend": ai_backend(), "kept": True}
    r = process_image(raw, ctx.out("img"), crop, size, q, **_g(grade))
    r.update(meta)
    return r


def _licences(ctx: stp.Ctx, pdir: Path, rows: List[Dict[str, Any]], title: str) -> Dict[str, Any]:
    full = []
    for r in rows:
        r = dict(r)
        if r.get("lic_step"):
            info = json.loads(ctx.output(r["lic_step"], "json").read_text(encoding="utf-8"))
            r.update(author=r.get("author") or info.get("author") or info.get("credit"), licence=r.get("licence") or info.get("licence"),
                     source=r.get("source") or info.get("page"))
        res = ctx.result(r["step"]) or {}
        if res.get("lowres"):
            r["subject"] = (r.get("subject") or "") + " (low resolution source)"
        full.append(r)
    dst = pdir / "img" / "LICENSES.md"
    old = dst.read_text(encoding="utf-8") if dst.is_file() else ""
    ctx.out("md").write_text(merge_block(old, licences_markdown(full, title), title), encoding="utf-8")
    missing = [r["file"] for r in full if not r.get("licence")]
    if missing:
        ctx.log(f"  ⚠ no licence recorded for: {', '.join(missing)} — add licence: to generate.yaml")
    return {"rows": len(full), "missing": missing}


def _join_guide(ctx: stp.Ctx, names: List[str]) -> Dict[str, Any]:
    import shutil
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found (needed to join the voice guide)")
    lst = ctx.checkpoint_dir() / "list.txt"
    lst.write_text("".join(f"file '{ctx.output(n, 'wav').as_posix()}'\n" for n in names), encoding="utf-8")
    subprocess.run([ff, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "24000", "-ac", "1",
                    "-c:a", "pcm_s16le", str(ctx.out("wav"))], check=True, timeout=600)
    return {"beats": len(names)}


def _lint(ctx: stp.Ctx, pdir: Path) -> Dict[str, Any]:
    from .lint import lint_video, format_issue
    issues = lint_video(pdir)
    errs = [i for i in issues if i[1] == "ERROR"]
    warns = [i for i in issues if i[1] == "WARN"]
    for i in errs[:20] + warns[:20]:
        ctx.log("  " + format_issue(*i))
    stp.atomic_write_json(ctx.out("report"), {"errors": len(errs), "warnings": len(warns),
                                              "issues": [{"slide": n, "level": lv, "msg": m} for n, lv, m in issues]})
    if errs:
        raise stp.StepFailed("lint", f"{len(errs)} lint error(s), first: {format_issue(*errs[0])}",
                             "fix video.yaml (or generate.yaml), then press Resume — the finished pictures are kept")
    return {"errors": 0, "warnings": len(warns)}


def _build_stills(ctx: stp.Ctx, pdir: Path) -> Dict[str, Any]:
    from .stills import render_stills

    def prog(ev: Dict[str, Any]) -> None:
        if ev.get("ev") == "step" and ev.get("status") == "done":
            snap = ev.get("snapshot") or {}
            steps = snap.get("steps") or []
            done = sum(1 for s in steps if s.get("status") == "done")
            ctx.progress(done, len(steps) or None, "slide", None, "", ev.get("label", ""))
    res = render_stills(pdir, log=ctx.log, progress=prog)
    ctx.meta["kept"] = {"sheet": True}  # the contact sheet is written in place by the stills job (itself atomic)
    return {"stills": len(res.get("stills") or []), "pdf": res.get("pdf"), "contact_sheet": res.get("contact_sheet")}


def _build_render(ctx: stp.Ctx, pdir: Path) -> Dict[str, Any]:
    from .render import render_project

    def prog(ev: Dict[str, Any]) -> None:
        if ev.get("ev") == "progress" and ev.get("overall") is not None:
            ctx.progress(float(ev["overall"]), 100.0, "%", None, "", ev.get("label", ""))
    res = render_project(pdir, progress=prog, progress_log=ctx.log)
    return {"rendered": len(res.get("rendered") or [])}


def generate(project: str | Path, *, resume: bool = True, only: Optional[str] = None, **kw: Any) -> Dict[str, Any]:
    job = build_job(project, **kw)
    res = job.run(resume=resume, only=only)
    kept = sum(1 for n in job.steps if (job.manifest["steps"].get(n) or {}).get("skipped"))
    return {"job": job.id, "manifest": str(job.path), "steps": len(job.steps), "kept": kept, "results": res}
