"""CLI for playlists (``khordegir playlist …``), YouTube publishing (``khordegir publish``, ``khordegir youtube …``)
and the channel-aware master prompt (``khordegir prompt --context``, ``khordegir new`` from the next planned episode)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

from . import channel as chn
from . import playlists as pls


def add_parsers(sub: Any) -> None:
    p = sub.add_parser("playlist", help="Playlists (playlists/<slug>.yaml): new | list | show | add | remove | move | status | sync | check | export | compile")
    p.add_argument("--root", default=None, help="Studio root (default: found from the current folder; KHORDEGIR_ROOT)")
    ps = p.add_subparsers(dest="pl_cmd", required=True)
    a = ps.add_parser("new", help="Create a playlist")
    a.add_argument("title")
    a.add_argument("--description", default="")
    a.add_argument("--tags", default="", help="Comma-separated YouTube playlist tags")
    a.add_argument("--slug", default="")
    a.add_argument("--force", action="store_true")
    ps.add_parser("list", help="List playlists with episode counts by status")
    a = ps.add_parser("show", help="Show a playlist's episodes in order")
    a.add_argument("playlist")
    a.add_argument("--json", action="store_true")
    a = ps.add_parser("add", help="Add an episode folder (slug) or a planned working title (--title)")
    a.add_argument("playlist")
    a.add_argument("episode", nargs="?", default="", help="Episode slug = videos/<slug> (may not exist yet)")
    a.add_argument("--title", default="", help="Working title (a planned episode needs no folder)")
    a.add_argument("--status", default="", choices=("",) + pls.STATUSES)
    a.add_argument("--at", type=int, default=None, help="1-based position (default: at the end)")
    a = ps.add_parser("remove", help="Remove an episode (slug or position); a recorded / published one needs --force")
    a.add_argument("playlist")
    a.add_argument("episode")
    a.add_argument("--force", action="store_true", help="Remove it even though it is recorded / published (its link goes too)")
    a = ps.add_parser("move", help="Move an episode to a position (1…n) or up / down / first / last")
    a.add_argument("playlist")
    a.add_argument("episode")
    a.add_argument("to")
    a = ps.add_parser("status", help="Add to or advance ONE episode (planned → scripted → recorded → exported → published [--url]); "
                                     "never moves back, never touches the other episodes")
    a.add_argument("playlist")
    a.add_argument("episode")
    a.add_argument("status", choices=pls.STATUSES)
    a.add_argument("--url", default="", help="The YouTube link (published)")
    a.add_argument("--video-id", default="", help="The YouTube video id (default: read from --url)")
    a.add_argument("--publish-at", default="", help="The scheduled publish time")
    a.add_argument("--force", action="store_true", help="Allow moving the episode BACK or replacing a published link (deliberate fixes only)")
    ps.add_parser("sync", help="Write every upload receipt (videos/<slug>/youtube-upload.json) into the playlists, forward only, "
                               "and regenerate the status tables in playlists/<series>.md")
    a = ps.add_parser("check", help="Refuse a playlist change that moves an episode back or loses a link (compares with a git ref)")
    a.add_argument("--against", default="HEAD", help="Git ref to compare with (default HEAD)")
    a = ps.add_parser("export", help="YouTube-ready playlist title + description (episodes in order, links when published)")
    a.add_argument("playlist")
    a.add_argument("-o", "--out", default=None)
    a = ps.add_parser("compile", help="Join the rendered episodes into one long video (2 s dissolves, music bed, .chapters.txt)")
    a.add_argument("playlist")
    a.add_argument("--out", required=True, help="Output .mp4")
    a.add_argument("--xfade", type=float, default=2.0, help="Dissolve between episodes, seconds (default 2)")
    a.add_argument("--music", default="auto", help="auto (the channel's 'sleep' bed when the episodes have no music) | sleep | off | a track id")
    a.add_argument("--size", default="", help="WxH (default: the first episode's size)")
    a.add_argument("--crf", type=int, default=20)
    a.add_argument("--preset", default="veryfast")

    p = sub.add_parser("publish", help="Upload an episode to YouTube with every field filled (title, description, tags, thumbnail, playlist, schedule); --dry-run / --kit")
    p.add_argument("project", help="Episode folder (videos/<slug>)")
    p.add_argument("--video", default=None, help="The MP4 to upload (default: final.mp4 / newest finished export)")
    p.add_argument("--when", default=None, help='Publish time, e.g. "2026-12-23T20:00Z" (default: the next free slot in channel.yaml)')
    p.add_argument("--dry-run", action="store_true", help="Print every field and check YouTube's limits; no API call")
    p.add_argument("--kit", nargs="?", const="", default=None, metavar="FOLDER",
                   help="Write an upload kit (title.txt, description.txt, tags.txt, thumbnail.jpg, chapters.txt, schedule.txt) for a manual upload")
    p.add_argument("--json", action="store_true")
    p.add_argument("--force", action="store_true", help="Upload even if this episode / a video with this title is already on the channel")
    p.add_argument("--no-preflight", action="store_true", help="Skip the checks on the file (duration, codecs, loudness, sleep words …)")
    p.add_argument("--no-retime", action="store_true", help="Keep the chapter times as written (do not time them from the final video)")
    p.add_argument("--no-captions", action="store_true", help="Do not upload captions")
    p.add_argument("--no-wait", action="store_true", help="Do not wait for YouTube's processing check")

    p = sub.add_parser("youtube", help="YouTube: connect | import-client | fix | login | logout | whoami | status | setup | stats | retime | preflight | exports")
    ys = p.add_subparsers(dest="yt_cmd", required=True)
    a = ys.add_parser("connect", help="Connect your channel in one step: the browser opens, you press Allow. With no app setup yet "
                                      "it guides you and picks up the downloaded file from ~/Downloads by itself")
    a.add_argument("--client-secret", default=None, help="Use (and keep) this client_secret_….json first")
    a.add_argument("--other-account", action="store_true", help="Let Google show its account / Brand Account chooser")
    a.add_argument("--channel", default="", help="Channel id to use when the sign-in reaches several channels")
    a.add_argument("--no-browser", action="store_true", help="Only print the sign-in address")
    a.add_argument("--no-wait", action="store_true", help="Do not wait for the setup file to land in Downloads")
    a.add_argument("--wait", type=int, default=900, help="Seconds to watch Downloads for the setup file (default 900)")
    a.add_argument("--port", type=int, default=0)
    a = ys.add_parser("import-client", help="Import the app's Google sign-in setup: a client_secret_….json, or --id + --secret")
    a.add_argument("file", nargs="?", default=None)
    a.add_argument("--id", default="", help="The client ID (…apps.googleusercontent.com)")
    a.add_argument("--secret", default="", help="The client secret")
    a.add_argument("--no-check", action="store_true", help="Do not ask Google whether it knows this client")
    a = ys.add_parser("privacy-policy", help="Print a ready-to-paste privacy policy for your own app (Google wants its link before “Publish app”)")
    a.add_argument("--app", default="")
    a.add_argument("--channel", default="")
    a.add_argument("--email", default="")
    a = ys.add_parser("fix", help="Explain an error Google showed (e.g. client_user_mismatch) and its fix")
    a.add_argument("code", help="client_user_mismatch | access_denied | redirect_uri_mismatch | no_channel | testing_expired …")
    a = ys.add_parser("login", help="Connect YouTube (browser sign-in, loopback + PKCE); --client-secret the client_secret_….json "
                                    "(default: the saved one, else the newest client_secret*.json in ~/Downloads)")
    a.add_argument("--client-secret", default=None)
    a.add_argument("--no-browser", action="store_true", help="Only print the sign-in URL")
    a.add_argument("--port", type=int, default=0)
    ys.add_parser("logout", help="Revoke and delete the stored token")
    ys.add_parser("whoami", help="Show the connected channel")
    a = ys.add_parser("status", help="connected / needs reconnect / not set up (+ an uploaded video's processing state with --video ID)")
    a.add_argument("--video", default="", help="A video id: YouTube's processing status for it")
    a = ys.add_parser("setup", help="The one-time Google Cloud step, with direct links; --client-secret checks + saves a client file")
    a.add_argument("--client-secret", default=None)
    a = ys.add_parser("stats", help="Channel analytics: totals with trend, videos, traffic, countries, best slot, insights")
    a.add_argument("--days", type=int, default=28, choices=(7, 28, 90))
    a.add_argument("--refresh", action="store_true", help="Ignore the local cache")
    a.add_argument("--video", default="", help="Retention curve for one video id")
    a.add_argument("--json", action="store_true")
    a = ys.add_parser("retime", help="Time chapters + captions from the final video (writes out/youtube/chapters.json, captions.srt/.vtt)")
    a.add_argument("project")
    a.add_argument("--video", default=None)
    a.add_argument("--no-asr", action="store_true")
    a = ys.add_parser("preflight", help="Pre-flight checks on the file that would be uploaded")
    a.add_argument("project")
    a.add_argument("--video", default=None)
    a = ys.add_parser("exports", help="The exports of an episode (newest first) — any can be uploaded with publish --video")
    a.add_argument("project")
    a.add_argument("--json", action="store_true")


def yt_id(url: str) -> str:
    """The 11-character video id in a youtu.be / watch?v= / shorts/ link ('' when there is none)."""
    import re
    m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else ""


def _counts(pl: dict) -> str:
    c = {s: 0 for s in pls.STATUSES}
    for e in pl.get("episodes") or []:
        c[e["status"]] = c.get(e["status"], 0) + 1
    return " · ".join(f"{v} {k}" for k, v in c.items() if v) or "empty"


def _show(pl: dict, root: Path) -> None:
    print(f"{pl['title']}  [{pl['slug']}]" + (f"  youtube:{pl['youtube_playlist_id']}" if pl.get("youtube_playlist_id") else ""))
    for n, e in enumerate(pl["episodes"], 1):
        has = "folder" if (root / "videos" / e["slug"]).is_dir() else "no folder"
        extra = f"  {e['url']}" if e.get("url") else ""
        extra += f"  publishes {e['publish_at']}" if e.get("publish_at") else ""
        print(f"  {n}. [{e['status']:<9}] {e['title']}  ({e['slug']}, {has}){extra}")


def playlist_cmd(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else chn.find_root()
    c = args.pl_cmd
    try:
        if c == "new":
            pl = pls.new(args.title, args.description, [t.strip() for t in args.tags.split(",") if t.strip()], args.slug, root, args.force)
            print(f"✓ playlists/{pl['slug']}.yaml")
            return 0
        if c == "list":
            for pl in pls.list_all(root):
                print(f"{pl['slug']:<32} {pl['title']:<50} {len(pl['episodes'])} episode(s): {_counts(pl)}"
                      + (f"  ✗ {pl['error']}" if pl.get("error") else ""))
            return 0
        if c == "show":
            pl = pls.load(args.playlist, root)
            if args.json:
                print(json.dumps(pl, ensure_ascii=False, indent=1))
            else:
                _show(pl, root)
            return 0
        if c == "add":
            if not args.episode and not args.title:
                print("add: give an episode slug or --title")
                return 2
            pl = pls.add(args.playlist, args.episode, args.title, args.status, args.at, root)
        elif c == "remove":
            pl = pls.remove(args.playlist, args.episode, root, force=args.force)
        elif c == "move":
            pl = pls.move(args.playlist, args.episode, args.to, root)
        elif c == "status":
            vid = args.video_id or yt_id(args.url)
            pl = pls.set_status(args.playlist, args.episode, args.status, args.url, root, force=args.force,
                                video_id=vid, publish_at=args.publish_at)
        elif c == "sync":
            for slug, moved in pls.sync(root).items():
                print(f"{slug}: " + (", ".join(moved) + " → from upload receipts" if moved else "up to date"))
            return 0
        elif c == "check":
            bad = pls.check(root, args.against)
            for b in bad:
                print("✗ " + b)
            print("✓ no episode moved back, no link lost" if not bad else f"{len(bad)} problem(s) — restore them before committing")
            return 1 if bad else 0
        elif c == "export":
            txt = pls.export_text(args.playlist, root)
            if args.out:
                Path(args.out).write_text(txt, encoding="utf-8")
                print(f"✓ {args.out}")
            else:
                print(txt, end="")
            return 0
        elif c == "compile":
            res = pls.compile_playlist(args.playlist, args.out, root, args.xfade, args.music, args.size, crf=args.crf,
                                       preset=args.preset, log=lambda m: print(m, flush=True))
            print(f"✓ {res['out']}  ({pls.fmt_ts(res['duration'], res['duration'] >= 3600)}, {len(res['episodes'])} episode(s))")
            print(f"  chapters → {res['chapters_file']}")
            for ln in res["chapters"]:
                print("   " + ln)
            if res.get("music_credits"):
                print(f"  music credits → {res['music_credits']}")
            return 0
        else:
            return 2
        for w in pls.LAST_WARNINGS:
            print("⚠ " + w)
        _show(pl, root)
        return 0
    except (FileNotFoundError, FileExistsError, ValueError, RuntimeError) as e:
        print(f"playlist {c}: {e}")
        return 1


PUBLISH_STAGES = [("timing", "Time chapters + captions"), ("preflight", "Pre-flight"), ("checks", "Duplicate + slot check"),
                  ("upload", "Upload"), ("captions", "Captions"), ("thumbnail", "Thumbnail"), ("playlist", "Playlist"),
                  ("schedule", "Schedule"), ("processing", "YouTube processing")]
_STAGE_WEIGHT = {"upload": 85.0}  # the upload is nearly all of the time; the other stages share the rest


def _mb(n: float) -> str:
    return f"{n / 1048576:.1f} MB"


def _hms(s: float) -> str:
    s = int(round(s))
    h, m, x = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{x:02d}" if h else f"{m}:{x:02d}"


class _PublishReporter:
    """Publish progress on stdout: plain lines in a terminal (exact %, MB, speed, ETA, retries), plus ``@@kh`` snapshot
    lines when the Studio runs this as a step of Export → Upload + schedule (KHORDEGIR_PROGRESS=1), so its job panel
    shows every publish stage and the live upload numbers."""

    def __init__(self) -> None:
        import os
        import time
        self.kh = os.environ.get("KHORDEGIR_PROGRESS") == "1"
        self.cur = ""
        self.done: List[str] = []
        self.up: dict = {}
        self.t0 = time.time()
        self._last_print = 0.0
        self._last_state = ""

    def _overall(self) -> float:
        other = (100.0 - _STAGE_WEIGHT["upload"]) / (len(PUBLISH_STAGES) - 1)
        tot = 0.0
        for k, _ in PUBLISH_STAGES:
            w = _STAGE_WEIGHT.get(k, other)
            if k in self.done:
                tot += w
            elif k == self.cur and k == "upload" and self.up.get("pct") is not None:
                tot += w * float(self.up["pct"]) / 100.0
        return round(min(100.0, tot), 2)

    def _emit(self) -> None:
        if not self.kh:
            return
        import time
        from . import steps as stp
        steps = []
        for k, label in PUBLISH_STAGES:
            st = "done" if k in self.done else "running" if k == self.cur else "pending"
            row = {"name": k, "label": label, "status": st}
            if k == "upload" and k == self.cur and self.up:
                row["pct"], row["note"] = self.up.get("pct"), self._note()
            steps.append(row)
        snap = {"steps": steps, "overall": self._overall(), "eta": self.up.get("eta") if self.cur == "upload" else None}
        ev = {"ev": "progress", "snapshot": snap, "step": self.cur, "label": dict(PUBLISH_STAGES).get(self.cur, self.cur),
              "overall": snap["overall"], "eta": snap["eta"], "elapsed": round(time.time() - self.t0, 1)}
        if self.cur == "upload" and self.up:
            ev.update(done=self.up.get("sent"), total=self.up.get("size"), unit="B", pct=self.up.get("pct"),
                      rate=self.up.get("rate"), rate_unit="B/s", note=self._note())
            if self.up.get("session"):  # only under the background uploader (KHORDEGIR_UPLOAD_JOB): it keeps it private
                ev["session"] = self.up["session"]
        print(stp.PROGRESS_PREFIX + json.dumps(ev, ensure_ascii=False, default=str), flush=True)

    def _note(self) -> str:
        u = self.up
        if not u:
            return ""
        t = f"{u.get('pct', 0):.2f}% · {_mb(u.get('sent', 0))} of {_mb(u.get('size', 0))}"
        if u.get("state") == "retrying":
            return t + " · ⚠ " + (u.get("note") or "reconnecting")
        if u.get("rate"):
            t += " · " + __import__("khordegir.net", fromlist=["fmt_rate"]).fmt_rate(u["rate"])
        if u.get("eta") is not None:
            t += f" · {_hms(u['eta'])} left"
        return t

    def stage(self, name: str) -> None:
        names = [k for k, _ in PUBLISH_STAGES]
        upto = len(names) if name == "done" else names.index(name) if name in names else 0
        self.done = names[:upto]          # stages skipped on the way (e.g. timing already done) count as done
        self.cur = "" if name == "done" else name
        self._emit()

    def detail(self, d: dict) -> None:
        import time
        self.up = d
        now = time.time()
        if not self.kh and (now - self._last_print >= 2 or d.get("state") != self._last_state or d.get("pct") == 100):
            print("  upload " + self._note(), flush=True)
            self._last_print = now
        self._last_state = d.get("state", "")
        self._emit()


def publish_cmd(args: argparse.Namespace) -> int:
    from . import youtube as yt
    from . import youtube_preflight as pf
    try:
        if args.kit is not None:
            res = yt.write_kit(args.project, args.kit or None, args.video, args.when)
            print(yt.format_dry_run(res["meta"]))
            print(f"\n✓ upload kit: {res['kit']}  ({', '.join(res['files'])})")
            return 0
        if args.dry_run:
            res = yt.publish(args.project, args.video, args.when, dry_run=True, preflight=not args.no_preflight)
            if args.json:
                print(json.dumps({"meta": res["meta"], "preflight": res.get("preflight")}, ensure_ascii=False, indent=1))
            else:
                print(yt.format_dry_run(res["meta"]))
                if res.get("preflight"):
                    print("\n" + pf.format_text(res["preflight"]))
            return 0 if res["ok"] else 1
        rep = _PublishReporter()
        res = yt.publish(args.project, args.video, args.when, log=lambda m: print(m, flush=True),
                         progress=None, force=args.force,
                         preflight=not args.no_preflight, timing=not args.no_retime, captions=not args.no_captions,
                         wait=not args.no_wait, stage=rep.stage, detail=rep.detail)
        rep.stage("done")
        print(json.dumps({k: v for k, v in res.items() if k not in ("meta", "preflight")}, ensure_ascii=False, indent=1) if args.json
              else f"✓ {res['url']}" + "".join(f"\n⚠ {w}" for w in res.get("warnings") or []))
        return 0
    except (yt.YouTubeError, FileNotFoundError, ValueError) as e:
        print(f"publish: {e}")
        return 1


def _print_problem(p: dict) -> None:
    print(f"✗ {p['title']}: {p['message']}")
    fx = p.get("fix") or {}
    if fx.get("url"):
        print(f"  {fx.get('label', 'Fix it')}: {fx['url']}")
    for i, st in enumerate(fx.get("steps") or [], 1):
        print(f"   {i}. {st}")
    nxt = {"reconnect": "then run: python3 -m khordegir youtube connect",
           "reconnect_other": "then run: python3 -m khordegir youtube connect --other-account",
           "import": "then run: python3 -m khordegir youtube import-client <file> (or --id … --secret …)",
           "setup": "then run: python3 -m khordegir youtube import-client <the new file>, and connect again"}
    a = fx.get("then") or fx.get("action")
    if a in nxt:
        print("  " + nxt[a])


def _ask(q: str, default: bool = True) -> bool:
    import sys
    if not sys.stdin or not sys.stdin.isatty():
        return False
    try:
        ans = input(q + (" [Y/n] " if default else " [y/N] ")).strip().lower()
    except EOFError:
        return False
    return default if not ans else ans.startswith("y")


def _yt_connect(args: argparse.Namespace) -> int:
    """`youtube connect`: the Studio's one button, in a terminal."""
    import time as _t
    from . import youtube as yt
    from . import youtube_fix as yf
    from . import youtube_setup as ys
    if args.client_secret:
        r = ys.save_client(Path(args.client_secret).expanduser().read_text(encoding="utf-8"), probe=True)
        print(f"✓ setup file added ({r.get('note', 'looks right')})")
    if not yt.has_client():
        found = [f for f in ys.find_client_files() if f["ok"]]
        if found:
            ys.save_client(Path(found[0]["path"]).read_text(encoding="utf-8"), probe=True)
            print(f"✓ found your setup file in Downloads: {found[0]['name']}")
        else:
            print("First time on this computer: make your app on Google once (about 5 minutes).")
            print(ys.PUBLISH_NEEDS.replace("press “Copy privacy policy text”", "run `python3 -m khordegir youtube privacy-policy`"))
            for i, st in enumerate(ys.steps(), 1):
                print(f"{i}. {st['title']}" + (f"\n   {st['url']}" if st["url"] else ""))
                for d in st["do"]:
                    print(f"   - {d}")
            if args.no_wait:
                print("Then run this again (or: python3 -m khordegir youtube import-client <file>).")
                return 1
            print(f"\nWatching ~/Downloads for the file (up to {args.wait // 60} min, Ctrl+C to stop)…")
            since, t0 = _t.time(), _t.time()
            while True:
                w = ys.watch_downloads(since)
                if w.get("imported"):
                    print(f"✓ found {w['found']['name']} — added")
                    break
                if w.get("error"):
                    print(f"✗ {w['found']['name'] if w.get('found') else 'file'}: {w['error']}")
                    since = _t.time()
                if _t.time() - t0 > args.wait:
                    print("No file arrived. Run this again when you have it.")
                    return 1
                _t.sleep(WATCH_EVERY)
            print(f"Now turn on YouTube for your app (one click): {yf.enable_apis_url(yt.client_info()['project_id'])}")
    other = bool(args.other_account)
    for attempt in range(2):
        try:
            me = yt.login(open_browser=not args.no_browser, port=args.port, select_account=other,
                          log=lambda m: print(m.replace("Open this page", "Your browser opens Google's page")))
            break
        except yt.YouTubeError as e:
            p = yf.from_error(e, project=yt.client_info()["project_id"])
            _print_problem(p)
            if getattr(e, "code", "") == "timeout":
                print("  If Google showed an error page instead (e.g. “restricted to personal use only”), run: "
                      "python3 -m khordegir youtube fix client_user_mismatch")
            if p["fix"].get("action") == "reconnect_other" and not attempt and _ask("Choose a different account / Brand Account now?"):
                other = True
                continue
            return 1
    if me.get("channels") and len(me["channels"]) > 1:
        chans = me["channels"]
        pick = args.channel
        if not pick:
            for i, ch in enumerate(chans, 1):
                print(f"  {i}. {ch['title']}  {ch.get('custom_url', '')}  ({ch['channel_id']})")
            import sys
            if sys.stdin and sys.stdin.isatty():
                try:
                    n = int(input("Which channel? [1] ").strip() or "1")
                    pick = chans[max(1, min(n, len(chans))) - 1]["channel_id"]
                except (ValueError, EOFError):
                    pick = chans[0]["channel_id"]
            else:
                print("Several channels: choose with --channel <id>; using the first for now.")
                pick = chans[0]["channel_id"]
        me = yt.select_channel(pick)
    off = yt.check_services()
    print(f"✓ connected: '{me['title']}' ({me['channel_id']}) — you stay connected")
    if off:
        _print_problem(yf.diagnose("api_disabled", api_project=off.get("project", ""), fix_url=off.get("fix_url", ""), name=off.get("name", "")))
    st = yt.connection_status()
    if st.get("problem") and st["problem"]["code"] == "testing_expiry_soon":
        _print_problem(st["problem"])
    return 0


