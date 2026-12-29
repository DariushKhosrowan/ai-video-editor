"""Project generation on the step engine (khordegir/generate.py): pictures (Commons / URL / local / AI), licences, the
voice guide, lint — every beat checkpointed. Crash injection at every kind of step: the finished work is never redone
and the result is byte-identical to an uninterrupted run. No network: a local HTTP server stands in for Commons and
the web, a tiny script for the AI generator, a sine WAV for the voice."""
import hashlib
import http.server
import io
import json
import math
import shutil
import struct
import sys
import threading
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
pytestmark = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="needs the sample deck")


def _png(color, size=(640, 480)):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


@pytest.fixture(scope="module")
def web():
    files = {"/a.png": _png((200, 30, 30)), "/b.png": _png((30, 200, 30), (400, 900)), "/c.png": _png((30, 30, 200))}
    hits = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            hits.append(self.path)
            body = files.get(self.path)
            if body is None:
                self.send_response(404); self.end_headers(); return
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield {"base": f"http://127.0.0.1:{srv.server_address[1]}", "hits": hits}
    srv.shutdown()


def _wav(text):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        n = 2400 + 120 * (len(text) % 50)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 7.0))) for i in range(n)))
    return b.getvalue()


@pytest.fixture
def env(tmp_path, monkeypatch, web):
    import khordegir.generate as gen
    for k in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    calls = {"commons": [], "process": [], "synth": [], "ai": []}
    real_process = gen.process_image
    crash = {"kind": None, "at": None, "n": 0, "exc": RuntimeError}

    def maybe_crash(kind, what):
        if crash["kind"] == kind:
            crash["n"] += 1
            if crash["n"] == crash["at"]:
                raise crash["exc"](f"simulated crash in {kind} ({what})")

    def commons(title, width=2400):
        calls["commons"].append(title)
        maybe_crash("commons", title)
        return {"title": title, "url": web["base"] + "/c.png", "page": "https://commons.wikimedia.org/wiki/" + title.replace(" ", "_"),
                "licence": "CC BY-SA 4.0", "author": "Test Author", "credit": ""}

    def process(src, dst, crop=None, size=(1920, 1080), quality=88):
        calls["process"].append(Path(dst).name.split("-", 3)[-1])
        maybe_crash("process", Path(dst).name)
        r = real_process(src, dst, crop, size, quality)
        return r

    def synth(text, rate):
        calls["synth"].append(text[:20])
        maybe_crash("synth", text[:20])
        return _wav(text)
    monkeypatch.setattr(gen, "commons_info", commons)
    monkeypatch.setattr(gen, "process_image", process)
    monkeypatch.setattr(gen, "synth", synth)
    monkeypatch.setattr(gen, "tts_engine", lambda: "test-voice")
    script = tmp_path / "fake_ai.py"
    log = tmp_path / "ai-calls.txt"
    script.write_text("import sys\nfrom PIL import Image\nargs=dict(zip(sys.argv[1::2], sys.argv[2::2]))\n"
                      f"open({str(log)!r},'a').write(args['--prompt']+'\\n')\n"
                      "Image.new('RGB',(1280,720),(len(args['--prompt'])*7%255,90,160)).save(args['--out'],'PNG')\n")
    monkeypatch.setenv("KHORDEGIR_AI_IMAGE_CMD", f"{sys.executable} {script} --prompt {{prompt}} --out {{out}}")
    calls["ai_log"] = log
    return {"gen": gen, "calls": calls, "crash": crash, "web": web}


