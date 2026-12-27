# -*- coding: utf-8 -*-
"""One Past, Two Memories — the shared episode kit (series bible: ../one-past-two-memories.md).

Every episode folder `videos/<slug>/process/` keeps only what is its own (beats.py = narration, visuals.py = the camera,
images.py = which Commons pictures, gen_en.py = titles / summary / sources / tags, make_thumbs.py = thumbnail drafts) and
calls this kit for everything the series shares:

* `series()`               — the playlist's title, subtitle, tagline and description, read from
                             playlists/one-past-two-memories.yaml: THE ONE PLACE FOR THE SERIES NAME. Rename it there and
                             re-run `python3 process/gen_en.py` in each episode folder; descriptions, pinned comments, end
                             screens and PLAN.md follow.
* `build_images()`         — download Wikimedia Commons originals (cached), grade them to the channel look, write img/,
                             img/hd/ and img/licences.json; `write_licenses()` turns that into img/LICENSES.md.
* `generate()`             — video.yaml (documentary series type, calm cinema picture engine), script.md (studio format), prompter/,
                             PLAN.md, RECORDING-CHECKLIST.md from the episode's beats + metadata.
* `make_thumbnails()`      — three 1280x720 JPG covers (the repo ignores PNG) + thumbnail.jpg + a preview strip.

Narration pace: ~145 wpm (documentary), 0.4 s soft fade per beat. Picture: calm cinema engine (edit_style: calm),
2–3 dissolving shots per beat, each 7–15 s.
"""
from __future__ import annotations

import html as _html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

KIT = Path(__file__).resolve().parent
STUDIO = KIT.parent.parent
sys.path.insert(0, str(STUDIO))

SLUG = "one-past-two-memories"
WPM = 145.0
FADE = 0.4
PAUSE_RE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)
SHOT_MIN, SHOT_MAX = 7.0, 15.0
UA = {"User-Agent": "KhordegirStudio/1.0 (https://github.com/DariushKhosrowan/ai-video-editor; Mazda Podcast)"}
CACHE = Path.home() / ".cache" / "khordegir-commons"
REF = STUDIO / "videos" / "medieval-christmas-en" / "img" / "wm-bodley-feast.jpg"   # the channel's warm grade
GRADE = 0.45      # documentary: a lighter pull towards the warm reference than the calm episodes


# ======================================================================= the series (one place for the name)
def series() -> Dict[str, Any]:
    from khordegir import playlists as pls
    pl = pls.load(SLUG, STUDIO)
    return {"slug": SLUG, "title": pl["title"], "subtitle": pl.get("subtitle", ""), "tagline": pl.get("tagline", ""),
            "description": pl["description"], "episodes": pl["episodes"]}


def episode_entry(slug: str) -> Dict[str, Any]:
    s = series()
    for i, e in enumerate(s["episodes"], start=1):
        if e["slug"] == slug:
            nxt = s["episodes"][i] if i < len(s["episodes"]) else None
            return {**e, "position": i, "next": nxt}
    raise SystemExit(f"{slug} is not in playlists/{SLUG}.yaml")


# ======================================================================= pictures
def _api(params):
    q = urllib.parse.urlencode({**params, "format": "json"})
    for i in range(8):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA), timeout=60))
            if "error" not in d:
                return d
        except Exception:
            pass
        time.sleep(4 + 4 * i)
    raise SystemExit("Commons API unreachable")


def commons_info(title: str) -> Dict[str, Any]:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (urllib.parse.quote(title, safe="")[:150] + ".info.json")
    if key.is_file():
        return json.loads(key.read_text())
    p = list(_api({"action": "query", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 3600,
                   "titles": "File:" + title})["query"]["pages"].values())[0]
    if "imageinfo" not in p:
        raise SystemExit(f"missing on Commons: {title}")
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    clean = lambda k: re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", md.get(k, {}).get("value", "")))).strip()
    d = {"title": title, "url": ii["url"], "thumb": ii.get("thumburl") or ii["url"], "w": ii["width"], "h": ii["height"],
         "page": ii.get("descriptionurl"), "artist": clean("Artist")[:160], "licence": clean("LicenseShortName"),
         "date": clean("DateTimeOriginal")[:80], "credit": clean("Credit")[:160], "desc": clean("ImageDescription")[:300]}
    key.write_text(json.dumps(d))
    time.sleep(1)
    return d