WATCH_EVERY = 2.0


def youtube_cmd(args: argparse.Namespace) -> int:
    from . import youtube as yt
    try:
        c = args.yt_cmd
        if c == "connect":
            return _yt_connect(args)
        if c == "import-client":
            from . import youtube_setup as ys
            if args.id or args.secret:
                r = ys.import_values(args.id, args.secret, probe=not args.no_check)
            elif args.file:
                r = ys.save_client(Path(args.file).expanduser().read_text(encoding="utf-8"), probe=not args.no_check)
            else:
                print("youtube import-client: give the file, or --id and --secret")
                return 1
            print(f"✓ setup imported ({r.get('note', 'looks right')}) — now run: python3 -m khordegir youtube connect")
            return 0
        if c == "privacy-policy":
            from . import youtube_setup as ys
            print(ys.privacy_policy(app=args.app, channel=args.channel, email=args.email))
            print("Publish it as a Google Doc:")
            for i, st in enumerate(ys.GOOGLE_DOC_STEPS, 1):
                print(f"  {i}. {st}")
            return 0
        if c == "fix":
            from . import youtube_fix as yf
            _print_problem(yf.diagnose(args.code, project=yt.client_info()["project_id"]))
            return 0
        if c == "login":
            from . import youtube_setup as ys
            cs = args.client_secret
            if not cs and not yt.has_client():
                found = [f for f in ys.find_client_files() if f["ok"]]
                if not found:
                    print("youtube login: no client file yet — run `python3 -m khordegir youtube setup` for the 3-minute Google Cloud step")
                    return 1
                cs = found[0]["path"]
                print(f"using {cs}")
            me = yt.login(cs, open_browser=not args.no_browser, port=args.port)
            print(f"✓ connected: '{me['title']}' ({me['channel_id']}) — the sign-in is stored privately in {yt.config_dir()}")
        elif c == "logout":
            print("✓ disconnected (token revoked and deleted)" if yt.logout() else "not connected")
        elif c == "whoami":
            me = yt.whoami(refresh=True)
            print(f"{me['title']}  ({me['channel_id']}{', ' + me['custom_url'] if me.get('custom_url') else ''})")
        elif c == "status":
            if args.video:
                print(json.dumps(yt.processing_status(args.video), ensure_ascii=False, indent=1))
                return 0
            st = yt.connection_status(verify=True)
            print(f"YouTube: {st['label']}" + (f" — {st['title']}" if st.get("title") else ""))
            if st.get("message"):
                print("  " + st["message"])
            return 0 if st["state"] == "connected" else 1
        elif c == "setup":
            from . import youtube_setup as ys
            if args.client_secret:
                r = ys.save_client(Path(args.client_secret).expanduser().read_text(encoding="utf-8"), probe=True)
                print(f"✓ client file saved ({r.get('note', 'looks right')}) — now run `python3 -m khordegir youtube login`")
                return 0
            for i, s in enumerate(ys.STEPS, 1):
                print(f"{i}. {s['title']}" + (f"\n   {s['url']}" if s["url"] else ""))
                for d in s["do"]:
                    print(f"   - {d}")
            alt = ys.ALTERNATIVE
            print(f"\n{alt['title']}:")
            for s in alt["steps"]:
                print(f"   - {s['title']}: {s['url']}")
            print("   " + alt["note"])
            found = ys.find_client_files()
            if found:
                print("\nFound in Downloads: " + ", ".join(f["name"] + ("" if f["ok"] else f" ({f['problem']})") for f in found))
        elif c == "stats":
            from . import youtube_analytics as ya
            if args.video:
                r = ya.retention(args.video, refresh=args.refresh)
                print(json.dumps(r, ensure_ascii=False, indent=1) if args.json else ya.format_retention(r))
                return 0
            rep = ya.report(days=args.days, refresh=args.refresh, root=chn.find_root())
            print(json.dumps(rep, ensure_ascii=False, indent=1) if args.json else ya.format_text(rep))
        elif c == "retime":
            from . import youtube_timing as tim
            folder = Path(args.project).resolve()
            v = Path(args.video).resolve() if args.video else pls.find_render(folder)
            if not v:
                print("youtube retime: no finished video in this episode")
                return 1
            r = tim.build(folder, v, use_asr=not args.no_asr)
            print(f"timed by {r['method']} · {r['cues']} caption cues → {r['srt']}")
            for ln in r["chapters"]:
                print("  " + ln)
            for n in r["notes"]:
                print("  ⚠ " + n)
        elif c == "preflight":
            from . import youtube_preflight as pf
            meta = yt.gather(args.project, args.video)
            res = pf.run(meta, chn.load(chn.find_root(Path(args.project))), Path(meta["captions"]) if meta.get("captions") else None)
            print(pf.format_text(res))
            return 0 if res["ok"] else 1
        elif c == "exports":
            from . import exports as ex
            items = ex.list_exports(Path(args.project))
            if args.json:
                print(json.dumps(items, ensure_ascii=False, indent=1))
            else:
                for e in items:
                    print(ex.describe(e))
                if not items:
                    print("no exports yet")
        return 0
    except (yt.YouTubeError, OSError, ValueError) as e:
        print(f"youtube {args.yt_cmd}: {e}")
        return 1


