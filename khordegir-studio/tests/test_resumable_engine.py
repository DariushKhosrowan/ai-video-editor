"""The resumable step engine (khordegir/steps.py): crash injection, invalidation, corruption, kill mid-write, retries,
lock, cache, versions. Pure Python + small text outputs: fast."""
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from khordegir import steps as st


class Calls(dict):
    def hit(self, k):
        self[k] = self.get(k, 0) + 1


def _pipeline(root: Path, calls: Calls, crash_at=None, src_text="hello", opts=None):
    """src -> upper -> exclaim -> final ; plus an independent branch src -> count."""
    src = root / "src.txt"
    if not src.exists():
        src.write_text(src_text)
    job = st.Job("demo", root, kind="demo", backoff=0)
    opts = opts or {}

    def mk(name, fn):
        def run(ctx):
            calls.hit(name)
            if crash_at == name:
                raise RuntimeError(f"boom in {name}")
            return fn(ctx)
        return run
    job.add(st.Step("upper", mk("upper", lambda c: c.out("o").write_text(src.read_text().upper())),
                    outputs={"o": "upper.txt"}, inputs=[src], options=opts.get("upper")))
    job.add(st.Step("exclaim", mk("exclaim", lambda c: c.out("o").write_text(c.output("upper", "o").read_text() + "!")),
                    deps=["upper"], outputs={"o": "exclaim.txt"}, options=opts.get("exclaim")))
    job.add(st.Step("count", mk("count", lambda c: c.out("o").write_text(str(len(src.read_text())))),
                    outputs={"o": "count.txt"}, inputs=[src]))
    job.add(st.Step("final", mk("final", lambda c: c.out("o").write_text(
        c.output("exclaim", "o").read_text() + "|" + c.output("count", "o").read_text())),
        deps=["exclaim", "count"], outputs={"o": root / "final.txt"}, final=("o",), options=opts.get("final")))
    return job


ORDER = ["upper", "exclaim", "count", "final"]


@pytest.mark.parametrize("crash", ORDER)
def test_crash_at_each_step_then_resume_runs_only_from_there(tmp_path, crash):
    ref = tmp_path / "ref"; ref.mkdir()
    _pipeline(ref, Calls()).run()
    expected = (ref / "final.txt").read_text()

    w = tmp_path / "w"; w.mkdir()
    c1 = Calls()
    with pytest.raises(st.StepFailed) as ei:
        _pipeline(w, c1, crash_at=crash).run()
    assert ei.value.step == crash and "boom" in ei.value.reason and ei.value.hint
    m = json.loads((w / ".khordegir-jobs" / "demo.json").read_text())
    assert m["steps"][crash]["status"] == "failed" and "Traceback" in m["steps"][crash]["traceback"]
    assert not (w / "final.txt").exists() or crash != "final"

    c2 = Calls()
    _pipeline(w, c2).run()
    finished_before = {n for n in ORDER if m["steps"].get(n, {}).get("status") == "done"}
    for n in finished_before:
        assert c2.get(n, 0) == 0, f"{n} finished before the crash and must not rerun"
    assert c2.get(crash) == 1
    assert (w / "final.txt").read_text() == expected


def test_changed_input_reruns_only_the_affected_steps(tmp_path):
    c = Calls()
    _pipeline(tmp_path, c).run()
    c2 = Calls()
    _pipeline(tmp_path, c2).run()
    assert c2 == {}  # nothing to do
    (tmp_path / "src.txt").write_text("other")
    c3 = Calls()
    _pipeline(tmp_path, c3).run()
    assert set(c3) == set(ORDER)  # every step reads src (directly or through upper)
    # an option of the last step only reruns that step
    c4 = Calls()
    _pipeline(tmp_path, c4, opts={"final": {"x": 1}}).run()
    assert c4 == {"final": 1}
    # an option of a middle step reruns it and its downstream, not the independent branch
    c5 = Calls()
    _pipeline(tmp_path, c5, opts={"final": {"x": 1}, "exclaim": {"loud": 2}}).run()
    assert c5 == {"exclaim": 1, "final": 1}


