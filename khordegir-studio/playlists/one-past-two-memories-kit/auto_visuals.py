# -*- coding: utf-8 -*-
"""One Past, Two Memories — automatic camera for an episode (calm cinema engine): from a short per-beat picture list, build
2–3 shots per beat so the picture changes every ~7–15 s, one slow move per shot, never the same move twice in a row,
chapter cards with a dip to warm black, rotating gentle transitions. An episode's process/visuals.py calls `build()`."""
import math
import re
from pathlib import Path

ROTATION = ["push-in", "pan-left", "drift-right", "pull-out", "tilt-up", "pan-right", "drift-left", "tilt-down"]
TRANS = ["dissolve", "warm-dissolve", "blur-dissolve", "push-dissolve"]
PAUSE = re.compile(r"\[pause\s*(\d+(?:\.\d+)?)\s*s\]", re.I)


def _secs(say, wpm=145.0):
    return len(PAUSE.sub(" ", say).split()) / wpm * 60 + sum(float(x) for x in PAUSE.findall(say)) + 0.4


def build(vdir: Path, beats, plan, cards):
    """plan: beat number -> (list of picture names or (name, move, focus) tuples, ambient type).
    cards: beat number -> (roman, title). Returns the V dict gen_en.py expects."""
    hd = vdir / "img" / "hd"
    V, last, k = {}, None, 0
    for i, (_act, _tpl, say, _f) in enumerate(beats, start=1):
        pics, amb = plan[i]
        dur = _secs(say)
        n = max(1, min(len(pics), 3, math.ceil(dur / 13.5)))
        while n > 1 and dur / n < 7.2:
            n -= 1
        shots = []
        for p in pics[:n]:
            name, move, focus = (p if isinstance(p, tuple) else (p, None, (50, 50)))
            if move is None or move == last:
                while ROTATION[k % len(ROTATION)] == last:
                    k += 1
                move = ROTATION[k % len(ROTATION)]
                k += 1
            ref = f"img/hd/{name}.jpg" if (hd / f"{name}.jpg").is_file() and not move.startswith("tilt") else f"img/{name}.jpg"
            if name.endswith(".webm"):
                ref = name
            shots.append({("video" if ref.endswith(".webm") else "photo"): ref, "move": move, "focus": list(focus)})
            last = move
        v = {"shots": shots, "ambient": [{"type": amb, "amount": 0.4 if amb in ("candle", "mist") else 0.45}]}
        if i in cards:
            v["card"] = cards[i]
        else:
            v["transition"] = TRANS[i % len(TRANS)]
        V[i] = v
    return V
