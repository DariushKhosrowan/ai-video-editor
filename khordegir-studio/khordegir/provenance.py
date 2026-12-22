"""Which project a take belongs to — and whether its picture really came from that project.

One source of truth: every take / session carries its project in its sidecar (``<take>.beats.json`` →
``project`` path + ``projectId``; ``<name>.session.json`` → ``project``). ``khordegir finish`` and the Studio's Export…
resolve the project ONLY from there (:func:`take_project`) — never from the global preferences, the last project, the
working directory or the project the Studio server happens to have open. A project given from outside (``finish
--project``, the open project of the Studio) is only an *expectation*: when it differs from the take's own project the
export is refused (:class:`ProjectConflict`).

The picture of a take recorded "as is" is checked before it is written out (:func:`check_picture`):

* new takes say which project the recording stage really showed (``stageProject``, written at record time by the
  desktop recorder / the Studio page, which refuse to record when it is not the take's project);
* legacy takes (recorded before that) are checked by their frames: a few raw frames are compared with the take's
  project's slides rendered at the same beats and moments, and with every sibling project's slides at the same beats.
  When another project's slides match better (the stale-stage bug fixed in 1cc7d08 baked another project's slides into
  the raw video), the verdict is ``mismatch`` and an as-recorded export is blocked — re-render the slides crisp from the
  take's own project instead (the voice and the beat timings of the take are kept).

The verdict is cached in the sidecar, keyed by the take's stamp (size + mtime) and the project's id + content hash, so
a changed take or an edited project is checked again.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

CHECK_VERSION = 1
SAMPLES = 4            # beats sampled per legacy take
THUMB = (96, 54)       # frames are compared as small grey images (text, layout, photo — not compression noise)
MATCH_RATIO = 0.8      # another project must be clearly closer than the take's own project to count as a mismatch


class ProvenanceError(ValueError):
    """The take's project cannot be established, or it conflicts with the expected one."""


class ProjectConflict(ProvenanceError):
    pass


class NoProject(ProvenanceError):
    """The take names no project and none was given (a plain video file): only a plain transcode is possible."""


class PictureMismatch(ProvenanceError):
    """The raw picture of the take was recorded from another project's stage."""

    def __init__(self, msg: str, verdict: Dict[str, Any]):
        super().__init__(msg)
        self.verdict = verdict


# ---------------------------------------------------------------- project identity
def _yaml_path(pdir: Path) -> Optional[Path]:
    for n in ("video.yaml", "video.yml"):
        if (pdir / n).is_file():
            return pdir / n
    return None


def is_project(pdir: Path) -> bool:
    return _yaml_path(Path(pdir)) is not None


def _title(pdir: Path) -> str:
    y = _yaml_path(pdir)
    if not y:
        return pdir.name
    for line in y.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("title:"):
            t = line[len("title:"):].strip()
            if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
                t = t[1:-1]
            return t or pdir.name
    return pdir.name


def _yaml_id(pdir: Path) -> str:
    y = _yaml_path(pdir)
    if not y:
        return ""
    for line in y.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("id:"):
            return line[3:].strip().strip("\"'")
    return ""


def project_id(pdir: str | Path) -> str:
    """Stable id of a project: its ``id:`` in video.yaml, else a hash of its title + folder name (survives moving the
    folder to another disk; two projects with the same title in different folders still differ)."""
    pdir = Path(pdir).resolve()
    own = _yaml_id(pdir)
    if own:
        return own
    return hashlib.sha1(f"{_title(pdir)}\n{pdir.name}".encode("utf-8")).hexdigest()[:12]