def test_upstream_rerun_with_identical_output_keeps_downstream(tmp_path):
    c = Calls()
    _pipeline(tmp_path, c).run()
    (tmp_path / ".khordegir-jobs" / "demo" / "upper.txt").unlink()  # intermediate cleaned up: nobody needs it → kept
    c2 = Calls()
    _pipeline(tmp_path, c2).run()
    assert c2 == {}
    c3 = Calls()  # force upper (same bytes): exclaim is planned downstream but kept, its input signature is unchanged
    _pipeline(tmp_path, c3).run(force=["upper"])
    assert c3 == {"upper": 1}


def test_corrupted_or_truncated_output_is_redone(tmp_path):
    _pipeline(tmp_path, Calls()).run()
    good = (tmp_path / "final.txt").read_text()
    (tmp_path / "final.txt").write_text(good[:3])
    c = Calls()
    _pipeline(tmp_path, c).run()
    assert c == {"final": 1} and (tmp_path / "final.txt").read_text() == good
    (tmp_path / "final.txt").write_text("")
    c = Calls()
    _pipeline(tmp_path, c).run()
    assert c == {"final": 1}


def test_cleaned_intermediate_is_rebuilt_when_a_step_needs_it(tmp_path):
    _pipeline(tmp_path, Calls()).run()
    (tmp_path / ".khordegir-jobs" / "demo" / "exclaim.txt").unlink()
    (tmp_path / "final.txt").unlink()
    c = Calls()
    _pipeline(tmp_path, c).run()
    assert c == {"exclaim": 1, "final": 1}


def test_killed_mid_write_leaves_no_fake_done(tmp_path):
    script = textwrap.dedent(f"""
        import os, sys
        sys.path.insert(0, {str(Path(__file__).resolve().parents[1])!r})
        from pathlib import Path
        from khordegir import steps as st
        root = Path({str(tmp_path)!r})
        job = st.Job("kill", root)
        def half(ctx):
            with open(ctx.out("o"), "w") as f:
                f.write("half of it"); f.flush()
            os._exit(9)  # the process dies (power loss / kill -9) in the middle of writing
        job.add(st.Step("w", half, outputs={{"o": root / "out.txt"}}, final=("o",)))
        job.run()
    """)
    r = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert r.returncode == 9
    assert not (tmp_path / "out.txt").exists()  # never at the real name
    assert list(tmp_path.glob(".part-*"))       # the half-written temp file is there…
    m = json.loads((tmp_path / ".khordegir-jobs" / "kill.json").read_text())
    assert m["steps"]["w"]["status"] == "running"  # …and the manifest does not say done
    job = st.Job("kill", tmp_path)
    job.add(st.Step("w", lambda c: c.out("o").write_text("whole"), outputs={"o": tmp_path / "out.txt"}, final=("o",)))
    job.run()  # takes over the stale lock of the dead process, cleans the temp file and redoes the step
    assert (tmp_path / "out.txt").read_text() == "whole" and not list(tmp_path.glob(".part-*"))
    assert [j for j in st.list_jobs(include_done=True) if j["id"] == "kill"][0]["status"] == "done"


def test_manifest_is_written_atomically(tmp_path):
    _pipeline(tmp_path, Calls()).run()
    jd = tmp_path / ".khordegir-jobs"
    assert not [p for p in jd.iterdir() if ".tmp-" in p.name]
    json.loads((jd / "demo.json").read_text())


def test_transient_errors_retry_with_backoff_deterministic_fail_fast(tmp_path):
    n = {"t": 0, "d": 0}

    def flaky(ctx):
        n["t"] += 1
        if n["t"] < 3:
            raise ConnectionResetError("Connection reset by peer")
        ctx.out("o").write_text("ok")

    def broken(ctx):
        n["d"] += 1
        raise ValueError("bad option")
    job = st.Job("r", tmp_path, backoff=0)
    job.add(st.Step("flaky", flaky, outputs={"o": "a.txt"}, retries=3))
    job.add(st.Step("broken", broken, outputs={"o": "b.txt"}, retries=3))
    with pytest.raises(st.StepFailed):
        job.run()
    assert n == {"t": 3, "d": 1}
    assert job.manifest["steps"]["flaky"]["status"] == "done"
    assert st.is_transient(TimeoutError()) and not st.is_transient(FileNotFoundError("x"))


