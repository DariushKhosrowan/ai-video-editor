"""Playlists: an ordered series of episodes stored as ``khordegir-studio/playlists/<slug>.yaml``.

    python3 -m khordegir playlist new "Calm Medieval Life | History for Bedtime" --tags "medieval history,calm history"
    python3 -m khordegir playlist list
    python3 -m khordegir playlist show calm-medieval-life
    python3 -m khordegir playlist add calm-medieval-life medieval-christmas-en          # an episode folder
    python3 -m khordegir playlist add calm-medieval-life --title "How Medieval Monks Kept Time"   # planned, no folder yet
    python3 -m khordegir playlist move calm-medieval-life 3 1                         # episode 3 → position 1
    python3 -m khordegir playlist status calm-medieval-life medieval-christmas-en published --url https://youtu.be/…
    python3 -m khordegir playlist export calm-medieval-life                           # YouTube-ready title + description
    python3 -m khordegir playlist compile calm-medieval-life --out medieval-3h.mp4     # one long video + .chapters.txt

A playlist file::

    title: Calm Medieval Life | History for Bedtime
    description: …
    tags: [medieval history, calm history, …]
    youtube_playlist_id: ''          # filled by `khordegir publish` the first time it adds an episode
    episodes:
      - slug: medieval-christmas-en  # = videos/<slug>/ (may not exist yet for a planned episode)
        title: What Christmas Was Really Like for Medieval Peasants
        status: scripted             # planned · scripted · recorded · published
        url: ''                      # the YouTube link once published
        publish_at: ''               # scheduled publish time (UTC) once uploaded

An episode is referred to by its slug or its 1-based position.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .channel import find_root

STATUSES = ("planned", "scripted", "recorded", "published")
DIR = "playlists"


def slugify(s: str) -> str:
    s = re.sub(r"\|.*$", "", str(s))  # "Story | Calm History for Bedtime" → "Story"
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60].strip("-") or "playlist"


def playlists_dir(root: Optional[str | Path] = None) -> Path:
    return (Path(root) if root else find_root()) / DIR


def _dump(obj: Dict[str, Any]) -> str:
    try:
        import yaml
        return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=110)
    except ImportError:  # JSON is valid YAML
        return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def path_of(slug: str, root: Optional[str | Path] = None) -> Path:
    p = Path(slug)
    if p.suffix in (".yaml", ".yml") and p.is_file():
        return p
    return playlists_dir(root) / f"{slugify(slug) if '/' not in slug else slug}.yaml"


def _norm_ep(e: Any) -> Dict[str, Any]:
    if isinstance(e, str):
        e = {"slug": e}
    e = dict(e or {})
    title = str(e.get("title") or "").strip()
    slug = str(e.get("slug") or "").strip() or (slugify(title) + "-en" if title else "")
    if not slug:
        raise ValueError("an episode needs a slug or a title")
    status = str(e.get("status") or "planned").strip().lower()
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)} (got {status!r})")
    out = {"slug": slug, "title": title or slug.replace("-", " ").title(), "status": status, "url": str(e.get("url") or "")}
    for k in ("publish_at", "video_id"):
        if e.get(k):
            out[k] = str(e[k])
    return out


def normalize(doc: Dict[str, Any], slug: str = "") -> Dict[str, Any]:
    tags = doc.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    eps = [_norm_ep(e) for e in (doc.get("episodes") or [])]
    seen = set()
    for e in eps:
        if e["slug"] in seen:
            raise ValueError(f"episode {e['slug']} is in the playlist twice")
        seen.add(e["slug"])
    out = {"slug": str(doc.get("slug") or slug), "title": str(doc.get("title") or slug), "description": str(doc.get("description") or ""),
           "tags": [str(t) for t in tags], "youtube_playlist_id": str(doc.get("youtube_playlist_id") or ""),
           "privacy": str(doc.get("privacy") or "public")}
    # the look every episode of the playlist gets (calm cinema: `edit_style: calm` + optional `calm:` overrides)
    if doc.get("edit_style"):
        out["edit_style"] = str(doc["edit_style"])
    if isinstance(doc.get("calm"), dict):
        out["calm"] = dict(doc["calm"])
    # a series with its own format (channel.yaml `series_types:`, e.g. `documentary`) and its branding lines
    for k in ("series_type", "subtitle", "tagline"):
        if doc.get(k):
            out[k] = str(doc[k])
    out["episodes"] = eps
    return out


def playlist_of(slug: str, root: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    """The playlist an episode folder belongs to (first match), or None."""
    for pl in list_all(root):
        if any(e["slug"] == slug for e in pl.get("episodes") or []):
            return pl
    return None


def load(slug: str, root: Optional[str | Path] = None) -> Dict[str, Any]:
    p = path_of(slug, root)
    if not p.is_file():
        raise FileNotFoundError(f"no playlist {slug!r} ({p})")
    from .project import load_yaml
    return normalize(load_yaml(p.read_text(encoding="utf-8")), p.stem)


def save(pl: Dict[str, Any], root: Optional[str | Path] = None) -> Path:
    pl = normalize(pl, pl.get("slug") or slugify(pl.get("title", "")))
    p = playlists_dir(root) / f"{pl['slug']}.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    body = {k: v for k, v in pl.items() if k != "slug"}
    tmp = p.with_suffix(".yaml.tmp")
    tmp.write_text(f"# Playlist · {pl['title']} — edit by hand or with `python3 -m khordegir playlist …` / Studio → Channel → Playlists\n"
                   + _dump(body), encoding="utf-8")
    tmp.replace(p)
    return p


def list_all(root: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    d = playlists_dir(root)
    out = []
    for p in sorted(d.glob("*.yaml")) if d.is_dir() else []:
        try:
            out.append(load(p.stem, root))
        except (ValueError, OSError) as e:
            out.append({"slug": p.stem, "title": p.stem, "error": str(e), "episodes": []})
    return out


def new(title: str, description: str = "", tags: Optional[List[str]] = None, slug: str = "",
        root: Optional[str | Path] = None, force: bool = False) -> Dict[str, Any]:
    slug = slugify(slug or title)
    if path_of(slug, root).exists() and not force:
        raise FileExistsError(f"playlist {slug} exists")
    pl = normalize({"title": title, "description": description, "tags": tags or [], "episodes": []}, slug)
    save(pl, root)
    return pl


def _index(pl: Dict[str, Any], ref: str) -> int:
    ref = str(ref).strip()
    if ref.isdigit():
        i = int(ref) - 1
        if not 0 <= i < len(pl["episodes"]):
            raise ValueError(f"no episode #{ref} (the playlist has {len(pl['episodes'])})")
        return i
    for i, e in enumerate(pl["episodes"]):
        if e["slug"] == ref or e["slug"] == ref.rstrip("/").split("/")[-1]:
            return i
    raise ValueError(f"no episode {ref!r} in {pl['slug']}")


def add(slug: str, episode: str = "", title: str = "", status: str = "", position: Optional[int] = None,
        root: Optional[str | Path] = None) -> Dict[str, Any]:
    pl = load(slug, root)
    r = Path(root) if root else find_root()
    ep_slug = Path(episode).name if episode else ""
    if ep_slug and not title:
        title = episode_title(r / "videos" / ep_slug) or ""
    folder = (r / "videos" / ep_slug) if ep_slug else None
    st = status or ("scripted" if folder and (folder / "video.yaml").is_file() else "planned")
    ep = _norm_ep({"slug": ep_slug, "title": title, "status": st})
    if any(e["slug"] == ep["slug"] for e in pl["episodes"]):
        raise ValueError(f"{ep['slug']} is already in {pl['slug']}")
    pos = len(pl["episodes"]) if position is None else max(0, min(len(pl["episodes"]), int(position) - 1))
    pl["episodes"].insert(pos, ep)
    save(pl, root)
    return pl


def remove(slug: str, ref: str, root: Optional[str | Path] = None) -> Dict[str, Any]:
    pl = load(slug, root)
    pl["episodes"].pop(_index(pl, ref))
    save(pl, root)
    return pl


def move(slug: str, ref: str, to: str, root: Optional[str | Path] = None) -> Dict[str, Any]:
    """Move an episode to a 1-based position; ``to`` may also be ``up`` / ``down`` / ``first`` / ``last``."""
    pl = load(slug, root)
    i = _index(pl, ref)
    n = len(pl["episodes"])
    j = {"up": i - 1, "down": i + 1, "first": 0, "last": n - 1}.get(str(to)) if not str(to).isdigit() else int(to) - 1
    if j is None:
        raise ValueError("move to a position (1…n) or up / down / first / last")
    j = max(0, min(n - 1, j))
    ep = pl["episodes"].pop(i)
    pl["episodes"].insert(j, ep)
    save(pl, root)
    return pl


def set_status(slug: str, ref: str, status: str, url: str = "", root: Optional[str | Path] = None,
               **extra: str) -> Dict[str, Any]:
    pl = load(slug, root)
    i = _index(pl, ref)
    status = status.strip().lower()
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    e = pl["episodes"][i]
    e["status"] = status
    if url:
        e["url"] = url
    for k, v in extra.items():
        if v:
            e[k] = str(v)
    save(pl, root)
    return pl


def find_episode(ep_slug: str, root: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    """Every playlist that holds this episode: [{"playlist": slug, "index": i, "episode": {...}}]."""
    out = []
    for pl in list_all(root):
        for i, e in enumerate(pl.get("episodes") or []):
            if e["slug"] == ep_slug:
                out.append({"playlist": pl["slug"], "index": i, "episode": e, "title": pl["title"]})
    return out


def auto_status(project_dir: str | Path, status: str, url: str = "", root: Optional[str | Path] = None, **extra: str) -> List[str]:
    """Move an episode forward (planned → scripted → recorded → published) in every playlist that holds it.
    Never moves it back. Returns the playlists changed. Never raises: a missing playlist folder is fine."""
    changed = []
    try:
        pdir = Path(project_dir).resolve()
        r = Path(root) if root else find_root(pdir)
        for hit in find_episode(pdir.name, r):
            cur = hit["episode"]["status"]
            if STATUSES.index(status) > STATUSES.index(cur) or (status == cur == "published" and url):
                set_status(hit["playlist"], hit["episode"]["slug"], status, url, r, **extra)
                changed.append(hit["playlist"])
    except Exception:  # noqa: BLE001 — bookkeeping must never break a render / recording / upload
        pass
    return changed


def next_planned(root: Optional[str | Path] = None, playlist: str = "") -> Optional[Dict[str, Any]]:
    """The first planned episode (in playlist order) whose folder has no video.yaml yet."""
    r = Path(root) if root else find_root()
    for pl in ([load(playlist, r)] if playlist else list_all(r)):
        for i, e in enumerate(pl.get("episodes") or []):
            if e["status"] == "planned" and not (r / "videos" / e["slug"] / "video.yaml").is_file():
                return {"playlist": pl["slug"], "playlist_title": pl["title"], "position": i + 1, **e}
    return None


def taken_slots(root: Optional[str | Path] = None, exclude: str = "") -> List[str]:
    """Publish times already used by scheduled / published episodes (playlists + every videos/*/youtube-upload.json)."""
    r = Path(root) if root else find_root()
    out = [e["publish_at"] for pl in list_all(r) for e in pl.get("episodes") or [] if e.get("publish_at") and e["slug"] != exclude]
    vids = r / "videos"
    for f in vids.glob("*/youtube-upload.json") if vids.is_dir() else []:
        if f.parent.name == exclude:
            continue
        try:
            pa = json.loads(f.read_text(encoding="utf-8")).get("publish_at")
            if pa:
                out.append(str(pa))
        except (ValueError, OSError):
            continue
    return out


# ------------------------------------------------------------------ episodes on disk
def episode_title(folder: Path) -> str:
    y = folder / "video.yaml"
    if not y.is_file():
        return ""
    from .project import load_yaml
    d = load_yaml(y.read_text(encoding="utf-8"))
    yt = d.get("youtube") if isinstance(d.get("youtube"), dict) else {}
    return str(yt.get("title") or d.get("title") or "")


def find_render(folder: Path) -> Optional[Path]:
    """The finished MP4 of an episode: video.yaml youtube.video, else final.mp4, else the newest finished export."""
    if not folder.is_dir():
        return None
    y = folder / "video.yaml"
    if y.is_file():
        from .project import load_yaml
        try:
            yt = load_yaml(y.read_text(encoding="utf-8")).get("youtube") or {}
            v = yt.get("video") if isinstance(yt, dict) else None
            if v and (folder / v).is_file():
                return folder / v
        except Exception:  # noqa: BLE001
            pass
    if (folder / "final.mp4").is_file():
        return folder / "final.mp4"
    cands = [p for pat in ("exports/*.mp4", "recordings/*-final.mp4", "recordings/*-final-*.mp4", "recordings/*-music.mp4",
                           "recordings/*final*.mp4") for p in folder.glob(pat)]
    cands = [p for p in cands if not p.name.endswith(".part.mp4")]
    return max(cands, key=lambda p: p.stat().st_mtime) if cands else None


def has_music(video: Path) -> bool:
    """A finished episode already carries a music bed when music.mix left its credits file beside it."""
    return video.with_name(video.stem + ".music-credits.txt").is_file() or video.stem.endswith("-music")


# ------------------------------------------------------------------ export
def fmt_ts(sec: float, hours: bool = False) -> str:
    s = int(round(max(0.0, sec)))
    h, m, ss = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{ss:02d}" if hours or h else f"{m}:{ss:02d}"


def export_text(slug: str, root: Optional[str | Path] = None) -> str:
    pl = load(slug, root)
    L = [pl["title"], "", pl["description"].strip(), "", "Episodes"]
    for n, e in enumerate(pl["episodes"], 1):
        line = f"{n}. {e['title']}"
        if e["status"] == "published" and e.get("url"):
            line += f" — {e['url']}"
        elif e["status"] != "published":
            line += " (coming soon)"
        L.append(line)
    if pl.get("youtube_playlist_id"):
        L += ["", f"Watch the whole series: https://www.youtube.com/playlist?list={pl['youtube_playlist_id']}"]
    if pl["tags"]:
        L += ["", "Playlist tags: " + ", ".join(pl["tags"])]
    return "\n".join(x for x in L if x is not None).replace("\n\n\n", "\n\n").strip() + "\n"


# ------------------------------------------------------------------ compile (1–3 h long video)
def _probe(path: Path) -> Dict[str, Any]:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path.name}: {r.stderr[-300:]}")
    j = json.loads(r.stdout or "{}")
    st = j.get("streams") or []
    v = next((s for s in st if s.get("codec_type") == "video"), {})
    return {"dur": float((j.get("format") or {}).get("duration") or 0), "w": v.get("width"), "h": v.get("height"),
            "audio": any(s.get("codec_type") == "audio" for s in st), "video": bool(v)}