def content_hash(pdir: str | Path) -> str:
    """Hash of everything the slides are made of: video.yaml + the project's own media files (name, size, mtime)."""
    pdir = Path(pdir).resolve()
    h = hashlib.sha1()
    y = _yaml_path(pdir)
    if y:
        h.update(y.read_bytes())
    for sub in ("img", "audio", "music"):
        d = pdir / sub
        if d.is_dir():
            for f in sorted(d.rglob("*")):
                if f.is_file():
                    st = f.stat()
                    h.update(f"{f.relative_to(pdir).as_posix()}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
    for f in sorted(pdir.glob("logo.*")):
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
    return h.hexdigest()[:16]


# video.yaml keys that never change a pixel of the slides: the sound mix, the YouTube metadata and the sources list.
# Changing them must not throw away a crisp render (a long episode takes an hour or more to re-render).
NON_VISUAL_KEYS = ("music", "voice", "youtube", "sources", "publish", "playlist", "export")


def visuals_hash(pdir: str | Path) -> str:
    """Hash of what the crisp SLIDES are made of: video.yaml without its sound / publish keys (parsed, so comments
    and formatting do not count either), the pictures and audio the stage uses, and the logo files. Background music
    (``music/``) and the voice / music / export settings are left out: changing them only re-mixes the sound."""
    pdir = Path(pdir).resolve()
    h = hashlib.sha1(b"visuals-v1\n")
    y = _yaml_path(pdir)
    if y:
        raw = y.read_bytes()
        try:
            from .project import load_yaml
            doc = load_yaml(raw.decode("utf-8"))
        except Exception:
            doc = None
        if isinstance(doc, dict):
            doc = {k: v for k, v in doc.items() if k not in NON_VISUAL_KEYS}
            h.update(json.dumps(doc, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8"))
        else:
            h.update(raw)
    for sub in ("img", "audio"):
        d = pdir / sub
        if d.is_dir():
            for f in sorted(d.rglob("*")):
                if f.is_file():
                    st = f.stat()
                    h.update(f"{f.relative_to(pdir).as_posix()}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
    for f in sorted(pdir.glob("logo.*")):
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{st.st_mtime_ns}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def identity(pdir: str | Path) -> Dict[str, str]:
    pdir = Path(pdir).resolve()
    return {"project": str(pdir), "projectId": project_id(pdir), "projectTitle": _title(pdir), "projectName": pdir.name}


def same_project(a: Any, b: Any) -> bool:
    if not a or not b:
        return False
    try:
        return Path(str(a)).resolve() == Path(str(b)).resolve()
    except OSError:
        return False


def cache_dir(pdir: str | Path, kind: str) -> Path:
    """A cache INSIDE the project, namespaced by its id: ``<project>/.khordegir-cache/<kind>/<projectId>/``."""
    pdir = Path(pdir).resolve()
    d = pdir / ".khordegir-cache" / kind / project_id(pdir)
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- the take's project (from its own sidecar only)
SESSION_SUFFIX = ".session.json"


def _sidecar(rec: Path) -> Path:
    return rec.with_name(rec.stem + ".beats.json")


def _read(p: Path) -> Dict[str, Any]:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def session_parts(sf: Path) -> List[Path]:
    sess = _read(sf)
    return [sf.parent / Path(str(x["name"])).name for x in sess.get("segments") or [] if isinstance(x, dict) and x.get("name")]


def recorded_project(rec: str | Path) -> Tuple[Optional[Path], str]:
    """(project, where it came from) as recorded with the take itself — no outside state. ``where``: "sidecar",
    "session", "folder" (a legacy take with no project field, inside ``<project>/recordings/``) or "" (unknown)."""
    rec = Path(rec)
    if rec.name.endswith(SESSION_SUFFIX):
        sess = _read(rec)
        owners = set()
        for part in session_parts(rec):
            pr = _read(_sidecar(part)).get("project")
            if pr:
                owners.add(Path(str(pr)).resolve())
        own = Path(str(sess["project"])).resolve() if sess.get("project") else None
        if own:
            owners.add(own)
        if len(owners) > 1:
            raise ProjectConflict(f"{rec.name} mixes takes of several projects ({', '.join(sorted(p.name for p in owners))}) — "
                                  "it cannot be exported as one video")
        if owners:
            return owners.pop(), "session"
    else:
        pr = _read(_sidecar(rec)).get("project")
        if pr:
            return Path(str(pr)).resolve(), "sidecar"
    d = rec.resolve().parent.parent
    if rec.resolve().parent.name == "recordings" and is_project(d):
        return d, "folder"
    return None, ""


def take_project(rec: str | Path, expected: Optional[str | Path] = None) -> Path:
    """The project a take / session belongs to — from its sidecar / session file only. ``expected`` (the open project,
    or ``finish --project``) must agree with it; a take with no project info at all uses ``expected`` explicitly given."""
    rec = Path(rec)
    own, _where = recorded_project(rec)
    exp = Path(expected).resolve() if expected else None
    if own is None:
        if exp is None:
            raise NoProject(f"{rec.name} does not say which project it was recorded for (no \"project\" in its "
                                  "sidecar) — give the project explicitly: khordegir finish <take> --project <project folder>")
        own = exp
    if exp is not None and own != exp:
        raise ProjectConflict(f"{rec.name} was recorded for another project (\"{own.name}\"), not \"{exp.name}\" — open "
                              f"{own.name} to export it (nothing was written)")
    if not is_project(own):
        raise ProvenanceError(f"{rec.name} was recorded for {own}, which is no longer a project folder (no video.yaml) — "
                              "move it back, or give the project with --project")
    return own


# ---------------------------------------------------------------- the picture of an as-recorded take
def _stamp(f: Path) -> str:
    st = f.stat()
    return f"{st.st_size}:{st.st_mtime_ns}"


def _video_parts(rec: Path) -> List[Tuple[Path, Dict[str, Any]]]:
    if rec.name.endswith(SESSION_SUFFIX):
        return [(p, _read(_sidecar(p))) for p in session_parts(rec) if p.is_file()]
    return [(rec, _read(_sidecar(rec)))]


def stage_verdict(side: Dict[str, Any], pdir: Path) -> Optional[Dict[str, Any]]:
    """What the take's own record says about its picture: None = nothing recorded (legacy take)."""
    if side.get("source") == "voice" or (side.get("width") == 0 and side.get("height") == 0):
        return {"verdict": "voice", "by": "sidecar", "detail": "voice-only take: the slides are always rendered from the project"}
    if side.get("aborted"):
        return {"verdict": "mismatch", "by": "recorder", "other": "", "otherName": "",
                "detail": f"the recorder refused this take: {side['aborted']}"}
    sp = side.get("stageProject")
    end = side.get("stageProjectEnd")
    if sp:
        if not same_project(sp, pdir) or (end and not same_project(end, pdir)):
            other = end if (end and not same_project(end, pdir)) else sp
            return {"verdict": "mismatch", "by": "stage", "other": str(other), "otherName": Path(str(other)).name,
                    "detail": f"the recording stage showed \"{Path(str(other)).name}\""}
        return {"verdict": "ok", "by": "stage", "detail": "the recording stage confirmed this project"}
    if side.get("stageVerified") is False and side.get("source") == "window":
        return None  # a picked window/screen: nothing to confirm — check the frames
    return None


def _gray(data: bytes, ff: str, kind: str, rec: Optional[Path] = None, t: float = 0.0) -> Optional[bytes]:
    w, h = THUMB
    vf = f"scale={w}:{h}:flags=area,boxblur=1:1,format=gray"
    if kind == "video":
        args = [ff, "-v", "error", "-ss", f"{t:.3f}", "-i", str(rec), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "pipe:1"]
        r = subprocess.run(args, capture_output=True)
    else:
        args = [ff, "-v", "error", "-f", "image2pipe", "-i", "pipe:0", "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "pipe:1"]
        r = subprocess.run(args, input=data, capture_output=True)
    return r.stdout if len(r.stdout) == w * h else None


def _dist(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


def _samples(side: Dict[str, Any], total: int) -> List[Tuple[int, float, float]]:
    """[(beat, time in the take, time inside the beat)] — the longest beats, sampled after their entrance animation."""
    from .finish import beat_segments
    segs = [s for s in beat_segments(side) if s[0] <= total and s[2] >= 0.8]
    segs.sort(key=lambda s: -s[2])
    seen, out = set(), []
    for b, start, d in segs:
        if b in seen:
            continue
        seen.add(b)
        local = round(min(max(d * 0.5, 0.6), 3.0), 3)
        out.append((b, round(start + local, 3), local))
        if len(out) >= SAMPLES:
            break
    return out


def render_stills(pdir: Path, shots: List[Tuple[int, float]]) -> Dict[Tuple[int, float], bytes]:
    """PNG screenshots of ``pdir``'s slides: {(beat, t): png} — beat-local time ``t`` after the slide loaded."""
    from playwright.sync_api import sync_playwright  # type: ignore
    from .project import load_project
    from .reel import _LOAD, _open, _payload
    proj = load_project(pdir, auto_lipsync=False)
    total = len(proj["slides"])
    out: Dict[Tuple[int, float], bytes] = {}
    with sync_playwright() as pw:
        browser, page = _open(pw)
        try:
            for b, t in shots:
                if not 1 <= b <= total:
                    continue
                page.evaluate(_LOAD, [_payload(proj["slides"][b - 1], total), proj["theme"]])
                page.evaluate("t => Stage.seek(t)", t)
                out[(b, t)] = page.screenshot(type="png")
        finally:
            browser.close()
    return out


def candidates(pdir: Path) -> List[Path]:
    """Every other project next to the take's project — the stages a stale recording stage could have shown."""
    root = pdir.parent
    try:
        return [d.resolve() for d in sorted(root.iterdir()) if d.is_dir() and d.resolve() != pdir and is_project(d)]
    except OSError:
        return []


def frame_check(rec: Path, side: Dict[str, Any], pdir: Path, others: Optional[List[Path]] = None) -> Dict[str, Any]:
    """Compare sampled raw frames with the take project's slides and the other projects' slides at the same beats."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return {"verdict": "unverified", "by": "frames", "detail": "ffmpeg missing: the picture could not be checked"}
    try:
        import playwright  # noqa: F401  # type: ignore
    except ImportError:
        return {"verdict": "unverified", "by": "frames", "detail": "Playwright missing: the picture could not be checked"}
    from .project import load_project
    total = len(load_project(pdir, auto_lipsync=False)["slides"])
    samples = _samples(side, total)
    if not samples:
        return {"verdict": "unverified", "by": "frames", "detail": "the take has no beat long enough to check"}
    raw = {}
    for b, t, local in samples:
        g = _gray(b"", ff, "video", rec, t)
        if g:
            raw[(b, local)] = g
    if not raw:
        return {"verdict": "unverified", "by": "frames", "detail": "no frame could be read from the take"}
    shots = list(raw.keys())
    others = candidates(pdir) if others is None else others
    scores: Dict[str, List[Optional[float]]] = {}
    for proj in [pdir, *others]:
        try:
            stills = render_stills(proj, shots)
        except Exception as e:  # noqa: BLE001 - a broken sibling project must not stop the check of this one
            if proj == pdir:
                return {"verdict": "unverified", "by": "frames", "detail": f"the project's slides could not be rendered: {e}"}
            continue
        row: List[Optional[float]] = []
        for k in shots:
            g = _gray(stills[k], ff, "image") if k in stills else None
            row.append(_dist(raw[k], g) if g else None)
        scores[str(proj)] = row
    own = scores.get(str(pdir)) or []
    votes: Dict[str, int] = {}
    own_best = 0
    for i, _k in enumerate(shots):
        d_own = own[i] if i < len(own) else None
        if d_own is None:
            continue
        best, best_d = None, None
        for p, row in scores.items():
            if p == str(pdir) or row[i] is None:
                continue
            if best_d is None or row[i] < best_d:
                best, best_d = p, row[i]
        if best is not None and best_d is not None and best_d < d_own * MATCH_RATIO:
            votes[best] = votes.get(best, 0) + 1
        elif best_d is None or d_own <= best_d:
            own_best += 1
    n = len(shots)
    detail_scores = {Path(p).name: [None if x is None else round(x, 2) for x in row] for p, row in scores.items()}
    if votes:
        other, v = max(votes.items(), key=lambda kv: kv[1])
        if v * 2 > n or (v >= 2 and v > own_best):
            return {"verdict": "mismatch", "by": "frames", "other": other, "otherName": Path(other).name, "beats": [k[0] for k in shots],
                    "scores": detail_scores,
                    "detail": f"{v} of {n} sampled frames show the slides of \"{Path(other).name}\", not this project's"}
    if own_best * 2 > n:
        return {"verdict": "ok", "by": "frames", "beats": [k[0] for k in shots], "scores": detail_scores,
                "detail": f"{own_best} of {n} sampled frames match this project's slides"}
    return {"verdict": "unverified", "by": "frames", "beats": [k[0] for k in shots], "scores": detail_scores,
            "detail": "the sampled frames match no project clearly (webcam / window capture?)"}


def check_picture(rec: str | Path, pdir: str | Path, deep: bool = True, others: Optional[List[Path]] = None) -> Dict[str, Any]:
    """Verdict on the picture of an as-recorded take (or every part of a session): ok | mismatch | voice | legacy
    (not checked yet, ``deep=False``) | unverified. Frame checks are cached in the take's sidecar."""
    rec, pdir = Path(rec), Path(pdir).resolve()
    pid, chash = project_id(pdir), content_hash(pdir)
    worst: Optional[Dict[str, Any]] = None
    rank = {"mismatch": 4, "unverified": 3, "legacy": 2, "ok": 1, "voice": 0}
    parts = _video_parts(rec)
    if not parts:
        return {"verdict": "unverified", "by": "", "detail": "no recorded part found"}
    for part, side in parts:
        v = stage_verdict(side, pdir)
        if v is None:
            cached = side.get("pictureCheck") if isinstance(side.get("pictureCheck"), dict) else {}
            key = {"v": CHECK_VERSION, "stamp": _stamp(part), "projectId": pid, "contentHash": chash}
            if cached and all(cached.get(k) == x for k, x in key.items()):
                v = cached
            elif deep:
                v = dict(frame_check(part, side, pdir, others), **key)
                sp = _sidecar(part)
                if sp.is_file() and v.get("verdict") in ("ok", "mismatch"):
                    data = _read(sp)
                    data["pictureCheck"] = v
                    sp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            else:
                v = {"verdict": "legacy", "by": "", "detail": "recorded before takes stored which project the stage showed — "
                                                              "its frames have not been checked yet"}
        v = dict(v, part=part.name)
        if worst is None or rank.get(v["verdict"], 3) > rank.get(worst["verdict"], 3):
            worst = v
    assert worst is not None
    return worst


def mismatch_message(rec: Path, pdir: Path, v: Dict[str, Any]) -> str:
    if v.get("by") == "recorder":
        return (f"{rec.name} cannot be exported as recorded: {v.get('detail', '')}. Re-render the slides from \"{pdir.name}\" "
                "(Export → \"Re-render slides from this project\") or record it again.")
    other = v.get("otherName") or "another project"
    return (f"The picture of {rec.name} was recorded from the stage of \"{other}\", not \"{pdir.name}\" ({v.get('detail', '')}). "
            f"Exporting it as recorded would put {other}'s slides in this video. Re-render the slides from \"{pdir.name}\" "
            "instead (Export → \"Re-render slides from this project\", or khordegir finish <take> --rerender): your voice and "
            "the beat timings of the take are kept.")