def test_job_lock_prevents_two_runs(tmp_path):
    job = st.Job("l", tmp_path)
    job.acquire()
    try:
        other = st.Job("l", tmp_path)
        # same pid → a re-entrant call from this process is allowed only once the lock is ours; simulate another pid
        lp = tmp_path / ".khordegir-jobs" / "l.lock"
        info = json.loads(lp.read_text()); info["pid"] = os.getppid(); lp.write_text(json.dumps(info))
        with pytest.raises(st.JobLocked):
            other.acquire()
    finally:
        (tmp_path / ".khordegir-jobs" / "l.lock").unlink(missing_ok=True)


def test_content_addressed_cache_reuses_work_across_jobs(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_STEP_CACHE", str(tmp_path / "cache"))
    calls = Calls()
    for i in (1, 2):
        d = tmp_path / f"p{i}"; d.mkdir()
        (d / "in.txt").write_text("same content")
        job = st.Job(f"c{i}", d, kind="cachedemo")
        job.add(st.Step("enh", lambda c, d=d: (calls.hit("enh"), c.out("o").write_text((d / "in.txt").read_text()[::-1]))[1],
                        outputs={"o": d / "out.txt"}, final=("o",), inputs=[d / "in.txt"], options={"k": 1}, cache=True))
        job.run()
        assert (d / "out.txt").read_text() == "tnetnoc emas"
    assert calls == {"enh": 1}


def test_version_bump_invalidates_but_code_changes_do_not(tmp_path):
    def build(version, body):
        job = st.Job("v", tmp_path)
        job.add(st.Step("s", body, outputs={"o": tmp_path / "o.txt"}, final=("o",), version=version))
        return job
    c = Calls()
    build(1, lambda ctx: (c.hit("a"), ctx.out("o").write_text("x"))[1]).run()
    build(1, lambda ctx: (c.hit("b"), ctx.out("o").write_text("y"))[1]).run()  # new code, same version: kept
    assert c == {"a": 1}
    build(2, lambda ctx: (c.hit("c"), ctx.out("o").write_text("z"))[1]).run()
    assert c == {"a": 1, "c": 1}


def test_only_and_restart(tmp_path):
    _pipeline(tmp_path, Calls()).run()
    c = Calls()
    _pipeline(tmp_path, c).run(only="exclaim")
    assert c == {"exclaim": 1}
    c = Calls()
    _pipeline(tmp_path, c).run(resume=False)
    assert set(c) == set(ORDER)


def test_progress_events_eta_and_registry(tmp_path):
    evs = []
    job = st.Job("p", tmp_path, kind="prog", progress=evs.append)

    def work(ctx):
        for i in range(1, 5):
            ctx.progress(i, 4, "beat")
        ctx.out("o").write_text("x")
    job.add(st.Step("w", work, outputs={"o": "o.txt"}, label="Work"))
    job.run()
    kinds = [e["ev"] for e in evs]
    assert kinds[0] == "plan" and "step" in kinds and kinds[-1] == "end"
    assert evs[-1]["snapshot"]["steps"][0]["status"] == "done"
    assert any(e["ev"] == "progress" and e["total"] == 4 for e in evs)
    hist = json.loads((st.registry_dir() / "timings.json").read_text())
    assert "prog/w" in hist
    line = st.PROGRESS_PREFIX + json.dumps({"ev": "x"})
    assert st.parse_line(line) == {"ev": "x"} and st.parse_line("plain log") is None


def test_list_jobs_reports_where_it_stopped(tmp_path):
    with pytest.raises(st.StepFailed):
        _pipeline(tmp_path, Calls(), crash_at="exclaim").run()
    j = st.find_job("demo")
    assert j["status"] == "failed" and j["stopped_at"] == 2 and "exclaim" in j["summary"]
