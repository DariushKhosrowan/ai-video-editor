"""Channel branding on finished videos: a short animated crest intro, a lower-third and an end screen.

Studio → Preferences → Logo → **Channel branding**, or Export → **Branding** (per export), or
``khordegir finish <take> --brand intro,lower,end``. All three are off by default; raw takes are never touched — the
graphics are added to the finished MP4 as the very last Finish step ("Channel branding"), after the logo and music.

* **Crest intro** (``intro``, about 2.5 s, ``brandIntroSec`` 1.5–4): the channel crest grows in softly on a dark
  background, the channel name and handle fade in under it, and everything fades out into the video.
* **Lower-third** (``lower``): a name / title card that slides in at the bottom-left (bottom-right in Persian) at
  ``brandLowerAt`` seconds into the video for ``brandLowerSec`` seconds.
* **End screen** (``end``, ``brandEndSec`` 5–20 s, default 10 — YouTube end screens are 5–20 s): the crest, a thank-you
  line, a **Subscribe** area under the crest and an empty **Next video** frame where YouTube's end-screen element goes.

Names never live in this file: the channel name and handle come from ``channel.yaml`` (``name`` / ``handle``, read with
``channel.load``), so renaming the channel is a one-line change there. A video can override them in its video.yaml::

    branding:
      name: Mazda Podcast            # channel name (default: channel.yaml name)
      handle: '@MazdaPodcast'        # (default: channel.yaml handle)
      lower_third: {name: Dariush, title: Host · Mazda Podcast}   # default: channel host name + channel name
      next: The Frost Fair of 1683   # a title for the Next video frame (optional)

English or Persian follows the video's language (``language:`` in video.yaml, else detected from the narration, as
the export profiles do): Persian cards are right-to-left in Vazirmatn (bundled), English cards in Montserrat / Inter.
The crest is the bundled Mazda Podcast crest (``assets/logos/mazda-media-512.png``, as the logo watermark), or the
logo file chosen in Preferences → Logo.

The text cards are drawn by headless Chromium (proper Persian shaping and bidi); without a browser the intro and the end
screen still show the crest and the lower-third is skipped (the Finish log says so).
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .project import PKG_DIR

FONT_DIR = PKG_DIR / "fonts"
LOGO_DIR = PKG_DIR / "assets" / "logos"
CREST = LOGO_DIR / "mazda-media-512.png"
PARTS = ("intro", "lower", "end")
DEFAULTS: Dict[str, Any] = {"brandIntro": False, "brandLower": False, "brandEnd": False,
                            "brandIntroSec": 2.5, "brandEndSec": 10.0, "brandLowerAt": 3.0, "brandLowerSec": 6.0}
W, H, FPS = 1920, 1080, 30
BG = "#0d0b09"      # warm near-black behind the intro and the end screen
GOLD = "#d8b36a"    # the crest's gold

TEXT = {
    "en": {"thanks": "Thanks for watching", "subscribe": "Subscribe", "next": "Watch next", "host": "Host"},
    "fa": {"thanks": "ممنون که تماشا کردید", "subscribe": "مشترک شوید", "next": "ویدیوی بعدی", "host": "میزبان"},
}


def _num(v: Any, default: float, lo: float, hi: float) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if x != x else max(lo, min(hi, x))


def _video_yaml(pdir: Optional[Path]) -> Dict[str, Any]:
    if pdir is None:
        return {}
    try:
        import yaml  # type: ignore
        y = yaml.safe_load((Path(pdir) / "video.yaml").read_text(encoding="utf-8")) or {}
        return y if isinstance(y, dict) else {}
    except Exception:  # noqa: BLE001 — branding never stops a Finish
        return {}


def identity(pdir: Optional[Path] = None, root: Optional[Path] = None) -> Dict[str, Any]:
    """{name, handle, lower_name, lower_title, next, lang, rtl} for a project: video.yaml ``branding:`` ⊕ channel.yaml."""
    from . import channel as _ch
    try:
        ch = _ch.load(root or (_ch.find_root(pdir) if pdir is not None else None))
    except Exception:  # noqa: BLE001
        ch = dict(_ch.DEFAULTS)
    y = _video_yaml(pdir)
    b = y.get("branding") if isinstance(y.get("branding"), dict) else {}
    name = str(b.get("name") or ch.get("name") or _ch.DEFAULTS["name"]).strip()
    handle = str(b.get("handle") or ch.get("handle") or "").strip()
    host = ((ch.get("authenticity") or {}).get("host") or {}) if isinstance(ch.get("authenticity"), dict) else {}
    lang = "en"
    if pdir is not None:
        try:
            from .profiles import project_language
            lang = project_language(Path(pdir))[0] or "en"
        except Exception:  # noqa: BLE001
            lang = "en"
    lang = "fa" if lang in ("fa", "ar") else "en"
    lt = b.get("lower_third") if isinstance(b.get("lower_third"), dict) else {}
    lower_name = str(lt.get("name") or (host.get("name") if isinstance(host, dict) else "") or name).strip()
    lower_title = str(lt.get("title") or f"{TEXT[lang]['host']} · {name}").strip()
    return {"name": name, "handle": handle, "lower_name": lower_name, "lower_title": lower_title,
            "next": str(b.get("next") or "").strip(), "lang": lang, "rtl": lang == "fa"}


def make(parts: Any, pdir: Optional[Path] = None, *, intro_sec: Any = None, end_sec: Any = None, lower_at: Any = None,
         lower_sec: Any = None, crest: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    """A normalised branding spec, or None when no part is on. ``parts``: "intro,lower,end" / a list / "off"."""
    if isinstance(parts, str):
        parts = [p.strip().lower() for p in parts.replace("+", ",").split(",")]
    on = [p for p in PARTS if p in (parts or [])]
    if not on:
        return None
    c = Path(crest).expanduser() if crest and str(crest) != "default" else CREST
    if not c.is_file():
        c = CREST
    spec = {"parts": on, "crest": str(c.resolve()),
            "intro_sec": round(_num(intro_sec, DEFAULTS["brandIntroSec"], 1.5, 4.0), 2),
            "end_sec": round(_num(end_sec, DEFAULTS["brandEndSec"], 5.0, 20.0), 2),
            "lower_at": round(_num(lower_at, DEFAULTS["brandLowerAt"], 0.0, 600.0), 2),
            "lower_sec": round(_num(lower_sec, DEFAULTS["brandLowerSec"], 2.0, 20.0), 2)}
    spec.update(identity(pdir))
    return spec


def from_prefs(prefs: Dict[str, Any], pdir: Optional[Path]) -> Optional[Dict[str, Any]]:
    """Spec from the Studio prefs (``brandIntro`` / ``brandLower`` / ``brandEnd`` …), None when all are off."""
    p = dict(DEFAULTS, **(prefs or {}))
    parts = [k for k, key in (("intro", "brandIntro"), ("lower", "brandLower"), ("end", "brandEnd")) if p.get(key)]
    crest = None
    try:
        from . import watermark as _wm
        crest = _wm.custom_logo(p, pdir) if pdir is not None else None
    except Exception:  # noqa: BLE001
        crest = None
    return make(parts, pdir, intro_sec=p.get("brandIntroSec"), end_sec=p.get("brandEndSec"), lower_at=p.get("brandLowerAt"),
                lower_sec=p.get("brandLowerSec"), crest=crest)


def cli_args(spec: Optional[Dict[str, Any]]) -> List[str]:
    """``khordegir finish`` options that reproduce ``spec`` (empty = no branding)."""
    if not spec:
        return []
    args = ["--brand", ",".join(spec["parts"]), "--brand-intro-sec", f"{spec['intro_sec']:g}", "--brand-end-sec", f"{spec['end_sec']:g}",
            "--brand-lower-at", f"{spec['lower_at']:g}", "--brand-lower-sec", f"{spec['lower_sec']:g}"]
    if Path(spec["crest"]).resolve() != CREST.resolve():
        args += ["--brand-crest", spec["crest"]]
    return args


def options(spec: Optional[Dict[str, Any]]) -> Any:
    """The spec as a Finish-step cache key (the crest by content, so a new crest file re-renders)."""
    if not spec:
        return None
    from .steps import file_sig
    f = Path(spec["crest"])
    return dict({k: v for k, v in spec.items() if k != "crest"}, crest=file_sig(f)["hash"] if f.is_file() else str(f))


# ---------------------------------------------------------------- the cards (HTML → transparent PNG)
def _font_face() -> str:
    faces = [("Vazirmatn", "Vazirmatn-Regular.woff2", 400), ("Vazirmatn", "Vazirmatn-Bold.woff2", 700),
             ("Montserrat", "Montserrat-600.woff2", 600), ("Montserrat", "Montserrat-800.woff2", 800),
             ("Inter", "Inter-400.woff2", 400), ("Inter", "Inter-600.woff2", 600)]
    return "".join(f"@font-face{{font-family:'{n}';src:url('{(FONT_DIR / f).resolve().as_uri()}') format('woff2');font-weight:{w};}}"
                   for n, f, w in faces if (FONT_DIR / f).is_file())


def card_html(kind: str, spec: Dict[str, Any]) -> str:
    """The HTML of one card, 1920×1080, transparent outside the drawn parts. ``kind``: title | lower | end."""
    rtl = bool(spec.get("rtl"))
    t = TEXT["fa" if rtl else "en"]
    e = lambda s: html.escape(str(s or ""))  # noqa: E731
    head_font = "'Vazirmatn',sans-serif" if rtl else "'Montserrat','Inter',sans-serif"
    body_font = "'Vazirmatn',sans-serif" if rtl else "'Inter','Montserrat',sans-serif"
    crest = Path(spec["crest"]).resolve().as_uri()
    css = (f"{_font_face()}html,body{{margin:0;width:{W}px;height:{H}px;background:transparent;overflow:hidden}}"
           f"body{{font-family:{body_font};color:#f4ead7;direction:{'rtl' if rtl else 'ltr'}}}"
           f".h{{font-family:{head_font};font-weight:{700 if rtl else 800}}}")
    if kind == "title":  # under the crest in the intro: channel name + handle (the crest itself is animated by ffmpeg)
        body = (f"<div style='position:absolute;left:0;right:0;top:700px;text-align:center'>"
                f"<div class='h' style='font-size:76px;letter-spacing:{0 if rtl else 3}px'>{e(spec['name'])}</div>"
                f"<div style='font-size:38px;color:{GOLD};margin-top:14px;direction:ltr'>{e(spec.get('handle'))}</div></div>")
    elif kind == "lower":
        side = "right" if rtl else "left"
        body = (f"<div style='position:absolute;{side}:96px;bottom:110px;display:flex;align-items:center;gap:26px;"
                f"background:rgba(13,11,9,.78);border-{side}:8px solid {GOLD};border-radius:14px;padding:22px 40px 22px 28px;"
                f"box-shadow:0 10px 40px rgba(0,0,0,.35)'>"
                f"<img src='{crest}' style='width:92px;height:92px;object-fit:contain'>"
                f"<div><div class='h' style='font-size:54px;line-height:1.15'>{e(spec['lower_name'])}</div>"
                f"<div style='font-size:32px;color:{GOLD};margin-top:6px'>{e(spec['lower_title'])}"
                + (f"<span style='color:#cfc3ad'> · </span><span dir='ltr' style='unicode-bidi:isolate;color:#cfc3ad'>{e(spec['handle'])}</span>" if spec.get("handle") else "")
                + "</div></div></div>")
    elif kind == "end":  # opaque: the whole end screen (the crest fades in on top in ffmpeg)
        nxt = e(spec.get("next"))
        crest_side = "right" if rtl else "left"
        body = (f"<div style='position:absolute;inset:0;background:radial-gradient(ellipse at 50% 40%,#2a2117 0%,{BG} 70%)'></div>"
                f"<div class='h' style='position:absolute;left:0;right:0;top:110px;text-align:center;font-size:72px'>{e(t['thanks'])}</div>"
                f"<div style='position:absolute;{crest_side}:200px;top:300px;width:520px;text-align:center'>"
                f"<div style='width:420px;height:420px;margin:0 auto;border-radius:50%;border:3px dashed rgba(216,179,106,.35)'></div>"
                f"<div data-k='subscribe' class='h' style='margin:34px auto 0;display:inline-block;background:#c4302b;color:#fff;"
                f"border-radius:12px;padding:16px 54px;font-size:46px'>{e(t['subscribe'])}</div>"
                f"<div class='h' style='font-size:44px;margin-top:22px'>{e(spec['name'])}</div>"
                f"<div style='font-size:32px;color:{GOLD};direction:ltr'>{e(spec.get('handle'))}</div></div>"
                f"<div style='position:absolute;{'left' if rtl else 'right'}:170px;top:330px;width:880px'>"
                f"<div data-k='next' style='width:880px;height:495px;border-radius:18px;border:4px solid rgba(244,234,215,.55);"
                f"background:rgba(255,255,255,.04);display:flex;align-items:center;justify-content:center;font-size:40px;color:#cfc3ad'>▶</div>"
                f"<div class='h' style='font-size:44px;margin-top:22px'>{e(t['next'])}</div>"
                + (f"<div style='font-size:34px;color:#cfc3ad;margin-top:6px'>{nxt}</div>" if nxt else "") + "</div>")
    else:
        raise ValueError(f"unknown card {kind!r}")
    return f"<!doctype html><html lang='{'fa' if rtl else 'en'}' dir='{'rtl' if rtl else 'ltr'}'><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>"


# where the crest sits on the end screen (ffmpeg overlay): centre of the dashed circle
def end_crest_box(spec: Dict[str, Any]) -> Dict[str, int]:
    size = 360
    cx = (W - 200 - 260) if spec.get("rtl") else (200 + 260)
    cy = 300 + 210
    return {"x": cx - size // 2, "y": cy - size // 2, "size": size}


def render_cards(spec: Dict[str, Any], out_dir: Path, log: Optional[Callable[[str], None]] = None) -> Dict[str, Path]:
    """Draw the text cards the spec needs as PNGs in ``out_dir`` ({} when no browser is available)."""
    say = log or (lambda m: None)
    kinds = (["title"] if "intro" in spec["parts"] else []) + [k for k in ("lower", "end") if k in spec["parts"]]
    if not kinds:
        return {}
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
        from .browser import launch_chromium
    except Exception:  # noqa: BLE001
        say("branding: no headless browser here — the crest is used without text cards (python3 -m khordegir setup)")
        return {}
    out: Dict[str, Path] = {}
    try:
        with sync_playwright() as pw:
            b = launch_chromium(pw, log=say)
            try:
                pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
                for k in kinds:
                    f = out_dir / f"brand-{k}.png"
                    hf = out_dir / f"brand-{k}.html"
                    hf.write_text(card_html(k, spec), encoding="utf-8")
                    pg.goto(hf.as_uri())
                    pg.evaluate("document.fonts.ready")
                    pg.screenshot(path=str(f), omit_background=(k != "end"), clip={"x": 0, "y": 0, "width": W, "height": H})
                    out[k] = f
            finally:
                b.close()
    except Exception as e:  # noqa: BLE001 — the crest alone still brands the video
        say(f"branding: text cards could not be drawn ({str(e).splitlines()[0]}) — crest only")
        return {}
    return out


# ---------------------------------------------------------------- ffmpeg
def _ffmpeg() -> str:
    f = shutil.which("ffmpeg")
    if not f:
        raise RuntimeError("ffmpeg not found")
    return f


def _has_audio(p: Path) -> bool:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def duration(p: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0.0
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def video_geometry(p: Path) -> Dict[str, Any]:
    """{w, h, fps} of the first video stream (even sizes; 1920×1080 / 30 when unknown) — the branded file keeps the
    finished video's own size and frame rate, so a 4K or 720p export is not rescaled."""
    out = {"w": W, "h": H, "fps": FPS}
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return out
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate",
                        "-of", "json", str(p)], capture_output=True, text=True)
    try:
        st = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
        w, h = int(st.get("width") or 0), int(st.get("height") or 0)
        if w >= 16 and h >= 16:
            out["w"], out["h"] = w - w % 2, h - h % 2
        for k in ("avg_frame_rate", "r_frame_rate"):
            a, _, b = str(st.get(k) or "").partition("/")
            f = float(a) / float(b or 1) if a else 0.0
            if 5 <= f <= 120:
                out["fps"] = round(f, 3)
                break
    except (ValueError, ZeroDivisionError, TypeError, IndexError):
        pass
    return out