def _fetch(d):
    from PIL import Image
    key = CACHE / (urllib.parse.quote(d["title"], safe="")[:150] + ".src.jpg")
    if not key.is_file():
        url = d["thumb"] if d["w"] > 3600 else d["url"]
        for i in range(8):
            try:
                key.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read())
                break
            except Exception:
                time.sleep(5 + 5 * i)
        time.sleep(1)
    im = Image.open(key)
    if im.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", im.size, (10, 14, 21))
        im = im.convert("RGBA")
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def _lab(rgb):
    import numpy as np
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _rgb(lab):
    import numpy as np
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = xyz @ M.T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255.0, 0, 255)


def _stats(im):
    import numpy as np
    s = im.copy()
    s.thumbnail((640, 640))
    a = _lab(np.asarray(s, dtype=np.float64)).reshape(-1, 3)
    return a.mean(0), a.std(0) + 1e-6


_REF = None


def grade(im, amount=GRADE):
    import numpy as np
    from PIL import Image
    global _REF
    if _REF is None:
        _REF = _stats(Image.open(REF).convert("RGB"))
    sm, ss = _stats(im)
    rm, rs = _REF
    tm, ts = sm + (rm - sm) * amount, ss + (rs - ss) * amount
    arr = np.asarray(im, dtype=np.float64)
    out = np.empty_like(arr, dtype=np.uint8)
    for y in range(0, im.height, 256):
        out[y:y + 256] = _rgb((_lab(arr[y:y + 256]) - sm) / ss * ts + tm).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def _cover(im, W, H, focus):
    from PIL import Image
    s = max(W / im.width, H / im.height)
    r = im.resize((max(W, round(im.width * s)), max(H, round(im.height * s))), Image.LANCZOS)
    x = min(max(0, round(r.width * focus[0] / 100 - W / 2)), r.width - W)
    y = min(max(0, round(r.height * focus[1] / 100 - H / 2)), r.height - H)
    return r.crop((x, y, x + W, y + H))


def _backed(im, W, H, page):
    from PIL import Image, ImageFilter
    back = _cover(im, W, H, (50, 50)).filter(ImageFilter.GaussianBlur(48))
    back = Image.eval(back, lambda v: int(v * 0.42))
    back.paste(page, ((W - page.width) // 2, (H - page.height) // 2))
    return back


def _pillar(im, W, H):
    from PIL import Image
    s = H / im.height
    page = im.resize((round(im.width * s), H), Image.LANCZOS)
    return _cover(im, W, H, (50, 50)) if page.width > W else _backed(im, W, H, page)


def _frame(im, W, H, maxup=1.25):
    from PIL import Image
    s = min(W / im.width, H / im.height, maxup)
    return _backed(im, W, H, im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS))


def build_images(vdir: Path, jobs: Dict[str, tuple], names: List[str] | None = None) -> None:
    """jobs: name -> (Commons title, kind cover|pillar|frame, focus (x%, y%), hd?). Writes img/, img/hd/, img/licences.json."""
    from PIL import Image
    img, hd = vdir / "img", vdir / "img" / "hd"
    img.mkdir(parents=True, exist_ok=True)
    lic_f = img / "licences.json"
    lic = json.loads(lic_f.read_text()) if lic_f.is_file() else {}
    for n in names or list(jobs):
        title, kind, focus, want_hd = jobs[n]
        d = commons_info(title)
        src = _fetch(d)
        g = grade(src)
        out = _pillar(g, 1920, 1080) if kind == "pillar" else _frame(g, 1920, 1080) if kind == "frame" else _cover(g, 1920, 1080, focus)
        out.save(img / f"{n}.jpg", quality=86, optimize=True, progressive=True)
        made_hd = False
        if want_hd and max(src.size) >= 2400:
            hd.mkdir(parents=True, exist_ok=True)
            s = min(1.0, 3200 / max(src.size))
            g.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS).save(hd / f"{n}.jpg", quality=80, optimize=True, progressive=True)
            made_hd = True
        lic[n] = {**d, "name": n, "kind": kind, "hd": made_hd, "src_size": list(src.size)}
        print(f"{n:24s} {lic[n]['src_size']} hd={made_hd} · {d['licence']} · {d['artist'][:40]}", flush=True)
        lic_f.write_text(json.dumps(lic, indent=1, ensure_ascii=False))


