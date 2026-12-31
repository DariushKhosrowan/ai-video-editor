"""Every beat of the round-two history examples ends a theme hold before its slide ends.

``Stage.load`` makes a clip last ``max(duration, last timeline tween + theme clip.hold)``. A territory change (with
its highlight), a battle phase card, an event or a camera keyframe ending later than ``duration - hold`` stretches the
rendered clip past the slide's declared duration — the first renders of history-territories (24.4 s / 18.8 s for
24 / 18 s slides) and history-battle-phases (38.2 s for 36 s) did exactly that. Python-side estimate of the timeline
end; since Phase 2.4 lint checks it too (history/timing.py, exact: tests/test_history_export.py)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from khordegir.history import battle as B
from khordegir.history import choreo as CH
from khordegir.history import territories as T

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("history-territories", "history-battle-phases", "history-trade-network", "history-route-campaign",
            "history-showcase")


def _hold(theme: str) -> float:
    js = (ROOT / "khordegir" / "themes" / f"{theme}.js").read_text(encoding="utf-8")
    return float(re.search(r"clip:\s*\{[^}]*hold:\s*([0-9.]+)", js).group(1))


def _ends(s):
    wins = CH.event_windows(s.get("events"))
    ends = [w[1] for w in wins.values()]
    for ev in s.get("events") or []:
        if ev.get("action") == "transition_territory" and T.HIGHLIGHT.get(ev.get("change")):
            ends.append(CH.event_window(ev)[1] + float(ev.get("hold_s", T.DEFAULT_HOLD_S)) + T.HIGHLIGHT_FADE_S)
        if ev.get("action") == "engage":  # the battle plan keeps an engagement on for its fade-out
            ends.append(CH.event_window(ev)[1] + B.ENGAGE_FADE_S)
    for kf in (s.get("camera") or {}).get("keyframes") or []:
        ends.append(CH.keyframe_start(kf, wins) + float(kf.get("duration_s") or 0))
    for ph in s.get("phases") or []:
        ends.append(float(ph.get("at_s") or 0) + float(ph.get("duration_s") or 0))
    return ends


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_beats_end_a_theme_hold_before_the_slide_ends(name):
    d = yaml.safe_load((ROOT / "examples" / name / "video.yaml").read_text(encoding="utf-8"))
    hold = _hold(d["theme"])
    for i, s in enumerate(d["slides"]):
        end = max(_ends(s) or [0.0])
        assert end <= float(s["duration"]) - hold + 1e-9, (name, i + 1, end, s["duration"], hold)
