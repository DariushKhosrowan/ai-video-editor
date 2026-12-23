"use strict";
/* Quit guard: while an export / upload / finish job runs in the Studio server, quitting the app (window ×, App → Quit,
   Ctrl+Q, a Help → Update restart, Open project / Restart Studio server — both restart the server) would kill it.
   Before any of those the app asks the Studio (GET /live/jobs → running[]) and, when a job runs, shows:

     "An export/upload is running (Step 2/3 · Upload · 42% · ETA 3:10). Quitting now would stop it."
     [Keep working] (default) · [Hide window, keep running] · [Quit when finished] · [Stop the job and quit]

   Hide puts the window away (a tray icon brings it back; minimised where no tray exists): the job runs on and the
   Studio notifies when it ends. "… when finished" queues the quit / restart: the guard polls the Studio and does it by
   itself as soon as no export runs (``QuitGuard.pending``; asking again replaces it, ``cancelPending`` drops it). Stop asks the Studio to stop each job cleanly (POST /live/run/<id>/stop): the step it was
   in is marked stopped and Resume continues from it next time. An unreachable Studio never blocks quitting.

   Uploads handed to the background uploader (khordegir/upload_worker.py, ``blocksQuit: false`` in /live/jobs) never
   block: they run in their own detached process and go on through a quit, a restart and an update. */

function fmtTime(sec) {
  if (sec == null || !Number.isFinite(Number(sec))) return "";
  sec = Math.max(0, Math.round(Number(sec)));
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
}

// "Step 2/3 · Upload to YouTube · 42% · ETA 3:10"
function jobLine(j) {
  const parts = [];
  if (j.stepsTotal > 1) parts.push(`Step ${j.stepNo}/${j.stepsTotal}`);
  if (j.step) parts.push(String(j.step));
  if (typeof j.pct === "number") parts.push(`${Math.floor(j.pct)}%`);
  const eta = fmtTime(j.eta);
  if (eta) parts.push(`ETA ${eta}`);
  return parts.join(" · ");
}

const LATER = { quit: "Quit when finished", restart: "Restart when finished", server: "Restart the server when finished" };

const ACTIONS = {
  quit: "Quitting now would stop it",
  restart: "Restarting the app now would stop it",
  server: "Restarting the Studio server (Open project / Restart) now would stop it",
};

/** The dialog's text for the running jobs (pure: unit-tested). */
function describe(jobs, action = "quit") {
  const why = ACTIONS[action] || ACTIONS.quit;
  const n = jobs.length;
  const message = n === 1 ? `An export/upload is running (${jobLine(jobs[0])}). ${why}.`
    : `${n} exports/uploads are running. ${why.replace(/ it$/, " them")}.`;
  const lines = jobs.map((j) => `• ${j.title || "Job"}: ${jobLine(j)}`);
  const detail = (n > 1 ? lines.join("\n") + "\n\n" : "") +
    "Keep working: nothing changes.\n" +
    (action === "quit" ? "Hide window: the app keeps running in the background (tray icon) and tells you when it is done.\n" : "") +
    `${LATER[action] || LATER.quit}: nothing stops now — it happens by itself as soon as the export is finished.\n` +
    "Stop the job: it stops cleanly and stays resumable — press Resume in the Studio's job panel next time; nothing finished is done again.";
  return { message, detail, title: "Export / upload running" };
}

function buttons(action, canHide) {
  const b = ["Keep working"];
  if (action === "quit" && canHide) b.push("Hide window, keep running");
  b.push(LATER[action] || LATER.quit);
  b.push(action === "quit" ? "Stop the job and quit" : action === "restart" ? "Stop the job and restart" : "Stop the job and continue");
  return b;
}

/** Ask; resolves "keep" | "hide" | "later" | "stop". Esc / closing the box = Keep working. */
async function ask(dialog, win, jobs, action = "quit", canHide = true) {
  const d = describe(jobs, action);
  const b = buttons(action, canHide);
  const opts = { type: "warning", title: d.title, message: d.message, detail: d.detail, buttons: b, defaultId: 0, cancelId: 0, noLink: true };
  // a hidden window (Hide, then the tray's Quit) cannot carry the box: then it is a window of its own
  const usable = win && !(win.isDestroyed && win.isDestroyed()) && !(win.isVisible && !win.isVisible());
  const r = usable ? await dialog.showMessageBox(win, opts) : await dialog.showMessageBox(opts);
  const label = b[r && typeof r.response === "number" ? r.response : 0] || b[0];
  return label.startsWith("Hide") ? "hide" : label.startsWith("Stop") ? "stop" : label.endsWith("when finished") ? "later" : "keep";
}

