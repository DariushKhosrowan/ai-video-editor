"""Vertical Shorts from a project's beat ranges — RESUMABLE (steps.py).

    python3 -m khordegir shorts videos/<slug>                 # every short in metadata.json → out/shorts/short-N.mp4
    python3 -m khordegir shorts videos/<slug> --short 2       # only the second one
    python3 -m khordegir shorts videos/<slug> --restart | --only short-2

The shorts are the ``shorts`` list of ``metadata.json`` (``{"beats": [first, last], "title", "hook_caption"}``).
Steps: ``clips-N`` renders the beats of short N as 9:16 slide clips (``render_project`` — itself resumable per clip, so
a crash keeps every finished clip), then ``short-N`` joins them into ``out/shorts/short-N.mp4`` and writes
``short-N.txt`` (title, hook caption, beats) for the upload. An edited beat re-renders only its own clip and re-joins
only the shorts that contain it.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import steps as stp


def load_shorts(pdir: Path) -> List[Dict[str, Any]]:
    f = pdir / "metadata.json"
    if not f.is_file():
        raise FileNotFoundError(f"{f} — the shorts are listed in metadata.json (\"shorts\": [{{\"beats\": [1, 9]}}])")
    data = json.loads(f.read_text(encoding="utf-8"))
    sh = data.get("shorts") or (data.get("youtube") or {}).get("shorts") or []
    out = []
    for i, s in enumerate(sh, 1):
        b = s.get("beats") if isinstance(s, dict) else None
        if not (isinstance(b, list) and len(b) == 2 and all(isinstance(x, int) for x in b) and b[0] <= b[1]):
            raise ValueError(f"metadata.json: short {i} needs \"beats\": [first, last]")
        out.append(dict(s, n=i))
    return out


def make_shorts(project: str | Path, *, which: Optional[List[int]] = None, fmt: str = "9:16", fps: int = 30,
                end_frame: Optional[int] = None, resume: bool = True, only: Optional[str] = None,
                log: Optional[Callable[[str], None]] = None, progress: Optional[Callable[[Dict[str, Any]], None]] = None,
                argv: Optional[List[str]] = None) -> Dict[str, Any]:
    from .render import render_project
    pdir = Path(project).resolve()
    shorts = [s for s in load_shorts(pdir) if not which or s["n"] in which]
    if not shorts:
        raise ValueError("no shorts to make (metadata.json has none, or --short picked none)")
    out = pdir / "out" / "shorts"
    clips_dir = out / "clips"
    yml = next((pdir / n for n in ("video.yaml", "video.yml") if (pdir / n).is_file()), None)
    say = log or (lambda m: None)
    job = stp.Job(f"shorts-{pdir.name}", out, kind="shorts", title=f"Shorts · {pdir.name}", log=say, progress=progress,
                  argv=argv, parallel=1)

    def clips(ctx: stp.Ctx, s: Dict[str, Any]) -> Dict[str, Any]:
        beats = list(range(s["beats"][0], s["beats"][1] + 1))

        def prog(ev: Dict[str, Any]) -> None:
            if ev.get("ev") == "progress" and ev.get("overall") is not None:
                ctx.progress(float(ev["overall"]), 100.0, "%", ev.get("rate"), ev.get("rate_unit") or "", ev.get("label", ""))
        res = render_project(pdir, formats=[fmt], fps=fps, out_dir=clips_dir, slide_filter=beats, end_frame=end_frame,
                             progress=prog, progress_log=ctx.log, resume=True)
        files = [r for r in res["rendered"] if Path(r).is_file()]
        if len(files) != len(beats):
            raise RuntimeError(f"short {s['n']}: {len(files)} of {len(beats)} clips were rendered")
        # the clips' content signatures: a re-rendered (edited) beat changes this result, so its short is joined again
        return {"clips": [Path(f).name for f in files], "sigs": [stp.file_sig(Path(f))["hash"] for f in files]}

    def join(ctx: stp.Ctx, s: Dict[str, Any]) -> Dict[str, Any]:
        ff = shutil.which("ffmpeg")
        if not ff:
            raise RuntimeError("ffmpeg not found")
        names = (ctx.result(f"clips-{s['n']}") or {}).get("clips") or []
        lst = ctx.checkpoint_dir() / f"list-{s['n']}.txt"
        lst.write_text("".join(f"file '{(clips_dir / n).as_posix()}'\n" for n in names), encoding="utf-8")
        stp.run_ffmpeg([ff, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        "-movflags", "+faststart", str(ctx.out("mp4"))],
                       progress=lambda d, t=None, *a: ctx.progress(d, t, "s", None, "", f"short {s['n']}"))
        ctx.out("txt").write_text(f"{s.get('title') or ''}\nHook caption: {s.get('hook_caption') or ''}\n"
                                  f"Beats {s['beats'][0]}–{s['beats'][1]} of {pdir.name}\n", encoding="utf-8")
        return {"mp4": str(out / f"short-{s['n']}.mp4")}

    for s in shorts:
        n = s["n"]
        job.add(stp.Step(f"clips-{n}", (lambda ctx, s=s: clips(ctx, s)), label=f"Short {n}: render beats {s['beats'][0]}–{s['beats'][1]} ({fmt})",
                         inputs=[yml] if yml else [], options={"beats": s["beats"], "fmt": fmt, "fps": fps, "ef": end_frame},
                         retries=1, weight=10.0))
        job.add(stp.Step(f"short-{n}", (lambda ctx, s=s: join(ctx, s)), label=f"Short {n}: join → short-{n}.mp4", deps=[f"clips-{n}"],
                         outputs={"mp4": out / f"short-{n}.mp4", "txt": out / f"short-{n}.txt"}, final=("mp4", "txt"),
                         options={"title": s.get("title"), "hook": s.get("hook_caption")}, retries=0, weight=1.0))
    # clips-N has no output of its own (render_project keeps the clips): force it so a deleted clip is re-rendered;
    # render_project then keeps every intact clip, so nothing finished is redone.
    job.run(resume=resume, only=only, force=[f"clips-{s['n']}" for s in shorts] if not only else ())
    return {"job": job.id, "shorts": [str(out / f"short-{s['n']}.mp4") for s in shorts]}
