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


ALIGN = FLOW.with_name("prompter-align.js")


def ajs(body):
    src = ("const fs=require('fs'),vm=require('vm');const m={exports:{}};"
           f"vm.runInNewContext(fs.readFileSync({json.dumps(str(ALIGN))},'utf8'),{{module:m}});const A=m.exports;"
           f"const out=(()=>{{{body}}})();process.stdout.write(JSON.stringify(out));")
    return json.loads(subprocess.run(["node", "--input-type=commonjs", "-e", src], capture_output=True, text=True, check=True).stdout)


SCRIPT = ("In 1941 the city of Edo had a million people. The roads were paved with stone and the markets never slept. "
          "Nobody knew the real reason the empire fell. And then the letters arrived from the coast.")


def test_resync_finds_three_consecutive_words_anywhere_in_the_beat():
    # he jumped far ahead (beyond the matcher's window) after a stall: 3 consecutive words re-place him
    r = ajs(f"const T=A.tokenize({json.dumps(SCRIPT)}); const w=A.alignStep(T.spoken,0,['real','reason','the','empire'],{{ahead:5}});"
            "return {win:w, rs:A.resyncStep(T.spoken,['uh','real','reason','the','empire']), n:T.spoken.indexOf('empire')+1}")
    assert r["win"] is None and r["rs"]["pos"] == r["n"] and r["rs"]["run"] >= 3
    # only function words → no re-sync (too weak); two words → too short
    assert ajs(f"const T=A.tokenize({json.dumps(SCRIPT)}); return A.resyncStep(T.spoken,['and','the','of'])") is None
    assert ajs(f"const T=A.tokenize({json.dumps(SCRIPT)}); return A.resyncStep(T.spoken,['markets','never'])") is None
    # back to an earlier line works too (re-read)
    r = ajs(f"const T=A.tokenize({json.dumps(SCRIPT)}); return [A.resyncStep(T.spoken,['roads','were','paved']).pos, T.spoken.indexOf('paved')+1]")
    assert r[0] == r[1]


def test_resync_repeated_phrase_prefers_the_nearest():
    s = "the red fox ran home. later the red fox ran home again. at last the red fox ran home"
    r = ajs(f"const T=A.tokenize({json.dumps(s)}); return [A.resyncStep(T.spoken,['red','fox','ran'],{{near:0}}).pos, A.resyncStep(T.spoken,['red','fox','ran'],{{near:T.spoken.length}}).pos, T.spoken.length]")
    assert r[0] == 4 and r[1] == r[2] - 1


def test_persian_normalisation_and_alignment():
    # Arabic yeh/kaf, ZWNJ, diacritics and Persian/Arabic digits all normalise to the same word
    assert ajs("return [A.normWord('كتاب'), A.normWord('کتاب'), A.normWord('مي\u200cروم'), A.normWord('میروم'), A.normWord('عِلم'), A.normWord('۱۹۴۱'), A.normWord('١٩٤١')]") == \
        ["کتاب", "کتاب", "میروم", "میروم", "علم", "1941", "1941"]
    fa = "امروز درباره تاریخ ایران صحبت می‌کنیم. کتاب‌های قدیمی داستان دیگری می‌گویند"
    r = ajs(f"const T=A.tokenize({json.dumps(fa)}); return [T.lang, A.alignStep(T.spoken,0,['امروز','درباره','تاريخ','ايران']), T.spoken.indexOf('ایران')+1]")
    assert r[0] == "fa" and r[1]["moved"] and r[1]["pos"] == r[2]