def _fit(w: int, h: int, valign: str = "center") -> str:
    """Scale a 1920×1080 card into w×h keeping its shape (transparent bars); ``valign`` bottom keeps a lower-third low."""
    y = "(oh-ih)" if valign == "bottom" else "(oh-ih)/2"
    return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:{y}:color=0x00000000"


def build_graph(spec: Dict[str, Any], cards: Dict[str, Path], body_dur: float, body_audio: bool = True,
                geometry: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """{inputs: [ffmpeg input args after the body (input 0)], graph, vout, aout, total} — the intro, the lower-third on
    the body and the end screen, joined into one stream at the body's own size and frame rate (``geometry``: {w, h,
    fps}; 1920×1080 / 30 by default). The cards are drawn at 1920×1080 and scaled to fit."""
    geo = dict({"w": W, "h": H, "fps": FPS}, **(geometry or {}))
    vw, vh, fps = int(geo["w"]), int(geo["h"]), geo["fps"]
    k = min(vw / W, vh / H)  # card scale
    inputs: List[List[str]] = []
    idx = [1]

    def add(args: List[str]) -> int:
        inputs.append(args)
        i = idx[0]
        idx[0] += 1
        return i

    norm = f"scale={vw}:{vh}:force_original_aspect_ratio=decrease,pad={vw}:{vh}:(ow-iw)/2:(oh-ih)/2,fps={fps},setsar=1,format=yuv420p"
    g: List[str] = [f"[0:v:0]{norm},setpts=PTS-STARTPTS[body0]"]
    body = "[body0]"
    if "lower" in spec["parts"] and "lower" in cards and body_dur > 1:
        at = min(spec["lower_at"], max(0.0, body_dur - 2.5))
        d = min(spec["lower_sec"], max(1.5, body_dur - at - 0.2))
        li = add(["-loop", "1", "-framerate", f"{fps:g}", "-t", f"{at + d + 0.5:.3f}", "-i", str(cards["lower"])])
        fd = 0.45
        slide = round(60 * k) * (1 if not spec.get("rtl") else -1)
        g.append(f"[{li}:v]format=rgba,{_fit(vw, vh, 'bottom')},fade=in:st={at:.3f}:d={fd}:alpha=1,fade=out:st={at + d - fd:.3f}:d={fd}:alpha=1[lt]")
        x = f"'if(lt(t,{at:.3f}),{-slide},if(lt(t,{at + fd:.3f}),{-slide}*(1-(t-{at:.3f})/{fd}),0))'"
        g.append(f"{body}[lt]overlay=x={x}:y=0:eof_action=pass:enable='between(t,{at:.3f},{at + d:.3f})',format=yuv420p[bodyl]")
        body = "[bodyl]"
    if body_audio:
        g.append("[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[abody]")
    else:
        g.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{body_dur:.3f}[abody]")
    segs_v, segs_a = [], []
    total = body_dur
    if "intro" in spec["parts"]:
        T = spec["intro_sec"]
        cs = max(16, int(round(420 * k / 2)) * 2)  # the crest: 420 px on 1080p
        ci = add(["-loop", "1", "-framerate", f"{fps:g}", "-t", f"{T:.3f}", "-i", spec["crest"]])
        g.append(f"color=c={BG}:s={vw}x{vh}:r={fps:g}:d={T:.3f},format=yuv420p[ibg]")
        # the crest grows from 78 % to 100 % in the first 0.9 s (eased) and fades in (scaled per frame, then padded
        # back to a fixed square canvas so the size never changes mid-stream)
        g.append(f"[{ci}:v]format=rgba,fade=in:st=0:d=0.6:alpha=1,scale={cs}:{cs},"
                 f"scale=w='trunc({cs}*(0.78+0.22*min(1,t/0.9)*(2-min(1,t/0.9)))/2)*2':h=-2:eval=frame,"
                 f"pad={cs}:{cs}:'(ow-iw)/2':'(oh-ih)/2':color=0x00000000:eval=frame,format=rgba[icr]")
        g.append(f"[ibg][icr]overlay=x='(W-w)/2':y='(H-h)/2-{round(110 * k)}':shortest=1[ic]")
        cur = "[ic]"
        if "title" in cards:
            ti = add(["-loop", "1", "-framerate", f"{fps:g}", "-t", f"{T:.3f}", "-i", str(cards["title"])])
            g.append(f"[{ti}:v]format=rgba,{_fit(vw, vh)},fade=in:st=0.7:d=0.6:alpha=1[ititle]")
            g.append(f"{cur}[ititle]overlay=0:0:shortest=1[it]")
            cur = "[it]"
        g.append(f"{cur}fade=out:st={T - 0.45:.3f}:d=0.45,format=yuv420p,setsar=1[intro]")
        g.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{T:.3f}[aintro]")
        segs_v.append("[intro]")
        segs_a.append("[aintro]")
        total += T
    segs_v.append(body)
    segs_a.append("[abody]")
    if "end" in spec["parts"]:
        T = spec["end_sec"]
        box = end_crest_box(spec)
        ox, oy = (vw - W * k) / 2, (vh - H * k) / 2  # where the fitted card sits
        bs = max(16, int(round(box["size"] * k / 2)) * 2)
        bx, by = round(ox + box["x"] * k), round(oy + box["y"] * k)
        if "end" in cards:
            ei = add(["-loop", "1", "-framerate", f"{fps:g}", "-t", f"{T:.3f}", "-i", str(cards["end"])])
            g.append(f"color=c={BG}:s={vw}x{vh}:r={fps:g}:d={T:.3f}[ebk]")
            g.append(f"[{ei}:v]format=rgba,{_fit(vw, vh)}[ecard]")
            g.append("[ebk][ecard]overlay=0:0:shortest=1,format=yuv420p,setsar=1[ebg]")
        else:
            g.append(f"color=c={BG}:s={vw}x{vh}:r={fps:g}:d={T:.3f},format=yuv420p[ebg]")
        ci = add(["-loop", "1", "-framerate", f"{fps:g}", "-t", f"{T:.3f}", "-i", spec["crest"]])
        g.append(f"[{ci}:v]format=rgba,scale={bs}:-2,fade=in:st=0.3:d=0.8:alpha=1[ecr]")
        g.append(f"[ebg][ecr]overlay={bx}:{by}:shortest=1,fade=in:st=0:d=0.5,format=yuv420p,setsar=1[endv]")
        g.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{T:.3f}[aend]")
        segs_v.append("[endv]")
        segs_a.append("[aend]")
        total += T
    n = len(segs_v)
    g.append("".join(v + a for v, a in zip(segs_v, segs_a)) + f"concat=n={n}:v=1:a=1[vout][aout]")
    return {"inputs": inputs, "graph": ";".join(g), "vout": "[vout]", "aout": "[aout]", "total": round(total, 3),
            "size": [vw, vh], "fps": fps}


def apply(src: str | Path, dst: str | Path, spec: Dict[str, Any], crf: int = 18, upload: Any = False,
          log: Optional[Callable[[str], None]] = None, work: Optional[Path] = None,
          progress: Optional[Callable[..., None]] = None) -> Dict[str, Any]:
    """``src`` (a finished MP4) → ``dst`` with the crest intro / lower-third / end screen of ``spec``. The encode runs
    on the GPU the Performance mode picks (perf.run), on the CPU again when that fails."""
    src, dst = Path(src), Path(dst)
    say = log or (lambda m: None)
    tmpd = Path(tempfile.mkdtemp(prefix="khordegir-brand-", dir=str(work) if work else None))
    try:
        cards = render_cards(spec, tmpd, say)
        if "lower" in spec["parts"] and "lower" not in cards:
            say("branding: lower-third skipped (no text card)")
        body_dur = duration(src)
        geo = video_geometry(src)
        gr = build_graph(spec, cards, body_dur, _has_audio(src), geo)
        from . import perf
        args = [_ffmpeg(), "-y", "-v", "error", "-i", str(src)]
        for a in gr["inputs"]:
            args += a
        args += ["-filter_complex", gr["graph"], "-map", gr["vout"], "-map", gr["aout"],
                 *perf.cpu_args(crf, "medium", upload, geo["h"], geo["fps"]),
                 "-pix_fmt", "yuv420p", "-r", f"{geo['fps']:g}", *perf.audio_args(upload), "-movflags", "+faststart", str(dst)]
        if progress is None:
            perf.run(args, lambda c: subprocess.run(c, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True), log=say)
        else:
            from .steps import run_ffmpeg
            perf.run(args, lambda c: run_ffmpeg(c, duration=gr["total"], progress=progress), log=say)
        say(f"branding: {' + '.join(spec['parts'])} · {spec['name']}" + (f" {spec['handle']}" if spec.get("handle") else "")
            + (" (Persian, RTL)" if spec.get("rtl") else ""))
        return {"out": str(dst), "parts": spec["parts"], "cards": sorted(cards), "duration": gr["total"],
                "name": spec["name"], "handle": spec.get("handle", ""), "lang": spec.get("lang", "en")}
    except subprocess.CalledProcessError as e:
        err = e.stderr if isinstance(e.stderr, str) else (e.stderr or b"").decode("utf-8", "replace")
        raise RuntimeError("branding: ffmpeg failed: " + err[-800:]) from e
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def preview_png(spec: Dict[str, Any], kind: str) -> bytes:
    """One card as PNG bytes for the Studio preview (``kind``: title | lower | end)."""
    s = dict(spec, parts=["intro", "lower", "end"])
    with tempfile.TemporaryDirectory(prefix="khordegir-brand-prev-") as d:
        cards = render_cards(s, Path(d))
        if kind not in cards:
            raise RuntimeError("no headless browser to draw the card")
        return cards[kind].read_bytes()


def describe(spec: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """A short, JSON-safe summary for the Studio (what will be added, with which name)."""
    if not spec:
        return {"on": False}
    return {"on": True, "parts": spec["parts"], "name": spec["name"], "handle": spec.get("handle", ""), "lang": spec.get("lang"),
            "rtl": bool(spec.get("rtl")), "lowerName": spec.get("lower_name"), "lowerTitle": spec.get("lower_title"),
            "introSec": spec["intro_sec"], "endSec": spec["end_sec"], "lowerAt": spec["lower_at"], "lowerSec": spec["lower_sec"]}


if __name__ == "__main__":  # pragma: no cover — quick look: python3 -m khordegir.branding videos/<name>
    import sys
    s = make("intro,lower,end", Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(json.dumps(describe(s), ensure_ascii=False, indent=1))
