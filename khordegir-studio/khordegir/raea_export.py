"""Optional RAEA backend: export a Khordegir deck (video.yaml) as a RAEA composition (React + TypeScript).

RAEA ("Render Anything Engine", https://github.com/shinyobjectz/raea) renders React/TypeScript compositions on the
local GPU (Rust + Bevy). Its API is Remotion-shaped: `<Composition>`, `<Series>`, `<Sequence>`, `useCurrentFrame()`,
`interpolate()`, `spring()`, `Easing`, `<Img>`, `staticFile()`, `registerRoot()`; `raea render edit.tsx -o out.mp4`,
`raea render edit.tsx -o frame.png --frame 45`, `raea check out.mp4`.

What this module does — and does not do:
  * It writes a SELF-CONTAINED project folder: `edit.tsx` (one composition, the deck's beats as data + a small set of
    beat renderers + transitions), `beats.json` (the same data, for inspection), `public/` (the deck's images and the
    Vazirmatn/Inter fonts) and a README with the exact commands.
  * Timing is the studio's narration clock (≈150 wpm, "(pause)" = 1.4 s) — identical beat lengths to `khordegir reel`.
  * It is OPTIONAL: nothing in build / reel / stills / live imports it, and it never needs RAEA installed. Rendering
    needs `raea` on PATH (macOS Apple Silicon, Windows x86_64, Linux x86_64; GPU with Metal / DX12 / Vulkan).
  * The Chromium stage (stage/*.js + templates) stays the reference renderer: RAEA beats are a faithful but simplified
    re-implementation (kind-level: photo, words, number, chapter, list, quiz, quote, versus, card). Persian shaping /
    bidi inside RAEA's text engine is NOT verified here — check one frame (`--frame`) before a full render.
  * Licence: RAEA is FSL-1.1-ALv2 (no competing product; Apache-2.0 after two years). Khordegir does not bundle or
    redistribute RAEA; it only writes source files the user renders with their own RAEA install.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .project import PKG_DIR, load_project
from .langdigits import project_uses_latin_digits

FPS = 30
KIND = {
    "photo": {"viral_podcast", "parallax_photo", "image_full", "photo_beat", "name_tag", "split_screen", "montage", "image_text", "zoom_to_detail"},
    "words": {"kinetic_words", "kinetic_text", "punch_in", "hook_title", "title_card", "but_wait", "section_break"},
    "number": {"stat_counter", "big_number", "number_morph", "counter_grid", "stat_hero"},
    "chapter": {"chapter_title", "chapter_card", "chapter_progress"},
    "list": {"chapter_overview", "top_countdown", "checklist_reveal", "recap_stack", "bullet_list", "timeline_track", "list_countdown", "step_by_step", "data_reveal"},
    "quiz": {"true_false", "question_hook", "quiz_poll", "myth_vs_fact", "fact_check"},
    "quote": {"quote_cinematic", "quote_highlight", "pull_quote", "quote_card", "quote"},
    "versus": {"versus_split", "split_compare", "bad_vs_good", "mistake_vs_correct", "compare"},
}
# studio cine transitions → RAEA entrance style (all implemented in edit.tsx below)
TRANSITIONS = {"none", "cut", "match", "whip", "zoom", "mask", "leak", "burn", "glitch", "carry", "dim", "flash", "blur", "ink", "push", "wipe", "punch"}
TRANS_FRAMES = {"none": 0, "cut": 0, "match": 10, "whip": 15, "zoom": 18, "mask": 21, "leak": 25, "burn": 34, "glitch": 12, "carry": 24,
                "dim": 39, "flash": 14, "blur": 18, "ink": 25, "push": 16, "wipe": 18, "punch": 9}
IMG_KEYS = ("photo", "image", "bg_image", "a_image", "b_image", "fg_image")


def _kind(tpl: str) -> str:
    for k, names in KIND.items():
        if tpl in names:
            return k
    return "card"


def _norm(w: str) -> str:
    w = str(w or "").lower().replace("ي", "ی").replace("ك", "ک").replace("\u200c", "")
    w = w.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    return re.sub(r"[“”\"'‘’()…\[\]*.,!?:;—–%«»،؛؟\-]+", "", w)


class _Clock:
    """Port of Stage.VK.clock (stage/viral-kit.js): when is a word of `say` spoken (lead 0.35 s, 2.5 words/s)."""

    def __init__(self, say: str, lead: float = 0.35, wps: float = 2.5):
        raw = re.sub(r"\(pause\)", " __pause__ ", str(say or ""), flags=re.I).split()
        self.words: List[str] = []
        self.at: List[float] = []
        c = 0.0
        for w in raw:
            if w == "__pause__":
                c += 1.4
                continue
            self.words.append(_norm(w))
            self.at.append(lead + c)
            c += 1 / wps
        self.end = lead + c

    def t(self, needle: Any, fallback: Optional[float] = None, start: float = 0.0) -> Optional[float]:
        if needle is None or needle == "":
            return fallback
        if isinstance(needle, (int, float)):
            return float(needle)
        parts = [_norm(p) for p in str(needle).split() if _norm(p)]
        for i in range(len(self.words)):
            if self.at[i] < start:
                continue
            if all(i + j < len(self.words) and (self.words[i + j] == p or self.words[i + j].startswith(p) or (len(p) > 3 and p in self.words[i + j]))
                   for j, p in enumerate(parts)):
                return self.at[i]
        return fallback


def _items(v: Any) -> List[Dict[str, Any]]:
    out = []
    for x in v if isinstance(v, list) else []:
        if isinstance(x, dict):
            sub = (x.get("sub") or x.get("text")) if x.get("title") else x.get("sub")
            out.append({"text": str(x.get("text") or x.get("title") or x.get("label") or x.get("date") or ""), "sub": str(sub or "")})
        else:
            a, _, b = str(x).partition("|")
            out.append({"text": a.strip(), "sub": b.strip()})
    return out


def _beat_data(s: Dict[str, Any], dur: float, img_map: Dict[str, str]) -> Dict[str, Any]:
    tpl = str(s.get("template") or "")
    kind = _kind(tpl)
    clock = _Clock(s.get("say") or "")
    img = None
    for k in IMG_KEYS:
        if isinstance(s.get(k), str) and s[k] in img_map:
            img = img_map[s[k]]
            break
    if img is None:
        for lk in ("panels", "items", "events", "chapters"):
            for it in s.get(lk) or []:
                if isinstance(it, dict) and isinstance(it.get("image"), str) and it["image"] in img_map:
                    img = img_map[it["image"]]
                    break
            if img:
                break
    title = s.get("title") or s.get("question") or s.get("statement") or s.get("term") or s.get("place") or s.get("name") or s.get("text") or ""
    d: Dict[str, Any] = {
        "template": tpl, "kind": kind, "frames": max(1, round(dur * FPS)),
        "transition": str(s.get("_transition") or "none"),
        "image": img, "eyebrow": s.get("eyebrow") or s.get("kicker") or s.get("prompt") or "",
        "title": title, "text": s.get("subtitle") or s.get("explanation") or s.get("definition") or s.get("sub") or s.get("caption") or s.get("label") or s.get("fact") or s.get("role") or "",
        "source": s.get("source") or "",
    }
    if kind == "words":
        line = str(s.get("text") or s.get("title") or s.get("sub") or "")
        toks: List[str] = []
        for li, ln in enumerate(re.split(r"\s+/\s+|\n", line)):
            if li:
                toks.append("\n")
            toks += re.findall(r"\*[^*]+\*|\S+", ln)
        words, last, frm = [], 0.3 - 0.16, 0.0
        for tk in toks:
            if tk == "\n":
                words.append({"w": "\n", "f": 0, "emph": False})
                continue
            emph = tk.startswith("*") and tk.endswith("*")
            for w in tk.strip("*").split():
                hit = clock.t(w, None, frm)
                t = max(hit if hit is not None else last + 0.16, last + 0.06)
                if hit is not None:
                    frm = hit
                last = t
                words.append({"w": w, "f": round(t * FPS), "emph": emph})
        d["words"] = words
    if kind == "number":
        d["value"] = str(s.get("value") or s.get("number") or s.get("to_value") or "0")
        d["prefix"], d["suffix"] = str(s.get("prefix") or ""), str(s.get("suffix") or "")
        d["countFrame"] = round((clock.t(s.get("count_at"), 0.55) or 0.55) * FPS)
    if kind == "chapter":
        d["number"] = s.get("number") or s.get("current") or 1
        d["total"] = s.get("total") or len(s.get("_chapters") or []) or d["number"]
    if kind == "list":
        src = s.get("items") or s.get("events") or s.get("chapters") or s.get("_chapters") or s.get("labels") or []
        d["items"] = _items(src)[:8]
        d["current"] = int(s.get("current") or 0)
    if kind == "quiz":
        d["options"] = [o["text"] for o in _items(s.get("options"))][:4]
        verdict = str(s.get("verdict") if s.get("verdict") is not None else "").lower()
        d["verdict"] = "true" if verdict in ("true", "yes", "1", "درست") else ("false" if verdict else "")
        d["answer"] = int(s.get("answer") or 0)
        d["revealFrame"] = round((clock.t(s.get("verdict_at") or s.get("reveal_at"), None, 1.0) or min(dur - 1.5, clock.end * 0.75)) * FPS)
    if kind == "quote":
        d["title"] = s.get("quote") or s.get("text") or s.get("term") or title
        d["text"] = s.get("author") or s.get("speaker") or s.get("definition") or ""
    if kind == "versus":
        d["a"] = {"title": s.get("a_title") or s.get("bad") or s.get("left_title") or "A", "image": img_map.get(str(s.get("a_image") or ""))}
        d["b"] = {"title": s.get("b_title") or s.get("good") or s.get("right_title") or "B", "image": img_map.get(str(s.get("b_image") or ""))}
    return d


def _collect_images(proj: Dict[str, Any], slides: List[Dict[str, Any]], pub: Path) -> Dict[str, str]:
    """Copy every local image the beats use into public/img/ and return {yaml value: 'img/<file>'}."""
    from .project import resolve_asset_path
    pdir = Path(proj["project_dir"]) if proj.get("project_dir") else None
    out: Dict[str, str] = {}
    vals: List[str] = []
    for s in slides:
        for k in IMG_KEYS:
            if isinstance(s.get(k), str):
                vals.append(s[k])
        for lk in ("panels", "items", "events", "chapters"):
            for it in s.get(lk) or []:
                if isinstance(it, dict) and isinstance(it.get("image"), str):
                    vals.append(it["image"])
    (pub / "img").mkdir(parents=True, exist_ok=True)
    for v in vals:
        if v in out or re.match(r"^(https?:|data:)", v):
            if re.match(r"^https?:", v):
                out[v] = v
            continue
        src = resolve_asset_path(pdir, v) if pdir else None
        if src is None and v.startswith("file://"):
            src = Path(v[7:])
        if src is None or not Path(src).is_file():
            continue
        name = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(src).name)
        shutil.copy2(src, pub / "img" / name)
        out[v] = f"img/{name}"
    return out


def export_raea(project_dir: str | Path, out_dir: Optional[str | Path] = None, *, start: int = 1, end: Optional[int] = None) -> Dict[str, Any]:
    from .reel import plan_reel
    proj = load_project(project_dir, presenter="hidden")
    proj.setdefault("project_dir", str(Path(project_dir).resolve()))
    raw_slides = proj["slides"]
    plan = plan_reel(proj, start, end)
    out = Path(out_dir) if out_dir else Path(project_dir) / "out" / "raea"
    pub = out / "public"
    (pub / "fonts").mkdir(parents=True, exist_ok=True)
    for f in ("Vazirmatn-Regular.woff2", "Vazirmatn-Bold.woff2", "Vazirmatn-Black.woff2", "Inter-400.woff2", "Inter-600.woff2"):
        src = PKG_DIR / "fonts" / f
        if src.is_file():
            shutil.copy2(src, pub / "fonts" / f)
    chosen = [raw_slides[b["index"] - 1] for b in plan]
    img_map = _collect_images(proj, chosen, pub)
    beats = []
    prev = None
    for b, s in zip(plan, chosen):
        s = dict(s)
        tr = str(s.get("cine_transition") or "")
        if not tr:
            if prev is None:
                tr = "none"
            elif prev.get("chapter_title") and s.get("chapter_title") and prev.get("chapter_title") != s.get("chapter_title"):
                tr = "burn"
            elif s.get("continues"):
                tr = "match"
            elif re.search(r"\(pause\)\s*$", str(prev.get("say") or ""), re.I):
                tr = "cut"
            else:
                tr = ["whip", "zoom", "push", "wipe", "blur", "ink"][b["index"] % 6]
        s["_transition"] = tr if tr in TRANSITIONS else "zoom"
        beats.append(_beat_data(s, float(b["duration"]), img_map))
        prev = s
    theme = proj.get("theme") or "khordegir-dark"
    # Per-video language (load_project's decision: yaml lang/digits, LTR theme, or English narration). Note
    # proj["dir"] is the project FOLDER, not a text direction, so it can't be used for this.
    latin = (proj.get("digits") == "latin") if proj.get("digits") else project_uses_latin_digits(proj, proj.get("slides") or [])
    rtl = not latin
    data = {"title": proj.get("title") or "khordegir", "fps": FPS, "width": 1920, "height": 1080, "rtl": rtl, "latin": latin,
            "transitionFrames": TRANS_FRAMES, "beats": beats}
    (out / "beats.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tsx = EDIT_TSX.replace("/*@@DATA@@*/null", json.dumps(data, ensure_ascii=False))
    (out / "edit.tsx").write_text(tsx, encoding="utf-8")
    (out / "README.md").write_text(README.replace("@@N@@", str(len(beats))).replace("@@S@@", f"{sum(b['frames'] for b in beats) / FPS:.1f}"), encoding="utf-8")
    return {"out": str(out), "edit": str(out / "edit.tsx"), "beats": len(beats), "frames": sum(b["frames"] for b in beats), "images": len(img_map)}


def render_with_raea(out_dir: str | Path, mp4: Optional[str] = None, frame: Optional[int] = None) -> Dict[str, Any]:
    """Run the user's own `raea` (if installed). Returns {ok, cmd, stdout|error}."""
    exe = shutil.which("raea")
    out = Path(out_dir)
    target = str(Path(mp4) if mp4 else out / ("frame.png" if frame is not None else "raea.mp4"))
    cmd = ["raea", "render", "edit.tsx", "-o", target] + (["--frame", str(frame)] if frame is not None else [])
    if not exe:
        return {"ok": False, "cmd": " ".join(cmd), "error": "raea is not installed (curl -fsSL https://raea.io/install | sh) — the Chromium pipeline is unaffected"}
    r = subprocess.run(cmd, cwd=str(out), capture_output=True, text=True)
    return {"ok": r.returncode == 0, "cmd": " ".join(cmd), "stdout": r.stdout[-2000:], "error": r.stderr[-2000:] if r.returncode else ""}


