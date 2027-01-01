/* Job windows + Jobs & queue — several exports / uploads at once, from any project.
 *
 * KhJobs.open(id)    every job gets its own floating window (float-window.js: drag, resize, minimise to a chip): its
 *                    queue place ("Queued — #2 for the YouTube upload queue" + Start now · Move up · Cancel), its live
 *                    steps / % / ETA / log (job-panel.js), Pause · Cancel while it runs, the full error report with
 *                    Copy details + Resume when it failed, the file (and the YouTube link) when it is done.
 * KhJobs.openQueue() the Jobs & queue panel: every job of the Studio (any project) — project, job, step, %, ETA, queue
 *                    place — with ▲ ▼ (reorder a queue), Start now (run in parallel), Pause, Cancel, Resume, Open; and
 *                    the two switches: Upload simultaneously · Exports in parallel (default: one at a time, queued —
 *                    recording stays smooth and one YouTube upload uses the quota at a time).
 * Data: GET /live/queue, POST /live/queue {action: move|now|pause|cancel|resume|dismiss|parallel, id, to, lane, on},
 * GET /live/run/<id> (the job + .queue: its place). A window whose job ends well closes by itself after a short countdown
 * (job-autoclose.js; hover / click / Keep open keeps it). Pure helpers (rowModel, queueLine) are exported for node tests.
 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const LANE = { export: "export", upload: "YouTube upload" };

  function fmtTime(sec) {
    if (sec == null || !isFinite(sec)) return "";
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  }

  /** "Queued — #2 for the YouTube upload queue" for a job waiting for its lane, else "". */
  function queueLine(q) {
    if (!q || !q.queued) return "";
    return q.position ? `Queued — #${q.position} for the ${LANE[q.lane] || q.lane} queue` : `Waiting for the ${LANE[q.lane] || q.lane} queue`;
  }

  /** One row of the Jobs & queue panel (from a /live/queue job). */
  function rowModel(b) {
    const state = b.status === "running" ? (b.queued ? "queued" : "running") : b.status === "done" ? "done" : b.status === "paused" ? "paused"
      : b.cancelled ? "cancelled" : b.stopped ? "stopped" : "failed";
    const where = state === "queued" ? `#${b.position || "?"} ${LANE[b.lane] || b.lane}` : state === "running" ? (b.now ? "running (started now)" : "running")
      : state === "paused" ? "paused — Resume any time" : state === "stopped" ? "stopped" : state;
    const actions = [];
    if (state === "queued") actions.push("up", "down", "now", "cancel");
    if (state === "running") actions.push("pause", "cancel");
    if (state === "paused") actions.push("resume", "cancel");
    if (state === "failed" || state === "stopped" || state === "cancelled") actions.push("resume");
    actions.push("remove");
    actions.push("open");
    return { id: b.id, project: b.projectTitle || b.project || "", name: b.out || b.title || "Job", step: state === "queued" ? queueLine(b) : b.step || "",
      pct: state === "done" ? 100 : Math.floor(b.pct || 0), eta: state === "running" && b.eta != null ? fmtTime(b.eta) : "", state, where, actions };
  }

  async function post(body) {
    const opts = { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    let r;
    if (root.KhError) r = await root.KhError.fetchJSON("/live/queue", opts, body);
    else { try { r = await (await fetch("/live/queue", opts)).json(); } catch (e) { r = { ok: false, error: String(e && e.message || e) }; } }
    if (!r.ok && root.KhError && r.report) root.KhError.report(r.report);
    return r;
  }

  // ---------------------------------------------------------------- one window per job
  const wins = new Map();  // id -> {dlg, panel, el}
  let cascade = 0;

  function make(id) {
    let w = null;
    const dlg = document.createElement("dialog");
    dlg.className = "wide jobwin"; dlg.dataset.job = id; dlg.setAttribute("aria-label", "Job");
    dlg.setAttribute("data-feature", "export.job_window");
    dlg.innerHTML = `<header class="ex-head jw-head"><h2 class="jw-title">Job</h2><span class="ex-wbtns">
        <button type="button" class="ex-x ex-min jw-min" title="Minimise — it goes on; its chip (bottom left) shows the step, % and ETA" aria-label="Minimise">–</button>
        <button type="button" class="ex-x jw-close" title="Close — the job goes on" aria-label="Close">×</button></span></header>
      <div class="jw-body"><p class="jw-sub"></p><p class="jw-queue" hidden></p>
        <p class="ex-row jw-acts"></p><div class="jw-card jp-inline"></div>
        <div class="kh-error-box jw-error" data-kh-error-box hidden role="alert"></div><div class="jw-result"></div></div>`;
    document.body.appendChild(dlg);
    const n = cascade++ % 6;
    const panel = root.KhFloat.make(dlg, {
      key: "job:" + id, label: "Job", handle: dlg.querySelector(".jw-head"), minButton: dlg.querySelector(".jw-min"),
      // a job window opens beside the last one; its place is kept while the Studio is open
      load: () => (w && w.st) || { x: Math.max(0, (root.innerWidth || 1280) - 560 - 20 - n * 28), y: 60 + n * 28, w: 540 },
      save: (st) => { if (w) w.st = st; },
      reopen: () => open(id), owns: (job) => !!job && job.id === id,
    });
    dlg.querySelector(".jw-close").onclick = () => dlg.close();
    w = { id, dlg, panel, st: null, job: null };
    wins.set(id, w);
    return w;
  }

  function render(w, job) {
    const before = w.job && w.job.status;
    w.job = job;
    const q = job.queue || {};
    const ex = job.export || {};
    const dlg = w.dlg;
    dlg.querySelector(".jw-title").textContent = (ex.publish ? "Export + upload " : ex.outName ? "Export " : "") + (ex.outName || job.title || "Job");
    dlg.querySelector(".jw-sub").textContent = [ex.projectTitle || ex.projectName || q.project ? "Project: " + (ex.projectTitle || ex.projectName || q.project) : "", job.title && ex.outName ? job.title : ""].filter(Boolean).join(" · ");
    const ql = job.status === "running" && (job.waiting || q.queued) ? queueLine(Object.assign({ queued: true, lane: (job.waiting || {}).lane }, q)) : "";
    const qel = dlg.querySelector(".jw-queue"); qel.hidden = !ql; qel.textContent = ql;
    const acts = [];
    if (ql) acts.push('<button type="button" class="btn primary" data-a="now" title="Run it now, beside the jobs already running">Start now (run in parallel)</button>', '<button type="button" class="btn" data-a="up">Move up</button>');
    if (job.status === "paused") acts.push('<button type="button" class="btn primary" data-a="resume" title="Continue from where it paused">Resume</button>');
    if (job.status === "running") acts.push(`<button type="button" class="btn" data-a="pause" title="Stop at the next safe point (a finished beat or upload chunk) — Resume continues from there any time later, also after a restart">Pause</button>`,
      '<button type="button" class="btn" data-a="cancel" title="Stop it and leave it out of the queue">Cancel</button>');
    dlg.querySelector(".jw-acts").innerHTML = acts.join(" ");
    dlg.querySelectorAll(".jw-acts [data-a]").forEach((b) => {
      b.onclick = async () => {
        const a = b.dataset.a;
        b.disabled = true;
        await post(a === "up" ? { action: "move", id: w.id, to: Math.max(1, (q.position || 1) - 1) } : { action: a, id: w.id });
        refresh(w.id);
      };
    });
    if (root.JobPanel) {
      const card = dlg.querySelector(".jw-card");
      const open = card.querySelector(".jp-log") && card.querySelector(".jp-log").open;
      root.JobPanel.renderInto(card, job, { logOpen: open, onAction: async (jb, mode, failed) => { const r = await root.JobPanel.act(jb, mode, failed); if (r && r.ok) refresh(r.job); } });
    }
    const err = dlg.querySelector(".jw-error");
    if (job.status === "failed" && root.KhError) {
      if (err.dataset.for !== job.id + ":" + (job.finished || "")) {
        const failed = ((job.inner && job.inner.steps) || []).find((x) => x.status === "failed");
        const lines = (job.output || "").trim().split("\n");
        const why = lines.filter((x) => /^\s*[✗■]/.test(x)).pop();
        root.KhError.show(err, root.KhError.make({ title: job.stopped ? "Stopped" : "The job stopped", where: "job " + job.id + (job.label ? " · " + job.label : ""),
          message: (why || "").replace(/^\s*[✗■]\s*/, "") || (failed && failed.error) || "", hint: (failed && failed.hint) || "",
          extra: "job log (last lines):\n" + lines.slice(-40).join("\n") }));
        err.dataset.for = job.id + ":" + (job.finished || "");
      }
    } else { err.hidden = true; err.dataset.for = ""; }
    const res = dlg.querySelector(".jw-result");
    if (job.status === "done") {
      const m = (job.output || "").match(/✓ (https:\/\/youtu\.be\/[\w-]+)/);
      res.innerHTML = (ex.out ? `✓ <span class="hint">${esc(ex.out)}</span>` : "✓ Done") + (m ? ` · ▶ <a href="${esc(m[1])}" target="_blank" rel="noopener">${esc(m[1])}</a>` : "");
    } else res.innerHTML = "";
    // it just ended well while you had it open: "Done ✓ — closing in 3s", then it closes (job-autoclose.js);
    // the file / link stays one click away in a toast + the job's chip
    if (before === "running" && root.KhAutoClose && root.KhAutoClose.isSuccess(job)) armAutoClose(w, job);
  }

  function armAutoClose(w, job) {
    const ex = job.export || {};
    const m = (job.output || "").match(/✓ (https:\/\/youtu\.be\/[\w-]+)/);
    const name = ex.outName || job.title || "Job";
    const actions = [{ label: "Show", run: () => open(w.id) }];
    if (m) actions.push({ label: "▶ YouTube", href: m[1] });
    if (ex.outName && root.studio && root.studio.act) actions.push({ label: "Exports…", run: () => root.studio.act("exportsDlg") });
    root.KhAutoClose.arm(w.dlg, { toast: { text: "✓ " + (ex.publish ? "Exported + uploaded " : ex.outName ? "Exported " : "Done: ") + name, actions } });
  }

  async function fetchJob(id) {
    try { const j = await (await fetch("/live/run/" + encodeURIComponent(id))).json(); return j && j.id ? j : null; } catch (_) { return null; }
  }
  async function refresh(id) {
    const job = await fetchJob(id);
    if (!job) return;
    const w = wins.get(id);
    if (w) render(w, job);
    if (root.JobPanel && job.status === "running") root.JobPanel.track(id);  // live updates (kh-job) + its chip
  }

  async function open(id) {
    if (!id || !root.KhFloat) return null;
    const w = wins.get(id) || make(id);
    w.panel.show();
    await refresh(id);
    return w;
  }

  // ---------------------------------------------------------------- Jobs & queue (the Jobs panel)
  // A compact floating panel (float-window.js: no backdrop, drag, resize, minimise, dock to a side) — the Studio's
  // stage, prompter and controls stay usable while it is open. One card per job: state, name, project, a progress bar,
  // step · % · ETA, its actions, and its log (collapsed; its own scroll area). Filter: All · Active · Done · Failed.
  let qwin = null, qtimer = 0, qlast = null;
  const FILTERS = { all: () => true, active: (x) => /^(running|queued|paused)$/.test(x.state), done: (x) => x.state === "done",
    failed: (x) => /^(failed|stopped|cancelled)$/.test(x.state) };
  const ICON = { running: '<i class="fl-spin" aria-label="running"></i>', queued: "⏳", paused: "⏸", done: "✓", failed: "✗", stopped: "■", cancelled: "✕" };
  const B = { up: ["▲", "Move up in its queue"], down: ["▼", "Move down"], now: ["Start now", "Run it now, in parallel"],
    pause: ["Pause", "Stop at the next safe point — Resume continues from there, any time later"],
    cancel: ["Cancel", "Stop it and take it out of the queue"], resume: ["Resume", "Continue from where it stopped"],
    dismiss: ["✓ Clear", "Remove from this list"], remove: ["✕", "Remove it from the list — a queued, running or paused job is cancelled first (asks); its files stay"],
    open: ["Details", "Its own window: every step, the full report"] };
  /** Which filter tab a row is counted under, and the counts of each (pure). */
  function counts(rows) {
    const c = {}; Object.keys(FILTERS).forEach((k) => { c[k] = rows.filter(FILTERS[k]).length; }); return c;
  }
  function getFilter() { try { return localStorage.getItem("kh.jobs.filter") || "all"; } catch (_) { return "all"; } }
  function setFilter(f) { try { localStorage.setItem("kh.jobs.filter", f); } catch (_) {} }

  function makeQueue() {
    const dlg = document.createElement("dialog");
    dlg.id = "dlgQueue"; dlg.className = "wide jobwin queue jobs-panel"; dlg.setAttribute("aria-labelledby", "qTitle");
    dlg.setAttribute("data-feature", "export.queue_panel");
    dlg.innerHTML = `<header class="ex-head jw-head" id="qHead" title="Drag to move · double-click to minimise"><h2 id="qTitle">Jobs &amp; queue</h2>
        <span class="q-count" id="qCount" aria-live="polite"></span><span class="ex-wbtns">
        <button type="button" class="ex-x ex-min" id="qMin" title="Minimise — every job goes on" aria-label="Minimise">–</button>
        <button type="button" class="ex-x" id="qClose" title="Close (Esc) — every job goes on" aria-label="Close">×</button></span></header>
      <nav class="q-tabs" role="tablist" aria-label="Show">${Object.keys(FILTERS).map((k) => `<button type="button" role="tab" class="q-tab" data-f="${k}">${k[0].toUpperCase() + k.slice(1)} <b></b></button>`).join("")}</nav>
      <div class="jw-body q-list" id="qBody" role="list"></div>
      <p class="hint q-empty" id="qEmpty">No exports or uploads yet.</p>
      <footer class="q-foot">
        <label class="check" title="Off (recommended): one YouTube upload at a time, the next starts by itself — one channel, one quota"><input type="checkbox" id="qUpPar"> Upload simultaneously</label>
        <label class="check" title="Off (recommended): one heavy export at a time, the next starts by itself — recording stays smooth"><input type="checkbox" id="qExPar"> Exports in parallel</label>
        <span class="grow"></span>
        <button type="button" class="btn" id="qPauseAll" title="Pause every export and upload at its next safe point — Resume continues any time later">Pause all</button>
        <button type="button" class="btn" id="qResumeAll" title="Resume every paused job">Resume all</button></footer>`;
    document.body.appendChild(dlg);
    const panel = root.KhFloat.make(dlg, { key: "queue", label: "Jobs & queue", handle: dlg.querySelector("#qHead"), minButton: dlg.querySelector("#qMin"),
      dockWidth: 420,
      // first time: a compact column at the right, under the menu bar — the stage stays in view
      load: () => (root.studio && root.studio.prefs && (root.studio.prefs().floatWin || {}).queue) || { w: 440 },
      save: (st) => { if (root.studio && root.studio.saveFloat) root.studio.saveFloat("queue", st); },
      reopen: () => openQueue(), owns: () => false });
    dlg.querySelector("#qClose").onclick = () => dlg.close();
    dlg.addEventListener("close", () => { clearTimeout(qtimer); });
    dlg.querySelector("#qUpPar").onchange = (ev) => setPar("upload", ev.target.checked);
    dlg.querySelector("#qExPar").onchange = (ev) => setPar("export", ev.target.checked);
    dlg.querySelector("#qPauseAll").onclick = async () => { const r = await post({ action: "pause-all" }); if (r.ok) renderQueue(r); };
    dlg.querySelector("#qResumeAll").onclick = async () => { const r = await post({ action: "resume-all" }); if (r.ok) renderQueue(r); };
    dlg.querySelectorAll(".q-tab").forEach((t) => { t.onclick = () => { setFilter(t.dataset.f); if (qlast) renderQueue(qlast); }; });
    qwin = { dlg, panel, cards: new Map() };
    return qwin;
  }
  async function setPar(lane, on) {
    const r = await post({ action: "parallel", lane, on });
    if (r.ok) { if (root.studio && root.studio.saveQueue) root.studio.saveQueue(r.lanes); renderQueue(r); }
  }

  // one card per job, kept between polls (only what changed is redrawn: a button under the pointer stays, an open log
  // stays open and keeps its scroll place)
  function cardFor(x) {
    let c = qwin.cards.get(x.id);
    if (c) return c;
    const el = document.createElement("div");
    el.className = "q-row"; el.dataset.id = x.id; el.setAttribute("role", "listitem");
    el.innerHTML = `<div class="q-main"></div><div class="q-acts"></div><div class="q-log" hidden><pre tabindex="0" aria-label="Log"></pre></div>`;
    c = { el, main: el.querySelector(".q-main"), acts: el.querySelector(".q-acts"), log: el.querySelector(".q-log"), pre: el.querySelector(".q-log pre"),
      logOpen: false, logTimer: 0, html: "", ahtml: "" };
    qwin.cards.set(x.id, c);
    return c;
  }
  async function pullLog(id) {
    const c = qwin && qwin.cards.get(id);
    if (!c || !c.logOpen || !qwin.dlg.open) return;
    clearTimeout(c.logTimer);
    let job = null;
    try { job = await (await fetch("/live/run/" + encodeURIComponent(id) + "?tail=8000")).json(); } catch (_) { job = null; }
    if (!c.logOpen) return;
    const text = job && root.JobPanel ? (job.output || "").trim() || (job.status === "failed" ? "✗ " + (job.error || "failed — no log") : "(no log yet)") : (job && job.output) || "(no log yet)";
    const atEnd = c.pre.scrollHeight - c.pre.scrollTop - c.pre.clientHeight < 24;
    if (c.pre.textContent !== text) { c.pre.textContent = text.slice(-8000); if (atEnd) c.pre.scrollTop = c.pre.scrollHeight; }
    if (job && job.status === "running") c.logTimer = setTimeout(() => pullLog(id), 2000);
  }
  function renderQueue(r) {
    qlast = r;
    const d = qwin.dlg;
    d.querySelector("#qUpPar").checked = !!(r.lanes && r.lanes.upload && r.lanes.upload.parallel);
    d.querySelector("#qExPar").checked = !!(r.lanes && r.lanes.export && r.lanes.export.parallel);
    const all = (r.jobs || []).map(rowModel);
    const n = counts(all);
    let f = getFilter(); if (!FILTERS[f]) f = "all";
    d.querySelectorAll(".q-tab").forEach((t) => { const on = t.dataset.f === f; t.classList.toggle("on", on); t.setAttribute("aria-selected", String(on)); t.querySelector("b").textContent = n[t.dataset.f] ? String(n[t.dataset.f]) : ""; });
    const run = all.filter((x) => x.state === "running").length, nq = all.filter((x) => x.state === "queued").length;
    d.querySelector("#qCount").textContent = [run ? run + " running" : "", nq ? nq + " queued" : ""].filter(Boolean).join(" · ");
    const pa = d.querySelector("#qPauseAll"), ra = d.querySelector("#qResumeAll");
    pa.hidden = !all.some((x) => x.state === "running" || x.state === "queued");
    ra.hidden = !all.some((x) => x.state === "paused");
    const rows = all.filter(FILTERS[f]);
    const empty = d.querySelector("#qEmpty");
    empty.hidden = !!rows.length;
    empty.textContent = all.length ? "Nothing here — " + (f === "active" ? "no job is running or waiting." : f === "done" ? "no job has finished yet." : "no job failed.") : "No exports or uploads yet.";
    const body = d.querySelector("#qBody");
    const keep = new Set(rows.map((x) => x.id));
    qwin.cards.forEach((c, id) => { if (!keep.has(id)) { clearTimeout(c.logTimer); c.el.remove(); qwin.cards.delete(id); } });
    rows.forEach((x, i) => {
      const b = (r.jobs || []).find((j) => j.id === x.id) || {};
      const c = cardFor(x);
      c.el.className = "q-row q-" + x.state + (c.logOpen ? " log-open" : "");
      const bar = x.state === "queued" ? "" : `<div class="q-prog${x.state === "running" && !x.pct ? " pulse" : ""}" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${x.pct}"><i style="width:${x.state === "running" && !x.pct ? 100 : x.pct}%"></i></div>`;
      const sub = [x.project, x.where !== x.state ? x.where : ""].filter(Boolean).join(" · ");
      const html = `<div class="q-top"><span class="q-ico" aria-hidden="true">${ICON[x.state] || "•"}</span>
          <span class="q-name"><b title="${esc(x.name)}">${esc(x.name)}</b>${sub ? `<small>${esc(sub)}</small>` : ""}</span>
          ${x.state === "queued" ? "" : `<span class="q-pct">${x.pct}%</span>`}</div>${bar}
        <div class="q-line"><span class="q-step" title="${esc(x.step)}">${esc(x.step || (x.state === "done" ? "Done" : ""))}</span>${x.eta ? `<span class="q-eta">ETA ${esc(x.eta)}</span>` : ""}</div>`;
      if (c.html !== html) { c.html = html; c.main.innerHTML = html; }
      const failedish = /^(failed|stopped|cancelled)$/.test(x.state);
      const btns = x.actions.filter((a) => a !== "remove" && a !== "open").map((a) => {
        const lbl = a === "resume" && failedish ? "↻ Retry" : B[a][0];
        const tip = a === "resume" && failedish ? "Resume from the step that stopped — nothing finished is done again" : B[a][1];
        return `<button type="button" class="btn${a === "resume" || a === "now" ? " primary" : ""}" data-a="${a}" title="${esc(tip)}">${esc(lbl)}</button>`;
      });
      if (x.state === "done" && b.out) btns.push(`<a class="btn" data-a="play" href="/recordings/${encodeURIComponent(b.out)}" target="_blank" rel="noopener" title="Open the finished file">▶ Open file</a>`);
      btns.push(`<button type="button" class="btn q-logbtn" data-a="log" aria-expanded="${c.logOpen}" title="Show / hide this job's log">${c.logOpen ? "Hide log" : "Log"}</button>`);
      btns.push(`<span class="grow"></span><button type="button" class="btn q-sub" data-a="open" title="${esc(B.open[1])}">${B.open[0]}</button>`);
      btns.push(`<button type="button" class="btn q-sub q-x" data-a="remove" title="${esc(B.remove[1])}" aria-label="Remove">${B.remove[0]}</button>`);
      const ahtml = btns.join("");
      if (c.ahtml !== ahtml) {
        c.ahtml = ahtml; c.acts.innerHTML = ahtml;
        c.acts.querySelectorAll("[data-a]").forEach((btn) => {
          btn.onclick = async (ev) => {
            const a = btn.dataset.a, id = x.id, job = ((qlast && qlast.jobs) || []).find((j) => j.id === id) || {};
            if (a === "play") return;  // the link opens the file
            ev.preventDefault();
            if (a === "open") { open(id); return; }
            if (a === "log") {
              c.logOpen = !c.logOpen; c.log.hidden = !c.logOpen;
              if (c.logOpen) pullLog(id); else clearTimeout(c.logTimer);
              renderQueue(qlast);
              return;
            }
            if (a === "remove" && (job.status === "running" || job.status === "paused")
                && !confirm(`Remove “${job.out || job.title || "this job"}”? It is cancelled first. What it already finished stays on disk.`)) return;
            btn.disabled = true;
            const bodyQ = a === "up" ? { action: "move", id, to: Math.max(1, (job.position || 1) - 1) } : a === "down" ? { action: "move", id, to: (job.position || 1) + 1 } : { action: a, id };
            const res = await post(bodyQ);
            if (res.ok) { renderQueue(res); if (a === "resume" && res.job && root.JobPanel) root.JobPanel.track(res.job); }
            else btn.disabled = false;
          };
        });
      }
      c.log.hidden = !c.logOpen;
      if (body.children[i] !== c.el) body.insertBefore(c.el, body.children[i] || null);
    });
  }
  async function pollQueue() {
    clearTimeout(qtimer);
    if (!qwin || !qwin.dlg.open) return;
    try { renderQueue(await (await fetch("/live/queue")).json()); } catch (_) {}
    qtimer = setTimeout(pollQueue, document.hidden || (root.KhPower && root.KhPower.on) ? 5000 : 1500);
  }
  function openQueue() {
    if (!root.KhFloat) return;
    if (!qwin) makeQueue();
    qwin.panel.show();
    pollQueue();
  }
  /** Open the Jobs panel, or close it when it is already on screen (the J hotkey / the menu). */
  function toggleQueue() {
    if (qwin && qwin.panel.expanded() && qwin.panel.isFront()) { qwin.dlg.close(); return false; }  // covered by another panel: forward
    openQueue(); return true;
  }

  const api = { open, openQueue, toggleQueue, counts, refresh, rowModel, queueLine, wins, get queueData() { return qlast; } };
  root.KhJobs = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  // every job update (job-panel.js) refreshes its open window
  if (typeof document !== "undefined" && document.addEventListener) {
    document.addEventListener("kh-job", (ev) => { const d = ev.detail || {}; const w = d.job && wins.get(d.job.id); if (w && w.dlg.open) render(w, d.job); });
  }
})(typeof window !== "undefined" ? window : globalThis);
