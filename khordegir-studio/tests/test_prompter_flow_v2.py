"""Prompter v2 pure logic (live_ui/prompter-flow.js) run in Node: centring, reverse flow, auto-advance."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

FLOW = Path(__file__).resolve().parents[1] / "khordegir" / "live_ui" / "prompter-flow.js"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node missing")


def js(body):
    src = ("const fs=require('fs'),vm=require('vm');const m={exports:{}};"
           f"vm.runInNewContext(fs.readFileSync({json.dumps(str(FLOW))},'utf8'),{{module:m}});const F=m.exports;"
           f"const out=(()=>{{{body}}})();process.stdout.write(JSON.stringify(out));")
    return json.loads(subprocess.run(["node", "--input-type=commonjs", "-e", src], capture_output=True, text=True, check=True).stdout)


def test_strip_always_centred_width_only():
    for w in (10, 45, 50, 100, 400, "x"):
        st = js(f"return F.centredStripStyle({json.dumps(w)})")
        assert st["left"] == "50%" and st["transform"] == "translateX(-50%)" and st["textAlign"] == "center"
    assert js("return F.centredStripStyle(undefined).width") == "50vw"
    assert js("return [F.clampWidth(5), F.clampWidth(300)]") == [30, 100]


def test_reverse_flow_current_on_top_past_below_dimmed():
    r = js("return F.reverseFlowLines(['a','b','c','d','e','f','g'], 5)")
    assert [x["idx"] for x in r] == [5, 4, 3, 2, 1]
    assert r[0]["role"] == "current" and all(x["role"] == "past" for x in r[1:])
    ops = [x["opacity"] for x in r]
    assert ops == sorted(ops, reverse=True) and min(ops) >= 0.4
    assert len(js("return F.reverseFlowLines(new Array(20).fill('x'), 10, 9)")) == 6  # keep clamped to 5
    assert len(js("return F.reverseFlowLines(new Array(20).fill('x'), 10, 1)")) == 4  # at least 3 past lines


def test_reverse_flow_reread_moves_line_back_to_top():
    r = js("return F.reverseFlowLines(['a','b','c','d','e','f'], 2)")
    assert [x["idx"] for x in r] == [2, 1, 0]


def test_classic_layout_still_available():
    r = js("return F.classicLines(['a','b','c','d'], 1)")
    assert [x["idx"] for x in r] == [1, 2, 3]


def _run(events, **o):
    return js(f"const st=F.createAdvance({json.dumps(o)});return {json.dumps(events)}.map(e=>F.advanceStep(st,e));")


def test_end_of_beat_advances_after_grace():
    ev = [{"pos": 9, "total": 10, "t": 0, "speaking": True},
          {"pos": 10, "total": 10, "t": 1.0, "speaking": True},
          {"pos": 10, "total": 10, "t": 1.3, "speaking": True},
          {"pos": 10, "total": 10, "t": 1.65, "speaking": True},
          {"pos": 10, "total": 10, "t": 2.0, "speaking": True}]
    assert _run(ev) == [False, False, False, True, False]  # fires exactly once


def test_pause_after_last_word_advances_sooner():
    ev = [{"pos": 10, "total": 10, "t": 0, "speaking": True}, {"pos": 10, "total": 10, "t": 0.4, "speaking": False}]
    assert _run(ev) == [False, True]


def test_no_advance_on_adlib_pause_mid_beat():
    ev = [{"pos": 5, "total": 10, "t": t, "speaking": False} for t in (0, 1, 2, 5)]
    assert _run(ev) == [False] * 4


def test_reread_back_cancels_pending_advance():
    ev = [{"pos": 10, "total": 10, "t": 0, "speaking": True}, {"pos": 6, "total": 10, "t": 0.5, "speaking": True},
          {"pos": 6, "total": 10, "t": 1.5, "speaking": False}]
    assert _run(ev) == [False, False, False]


def test_skip_to_end_advances():
    ev = [{"pos": 2, "total": 10, "t": 0, "speaking": True}, {"pos": 10, "total": 10, "t": 0.1, "speaking": True},
          {"pos": 10, "total": 10, "t": 0.8, "speaking": True}]
    assert _run(ev) == [False, False, True]


def test_disabled_never_advances_and_grace_clamped():
    assert _run([{"pos": 10, "total": 10, "t": 0, "enabled": False}, {"pos": 10, "total": 10, "t": 9, "enabled": False}]) == [False, False]
    assert js("return [F.createAdvance({graceSec:5}).o.graceSec, F.createAdvance({graceSec:0}).o.graceSec]") == [0.8, 0.4]
