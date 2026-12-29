"""Episode status that only moves forward, and published links that are never lost.

The playlist YAML (``playlists/<series>.yaml``, ``episodes[]``) is the ONE source of truth for each episode's status and
YouTube link. Everything else is derived from it or feeds into it, forward only:

* ``videos/<slug>/youtube-upload.json`` — the upload receipt ``khordegir publish`` writes (machine-local, git-ignored).
  An episode with a receipt is ``published`` with that link, whatever a stale YAML says (``evidence_from_receipts``).
* ``playlists/<series>.md`` — the series plan; its status table between the ``episode-status`` markers is generated
  from the YAML (``render_table`` / ``update_markdown``), never written by hand.

Rules (``merge_episode`` / ``merge_playlist``):

1. Status order ``planned < scripted < recorded < exported < published``. A write can only move an episode forward.
2. Protected fields — ``url``, ``video_id``, ``published_at``, ``youtube_title`` and the playlist's
   ``youtube_playlist_id`` — are never cleared, and a published episode's link is never replaced.
3. Updating one episode leaves every other episode as it was (the YAML writer in ``playlists.py`` keeps the other
   blocks byte for byte).
4. An episode missing from a rewritten list is kept (with a warning) unless it was removed on purpose.
5. ``force=True`` (CLI ``--force``) is the one deliberate way to move an episode back or replace a link.

Docs: docs/episode-status.md. Tests: tests/test_episode_status.py.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

RANK: Tuple[str, ...] = ("planned", "scripted", "recorded", "exported", "published")
LINK_FIELDS = ("url", "video_id")                                  # never replaced once published (unless force)
PROTECTED = ("url", "video_id", "published_at", "youtube_title")   # never cleared
OPTIONAL = ("publish_at", "video_id", "published_at", "youtube_title")  # written only when set
PLAYLIST_PROTECTED = ("youtube_playlist_id",)
MD_BEGIN = "<!-- episode-status:begin"
MD_END = "<!-- episode-status:end -->"


class DowngradeRefused(ValueError):
    """A write would move an episode back or drop / replace a published link."""


def rank(status: Any) -> int:
    s = str(status or "planned").strip().lower()
    return RANK.index(s) if s in RANK else 0


def today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def merge_episode(old: Optional[Dict[str, Any]], new: Dict[str, Any], force: bool = False) -> Tuple[Dict[str, Any], List[str]]:
    """``new`` laid over ``old`` without ever moving the status back or losing a link. Returns (merged, warnings)."""
    new = dict(new)
    if not old or force:
        return new, []  # force: the new episode is taken as written (a deliberate correction)
    old = dict(old)
    slug = new.get("slug") or old.get("slug") or "?"
    out = {**old, **{k: v for k, v in new.items() if v not in (None, "")}}
    warn: List[str] = []
    ro, rn = rank(old.get("status")), rank(new.get("status") or old.get("status"))
    if rn < ro:
        out["status"] = old["status"]
        warn.append(f"{slug}: kept '{old['status']}' (a write tried to move it back to '{new.get('status')}')")
    for k in PROTECTED:
        if old.get(k) and not new.get(k):
            out[k] = old[k]
            if k in new:
                warn.append(f"{slug}: kept {k} {old[k]} (a write tried to clear it)")
    if old.get("status") == "published" or old.get("url"):
        for k in LINK_FIELDS:
            if old.get(k) and new.get(k) and str(new[k]) != str(old[k]):
                out[k] = old[k]
                warn.append(f"{slug}: kept the published {k} {old[k]} (a write tried to replace it with {new[k]})")
    if "url" not in out:
        out["url"] = ""
    return out, warn


def valuable(e: Dict[str, Any]) -> bool:
    """Recorded or further, or holding a link: an episode whose loss would lose the owner's work."""
    return rank(e.get("status")) >= rank("recorded") or bool(e.get("url") or e.get("video_id"))


def merge_playlist(old: Optional[Dict[str, Any]], new: Dict[str, Any], force: bool = False,
                   removed: Iterable[str] = (), only_valuable: bool = False) -> Tuple[Dict[str, Any], List[str]]:
    """A whole playlist written over the one on disk: every episode merged forward-only by slug, episodes the new list
    forgot put back next to their old neighbour (unless in ``removed``; with ``only_valuable`` only recorded /
    published ones), the YouTube playlist id never cleared."""
    if not old:
        return dict(new), []
    removed = set(removed)
    out = dict(new)
    warn: List[str] = []
    for k in PLAYLIST_PROTECTED:
        if old.get(k) and not new.get(k):
            out[k] = old[k]
    old_eps = {e["slug"]: e for e in old.get("episodes") or []}
    eps: List[Dict[str, Any]] = []
    for e in new.get("episodes") or []:
        m, w = merge_episode(old_eps.get(e["slug"]), e, force)
        eps.append(m)
        warn += w
    have = {e["slug"] for e in eps}
    order = [e["slug"] for e in old.get("episodes") or []]
    for i, slug in enumerate(order):
        if slug in have or slug in removed or (only_valuable and not valuable(old_eps[slug])):
            continue
        e = old_eps[slug]
        prev = next((order[j] for j in range(i - 1, -1, -1) if order[j] in have), None)
        pos = next((n + 1 for n, x in enumerate(eps) if x["slug"] == prev), 0) if prev else 0
        eps.insert(pos, e)
        have.add(slug)
        warn.append(f"{slug}: kept the episode ('{e.get('status')}') that a rewrite left out of the list")
    out["episodes"] = eps
    return out, warn


