"""Export → Upload refuses a take longer than the channel maximum BEFORE the long export, and a pre-flight failure
gets a hint that says Resume alone re-checks the same file."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import live  # noqa: E402


def test_take_length_from_sidecar(tmp_path):
    rec = tmp_path / "take-1.mp4"
    rec.write_bytes(b"")
    rec.with_name("take-1.beats.json").write_text(json.dumps({"duration": 1030.0, "events": []}))
    assert abs(live.take_length(rec) - 1030.0) < 0.01


def test_take_length_session(tmp_path):
    s = tmp_path / "ep.session.json"
    s.write_text(json.dumps({"segments": [{"name": "a.mp4", "duration": 600, "keep": 500},
                                          {"name": "b.mp4", "duration": 530, "keep": None}]}))
    assert abs(live.take_length(s) - 1030.0) < 0.01


def test_channel_max_default(tmp_path):
    (tmp_path / "channel.yaml").write_text("format:\n  max_minutes: 15\n")
    (tmp_path / "videos" / "ep").mkdir(parents=True)
    assert live.channel_max_seconds(tmp_path / "videos" / "ep") == 720 * 60  # max_minutes is not an upload limit
    (tmp_path / "channel.yaml").write_text("format:\n  max_minutes: 15\n  upload_max_minutes: 15\n")
    assert live.channel_max_seconds(tmp_path / "videos" / "ep") == 900


def test_preflight_hint_text():
    e = live.StepFailedHint("x", live.PREFLIGHT_HINT)
    assert "Resume re-checks the SAME file" in e.hint
    assert "Resume" in live.StepFailedHint("y").hint