README = """# Khordegir → RAEA export (optional GPU backend)

Generated by `python3 -m khordegir raea <project>` — @@N@@ beats, @@S@@ s at 30 fps, 1920×1080.

```bash
curl -fsSL https://raea.io/install | sh          # once (macOS Apple Silicon, Linux x86_64, Windows: install.ps1)
raea render edit.tsx -o frame.png --frame 45     # look at one frame first (Persian shaping, fonts)
raea render edit.tsx -o khordegir-raea.mp4       # whole deck on your GPU
raea check khordegir-raea.mp4                    # RAEA's own QA (clipped text, contrast, freezes, loudness)
```

* `edit.tsx` is self-contained: the deck's beats are a JSON constant at the top (`DATA`), followed by one renderer per
  beat kind (photo, words, number, chapter, list, quiz, quote, versus, card) and the studio's transitions
  (whip, zoom, push, wipe, blur, ink, flash, punch, burn, leak, glitch, dim, match, cut) as pure functions of the frame.
* `public/img/` holds the deck's images, `public/fonts/` the Vazirmatn / Inter fonts (`staticFile("…")`).
* The Chromium stage remains the reference look (`khordegir reel` / `build`); this export is a simplified port for
  GPU rendering and for taking the edit further in RAEA (3D, game-style scenes, RAEA's own timeline and agent skills).
* Persian right-to-left shaping in RAEA's text engine has not been verified by Khordegir — check the frame above.
"""