def _project(tmp_path, name, web):
    p = tmp_path / name / "english-convey-video1"
    shutil.copytree(DECK, p, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-*"))
    (p / "raw").mkdir()
    (p / "raw" / "scan.png").write_bytes(_png((120, 120, 40), (1000, 800)))
    plan = {
        "size": [640, 360],
        "images": [
            {"file": "gen-b001-commons.jpg", "beat": 1, "subject": "A Commons photo", "commons": "File:Test photo.jpg", "crop": 0.3},
            {"file": "gen-b002-url.jpg", "beat": 2, "url": web["base"] + "/a.png", "licence": {"name": "CC0", "author": "Me", "source": "https://example.org/a"}},
            {"file": "gen-b003-tall.jpg", "beat": 3, "url": web["base"] + "/b.png", "crop": "blur", "licence": {"name": "Public domain"}},
            {"file": "gen-b004-local.png", "beat": 4, "local": "raw/scan.png", "licence": {"name": "Public domain", "source": "archive"}},
            {"file": "gen-b005-ai.jpg", "beat": 5, "ai": "a candle on a desk at night"},
        ],
        "tts": {"beats": [1, 2, 3]},
        "build": "none",
    }
    import yaml
    (p / "generate.yaml").write_text(yaml.safe_dump(plan, sort_keys=False), encoding="utf-8")
    return p


OUTS = ["img/gen-b001-commons.jpg", "img/gen-b002-url.jpg", "img/gen-b003-tall.jpg", "img/gen-b004-local.png", "img/gen-b005-ai.jpg",
        "img/LICENSES.md", "gen/licences/gen-b001-commons.json", "audio/guide/beat-001.wav", "audio/guide/beat-003.wav",
        "audio/guide-track.wav", "out/generate-lint.json"]


def _hashes(p):
    out = {}
    for rel in OUTS:
        f = p / rel
        out[rel] = hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
    lint = json.loads((p / "out/generate-lint.json").read_text())
    lint.pop("issues", None)
    out["out/generate-lint.json"] = lint
    return out


def _manifest(p):
    return json.loads(next((p / ".khordegir-jobs").glob("generate-*.json")).read_text())


def test_clean_run_and_full_resume_keeps_everything(tmp_path, env):
    gen, calls = env["gen"], env["calls"]
    p = _project(tmp_path, "a", env["web"])
    res = gen.generate(p)
    assert res["kept"] == 0
    for rel in OUTS:
        assert (p / rel).is_file(), rel
    from PIL import Image
    assert Image.open(p / "img/gen-b002-url.jpg").size == (640, 360)
    lic = (p / "img/LICENSES.md").read_text()
    assert "Test Author" in lic and "CC BY-SA 4.0" in lic and "CC0" in lic and "AI-generated" in lic
    assert len(calls["process"]) == 5 and len(calls["synth"]) == 3
    for k in calls:
        if isinstance(calls[k], list):
            calls[k].clear()
    res2 = gen.generate(p)
    assert res2["kept"] == res2["steps"]
    assert calls["process"] == [] and calls["synth"] == [] and calls["commons"] == []
    assert calls["ai_log"].read_text().count("\n") == 1   # the AI picture was made once


@pytest.mark.parametrize("kind,at", [("commons", 1), ("process", 2), ("process", 5), ("synth", 2)])
def test_crash_injection_resumes_only_unfinished_and_output_is_identical(tmp_path, env, kind, at, monkeypatch):
    gen, calls, crash = env["gen"], env["calls"], env["crash"]
    ref = _project(tmp_path, "ref", env["web"])
    gen.generate(ref)
    monkeypatch.setenv("KHORDEGIR_STEP_CACHE", str(tmp_path / "other-cache"))  # no reuse of the reference run's work
    want = _hashes(ref)
    for k in calls:
        if isinstance(calls[k], list):
            calls[k].clear()
    p = _project(tmp_path, "crash", env["web"])
    crash.update(kind=kind, at=at, n=0)
    from khordegir.steps import StepFailed
    with pytest.raises(StepFailed):
        gen.generate(p)
    m = _manifest(p)
    done1 = {n for n, r in m["steps"].items() if r["status"] == "done"}
    failed = [n for n, r in m["steps"].items() if r["status"] == "failed"]
    assert len(failed) == 1 and done1
    assert not list(p.rglob(".part-*")), "no half-written file is left behind"
    crash.update(kind=None)
    for k in calls:
        if isinstance(calls[k], list):
            calls[k].clear()
    res = gen.generate(p)
    m2 = _manifest(p)
    rerun = {n for n, r in m2["steps"].items() if not r.get("skipped")}
    assert not (rerun & done1), f"finished steps were redone: {rerun & done1}"
    assert failed[0] in rerun
    assert res["kept"] >= len(done1)
    assert _hashes(p) == want


def test_kill_mid_write_never_leaves_a_done_looking_file(tmp_path, env):
    gen, crash = env["gen"], env["crash"]
    p = _project(tmp_path, "kill", env["web"])
    crash.update(kind="process", at=3, n=0, exc=KeyboardInterrupt)
    with pytest.raises(KeyboardInterrupt):
        gen.generate(p, parallel=1)
    m = _manifest(p)
    assert any(r.get("error") == "interrupted" for r in m["steps"].values())
    assert not list(p.rglob(".part-*"))
    crash.update(kind=None, exc=RuntimeError)
    gen.generate(p)
    assert all(r["status"] == "done" for r in _manifest(p)["steps"].values())


def test_edited_beat_reruns_alone(tmp_path, env):
    import yaml
    gen, calls = env["gen"], env["calls"]
    p = _project(tmp_path, "edit", env["web"])
    gen.generate(p)
    plan = yaml.safe_load((p / "generate.yaml").read_text())
    plan["images"][1]["crop"] = 0.9          # beat 2's crop changed
    plan["tts"]["beats"] = [1, 2, 3]
    (p / "generate.yaml").write_text(yaml.safe_dump(plan, sort_keys=False))
    for k in calls:
        if isinstance(calls[k], list):
            calls[k].clear()
    gen.generate(p)
    m = _manifest(p)
    rerun = sorted(n for n, r in m["steps"].items() if not r.get("skipped"))
    assert [n for n in rerun if n.startswith(("img-", "ai-", "lic-", "tts-"))] == ["img-gen-b002-url"]
    assert len(calls["process"]) == 1 and calls["synth"] == []
    # a deleted picture is made again, alone (here straight from the content cache: identical work is never redone)
    before = hashlib.sha256((p / "img/gen-b004-local.png").read_bytes()).hexdigest()
    (p / "img/gen-b004-local.png").unlink()
    gen.generate(p)
    m = _manifest(p)
    assert [n for n, r in m["steps"].items() if not r.get("skipped") and n.startswith(("img-", "ai-"))] == ["img-gen-b004-local"]
    assert m["steps"]["img-gen-b004-local"].get("cached") is True
    assert hashlib.sha256((p / "img/gen-b004-local.png").read_bytes()).hexdigest() == before


def test_ai_without_backend_fails_with_fix_then_drop_in_resumes(tmp_path, env, monkeypatch):
    gen = env["gen"]
    monkeypatch.delenv("KHORDEGIR_AI_IMAGE_CMD")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    p = _project(tmp_path, "drop", env["web"])
    from khordegir.steps import StepFailed
    with pytest.raises(StepFailed):
        gen.generate(p)
    m = _manifest(p)
    assert m["steps"]["ai-gen-b005-ai"]["status"] == "failed"
    assert "drop/" in m["steps"]["ai-gen-b005-ai"]["hint"]
    assert m["steps"]["lint"]["status"] == "blocked"
    assert all(m["steps"][n]["status"] == "done" for n in m["steps"] if n.startswith(("img-", "tts-")))
    (p / "drop").mkdir()
    (p / "drop" / "gen-b005-ai.png").write_bytes(_png((9, 9, 9), (1600, 900)))
    env["calls"]["process"].clear()
    gen.generate(p)
    assert env["calls"]["process"] == ["gen-b005-ai.jpg"]


def test_manifest_travels_with_the_project_claim_branch(tmp_path, env):
    """A build interrupted on one checkout continues on another (the scheduled build's claim branch): the manifest
    holds no absolute paths, so the copied project keeps every finished beat."""
    gen, calls, crash = env["gen"], env["calls"], env["crash"]
    p = _project(tmp_path, "first", env["web"])
    crash.update(kind="synth", at=3, n=0)
    from khordegir.steps import StepFailed
    with pytest.raises(StepFailed):
        gen.generate(p)
    crash.update(kind=None)
    q = tmp_path / "second-clone" / p.name
    shutil.copytree(p, q, ignore=shutil.ignore_patterns("generate-*"))  # a fresh checkout: no work folder …
    (q / ".khordegir-jobs").mkdir(exist_ok=True)
    shutil.copy2(next((p / ".khordegir-jobs").glob("generate-*.json")), q / ".khordegir-jobs")  # … only the manifest
    for k in calls:
        if isinstance(calls[k], list):
            calls[k].clear()
    gen.generate(q)
    assert calls["process"] == [] and calls["commons"] == []
    assert calls["synth"] and len(calls["synth"]) == 1


def test_cli_generate_and_plan(tmp_path, env, capsys):
    from khordegir.cli import main
    p = _project(tmp_path, "cli", env["web"])
    assert main(["generate", str(p), "--plan"]) == 0
    out = capsys.readouterr().out
    assert "run   Picture gen-b002-url.jpg" in out or "run " in out
    assert main(["generate", str(p)]) == 0
    assert main(["generate", str(p), "--plan"]) == 0
    assert "run " not in capsys.readouterr().out.split("generate:")[-1]
