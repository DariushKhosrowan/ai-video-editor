"""Realistic jobs for the Jobs window (browser tests and screenshots): a running export, a background upload with
bytes, a queued export, a finished export, a failed one."""
from __future__ import annotations

import time
from typing import Any, Dict


def _job(jid: str, title: str, state: str, **kw: Any) -> Dict[str, Any]:
    now = time.time()
    steps = kw.pop("steps", [{"label": "Finish → MP4", "args": ["finish", "take.mp4"]}])
    step = kw.pop("step", 1)
    j = {"id": jid, "args": [s["args"] for s in steps], "status": "running" if state in ("running", "queued") else state,
         "output": kw.pop("output", ""), "code": None, "started": now - kw.pop("ago", 300), "step": step,
         "steps": len(steps), "label": steps[min(len(steps), step) - 1]["label"], "results": kw.pop("results", []),
         "chain": kw.pop("chain", [{"label": s["label"], "status": "running"} for s in steps]), "inner": kw.pop("inner", None),
         "progress": kw.pop("progress", None), "title": title, "spec": {"steps": steps, "cwd": "/tmp", "extra": {}, "title": title},
         "export": kw.pop("export", {})}
    j.update(kw)
    return j


def fill(jobs: Any) -> None:
    now = time.time()
    log = "\n".join([
        "project: medieval-monastery-day-en (from the take's sidecar)",
        "── step 1/5 · Check the recorded picture ──",
        "picture: ok — the recording stage confirmed this project",
        "── step 2/5 · Podcast voice clean-up ──",
        "voice: kept from the cache (Podcast voice v3 · −16.0 LUFS)",
        "── step 3/5 · Re-render the slides crisp ──",
        "beat 41/76 · frame 1230/2280 · 54 fps",
    ])
    a = _job("studio-a1", "Export medieval-monastery-day-en", "running", ago=412, step=1,
             steps=[{"label": "Finish → MP4 (slides re-rendered crisp)", "args": ["finish", "t"], "required": True},
                    {"label": "Contact sheet + slides PDF", "args": ["stills", "p"]},
                    {"label": "Upload + schedule on YouTube", "args": ["publish", "p"]}],
             chain=[{"label": "Finish → MP4 (slides re-rendered crisp)", "status": "running"},
                    {"label": "Contact sheet + slides PDF", "status": "pending"},
                    {"label": "Upload + schedule on YouTube", "status": "pending"}],
             inner={"steps": [{"name": "picture", "label": "Check the recorded picture", "status": "done", "seconds": 1.2},
                              {"name": "voice", "label": "Podcast voice clean-up", "status": "done", "seconds": 0.4, "skipped": True},
                              {"name": "visuals", "label": "Re-render the slides crisp", "status": "running", "pct": 54.0,
                               "note": "beat 41 (41/76) · frame 1230/2280"},
                              {"name": "mux", "label": "Encode the MP4 with logo", "status": "pending"},
                              {"name": "music", "label": "Background music", "status": "pending"}],
                    "overall": 47.0, "eta": 388},
             progress={"ev": "progress", "step": "visuals", "pct": 54.0, "rate": 54.2, "rate_unit": "fps", "eta": 388, "done": 1230, "total": 2280, "unit": "frames"},
             output=log, export={"projectName": "medieval-monastery-day-en", "projectTitle": "A Day in a Medieval Monastery",
                                  "outName": "monastery-ep3-final.mp4", "out": "/home/you/KhordegirStudio/videos/medieval-monastery-day-en/recordings/monastery-ep3-final.mp4",
                                  "recording": "take-20261223-193546.webm", "folder": "/home/you/KhordegirStudio/videos/medieval-monastery-day-en/recordings"},
             detached={"worker": "ex-4f1c2a9b7d10", "kind": "export"}, worker={"id": "ex-4f1c2a9b7d10", "state": "running"})
    b = _job("studio-b2", "Export herod-last-order", "running", ago=1900, step=2,
             steps=[{"label": "Finish → MP4", "args": ["finish", "t"]}, {"label": "Upload + schedule on YouTube", "args": ["publish", "p"]}],
             chain=[{"label": "Finish → MP4", "status": "done"}, {"label": "Upload + schedule on YouTube", "status": "running"}],
             results=[{"label": "Finish → MP4", "code": 0}],
             inner={"steps": [{"name": "preflight", "label": "Pre-flight", "status": "done", "seconds": 2},
                              {"name": "upload", "label": "Upload", "status": "running", "pct": 63.0, "note": "1.21 GB of 1.92 GB · 4.8 MB/s"},
                              {"name": "captions", "label": "Captions", "status": "pending"},
                              {"name": "thumbnail", "label": "Thumbnail", "status": "pending"},
                              {"name": "schedule", "label": "Schedule Fri 18:00", "status": "pending"}], "overall": 81.0, "eta": 151},
             progress={"ev": "progress", "step": "upload", "pct": 63.0, "rate": 5033164.8, "rate_unit": "B/s", "eta": 151,
                       "done": 1299227607, "total": 2061584302, "unit": "B"},
             output="↗ handed to the background uploader (up-91be20c4aa01)\n— run 2 · attempt 2 —\nresuming at byte 812 646 400 of 2 061 584 302\n",
             export={"projectName": "herod-last-order", "projectTitle": "King Herod's Last Order", "outName": "herod-final.mp4",
                     "out": "/home/you/KhordegirStudio/videos/herod-last-order/recordings/herod-final.mp4"},
             detached={"worker": "up-91be20c4aa01", "kind": "upload"}, worker={"id": "up-91be20c4aa01", "state": "running", "attempts": 1})
    c = _job("studio-c3", "Export riemann-hypothesis", "queued", ago=60,
             export={"projectName": "riemann-hypothesis", "outName": "riemann-final.mp4", "out": "/home/you/v/riemann-final.mp4"},
             detached={"worker": "ex-77aa", "kind": "export"}, worker={"id": "ex-77aa", "state": "queued", "position": 1},
             chain=[{"label": "Finish → MP4", "status": "queued"}])
    d = _job("studio-d4", "Export christmas-visuals", "done", ago=5400, finished=now - 3100, code=0,
             chain=[{"label": "Finish → MP4", "status": "done"}], results=[{"label": "Finish → MP4", "code": 0}],
             export={"projectName": "christmas-visuals", "outName": "christmas-final.mp4", "out": "/home/you/v/christmas-final.mp4"})
    e = _job("studio-e5", "Export calm-15min", "failed", ago=7200, finished=now - 6800, code=1,
             chain=[{"label": "Finish → MP4", "status": "failed"}],
             inner={"steps": [{"name": "picture", "label": "Check the recorded picture", "status": "done", "seconds": 1},
                              {"name": "music", "label": "Background music", "status": "failed", "error": "ffmpeg music mix failed: no such file strain.mp3",
                               "hint": "pick another track in Export → Music, then Resume"}]},
             output="✗ Background music: ffmpeg music mix failed\n  fix: pick another track in Export → Music, then Resume\n",
             export={"projectName": "calm-15min", "outName": "calm-final.mp4", "out": "/home/you/v/calm-final.mp4"})
    for j in (a, b, c, d, e):
        jobs.jobs[j["id"]] = j