def compile_playlist(slug: str, out: str | Path, root: Optional[str | Path] = None, xfade: float = 2.0,
                     music_mode: str = "auto", size: str = "", fps: int = 30, crf: int = 20, preset: str = "veryfast",
                     log: Callable[[str], None] = print) -> Dict[str, Any]:
    """Join the rendered episodes in playlist order with soft dissolves; lay the calm bed under it when the episodes
    have none (music_mode auto) or always (sleep / any track id); write ``<out>.chapters.txt`` (one chapter per episode)."""
    r = Path(root) if root else find_root()
    pl = load(slug, r)
    clips, skipped = [], []
    for n, e in enumerate(pl["episodes"], 1):
        f = find_render(r / "videos" / e["slug"])
        if not f:
            skipped.append(e["slug"])
            log(f"⚠ skipped #{n} {e['slug']}: no rendered MP4 (looked for video.yaml youtube.video, final.mp4, exports/, recordings/*-final.mp4)")
            continue
        info = _probe(f)
        if not info["video"] or info["dur"] <= 0:
            skipped.append(e["slug"])
            log(f"⚠ skipped #{n} {e['slug']}: {f.name} has no picture")
            continue
        clips.append({"episode": e, "file": f, **info})
    if not clips:
        raise RuntimeError("nothing to compile: no episode of this playlist has a rendered MP4 yet")
    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if size:
        W, H = (int(x) for x in size.lower().split("x"))
    else:
        W, H = int(clips[0]["w"] or 1920), int(clips[0]["h"] or 1080)
    x = float(xfade)
    if len(clips) > 1:
        x = max(0.1, min(x, min(c["dur"] for c in clips) / 2 - 0.05))
    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for c in clips:
        args += ["-i", str(c["file"])]
    silent_idx = {}
    for i, c in enumerate(clips):
        if not c["audio"]:
            silent_idx[i] = len(clips) + len(silent_idx)
            args += ["-f", "lavfi", "-t", f"{c['dur']:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    fg = []
    for i, c in enumerate(clips):
        fg.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                  f"fps={fps},format=yuv420p,settb=AVTB[v{i}]")
        ai = silent_idx.get(i, i)
        fg.append(f"[{ai}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=0:{c['dur']:.3f},asetpts=PTS-STARTPTS[a{i}]")
    starts, t = [], 0.0
    for i, c in enumerate(clips):
        starts.append(t)
        t += c["dur"] - (x if i < len(clips) - 1 else 0)
    total = t
    vl, al = "[v0]", "[a0]"
    for i in range(1, len(clips)):
        off = starts[i]
        fg.append(f"{vl}[v{i}]xfade=transition=fade:duration={x:.3f}:offset={off:.3f}[vx{i}]")
        fg.append(f"{al}[a{i}]acrossfade=d={x:.3f}:c1=tri:c2=tri[ax{i}]")
        vl, al = f"[vx{i}]", f"[ax{i}]"
    spec = None
    any_music = any(has_music(c["file"]) for c in clips)
    mm = (music_mode or "auto").lower()
    if mm != "off" and (mm != "auto" or not any_music):
        from . import music as mu
        from .channel import load as load_channel
        spec = mu.make(load_channel(r).get("music_profile", "sleep") if mm == "auto" else mm, project=None)
    dst = out.with_name(out.stem + ".nomusic" + out.suffix) if spec else out
    args += ["-filter_complex", ";".join(fg), "-map", vl, "-map", al, "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(dst)]
    log(f"compile: {len(clips)} episode(s) · {fmt_ts(total, total >= 3600)} · {x:g} s dissolves → {out.name}")
    rr = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if rr.returncode != 0:
        raise RuntimeError("ffmpeg compile failed:\n" + (rr.stderr or "")[-1500:])
    credits = None
    if spec:
        from . import music as mu
        log(f"compile: laying the '{spec.get('preset') or ','.join(spec['tracks'])}' music bed under the whole video")
        res = mu.mix(dst, out, spec)
        credits = res.get("credits")
        dst.unlink(missing_ok=True)
    hours = total >= 3600
    chapters = [f"{fmt_ts(s, hours)} {c['episode']['title']}" for s, c in zip(starts, clips)]
    ch_file = out.with_name(out.stem + ".chapters.txt")
    ch_file.write_text("\n".join(chapters) + "\n", encoding="utf-8")
    warn = []
    if len(chapters) < 3:
        warn.append("YouTube shows chapters only with 3 or more (this compilation has %d)" % len(chapters))
    if total < 3600:
        warn.append(f"the compilation is {fmt_ts(total)} — under an hour (aim 1–3 h)")
    elif total > 3 * 3600 + 600:
        warn.append(f"the compilation is {fmt_ts(total, True)} — over 3 h")
    for w in warn:
        log("⚠ " + w)
    return {"out": str(out), "duration": round(total, 2), "episodes": [c["episode"]["slug"] for c in clips], "skipped": skipped,
            "chapters": chapters, "chapters_file": str(ch_file), "music": bool(spec), "music_credits": credits, "xfade": x,
            "warnings": warn}