# ------------------------------------------------------------------ master prompt with channel + playlist context
def new_from_plan(args: argparse.Namespace) -> Optional[int]:
    """`khordegir new` with no --from: write videos/<next planned slug>/PROMPT.md (master prompt + channel/playlist
    context + the episode's working title) and tell the user what to do next. Returns None when --from was given."""
    if getattr(args, "src", None):
        return None
    from . import catalog as cat
    root = chn.find_root(Path(args.videos).resolve().parent if args.videos else None)
    nxt = pls.next_planned(root, getattr(args, "playlist", "") or "")
    if args.name:
        hit = pls.find_episode(args.name, root)
        nxt = ({"playlist": hit[0]["playlist"], "position": hit[0]["index"] + 1, **hit[0]["episode"]} if hit else
               {"slug": args.name, "title": args.name.replace("-", " "), "playlist": "", "position": None})
    if not nxt:
        print("new: no planned episode left in playlists/ — add one (`khordegir playlist add <playlist> --title …`) or give --from package.md")
        return 1
    pdir = Path(args.videos) / nxt["slug"]
    pdir.mkdir(parents=True, exist_ok=True)
    prompt = cat.prompt_with_context(root=root, episode=nxt)
    (pdir / "PROMPT.md").write_text(prompt, encoding="utf-8")
    print(f"new: {nxt['title']}" + (f"  (episode {nxt['position']} of {nxt['playlist']})" if nxt.get("playlist") else ""))
    print(f"  wrote {pdir / 'PROMPT.md'} — the master prompt with the channel profile, playlist and this topic filled in")
    print("  next: paste it into Google AI Studio, save the whole answer as package.md, then")
    print(f"        python3 -m khordegir new {nxt['slug']} --from package.md")
    return 0