def problems(old: Optional[Dict[str, Any]], new: Dict[str, Any]) -> List[str]:
    """What a change from ``old`` to ``new`` would lose: downgrades, cleared or replaced links, dropped episodes."""
    if not old:
        return []
    out = []
    new_eps = {e["slug"]: e for e in new.get("episodes") or []}
    for e in old.get("episodes") or []:
        n = new_eps.get(e["slug"])
        if n is None:
            if valuable(e):
                out.append(f"{e['slug']}: dropped from the list (it was '{e.get('status')}'{', ' + e['url'] if e.get('url') else ''})")
            continue
        if rank(n.get("status")) < rank(e.get("status")):
            out.append(f"{e['slug']}: status moved back {e.get('status')} → {n.get('status')}")
        for k in PROTECTED:
            if e.get(k) and not n.get(k):
                out.append(f"{e['slug']}: {k} removed (was {e[k]})")
            elif e.get(k) and k in LINK_FIELDS and str(n.get(k)) != str(e[k]):
                out.append(f"{e['slug']}: {k} replaced ({e[k]} → {n.get(k)})")
    for k in PLAYLIST_PROTECTED:
        if old.get(k) and not new.get(k):
            out.append(f"{k} removed (was {old[k]})")
    return out


# ------------------------------------------------------------------ evidence: the upload receipts
def evidence_from_receipts(root: Path, slugs: Optional[Iterable[str]] = None) -> Dict[str, Dict[str, Any]]:
    """``videos/<slug>/youtube-upload.json`` written by ``khordegir publish``: {slug: {status: published, url, video_id,
    publish_at}} for every episode that really is on YouTube."""
    vids = Path(root) / "videos"
    out: Dict[str, Dict[str, Any]] = {}
    names = list(slugs) if slugs is not None else [p.name for p in vids.iterdir()] if vids.is_dir() else []
    for name in names:
        f = vids / name / "youtube-upload.json"
        if not f.is_file():
            continue
        try:
            rec = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        vid = str(rec.get("video_id") or "").strip()
        if not vid:
            continue
        ev = {"slug": name, "status": "published", "url": str(rec.get("url") or f"https://youtu.be/{vid}"), "video_id": vid}
        if rec.get("publish_at"):
            ev["publish_at"] = str(rec["publish_at"])
        up = str(rec.get("uploaded_at") or "")
        m = re.match(r"(\d{4}-\d{2}-\d{2})", up)
        if m:
            ev["published_at"] = m.group(1)
        out[name] = ev
    return out


def apply_evidence(pl: Dict[str, Any], evidence: Dict[str, Dict[str, Any]]) -> List[str]:
    """Move episodes forward in place from receipts (never back). Returns the slugs changed."""
    changed = []
    for i, e in enumerate(pl.get("episodes") or []):
        ev = evidence.get(e["slug"])
        if not ev:
            continue
        m, _ = merge_episode(e, {**ev, "title": e.get("title", ""), "slug": e["slug"]})
        if m != e:
            pl["episodes"][i] = m
            changed.append(e["slug"])
    return changed


# ------------------------------------------------------------------ the generated table in playlists/<series>.md
def _cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_table(pl: Dict[str, Any]) -> str:
    L = [f"{MD_BEGIN} — generated from playlists/{pl.get('slug', '')}.yaml by `python3 -m khordegir playlist sync`; "
         "do not edit by hand, change one episode with `python3 -m khordegir playlist status` -->",
         "", "| # | Episode | Folder | Status | Publish slot | YouTube |", "|---|---|---|---|---|---|"]
    for n, e in enumerate(pl.get("episodes") or [], 1):
        st = e.get("status", "planned")
        if st == "published" and e.get("published_at"):
            st += f" {e['published_at']}"
        L.append(f"| {n} | {_cell(e.get('title', ''))} | `{e['slug']}` | **{st}** | {_cell(e.get('publish_at', '')) or '—'} | "
                 f"{e.get('url') or '—'} |")
    L += ["", MD_END]
    return "\n".join(L)


def update_markdown(md: Path, pl: Dict[str, Any]) -> bool:
    """Rewrite only the block between the markers. False when the file has no markers or nothing changed."""
    if not md.is_file():
        return False
    txt = md.read_text(encoding="utf-8")
    a = txt.find(MD_BEGIN)
    b = txt.find(MD_END, a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        return False
    new = txt[:a] + render_table(pl) + txt[b + len(MD_END):]
    if new == txt:
        return False
    tmp = md.with_suffix(md.suffix + ".tmp")
    tmp.write_text(new, encoding="utf-8")
    tmp.replace(md)
    return True