async function getJSON(fetchImpl, url, init) {
  const ctl = typeof AbortController === "function" ? new AbortController() : null;
  const t = ctl ? setTimeout(() => ctl.abort(), 2500) : null;
  try {
    const r = await fetchImpl(url, Object.assign({}, init || {}, ctl ? { signal: ctl.signal } : {}));
    return await r.json();
  } finally { if (t) clearTimeout(t); }
}

/** The stoppable jobs running in the Studio at ``base`` that quitting would end ([] when it does not answer: it never
 *  blocks quitting). Uploads in the background uploader (``blocksQuit: false``) are left out: they go on by themselves. */
async function runningJobs(base, fetchImpl = globalThis.fetch) {
  if (!base || !fetchImpl) return [];
  try {
    const r = await getJSON(fetchImpl, `${base}/live/jobs`);
    return ((r && r.running) || []).filter((j) => j && j.status === "running" && j.stoppable !== false && j.blocksQuit !== false);
  } catch (_) { return []; }
}

/** Stop each job cleanly (each stays resumable); waits until the Studio reports them ended (bounded). */
async function stopJobs(base, jobs, fetchImpl = globalThis.fetch) {
  const out = [];
  for (const j of jobs) {
    try {
      const r = await getJSON(fetchImpl, `${base}/live/run/${encodeURIComponent(j.id)}/stop`,
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ wait: 2 }) });
      out.push({ id: j.id, ok: !!(r && r.ok), status: r && r.status });
    } catch (e) { out.push({ id: j.id, ok: false, error: String(e && e.message || e) }); }
  }
  return out;
}

/** One guard for every way out. ``check(action, later)`` resolves true when it may go on (nothing runs, or the user
 *  chose Stop and the jobs were stopped), false when it must not (Keep working, Hide, "… when finished", or a question
 *  already open). With "… when finished" ``later()`` is called by itself once no blocking job runs any more. */
class QuitGuard {
  constructor({ getBase, dialog, getWin, canHide = () => true, onHide = () => {}, onDefer = () => {}, fetchImpl = globalThis.fetch, log = () => {}, pollMs = 2000 }) {
    Object.assign(this, { getBase, dialog, getWin, canHide, onHide, onDefer, fetchImpl, log, pollMs });
    this.asking = null;
    this.pending = null;  // {action, since, jobs} — the queued "… when finished"
  }

  /** Run ``fn`` as soon as nothing blocks any more (polls the Studio). One at a time: a new one replaces the old. */
  defer(action, fn, jobs = []) {
    this.cancelPending();
    const p = { action, since: Date.now(), jobs: jobs.map((j) => j.id), timer: null };
    this.pending = p;
    const tick = async () => {
      if (this.pending !== p) return;
      const left = await runningJobs(this.getBase(), this.fetchImpl);
      if (this.pending !== p) return;
      if (left.length) { p.timer = setTimeout(tick, this.pollMs); return; }
      this.pending = null;
      this.log(`quit guard: ${action} when finished → now`);
      try { await fn(); } catch (e) { this.log(`quit guard: ${action} failed: ${e && e.message || e}`); }
    };
    p.timer = setTimeout(tick, this.pollMs);
    try { this.onDefer(p); } catch (_) {}
    return p;
  }

  cancelPending() {
    const p = this.pending;
    this.pending = null;
    if (p && p.timer) clearTimeout(p.timer);
    return !!p;
  }

  async check(action = "quit", later = null) {
    if (this.asking) return this.asking.then(() => false);  // one question at a time; a second Ctrl+Q waits for it
    const base = this.getBase();
    const jobs = await runningJobs(base, this.fetchImpl);
    if (!jobs.length) return true;
    let choice;
    this.asking = ask(this.dialog, this.getWin(), jobs, action, !!this.canHide());
    try { choice = await this.asking; } finally { this.asking = null; }
    this.log(`quit guard (${action}): ${jobs.map((j) => j.id).join(",")} → ${choice}`);
    if (choice === "hide") { this.onHide(jobs); return false; }
    if (choice === "later") { if (typeof later === "function") this.defer(action, later, jobs); return false; }
    if (choice !== "stop") return false;
    await stopJobs(base, jobs, this.fetchImpl);
    return true;
  }
}

module.exports = { QuitGuard, describe, buttons, ask, runningJobs, stopJobs, jobLine, fmtTime, LATER };
