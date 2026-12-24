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

  // ---------------------------------------------------------------- Jobs & queue
  let qwin = null, qtimer = 0, qlast = null;
  function makeQueue() {
    const dlg = document.createElement("dialog");
    dlg.id = "dlgQueue"; dlg.className = "wide jobwin queue"; dlg.setAttribute("aria-labelledby", "qTitle");
    dlg.setAttribute("data-feature", "export.queue_panel");
    dlg.innerHTML = `<header class="ex-head jw-head" id="qHead"><h2 id="qTitle">Jobs &amp; queue</h2><span class="ex-wbtns">
        <button type="button" class="ex-x ex-min" id="qMin" title="Minimise" aria-label="Minimise">–</button>
        <button type="button" class="ex-x" id="qClose" title="Close — every job goes on" aria-label="Close">×</button></span></header>
      <div class="jw-body"><p class="ex-row q-switches">
        <label class="check" title="Off (recommended): one YouTube upload at a time, the next starts by itself — one channel, one quota"><input type="checkbox" id="qUpPar"> Upload simultaneously</label>
        <label class="check" title="Off (recommended): one heavy export at a time, the next starts by itself — recording stays smooth"><input type="checkbox" id="qExPar"> Exports in parallel</label>
        <button type="button" class="btn" id="qPauseAll" title="Pause every export and upload at its next safe point — Resume continues any time later">Pause all</button>
        <button type="button" class="btn" id="qResumeAll" title="Resume every paused job">Resume all</button></p>
        <table class="q-table"><thead><tr><th>Project</th><th>Job</th><th>Step</th><th>%</th><th>ETA</th><th>Queue</th><th></th></tr></thead><tbody id="qBody"></tbody></table>
        <p class="hint" id="qEmpty">No exports or uploads yet.</p></div>`;
    document.body.appendChild(dlg);
    const panel = root.KhFloat.make(dlg, { key: "queue", label: "Jobs & queue", handle: dlg.querySelector("#qHead"), minButton: dlg.querySelector("#qMin"),
      load: () => (root.studio && root.studio.prefs && (root.studio.prefs().floatWin || {}).queue) || { w: 760 },
      save: (st) => { if (root.studio && root.studio.saveFloat) root.studio.saveFloat("queue", st); },
      reopen: () => openQueue(), owns: () => false });
    dlg.querySelector("#qClose").onclick = () => dlg.close();
    dlg.addEventListener("close", () => { clearTimeout(qtimer); });
    dlg.querySelector("#qUpPar").onchange = (ev) => setPar("upload", ev.target.checked);
    dlg.querySelector("#qExPar").onchange = (ev) => setPar("export", ev.target.checked);
    dlg.querySelector("#qPauseAll").onclick = async () => { const r = await post({ action: "pause-all" }); if (r.ok) renderQueue(r); };
    dlg.querySelector("#qResumeAll").onclick = async () => { const r = await post({ action: "resume-all" }); if (r.ok) renderQueue(r); };
    qwin = { dlg, panel };
    return qwin;
  }
  async function setPar(lane, on) {
    const r = await post({ action: "parallel", lane, on });
    if (r.ok) { if (root.studio && root.studio.saveQueue) root.studio.saveQueue(r.lanes); renderQueue(r); }
  }
  function renderQueue(r) {
    qlast = r;
    const d = qwin.dlg;
    d.querySelector("#qUpPar").checked = !!(r.lanes && r.lanes.upload && r.lanes.upload.parallel);
    d.querySelector("#qExPar").checked = !!(r.lanes && r.lanes.export && r.lanes.export.parallel);
    const rows = (r.jobs || []).map(rowModel);
    const pa = d.querySelector("#qPauseAll"), ra = d.querySelector("#qResumeAll");
    if (pa) pa.hidden = !rows.some((x) => x.state === "running" || x.state === "queued");
    if (ra) ra.hidden = !rows.some((x) => x.state === "paused");
    d.querySelector("#qEmpty").hidden = !!rows.length;
    const B = { up: ["▲", "Move up in its queue"], down: ["▼", "Move down"], now: ["Start now", "Run it now, in parallel"], pause: ["Pause", "Stop at the next safe point — Resume continues from there, any time later"],
      cancel: ["Cancel", "Stop it and take it out of the queue"], resume: ["Resume", "Continue from where it stopped"], dismiss: ["✓ Clear", "Remove from this list"], remove: ["✕ Remove", "Remove it from the list — a queued, running or paused job is cancelled first (asks); its files stay"], open: ["Open", "Its own window"] };
    d.querySelector("#qBody").innerHTML = rows.map((x) => `<tr class="q-${esc(x.state)}" data-id="${esc(x.id)}"><td>${esc(x.project)}</td><td><b>${esc(x.name)}</b></td>
      <td class="q-step">${esc(x.step)}</td><td>${x.state === "queued" ? "" : x.pct + "%"}</td><td>${esc(x.eta)}</td><td>${esc(x.where)}</td>
      <td class="q-acts">${x.actions.map((a) => `<button type="button" class="btn" data-a="${a}" title="${esc(B[a][1])}">${esc(B[a][0])}</button>`).join("")}</td></tr>`).join("");
    d.querySelectorAll("#qBody tr").forEach((tr) => {
      const b = (r.jobs || []).find((j) => j.id === tr.dataset.id);
      tr.querySelectorAll("[data-a]").forEach((btn) => {
        btn.onclick = async () => {
          const a = btn.dataset.a, id = tr.dataset.id;
          if (a === "open") { open(id); return; }
          if (a === "remove" && b && (b.status === "running" || b.status === "paused")
              && !confirm(`Remove “${b.out || b.title || "this job"}”? It is cancelled first. What it already finished stays on disk.`)) return;
          btn.disabled = true;
          const body = a === "up" ? { action: "move", id, to: Math.max(1, (b.position || 1) - 1) } : a === "down" ? { action: "move", id, to: (b.position || 1) + 1 } : { action: a, id };
          const res = await post(body);
          if (res.ok) { renderQueue(res); if (a === "resume" && res.job && root.JobPanel) root.JobPanel.track(res.job); }
          else btn.disabled = false;
        };
      });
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

  const api = { open, openQueue, refresh, rowModel, queueLine, wins, get queueData() { return qlast; } };
  root.KhJobs = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  // every job update (job-panel.js) refreshes its open window
  if (typeof document !== "undefined" && document.addEventListener) {
    document.addEventListener("kh-job", (ev) => { const d = ev.detail || {}; const w = d.job && wins.get(d.job.id); if (w && w.dlg.open) render(w, d.job); });
  }
})(typeof window !== "undefined" ? window : globalThis);