def write_licenses(vdir: Path, title: str, origins: Dict[str, str], notes: str = "") -> str:
    """img/LICENSES.md from img/licences.json + a one-line origin per file. Returns the description's image-credit line."""
    lic = json.loads((vdir / "img" / "licences.json").read_text())
    L = [f"# Image licences — {title} (Mazda Podcast · {series()['title']})", "",
         "All pictures are real objects, manuscripts, sculpture, paintings, historic photographs or site photos from Wikimedia "
         "Commons (no AI images). Each file is graded by Mazda Podcast (warm grade; 16:9 crop, or shown whole on a blurred backdrop: "
         "'pillar' for tall pictures, 'frame' for small ones); CC BY / CC BY-SA derivatives keep their licence. `img/hd/` holds "
         "larger versions of the same files for traverses and push-ins. Each entry: file — Commons title · author · licence · source, "
         "then **Date** and **Origin** (checked " + time.strftime("%Y-%m-%d") + ").", ""]
    if notes:
        L += [notes, ""]
    credits: Dict[str, List[str]] = {}
    for n, d in sorted(lic.items()):
        hd = " (also `hd/" + n + ".jpg`)" if d.get("hd") else ""
        artist = d["artist"] or "unknown"
        L.append(f"- `{n}.jpg`{hd} — {d['title']} · {artist} · {d['licence']} · {d['page']}")
        L.append(f"  - **Date:** {d['date'] or 'see source'} · **Origin:** {origins.get(n, d['desc'][:200] or 'see source')}")
        if not re.search(r"public domain|cc0|pdm", d["licence"], re.I):
            credits.setdefault(d["licence"], []).append(artist)
    pd = sum(1 for d in lic.values() if re.search(r"public domain|cc0|pdm", d["licence"], re.I))
    parts = [f"{', '.join(sorted(set(a)))} ({k})" for k, a in sorted(credits.items())]
    credit = ("Images via Wikimedia Commons: " + (f"{pd} public-domain / CC0 pictures; " if pd else "")
              + ("photos and scans by " + "; ".join(parts) if parts else "") + ". Full list: img/LICENSES.md in the project.").replace("; .", ".")
    L += ["", "## Credit line for the description", "", "```", credit, "```"]
    (vdir / "img" / "LICENSES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return credit


# ======================================================================= timing
def words_of(say: str) -> int:
    return len(PAUSE_RE.sub(" ", say).split())


def secs(say: str) -> float:
    return words_of(say) / WPM * 60.0 + sum(float(x) for x in PAUSE_RE.findall(say)) + FADE


def mmss(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


# ======================================================================= music (documentary bed)
def music_block() -> Dict[str, Any]:
    from khordegir.music import PRESETS
    lib = {t["id"]: t for t in json.loads((STUDIO / "khordegir" / "assets" / "music" / "library.json").read_text())["tracks"]}
    pre = PRESETS["documentary"]
    tracks = [lib[t] for t in pre["tracks"]]
    credit = "Music: " + "; ".join(f"\"{t['title']}\" by {t['artist']}" for t in tracks) + \
             " — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/"
    return {"profile": "documentary", "tracks": list(pre["tracks"]), "level": pre["level"], "duck": pre["duck"],
            "fade_in": pre["fade_in"], "fade_out": pre["fade_out"], "xfade": pre["xfade"],
            "license": "CC BY 4.0 (Kevin MacLeod, incompetech.com)", "sources": [t["page"] for t in tracks], "credit": credit}


# ======================================================================= the generator
def _slides(BT, VS):
    slides, last = [], None
    warn = []
    for i, (act, tpl, say, f) in enumerate(BT.B, start=1):
        s = {"template": tpl, "act": act, "chapter_title": BT.CHAPTERS[act - 1]["title"], "say": say}
        f = dict(f)
        s.update({k: v for k, v in f.items() if k not in ("motion", "text")})
        s["duration"] = round(secs(say), 1)
        v = VS.V[i]
        shots = [dict(x) for x in v["shots"]]
        s["photo"] = next((x["photo"] for x in shots if "photo" in x), f.get("photo"))
        s["shots"] = shots
        s["ambient"] = v["ambient"]
        if v.get("card"):
            s["chapter_card"] = {"number": v["card"][0], "title": v["card"][1]}
            s["transition"] = "dip-warm"
        else:
            s["transition"] = v.get("transition", "auto")
        if tpl == "viral_podcast":
            s.setdefault("visual_look", "warm-essay")
        s["fx"] = {"leak": False, "dust": False}
        seg = s["duration"] / len(shots)
        if not (SHOT_MIN <= seg <= SHOT_MAX):
            warn.append(f"beat {i:02d}: picture changes every {seg:.1f} s (aim {SHOT_MIN:.0f}–{SHOT_MAX:.0f} s)")
        moves = [x["move"] for x in shots]
        if last in moves[:1] or any(a == b for a, b in zip(moves, moves[1:])):
            warn.append(f"beat {i:02d}: repeated camera move {moves} (previous beat ended on {last})")
        last = moves[-1]
        slides.append(s)
    return slides, warn


def _timeline(slides):
    t, out = 0.0, []
    for s in slides:
        out.append(t)
        t += secs(s["say"])
    return out, t


def generate(vdir: Path, BT, VS, EP: Dict[str, Any]) -> Dict[str, Any]:
    """Build video.yaml, script.md, prompter/, PLAN.md and RECORDING-CHECKLIST.md. EP: the episode's own metadata (see an
    episode's process/gen_en.py). The series name, subtitle, tagline and the next episode come from the playlist YAML."""
    import yaml
    S = series()
    me = episode_entry(vdir.name)
    title = me["title"]
    slides, warn = _slides(BT, VS)
    starts, total = _timeline(slides)
    words = sum(words_of(s["say"]) for s in slides)
    chapters, seen = [], set()
    for s, st in zip(slides, starts):
        if s["act"] not in seen:
            seen.add(s["act"])
            chapters.append(f"{mmss(st)} {BT.CHAPTERS[s['act'] - 1]['short']}")
    mus = music_block()
    nxt = me.get("next")
    series_line = f"{S['title']} — {S['subtitle']}. {S['tagline']}"
    next_line = (f"Next in {S['title']}: {nxt['title']}" if nxt else f"More from {S['title']} soon.")
    srcs = "\n".join(f"- {s}" for s in EP["sources"])
    desc = (EP["summary"].strip() + "\n\nChapters\n" + "\n".join(chapters) + "\n\nSources\n" + srcs + "\n\n" + mus["credit"]
            + "\n\n" + EP["image_credit"] + "\n\n" + series_line + " " + EP.get("series_hook", "") + "\n" + next_line
            + "\n\nSubscribe to Mazda Podcast for the next episode of the series.\n\n" + " ".join(EP["hashtags"]))
    desc = re.sub(r" +\n", "\n", desc)
    pinned = EP["pinned_question"].strip() + f"\n\nThis is episode {me['position']} of {S['title']}, {S['subtitle'].lower()}: " + \
        "how different societies remember the same past. " + (f"Next: {nxt['title']}" if nxt else "")
    yt = {
        "title": title, "alternate_titles": EP["alt_titles"], "ab_test": {"A": title, "B": EP["alt_titles"][0]},
        "thumbnail": {"file": "thumbnail.jpg", "text": EP["thumb_text"], "concept": EP["thumb_concept"],
                      "options": EP["thumb_options"], "recommended": EP["thumb_recommended"]},
        "hook_15s": EP["hook"], "description": desc, "tags": EP["tags"],
        "playlist": SLUG, "playlist_position": me["position"], "publish_at": me.get("publish_at", ""),
        "synthetic_media": False, "political": EP.get("political", False), "chapters": chapters,
        "pinned_comment": pinned.strip(),
        "end_screen": {"text": next_line + f" · the full {S['title']} playlist",
                       "elements": [{"type": "video", "title": nxt["title"] if nxt else "", "slug": nxt["slug"] if nxt else ""},
                                    {"type": "playlist", "title": S["title"], "slug": SLUG}],
                       "seconds": 20},
        "shorts": EP.get("shorts", []),
    }
    if EP.get("thumb_composition"):      # optional (docs/authenticity.md): portrait · object · document · landscape · …
        yt["thumbnail"]["composition"] = EP["thumb_composition"]
    doc = {"title": title, "theme": "mazda-media", "presenter": "hidden", "format": "16:9", "edit_style": "calm",
           "transition": "auto", "film_grain": True, "hide_captions": True, "series_type": "documentary",
           "chapters": BT.CHAPTERS, "podcast": {"show": "Mazda Podcast", "host": "Dariush Khosrowan"},
           "copy": ["mp4", "png", "prompter"], "music": mus, "sources": EP["sources"], "youtube": yt, "slides": slides}
    if EP.get("authenticity"):           # optional (docs/authenticity.md): opening type + the episode's own angle
        doc = {k: v for k, v in doc.items() if k != "slides"} | {"authenticity": EP["authenticity"], "slides": slides}
    header = (f"# {title} — Mazda Podcast · {S['title']}, Ep {me['position']} — GENERATED by process/gen_en.py from process/beats.py\n"
              f"# (narration) and process/visuals.py (camera). Edit those and re-run; never hand-edit `say` here. The series name comes\n"
              f"# from playlists/{SLUG}.yaml. Documentary series type (channel.yaml series_types.documentary), calm cinema picture engine.\n"
              f"# Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .   Record: python3 -m khordegir live .\n")
    (vdir / "video.yaml").write_text(header + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=4096), encoding="utf-8")

    # script.md is the studio's own (PRINCIPLES #25: generated from video.yaml, also by lint / Studio); the kit's timing at
    # 145 wpm lives in PLAN.md and the gen_en.py printout.
    from khordegir.script_md import write_script
    write_script(vdir)

    from khordegir.outputs import export_obs_bundle
    from khordegir.project import load_project
    export_obs_bundle(load_project(str(vdir)), vdir / "prompter")

    _plan(vdir, S, me, EP, yt, words, total, len(slides), chapters, mus)
    _checklist(vdir, S, me, words, total)
    return {"beats": len(slides), "words": words, "seconds": total, "length": mmss(total), "chapters": chapters, "warnings": warn}


def _plan(vdir, S, me, EP, yt, words, total, n, chapters, mus):
    t = me["title"]
    L = [f"# {t} — Mazda Podcast publish plan", "",
         f"**{S['title']} · Episode {me['position']}** — {S['subtitle']}. *{S['tagline']}*",
         f"Series bible: `playlists/{SLUG}.md` · format: documentary series type (PRINCIPLES.md → \"Series: One Past, Two Memories\").", "",
         EP["plan_intro"].strip(), "",
         f"Status: script fact-checked (`FACT-AUDIT.md`), {n} beats / {words} words, est. **{mmss(total)}** at ~145 wpm incl. pauses; "
         "`video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** "
         "(`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.", "",
         "| File | What |", "|---|---|",
         "| `process/beats.py` | Narration source of truth (F-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |",
         "| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |",
         "| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |",
         "| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |",
         "| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |", "",
         "## 1. Hook", "", f"> {EP['hook']}", "", EP.get("hook_notes", "").strip(), "",
         "## 2. Title", "", f"**Pick: {t}** ({len(t)} chars).", "", "Alternatives (all in `youtube.alternate_titles`):"]
    L += [f"{i}. {a} ({len(a)} chars)" for i, a in enumerate(EP["alt_titles"], 1)]
    L += ["", EP.get("title_notes", "").strip(), "", "## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)", ""]
    for o in EP["thumb_options"]:
        mark = " ← **RECOMMENDED** (= `thumbnail.jpg`)" if o["file"] == EP["thumb_recommended"] else ""
        L.append(f"- **{o['label']}** `thumbnails/{o['file']}`{mark}: {o['why']}")
    L += ["", "## 4. Description", "", "```", yt["description"], "```",
          "Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).", "",
          "## 5. Tags", "", ", ".join(EP["tags"]), "", "## 6. Pinned comment", "", yt["pinned_comment"], "",
          "## 7. End screen (last 20 s)", "", f"{yt['end_screen']['text']} — elements: next episode + the playlist.", "",
          "## 8. Music", "", mus["credit"], "",
          "Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).", "",
          "## 9. Publish slot", "", f"**{me.get('publish_at', 'TBD')}** (20:00 UTC; 23:30 Tehran). " + EP.get("slot_note", ""), "",
          "## 10. Shorts (optional)", ""]
    L += [f"- {s['title']} — beats {s['beats']}, ~{s['seconds']} s, caption \"{s['hook_caption']}\"" for s in EP.get("shorts", [])]
    (vdir / "PLAN.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def _checklist(vdir, S, me, words, total):
    L = [f"# Recording checklist — {me['title']}", "",
         f"{S['title']} · Ep {me['position']} · {words} words · est. {mmss(total)} at ~145 wpm", "",
         "## Voice (series bible §1)",
         "- [ ] Documentary storyteller: curious, confident, restrained. Not the bedtime voice; not a hype voice.",
         "- [ ] ~145 wpm. Let the turning lines land (\"But there is another side to this story.\").",
         "- [ ] Names: say them once slowly the first time (see the pronunciation notes in `process/beats.py`).",
         "- [ ] Quotes are quotes: slightly slower, a breath before and after.", "",
         "## Session",
         "- [ ] `python3 -m khordegir live .` — teleprompter from `prompter/`.",
         "- [ ] Record in one or two takes; retakes by beat number.",
         "- [ ] Finish: `python3 -m khordegir finish <take> --music documentary`.",
         "- [ ] Re-time the chapter stamps in the description from the take.", "",
         "## Before publishing",
         "- [ ] `python3 -m khordegir lint .` → 0 errors.",
         "- [ ] `python3 -m khordegir publish videos/" + vdir.name + " --dry-run` (slot, playlist, thumbnail, description).",
         f"- [ ] Slot: {me.get('publish_at', 'TBD')} (UTC). Add to the playlist {S['title']}.",
         "- [ ] Pin the pinned comment; set the end screen (next episode + playlist)."]
    (vdir / "RECORDING-CHECKLIST.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ======================================================================= thumbnails (Pillow; JPG)
def _font(w, size):
    from fontTools.ttLib import TTFont
    from PIL import ImageFont
    b = io.BytesIO()
    f = TTFont(str(STUDIO / "khordegir" / "fonts" / f"Montserrat-{w}.woff2"))
    f.flavor = None
    f.save(b)
    b.seek(0)
    return ImageFont.truetype(b, size)


def make_thumbnails(vdir: Path, drafts: Dict[str, Dict[str, Any]], recommended: str) -> None:
    """drafts: file stem -> {"layout": split|right|full, "pics": [(file in img/ or img/hd/, fx, fy), ...], "lines": [l1, l2],
    "kicker": str}. Premium documentary covers: one or two real elements, cinematic dark grade, 0–4 words, no flags/maps/arrows."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    out = vdir / "thumbnails"
    out.mkdir(exist_ok=True)
    CREAM, GOLD = (243, 230, 196, 255), (212, 165, 42, 255)
    logo = Image.open(STUDIO / "khordegir" / "assets" / "logos" / "mazda-media-256.png").convert("RGBA").resize((56, 56))

    def pic(ref):
        for p in (vdir / "img" / "hd" / ref, vdir / "img" / ref):
            if p.is_file():
                return Image.open(p).convert("RGB")
        raise SystemExit(f"thumbnail picture missing: {ref}")

    def cover(im, W, H, fx, fy):
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x = int((im.width - W) * fx / 100)
        y = int((im.height - H) * fy / 100)
        return im.crop((x, y, x + W, y + H))

    def cine(im):
        im = ImageEnhance.Color(im).enhance(0.85)
        im = ImageEnhance.Contrast(im).enhance(1.12)
        return ImageEnhance.Brightness(im).enhance(0.9)

    def vignette(c, strength=200):
        W, H = c.size
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).ellipse((-W * 0.15, -H * 0.25, W * 1.15, H * 1.25), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(120))
        dark = Image.new("RGBA", (W, H), (10, 14, 21, strength))
        dark.putalpha(Image.eval(m, lambda v: int((255 - v) * strength / 255)))
        c.alpha_composite(dark)

    def text(c, xy, s, f, fill, anchor="la"):
        layer = Image.new("RGBA", c.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((xy[0], xy[1] + 5), s, font=f, fill=(0, 0, 0, 230), anchor=anchor)
        c.alpha_composite(layer.filter(ImageFilter.GaussianBlur(12)))
        ImageDraw.Draw(c).text(xy, s, font=f, fill=fill, anchor=anchor)

    for stem, d in drafts.items():
        c = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
        ps = d["pics"]
        if d["layout"] == "split":
            (a, ax, ay), (b, bx, by) = ps
            left, right = cine(cover(pic(a), 640, 720, ax, ay)), cine(cover(pic(b), 640, 720, bx, by))
            c.paste(left, (0, 0))
            c.paste(right, (640, 0))
            seam = Image.new("L", (1280, 720), 0)
            ImageDraw.Draw(seam).rectangle((600, 0, 680, 720), fill=255)
            blend = Image.composite(Image.new("RGBA", (1280, 720), (10, 14, 21, 255)), c, seam.filter(ImageFilter.GaussianBlur(40)))
            c = Image.blend(c, blend, 0.75)
            ImageDraw.Draw(c).line((640, 90, 640, 630), fill=(212, 165, 42, 200), width=3)
        elif d["layout"] == "right":
            (a, ax, ay), = ps
            c.paste(cine(cover(pic(a), 820, 720, ax, ay)), (460, 0))
            g = Image.new("L", (1280, 1))
            for x in range(1280):
                g.putpixel((x, 0), 255 if x < 470 else max(0, int(255 * (1 - (x - 470) / 330))))
            ov = Image.new("RGBA", (1280, 720), (10, 14, 21, 255))
            ov.putalpha(g.resize((1280, 720)))
            c.alpha_composite(ov)
        else:
            (a, ax, ay), = ps
            c.paste(cine(cover(pic(a), 1280, 720, ax, ay)), (0, 0))
        vignette(c, 150)
        lines = d["lines"]
        f = _font(800, d.get("size", 96))
        if d["layout"] == "split":
            band = Image.new("RGBA", (1280, 180), (10, 14, 21, 0))
            gb = Image.new("L", (1, 180))
            for y in range(180):
                gb.putpixel((0, y), int(235 * min(1, y / 90)))
            band.putalpha(gb.resize((1280, 180)))
            c.alpha_composite(band, (0, 540))
            text(c, (640, 628), " ".join(lines), f, CREAM, anchor="ms")
        else:
            y0 = 260 if len(lines) > 1 else 310
            for i, ln in enumerate(lines):
                text(c, (64, y0 + i * 104), ln, f, GOLD if i == len(lines) - 1 else CREAM)
        if d.get("kicker"):
            text(c, (64 if d["layout"] != "split" else 640, 92), "  ".join(" ".join(w) for w in d["kicker"].upper().split()),
                 _font(600, 26), GOLD, anchor="la" if d["layout"] != "split" else "ma")
        c.alpha_composite(logo, (1280 - 56 - 40, 720 - 56 - 36))
        c.convert("RGB").save(out / f"{stem}.jpg", quality=90, optimize=True)
    strip = Image.new("RGB", (len(drafts) * 330 + 10, 200), (10, 14, 21))
    for i, stem in enumerate(drafts):
        strip.paste(Image.open(out / f"{stem}.jpg").resize((320, 180), Image.LANCZOS), (10 + i * 330, 10))
    strip.save(out / "preview-320.jpg", quality=88)
    Image.open(out / recommended).convert("RGB").save(vdir / "thumbnail.jpg", quality=90)
