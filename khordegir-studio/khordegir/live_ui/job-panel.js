/* Job panel — one component for every background job (Finish → MP4, render, setup, generation, downloads).
 *
 * A dock (bottom-right, sticky over the Studio) with, per job: overall % and the current step's own %
 * ("Step 3/7 · Re-render the slides crisp · beat 41/76 · 54%"), elapsed time + ETA, speed (fps / MB/s), a vertical
 * step list (✓ done · spinner running · ✗ failed · • pending, each with its duration), a live log tail that expands,
 * and — when a job fails — Resume from failed step (primary) · Retry this step only · Start over.
 * Collapsed it is a mini bar. A desktop notification + a short sound when a job finishes or fails.
 * Unfinished jobs from before a Studio restart are listed on load with their Resume button.
 *
 * Data: GET /live/run/<id> (the job: chain[], inner{steps, overall, eta}, progress{step, pct, done, total, unit,
 * rate, rate_unit, note}), GET /live/jobs (resumable), POST /live/run/<id>/resume {mode: resume|step|restart}.
 * Progress is real (ffmpeg -progress, Playwright frames) — no timers fake it; a phase that cannot be measured pulses.
 */
(function () {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  function fmtTime(sec) {
    if (sec == null || !isFinite(sec)) return "";
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  }

  function _bytesRate(r) {
    r = +r || 0;
    const [v, u] = r >= 1048576 ? [r / 1048576, "MB/s"] : r >= 1024 ? [r / 1024, "KB/s"] : [r, "B/s"];
    return u === "B/s" ? `${Math.round(v)} B/s` : `${v.toFixed(v >= 100 ? 0 : v >= 10 ? 1 : 2)} ${u}`;
  }
  function fmtRate(r, unit) {
    if (r == null || !isFinite(r) || r <= 0) return "";
    if (unit === "B/s") return _bytesRate(r);
    return (r >= 10 ? r.toFixed(0) : r.toFixed(1)) + " " + (unit || "/s");
  }

  /** The numbers the panel shows, from a /live/run/<id> job (pure: unit-tested in node). */
  function model(job) {
    const chain = job.chain || [];
    const n = chain.length || job.steps || 1;
    const i = Math.max(1, job.step || 1);
    const inner = job.inner || null;
    const pr = job.progress || null;
    let steps;
    if (inner && inner.steps && inner.steps.length) {
      steps = inner.steps.map((s) => ({ name: s.name, label: s.label, status: s.skipped && s.status === "done" ? "kept" : s.status,
        seconds: s.seconds, pct: s.pct, note: s.note, error: s.error, hint: s.hint, chain: inner.chain || i }));
      chain.forEach((c, k) => { if (k + 1 !== (inner.chain || i)) steps.push({ name: "c" + (k + 1), label: c.label, status: c.status, chain: k + 1, outer: true }); });
    } else {
      steps = chain.map((c, k) => ({ name: "c" + (k + 1), label: c.label, status: c.status, chain: k + 1, outer: true }));
    }
    const running = steps.find((s) => s.status === "running");
    const failed = steps.find((s) => s.status === "failed");
    const innerOverall = inner && typeof inner.overall === "number" ? inner.overall : null;
    let overall = job.status === "done" ? 100 : ((i - 1) + (innerOverall != null ? innerOverall / 100 : 0)) / n * 100;
    if (pr && typeof pr.overall === "number" && n === 1) overall = pr.overall;
    const pausedS = steps.find((s) => s.status === "paused");
    const cur = running || failed || pausedS;
    const idx = cur ? steps.indexOf(cur) + 1 : steps.filter((s) => s.status === "done" || s.status === "kept").length;
    let line = "";
    const q = job.queue || {};
    if (job.status === "running" && q.waitingPower) line = "🔌 Waiting for power — starts by itself when the charger is connected";
    else if (job.status === "running" && (job.waiting || q.queued)) line = q.position ? `Queued — #${q.position} for the ${(job.waiting || q).lane === "upload" ? "YouTube upload" : "export"} queue` : "Queued";
    else if (job.status === "done") line = "✓ Done";
    else if (job.status === "paused") line = `⏸ Paused${cur ? ` at step ${idx}/${steps.length}: ${cur.label}` : ""} — Resume continues from here (any time, also after a restart)`;
    else if (job.status === "running" && job.pause_req) line = `Pausing${cur ? ` · ${cur.label}` : ""} — finishing the current beat / chunk…`;
    else if (job.status === "failed") line = failed ? `✗ Stopped at step ${idx}/${steps.length}: ${failed.label}` : "✗ Failed — see the log";
    else if (cur) {
      line = `Step ${idx}/${steps.length} · ${cur.label}`;
      if (pr && pr.step === cur.name) {
        if (pr.note) line += " · " + pr.note;
        if (pr.unit === "frame" && pr.total) line += ` · frame ${Math.round(pr.done)}/${Math.round(pr.total)}`;
        if (typeof pr.pct === "number") line += ` · ${Math.round(pr.pct)}%`;
      }
    } else line = "Starting…";
    // its upload runs in the background uploader (upload_worker.py): closing, restarting or updating the Studio does not stop it
    const background = job.status === "running" && !!q.background;
    if (background) line += " · ↗ in the background uploader — safe to close, restart or update the Studio";
    const stepPct = pr && running && pr.step === running.name && typeof pr.pct === "number" ? pr.pct : null;
    const eta = pr && pr.eta != null ? pr.eta : inner && inner.eta != null ? inner.eta : null;
    const elapsed = (job.finished || Date.now() / 1000) - (job.started || Date.now() / 1000);
    return { steps, overall: Math.max(0, Math.min(100, overall)), stepPct, line, eta: job.status === "running" ? eta : null,
      elapsed, rate: pr ? fmtRate(pr.rate, pr.rate_unit) : "", failed: failed || null, status: job.status, title: job.title || "Job", background };
  }

  function stepIcon(s) {
    return { done: '<b class="jp-ok">✓</b>', kept: '<b class="jp-ok" title="kept from the earlier run">✓</b>', running: '<i class="jp-spin" aria-label="running"></i>',
      failed: '<b class="jp-bad">✗</b>', paused: '<b class="jp-dim" title="paused">⏸</b>', blocked: '<b class="jp-dim">•</b>' }[s.status] || '<b class="jp-dim">•</b>';
  }

  /** The log, or — for a failed job with an empty log — its failed steps' error + fix (never an empty failed log). */
  function logText(job, m) {
    const out = job.output || "";
    if (out.trim() || job.status !== "failed") return out;
    const lines = m.steps.filter((s) => s.status === "failed").map((s) => `✗ ${s.label}: ${s.error || "failed"}` + (s.hint ? `\n  fix: ${s.hint}` : ""));
    if (job.error) lines.unshift("✗ " + job.error);
    return lines.length ? lines.join("\n") : "✗ the job failed without writing a log (the Studio's terminal may have more)";
  }

  /** The Performance indicator under a running job: which GPU / CPU encodes it and why (perf.py → job.perf). Pure. */
  function perfLine(perf) {
    if (!perf || !perf.label) return null;
    const icon = perf.saving ? "🔋" : perf.backend && perf.backend !== "cpu" ? "⚡" : "🖥";
    return { text: `${icon} ${perf.label}`, title: "Preferences → Performance decides this. " + (perf.reason || ""),
      cls: perf.saving ? "saving" : perf.backend && perf.backend !== "cpu" ? "gpu" : "cpu" };
  }

  function renderInto(el, job, opts) {
    opts = opts || {};
    const m = model(job);
    const pf = m.status === "running" ? perfLine(job.perf) : null;
    const pulse = m.status === "running" && m.stepPct == null;
    const list = m.steps.map((s) => `<li class="jp-step ${esc(s.status)}">${stepIcon(s)} <span class="jp-lbl">${esc(s.label)}</span>` +
      (s.status === "running" && typeof s.pct === "number" ? ` <span class="jp-pct">${Math.round(s.pct)}%</span>` : "") +
      (s.status === "kept" ? ' <span class="jp-dim">kept</span>' : "") +
      (s.seconds ? ` <span class="jp-dur">${fmtTime(s.seconds)}</span>` : "") +
      (s.status === "failed" && s.error ? `<div class="jp-err">${esc(s.error)}${s.hint ? `<br><span class="jp-hint">Fix: ${esc(s.hint)}</span>` : ""}</div>` : "") + "</li>").join("");
    const meta = [m.elapsed > 0 ? "elapsed " + fmtTime(m.elapsed) : "", m.eta != null ? "ETA " + fmtTime(m.eta) : "", m.rate].filter(Boolean).join(" · ");
    const btns = m.status === "failed" ? `<div class="jp-actions">
        <button type="button" class="btn primary jp-resume" data-mode="resume">Resume from failed step</button>
        ${m.failed && !m.failed.outer ? '<button type="button" class="btn jp-retry" data-mode="step">Retry this step only</button>' : ""}
        <button type="button" class="btn jp-restart" data-mode="restart">Start over</button>
        <button type="button" class="btn jp-remove" data-mode="remove" title="Remove it from the job list (its files stay)">✕ Remove</button></div>`
      : m.status === "paused" ? `<div class="jp-actions">
        <button type="button" class="btn primary jp-resume" data-mode="resume" title="Continue from where it paused">Resume</button>
        <button type="button" class="btn jp-restart" data-mode="restart">Start over</button>
        <button type="button" class="btn jp-remove" data-mode="remove" title="Cancel it and remove it from the job list (its files stay)">✕ Remove</button></div>`
      : m.status === "running" && (job.queue || {}).waitingPower ? `<div class="jp-actions">
        <button type="button" class="btn primary jp-powernow" data-mode="power-now" title="Start this export now, on battery">Start now anyway</button>
        <button type="button" class="btn jp-cancel" data-mode="cancel" title="Do not export it">Cancel</button></div>`
      : m.status === "running" && !job.pause_req && (job.spec || job.queue || job.chain) ? `<div class="jp-actions">
        <button type="button" class="btn jp-pause" data-mode="pause" title="Stop at the next safe point (a finished beat or upload chunk), release the CPU / GPU; Resume continues from there any time later">Pause</button></div>` : "";
    const html = `<div class="jp-card ${esc(m.status)}" role="group" aria-label="${esc(m.title)}">
      <div class="jp-head"><b class="jp-title">${esc(m.title)}</b> <span class="jp-big">${Math.floor(m.overall)}%</span></div>
      <div class="jp-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(m.overall)}"><i style="width:${m.overall.toFixed(1)}%"></i></div>
      <div class="jp-line" aria-live="polite">${esc(m.line)}</div>
      ${m.status === "running" ? `<div class="jp-bar jp-sub ${pulse ? "pulse" : ""}"><i style="width:${pulse ? 100 : m.stepPct.toFixed(1)}%"></i></div>` : ""}
      ${pulse ? '<div class="jp-dim jp-working">working…</div>' : ""}
      <div class="jp-meta">${esc(meta)}</div>
      ${pf ? `<div class="jp-perf ${pf.cls}" title="${esc(pf.title)}">${esc(pf.text)}</div>` : ""}
      <ol class="jp-steps">${list}</ol>${btns}
      ${opts.log !== false ? `<details class="jp-log"${opts.logOpen ? " open" : ""}><summary>Log</summary><pre>${esc(logText(job, m).slice(-6000))}</pre></details>` : ""}
    </div>`;
    // the same picture as last time (polled twice a second): no DOM rebuild, no relayout — the window stays smooth
    if (el.__khHtml === html) return m;
    el.__khHtml = html;
    el.innerHTML = html;
    el.querySelectorAll(".jp-actions button").forEach((b) => {
      b.onclick = () => (opts.onAction || act)(job, b.dataset.mode, m.failed);
    });
    const pre = el.querySelector(".jp-log pre"); if (pre) pre.scrollTop = pre.scrollHeight;
    return m;
  }

  async function act(job, mode, failed) {
    if (mode === "restart" && !confirm("Start over? Everything this job already finished is done again from the beginning.")) return null;
    if (mode === "remove") { // an unfinished / failed / paused job: off the list for good (never offered for Resume again)
      if (!confirm(`Remove “${job.title || job.label || "this job"}” from the job list?\n\nIt will not be offered for Resume again. Files it already made stay on disk.`)) return null;
      try {
        const r = await (await fetch("/live/queue", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "remove", id: job.id }) })).json();
        if (r.ok === false) throw new Error(r.error || "failed");
      } catch (e) { alert("Remove failed:\n\n" + e.message); return null; }
      const slot = tracked.get(job.id); if (slot) { clearTimeout(slot.timer); slot.el.remove(); }
      tracked.delete(job.id); closedFor.add(job.id);
      loadUnfinished();
      return { ok: true, removed: job.id };
    }
    if (mode === "power-now" || mode === "cancel") {  // Export when plugged in: Start now anyway · Cancel
      try { await fetch("/live/queue", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: mode === "cancel" ? "cancel" : "start-now", id: job.id }) }); } catch (_) {}
      track(job.id);
      return { ok: true, job: job.id };
    }
    if (mode === "pause") {
      try { await fetch("/live/queue", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "pause", id: job.id }) }); } catch (_) {}
      track(job.id);
      return { ok: true, job: job.id };
    }
    const body = { mode };
    if (mode === "step" && failed) { body.step = failed.name; body.chain = failed.chain || 1; }
    const url = "/live/run/" + encodeURIComponent(job.id) + "/resume";
    let r;
    if (window.KhError) r = await window.KhError.fetchJSON(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }, Object.assign({ job: job.id }, body));
    else { try { r = await (await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json(); } catch (e) { r = { ok: false, error: String(e && e.message || e) }; } }
    if (!r.ok) {
      const rep = r.report || { message: r.error || "", where: url };
      const t = window.KhError ? (window.KhError.report(window.KhError.make(rep)), window.KhError.text(window.KhError.make(rep))) : "✗ " + (r.error || "Unknown error — no message from " + url);
      alert((mode === "restart" ? "Start over" : mode === "step" ? "Retry this step" : "Resume") + " failed:\n\n" + t);
      return null;
    }
    track(r.job);
    return r;
  }

  // ---- the dock
  const tracked = new Map();
  let dock = null, closedFor = new Set();
  const refloat = () => { try { if (window.KhFloat) window.KhFloat.renderDock(); } catch (_) {} };
  const showDock = (id) => { if (dock.hidden && closedFor.has(id)) return; if (dock.hidden) { dock.hidden = false; refloat(); } };
  function ensureDock() {
    if (dock) return dock;
    dock = document.createElement("aside");
    dock.className = "jp-dock"; dock.id = "jobDock"; dock.setAttribute("aria-label", "Jobs");
    dock.innerHTML = '<header class="jp-dock-head"><b>Jobs</b><span class="jp-mini" aria-live="polite"></span><button type="button" class="jp-toggle" title="Collapse / expand" aria-expanded="true">▾</button><button type="button" class="jp-close" title="Hide">×</button></header><div class="jp-body"></div><div class="jp-unfinished"></div>';
    document.body.appendChild(dock);
    const tg = dock.querySelector(".jp-toggle");
    tg.onclick = () => {
      // folded to its mini bar only because a panel is open (float-window.js): ▴ opens it (until the panels close)
      if (dock.classList.contains("kh-auto-mini")) { dock.classList.remove("kh-auto-mini"); dock.dataset.khUserOpen = "1"; tg.textContent = "▾"; tg.setAttribute("aria-expanded", "true"); return; }
      const c = dock.classList.toggle("collapsed"); tg.textContent = c ? "▴" : "▾"; tg.setAttribute("aria-expanded", String(!c)); try { localStorage.setItem("kh.jobDock.collapsed", c ? "1" : ""); } catch (_) {} };
    // × hides the dock for the jobs it shows now (a job started later brings it back); their chips then show bottom left
    dock.querySelector(".jp-close").onclick = () => { closedFor = new Set(tracked.keys()); dock.hidden = true; refloat(); };
    try { if (localStorage.getItem("kh.jobDock.collapsed")) { dock.classList.add("collapsed"); tg.textContent = "▴"; } } catch (_) {}
    // drag it by its title bar anywhere — expanded or collapsed (double-click the title: back to the corner)
    const head = dock.querySelector(".jp-dock-head");
    head.title = "Drag to move · double-click to put it back in the corner";
    if (window.KhFloat && window.KhFloat.movable) window.KhFloat.movable(dock, "jobDock", head);
    return dock;
  }

  function notify(job, seenRunning) {
    const ok = job.status === "done";
    try {
      const ac = new (window.AudioContext || window.webkitAudioContext)();
      const chime = () => {
        const o = ac.createOscillator(), g = ac.createGain();
        o.frequency.value = ok ? 880 : 220; g.gain.setValueAtTime(0.08, ac.currentTime); g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + 0.5);
        o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + 0.5);
      };
      // Preferences → Recording → Sound output device (sound-output.js) — the chime plays where the Studio's sounds go
      const S = window.KhordegirSound;
      if (S && S.applyCtx) S.applyCtx(ac, "studio").then(chime, chime); else chime();
    } catch (_) {}
    // a system notification when you would not see it: the page is hidden, or (float-window.js) the job's panel is
    // minimised / closed — through the desktop app when it runs in it, else the browser's own notifications
    // (not for a job that had already ended when the panel first saw it: nothing new happened)
    const want = seenRunning !== false && (document.hidden !== false || !!(window.KhFloat && window.KhFloat.wantsNotice(job)));
    if (!want) return;
    const ex = job.export || {};
    if (job.status === "paused") return;  // you pressed Pause: nothing to tell
    const title = (ok ? "✓ " : "✗ ") + (ex.outName ? (ex.publish ? "Export + upload " : "Export ") + ex.outName : (job.title || "Job"));
    const body = ok ? (ex.publish ? "Exported, uploaded and scheduled" : "Finished")
      : job.stopped ? "Stopped — press Resume in the Studio to continue" : "Stopped — open the Studio to resume";
    try {
      const desk = window.khordegirDesktop;
      if (desk && typeof desk.notify === "function") { desk.notify(title, body); return; }
      if (window.Notification && Notification.permission === "granted") new Notification(title, { body });
    } catch (_) {}
  }

  function track(id, opts) {
    if (!id) return;
    ensureDock(); showDock(id);
    if (window.Notification && Notification.permission === "default") { try { Notification.requestPermission(); } catch (_) {} }
    let slot = tracked.get(id);
    if (!slot) {
      const el = document.createElement("div"); el.className = "jp-slot";
      dock.querySelector(".jp-body").prepend(el);
      slot = { el, timer: 0, last: null, opts: opts || {} };
      tracked.set(id, slot);
    }
    clearTimeout(slot.timer);
    const tick = async () => {
      let job;
      // ?tail: the last 8 kB of the log are all the panel shows (the whole log is up to 60 kB, read twice a second)
      try { job = await (await fetch("/live/run/" + encodeURIComponent(id) + "?tail=8000")).json(); } catch (_) { slot.timer = setTimeout(tick, 1500); return; }
      if (job.error) return;
      const open = slot.el.querySelector(".jp-log") && slot.el.querySelector(".jp-log").open;
      const m = renderInto(slot.el, job, { logOpen: open });
      dock.querySelector(".jp-mini").innerHTML = `<span class="jp-mini-bar"><i style="width:${m.overall.toFixed(1)}%"></i></span> ${Math.floor(m.overall)}% ${esc(m.line.slice(0, 60))}`;
      if (slot.opts.onUpdate) slot.opts.onUpdate(job, m);
      // every job update, for the floating panels' chips + the taskbar progress (float-window.js)
      try { document.dispatchEvent(new CustomEvent("kh-job", { detail: { job, model: m } })); } catch (_) {}
      // Upload-only mode reads the progress every few seconds (the jobs run on the server either way)
      if (job.status === "running") { slot.last = "running"; slot.timer = setTimeout(tick, pollMs()); return; }
      if (slot.last !== job.status) { notify(job, slot.last === "running"); if (slot.opts.onDone) slot.opts.onDone(job, m); }
      slot.last = job.status;
      loadUnfinished();
    };
    tick();
  }

  /** How often a running job is read: once a second (progress moves smoothly at that rate), every 4 s while the
   *  window is hidden, Upload-only mode's own slow rate when it is on. */
  function pollMs() {
    if (typeof document !== "undefined" && document.hidden) return 4000;
    return window.KhPower ? window.KhPower.pollMs(1000) : 1000;
  }

  async function loadUnfinished() {
    let r;
    try { r = await (await fetch("/live/jobs")).json(); } catch (_) { return; }
    const list = (r.jobs || []).filter((j) => !tracked.has(j.id));
    (r.running || []).forEach((j) => { if (!tracked.has(j.id)) track(j.id); });
    if (!list.length) { if (dock) dock.querySelector(".jp-unfinished").innerHTML = ""; return; }
    ensureDock(); if (list.some((j) => !closedFor.has(j.id))) showDock("");
    dock.querySelector(".jp-unfinished").innerHTML = "<b>Unfinished jobs</b>" + list.map((j) =>
      `<div class="jp-un"><span>${esc(j.label)}</span> <button type="button" class="btn primary" data-id="${esc(j.id)}" data-mode="resume">Resume</button> <button type="button" class="btn" data-id="${esc(j.id)}" data-mode="restart">Start over</button> <button type="button" class="btn jp-remove" data-id="${esc(j.id)}" data-mode="remove" title="Remove it from the list — it will not be offered again (its files stay)">✕ Remove</button></div>`).join("");
    dock.querySelectorAll(".jp-un button").forEach((b) => { b.onclick = () => act({ id: b.dataset.id, label: (list.find((j) => j.id === b.dataset.id) || {}).title }, b.dataset.mode, null); });
  }

  const api = { model, renderInto, track, act, loadUnfinished, fmtTime, fmtRate, perfLine, pollMs };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof window !== "undefined") {
    window.JobPanel = api;
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", loadUnfinished); else loadUnfinished();
  }
})();