EDIT_TSX = r"""// Khordegir Studio → RAEA composition (generated by `python3 -m khordegir raea`; edit freely, regenerate to reset).
// One composition, 1920×1080 @ 30 fps. Every value is a pure function of the frame (deterministic renders).
// Data: the deck's beats (template kind, frames, transition, texts, image paths) exported from video.yaml.
import React from "react";
import { AbsoluteFill, Composition, Easing, Img, Series, interpolate, registerRoot, spring, staticFile, useCurrentFrame } from "raea";

type Beat = { template: string; kind: string; frames: number; transition: string; image?: string | null; eyebrow?: string; title?: string; text?: string;
  source?: string; words?: { w: string; f: number; emph: boolean }[]; value?: string; prefix?: string; suffix?: string; countFrame?: number;
  number?: number; total?: number; items?: { text: string; sub?: string }[]; current?: number; options?: string[]; verdict?: string; answer?: number;
  revealFrame?: number; a?: { title: string; image?: string | null }; b?: { title: string; image?: string | null } };
const DATA: { title: string; fps: number; width: number; height: number; rtl: boolean; latin?: boolean; transitionFrames: Record<string, number>; beats: Beat[] } = /*@@DATA@@*/null;

// ---- the look (khordegir-dark tokens)
const C = { bg: "#090D16", text: "#F8FAFC", muted: "#94A3B8", accent: "#FFD600", danger: "#E53935", good: "#22C55E" };
const FONT = DATA.rtl ? "Vazirmatn, Inter, sans-serif" : "Inter, Vazirmatn, sans-serif";
const css = `
@font-face{font-family:"Vazirmatn";src:url("${staticFile("fonts/Vazirmatn-Regular.woff2")}");font-weight:400;}
@font-face{font-family:"Vazirmatn";src:url("${staticFile("fonts/Vazirmatn-Bold.woff2")}");font-weight:700;}
@font-face{font-family:"Vazirmatn";src:url("${staticFile("fonts/Vazirmatn-Black.woff2")}");font-weight:900;}
@font-face{font-family:"Inter";src:url("${staticFile("fonts/Inter-400.woff2")}");font-weight:400;}
@font-face{font-family:"Inter";src:url("${staticFile("fonts/Inter-600.woff2")}");font-weight:700;}`;

// ---- helpers
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const OUT = Easing.out(Easing.exp);
const ease = (f: number, a: number, b: number, from = 0, to = 1, e = OUT) => interpolate(f, [a, b], [from, to], { ...clamp, easing: e });
const FA = "۰۱۲۳۴۵۶۷۸۹";
const LATIN = DATA.latin ?? !DATA.rtl; // English video => 0-9 % , .  (Persian => ۰-۹ ٪)
const digits = (s: string) => (LATIN
  ? String(s).replace(/[۰-۹]/g, (d) => String(FA.indexOf(d))).replace(/٪/g, "%").replace(/٫/g, ".").replace(/٬/g, ",")
  : String(s).replace(/[0-9]/g, (d) => FA[+d]).replace(/%/g, "٪"));
const plain = (s?: string) => String(s ?? "").replace(/\*|~|==|__/g, "");
/** *accent* markup → spans */
function Rich({ s }: { s?: string }) {
  const parts = String(s ?? "").split(/(\*[^*]+\*)/g);
  return <>{parts.map((p, i) => (p.startsWith("*") && p.endsWith("*") ? <span key={i} style={{ color: C.accent }}>{p.slice(1, -1)}</span> : <span key={i}>{p}</span>))}</>;
}
const src = (p?: string | null) => (!p ? "" : /^https?:/.test(p) ? p : staticFile(p));

/** Full-frame photo with a slow Ken Burns push and a readability gradient. */
function Plate({ image, dim = 0.55, frames }: { image?: string | null; dim?: number; frames: number }) {
  const f = useCurrentFrame();
  const k = interpolate(f, [0, Math.max(1, frames)], [1.02, 1.09], clamp);
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse at 50% 38%, #172033 0%, ${C.bg} 72%)`, overflow: "hidden" }}>
      {image ? <Img src={src(image)} style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${k})` }} /> : null}
      <AbsoluteFill style={{ background: `linear-gradient(180deg, rgba(5,8,14,${dim * 0.6}) 0%, rgba(5,8,14,${dim}) 60%, rgba(5,8,14,${Math.min(0.95, dim + 0.25)}) 100%)` }} />
    </AbsoluteFill>
  );
}
function Eyebrow({ s, f }: { s?: string; f: number }) {
  if (!s) return null;
  return <div style={{ display: "flex", gap: 18, alignItems: "center", color: C.accent, fontWeight: 800, fontSize: 30, opacity: ease(f, 2, 12) }}>
    <div style={{ width: 64 * ease(f, 2, 16), height: 5, background: C.accent, borderRadius: 3 }} /><Rich s={s} /></div>;
}
const rise = (f: number, at: number, dist = 40) => ({ opacity: ease(f, at, at + 6), transform: `translateY(${(1 - ease(f, at, at + 16)) * dist}px)` });

// ---- beat renderers (one per kind)
function PhotoBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.45} />
    <div style={{ position: "absolute", bottom: 130, [DATA.rtl ? "right" : "left"]: 130, width: 1250 }}>
      <Eyebrow s={b.eyebrow} f={f} />
      <div style={{ marginTop: 14, fontSize: 104, fontWeight: 900, lineHeight: 1.12, color: C.text, ...rise(f, 12) }}><Rich s={b.title} /></div>
      {b.text ? <div style={{ marginTop: 16, fontSize: 40, color: "rgba(248,250,252,.85)", ...rise(f, 24, 20) }}><Rich s={b.text} /></div> : null}
    </div></AbsoluteFill>;
}
function WordsBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const lines: { w: string; f: number; emph: boolean }[][] = [[]];
  (b.words || []).forEach((w) => (w.w === "\n" ? lines.push([]) : lines[lines.length - 1].push(w)));
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.7} />
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 10, transform: `scale(${1 + 0.04 * ease(f, 0, b.frames, 0, 1, Easing.inOut(Easing.cubic))})` }}>
      {lines.map((ln, li) => <div key={li} style={{ display: "flex", flexDirection: "row", gap: 28, fontSize: 120, fontWeight: 900, color: C.text }}>
        {ln.map((w, i) => { const s = spring({ frame: f - w.f, fps: DATA.fps, config: { damping: 12, stiffness: 180 } });
          return <span key={i} style={{ opacity: f >= w.f ? 1 : 0, transform: `scale(${1.25 - 0.25 * s})`, color: w.emph ? "#0B0F17" : C.text,
            background: w.emph ? C.accent : "transparent", borderRadius: 14, padding: w.emph ? "0 14px" : 0 }}>{w.w}</span>; })}
      </div>)}
    </AbsoluteFill></AbsoluteFill>;
}
function NumberBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const target = parseFloat(String(b.value).replace(/[۰-۹]/g, (d) => String(FA.indexOf(d))).replace(/[٫]/g, ".").replace(/[^0-9.\-]/g, "")) || 0;
  const dec = (String(b.value).split(/[.٫]/)[1] || "").length;
  const c0 = b.countFrame ?? 16;
  const v = target * ease(f, c0, c0 + 50);
  const punch = 1 + 0.07 * interpolate(f, [c0 + 48, c0 + 52, c0 + 66], [0, 1, 0], clamp);
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.82} />
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
      <Eyebrow s={b.eyebrow} f={f} />
      <div style={{ direction: "ltr", fontSize: 290, fontWeight: 900, color: C.accent, transform: `scale(${punch})`, opacity: ease(f, c0 - 4, c0 + 4) }}>
        {digits(`${b.prefix || ""}${v.toFixed(dec)}${b.suffix || ""}`)}</div>
      <div style={{ fontSize: 58, fontWeight: 800, color: C.text, ...rise(f, 10, 26) }}><Rich s={b.text} /></div>
    </AbsoluteFill></AbsoluteFill>;
}
function ChapterBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const n = Number(b.number) || 1, N = Math.max(n, Number(b.total) || n);
  const bars = 96 * ease(f, 0, 18);
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.6} />
    <div style={{ position: "absolute", top: 40, [DATA.rtl ? "left" : "right"]: 40, fontSize: 760, fontWeight: 900, color: "transparent", WebkitTextStroke: `5px ${C.accent}`, opacity: 0.55 * ease(f, 3, 18) }}>{digits(String(n).padStart(2, "0"))}</div>
    <div style={{ position: "absolute", bottom: 230, [DATA.rtl ? "right" : "left"]: 140, width: 1180 }}>
      <Eyebrow s={`${b.eyebrow || (DATA.rtl ? "فصل" : "Chapter")} ${digits(String(n))}`} f={f} />
      <div style={{ marginTop: 26, fontSize: 116, fontWeight: 900, color: C.text, ...rise(f, 18, 60) }}><Rich s={b.title} /></div>
      {b.text ? <div style={{ marginTop: 20, fontSize: 40, color: "rgba(248,250,252,.82)", ...rise(f, 30, 20) }}><Rich s={b.text} /></div> : null}
      <div style={{ marginTop: 40, display: "flex", gap: 12 }}>{Array.from({ length: N }, (_, i) => <div key={i} style={{ width: Math.min(120, 720 / N), height: 10, borderRadius: 5, background: "rgba(255,255,255,.18)", overflow: "hidden" }}>
        <div style={{ height: "100%", background: i < n - 1 ? "rgba(255,255,255,.75)" : C.accent, width: `${100 * (i < n - 1 ? ease(f, 30, 42) : i === n - 1 ? ease(f, 36, 70) : 0)}%` }} /></div>)}</div>
    </div>
    <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: bars, background: "#000" }} />
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: bars, background: "#000" }} />
  </AbsoluteFill>;
}
function ListBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const items = b.items || [];
  const rowH = Math.min(130, Math.floor(660 / Math.max(1, items.length)));
  const hi = (b.current || 0) - 1;
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.84} />
    <div style={{ position: "absolute", top: 100, [DATA.rtl ? "right" : "left"]: 120, width: 1100 }}>
      <Eyebrow s={b.eyebrow} f={f} />
      <div style={{ marginTop: 14, fontSize: 76, fontWeight: 900, color: C.text, ...rise(f, 6, 30) }}><Rich s={b.title} /></div>
      <div style={{ marginTop: 40 }}>{items.map((it, i) => <div key={i} style={{ height: rowH - 12, marginBottom: 12, borderRadius: 20, display: "flex", alignItems: "center", gap: 26, padding: "0 30px",
        background: i === hi ? C.accent : "rgba(255,255,255,.07)", color: i === hi ? "#0B0F17" : C.text, fontSize: Math.round(rowH * 0.36), fontWeight: 800, ...rise(f, 14 + i * 6, 30) }}>
        <span style={{ color: i === hi ? "#0B0F17" : C.accent, fontWeight: 900 }}>{digits(String(i + 1).padStart(2, "0"))}</span><span><Rich s={it.text} /></span></div>)}</div>
    </div></AbsoluteFill>;
}
function QuizBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const r = b.revealFrame ?? Math.round(b.frames * 0.6);
  const opts = b.options && b.options.length ? b.options : (b.verdict ? [DATA.rtl ? "درست" : "TRUE", DATA.rtl ? "غلط" : "FALSE"] : []);
  const right = b.answer ? b.answer - 1 : b.verdict === "true" ? 0 : b.verdict === "false" ? 1 : -1;
  const v = ease(f, r, r + 10);
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.82} />
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 60, padding: "0 200px" }}>
      <div style={{ fontSize: 80, fontWeight: 900, color: C.text, textAlign: "center", ...rise(f, 8, 34) }}><Rich s={b.title} /></div>
      <div style={{ display: "flex", flexDirection: "row", gap: 40 }}>{opts.map((o, i) => <div key={i} style={{ minWidth: 380, height: 120, borderRadius: 28,
        border: `5px solid ${i === right && v > 0.5 ? C.good : "rgba(255,255,255,.2)"}`, background: i === right ? `rgba(34,197,94,${0.85 * v})` : "rgba(8,10,16,.45)",
        opacity: (i === right || right < 0 ? 1 : 1 - 0.6 * v) * ease(f, 20 + i * 4, 30 + i * 4), display: "flex", alignItems: "center", justifyContent: "center", fontSize: 50, fontWeight: 900, color: C.text }}><Rich s={o} /></div>)}</div>
      {b.text ? <div style={{ fontSize: 40, color: "rgba(248,250,252,.9)", textAlign: "center", ...rise(f, r + 14, 24) }}><Rich s={b.text} /></div> : null}
    </AbsoluteFill></AbsoluteFill>;
}
function QuoteBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.86} />
    <div style={{ position: "absolute", top: 220, [DATA.rtl ? "right" : "left"]: 170, width: 1400 }}>
      <div style={{ fontSize: 240, lineHeight: 0.7, color: C.accent, fontFamily: "Georgia, serif", direction: "ltr", opacity: ease(f, 2, 10) }}>{DATA.rtl ? "«" : "“"}</div>
      <div style={{ marginTop: 30, fontSize: 68, fontWeight: 800, lineHeight: 1.45, color: C.text, ...rise(f, 8, 24) }}><Rich s={b.title} /></div>
      <div style={{ marginTop: 40, fontSize: 46, fontWeight: 900, color: C.text, ...rise(f, 24, 18) }}><Rich s={b.text} /></div>
    </div></AbsoluteFill>;
}
function VersusBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  const u = ease(f, 3, 20);
  const vs = interpolate(f, [22, 29], [3, 1], { ...clamp, easing: Easing.in(Easing.exp) });
  const side = (s: { title: string; image?: string | null } | undefined, left: boolean) => <div style={{ position: "absolute", top: 0, bottom: 0, width: 1000, [left ? "left" : "right"]: -40,
    overflow: "hidden", transform: `translateX(${(left ? -1 : 1) * (1 - u) * 1200}px)`, clipPath: left ? "polygon(0 0, 86% 0, 100% 100%, 0 100%)" : "polygon(14% 0, 100% 0, 100% 100%, 0 100%)" }}>
    {s?.image ? <Img src={src(s.image)} style={{ width: "100%", height: "100%", objectFit: "cover", opacity: 0.8 }} /> : <AbsoluteFill style={{ background: left ? "#0b1f33" : "#33100f" }} />}
    <div style={{ position: "absolute", top: 120, [left ? "left" : "right"]: 160, fontSize: 88, fontWeight: 900, color: C.text }}><Rich s={s?.title} /></div></div>;
  const startIsLeft = !DATA.rtl;
  return <AbsoluteFill style={{ background: "#000" }}>{side(startIsLeft ? b.a : b.b, true)}{side(startIsLeft ? b.b : b.a, false)}
    <div style={{ position: "absolute", left: 880, top: 460, width: 160, height: 160, borderRadius: 80, background: C.accent, color: "#0B0F17", display: "flex", alignItems: "center",
      justifyContent: "center", fontSize: 70, fontWeight: 900, opacity: f >= 22 ? 1 : 0, transform: `scale(${vs})` }}>VS</div></AbsoluteFill>;
}
function CardBeat({ b }: { b: Beat }) {
  const f = useCurrentFrame();
  return <AbsoluteFill><Plate image={b.image} frames={b.frames} dim={0.8} />
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", gap: 24, padding: "0 220px", textAlign: "center" }}>
      <Eyebrow s={b.eyebrow} f={f} />
      <div style={{ fontSize: 86, fontWeight: 900, color: C.text, ...rise(f, 6, 30) }}><Rich s={b.title} /></div>
      {b.text ? <div style={{ fontSize: 42, color: "rgba(248,250,252,.85)", ...rise(f, 16, 20) }}><Rich s={b.text} /></div> : null}
    </AbsoluteFill></AbsoluteFill>;
}
const RENDER: Record<string, (p: { b: Beat }) => React.ReactElement> = { photo: PhotoBeat, words: WordsBeat, number: NumberBeat, chapter: ChapterBeat, list: ListBeat,
  quiz: QuizBeat, quote: QuoteBeat, versus: VersusBeat, card: CardBeat };

/** The incoming beat's transition (it overlaps the outgoing beat by T frames; the outgoing one stays beneath). */
function Enter({ b, children }: { b: Beat; children: React.ReactNode }) {
  const f = useCurrentFrame();
  const T = DATA.transitionFrames[b.transition] ?? 0;
  if (!T || f >= T) return <AbsoluteFill>{children}</AbsoluteFill>;
  const u = interpolate(f, [0, T], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const dir = DATA.rtl ? -1 : 1;
  let style: React.CSSProperties = {};
  let over: React.ReactNode = null;
  switch (b.transition) {
    case "whip": style = { transform: `translateX(${dir * 2150 * (1 - u)}px)`, filter: `blur(${18 * Math.sin(Math.PI * u)}px)` }; break;
    case "push": style = { transform: `translateX(${dir * 1920 * (1 - u)}px)` }; break;
    case "zoom": style = { transform: `scale(${0.8 + 0.2 * u})`, filter: `blur(${(1 - u) * 14}px)`, opacity: u }; break;
    case "blur": case "match": case "carry": style = { opacity: u, filter: `blur(${(1 - u) * 24}px)` }; break;
    case "wipe": case "mask": style = { clipPath: dir > 0 ? `inset(0 0 0 ${100 - 100 * u}%)` : `inset(0 ${100 - 100 * u}% 0 0)` }; break;
    case "ink": style = { clipPath: `circle(${u * 120}% at 40% 50%)` }; break;
    case "dim": style = { opacity: interpolate(u, [0.5, 1], [0, 1], clamp) }; over = <AbsoluteFill style={{ background: "#000", opacity: 1 - Math.abs(u * 2 - 1) }} />; break;
    case "flash": case "leak": case "burn": style = { opacity: u > 0.3 ? 1 : 0 }; over = <AbsoluteFill style={{ background: b.transition === "flash" ? "#fff" : "radial-gradient(60% 80% at 25% 45%, rgba(255,180,90,.95), rgba(255,90,30,0) 70%)", opacity: u < 0.3 ? u / 0.3 : 1 - (u - 0.3) / 0.7 }} />; break;
    case "glitch": style = { opacity: u > 0.45 ? 1 : 0, transform: `translateX(${(f % 3 - 1) * 24 * (1 - u)}px)` }; break;
    case "punch": style = { transform: `scale(${1.16 - 0.16 * Easing.out(Easing.exp)(u)})` }; break;
    default: style = {};
  }
  return <AbsoluteFill><AbsoluteFill style={style}>{children}</AbsoluteFill>{over}</AbsoluteFill>;
}

export default function KhordegirDeck() {
  return (
    <AbsoluteFill style={{ background: C.bg, direction: DATA.rtl ? "rtl" : "ltr", fontFamily: FONT, color: C.text }}>
      <style>{css}</style>
      <Series>
        {DATA.beats.map((b, i) => {
          const T = i === 0 ? 0 : Math.min(DATA.transitionFrames[b.transition] ?? 0, Math.floor(DATA.beats[i - 1].frames / 2));
          const R = RENDER[b.kind] || CardBeat;
          return <Series.Sequence key={i} name={`beat ${i + 1} · ${b.template}`} durationInFrames={b.frames + T} offset={-T}>
            <Enter b={b}><R b={b} /></Enter>
          </Series.Sequence>;
        })}
      </Series>
    </AbsoluteFill>
  );
}

const TOTAL = DATA.beats.reduce((a, b) => a + b.frames, 0);
registerRoot(() => <Composition id="khordegir-deck" component={KhordegirDeck} width={DATA.width} height={DATA.height} fps={DATA.fps} durationInFrames={Math.max(1, TOTAL)} />);
"""
