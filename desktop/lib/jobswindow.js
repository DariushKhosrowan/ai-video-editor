"use strict";
/* Exports & Uploads: the Jobs window — its own BrowserWindow (own taskbar / dock entry, title, icon) showing
   <studio>/jobs. The app keeps running while it (or the tray) is alive, so closing the Studio window never ends a job.

   JobsWatch polls GET /live/jobs-window: it opens the window by itself when a new export / upload starts, feeds the
   shutdown inhibitor (lib/inhibit.js) and the tray tooltip, and answers "is anything running?" for the close warning.
   The close warning (closing the Jobs window, the tray's Quit, Ctrl+Q while a job runs) names the jobs, their step and %:
     [Keep open] (default) · [Hide to tray (keeps working)] · [Quit when finished] · [Pause job(s) and quit]
   Pause all / Resume all (tray, Jobs window): every export / upload stops at its next safe point and stays paused on
   disk — also over an app restart, an update or a reboot — until Resume continues it from there.                   */
const { reasonFor } = require("./inhibit");

const active = (jobs) => (jobs || []).filter((j) => j && (j.state === "running" || j.state === "queued"));

function line(j) {
  const bits = [];
  if (j.stepsTotal > 1) bits.push(`step ${j.stepNo}/${j.stepsTotal}`);
  if (j.step) bits.push(String(j.step));
  if (j.state === "running" && typeof j.pct === "number") bits.push(`${Math.floor(j.pct)}%`);
  if (j.state === "queued") bits.push("queued");
  return bits.join(" · ");
}

const CLOSE_BUTTONS = ["Keep open", "Hide to tray (keeps working)", "Quit when finished", "Pause job(s) and quit"];
const paused = (jobs) => (jobs || []).filter((j) => j && j.state === "paused");

/** The close warning's text (pure: unit-tested). ``what``: "close" (the Jobs window ×) | "quit". */
function describeClose(jobs, what = "close") {
  const a = active(jobs);
  const n = a.length;
  const names = a.map((j) => `• ${j.kind === "upload" ? "Upload" : "Export"} ${j.out || j.title}: ${line(j)}${j.background ? " (background worker)" : ""}`);
  const bg = a.every((j) => j.background);
  const message = n === 1 ? `${a[0].kind === "upload" ? "An upload" : "An export"} is running: ${a[0].out || a[0].title} (${line(a[0])}).`
    : `${n} exports / uploads are running.`;
  const detail = (n > 1 ? names.join("\n") + "\n\n" : "") +
    (bg ? "They run in the background workers, so quitting the app does not stop them — but this computer may then sleep or shut down while they run, and nothing shows their progress.\n\n"
        : "Quitting now would stop the ones running inside the Studio server.\n\n") +
    "Keep open: nothing changes.\n" +
    "Hide to tray: the window goes away, the jobs keep working and the computer stays awake; the tray icon brings it back.\n" +
    "Quit when finished: the app quits by itself as soon as every job has ended.\n" +
    "Pause job(s) and quit: each job stops at its next safe point and stays paused — Resume (any time later, also after a restart) continues it from there; nothing finished is redone.";
  return { title: "Exports & uploads running", message, detail, buttons: CLOSE_BUTTONS.slice() };
}

/** Ask; resolves "keep" | "hide" | "later" | "stop". Esc = Keep open. */
async function askClose(dialog, win, jobs, what = "close") {
  const d = describeClose(jobs, what);
  const opts = { type: "warning", title: d.title, message: d.message, detail: d.detail, buttons: d.buttons, defaultId: 0, cancelId: 0, noLink: true };
  const usable = win && !(win.isDestroyed && win.isDestroyed()) && !(win.isVisible && !win.isVisible());
  const r = usable ? await dialog.showMessageBox(win, opts) : await dialog.showMessageBox(opts);
  return ["keep", "hide", "later", "stop"][r && typeof r.response === "number" ? r.response : 0] || "keep";
}

async function postJSON(fetchImpl, url, body) {
  const r = await fetchImpl(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.json();
}

/** Pause every running / queued job (resumable at any later time): chain jobs through /live/queue, worker-only jobs
    through /live/bg. A job running inside the Studio server stops now; one in a background worker at its next safe point. */
async function stopAll(base, jobs, fetchImpl = globalThis.fetch) {
  const out = [];
  for (const j of active(jobs)) {
    try {
      const r = j.worker ? await postJSON(fetchImpl, `${base}/live/bg`, { queue: j.queueKind, action: "pause", id: j.id })
        : await postJSON(fetchImpl, `${base}/live/queue`, { action: "pause", id: j.id, wait: 3 });
      out.push({ id: j.id, ok: !!(r && r.ok) });
    } catch (e) { out.push({ id: j.id, ok: false, error: String(e && e.message || e) }); }
  }
  return out;
}

/** Pause all / Resume all (the tray, the Jobs window): one call, the server does every queue. */
async function pauseAll(base, fetchImpl = globalThis.fetch) { return postJSON(fetchImpl, `${base}/live/queue`, { action: "pause-all" }); }
async function resumeAll(base, fetchImpl = globalThis.fetch) { return postJSON(fetchImpl, `${base}/live/queue`, { action: "resume-all" }); }

class JobsWatch {
  /** ``openWindow({inactive})``: show the Jobs window; ``onChange(view)``: after every poll (tray, menu). */
  constructor({ getBase, fetchImpl = globalThis.fetch, inhibitor = null, openWindow = () => {}, onChange = () => {}, onNotify = () => {},
    log = () => {}, pollMs = 2000, autoOpen = true, staleMs = 20000, now = () => Date.now() } = {}) {
    Object.assign(this, { getBase, fetchImpl, inhibitor, openWindow, onChange, onNotify, log, pollMs, autoOpen, staleMs, now });
    this.lastOk = now();
    this.view = { jobs: [], counts: {}, active: 0 };
    this.known = null;   // active ids already seen (null: first poll — the window opens for jobs found at start too)
    this.timer = null;
    this.ok = false;
    this.countdownAt = null;
  }

  get jobs() { return this.view.jobs || []; }
  get running() { return active(this.jobs); }
  get busy() { return this.running.length > 0; }

  async poll() {
    const base = this.getBase();
    if (!base) { this.ok = false; this._staleCheck(); return this.view; }
    try {
      const ctl = typeof AbortController === "function" ? new AbortController() : null;
      const t = ctl ? setTimeout(() => ctl.abort(), 2500) : null;
      const r = await this.fetchImpl(`${base}/live/jobs-window`, ctl ? { signal: ctl.signal } : {});
      if (t) clearTimeout(t);
      this.apply(await r.json());
      this.ok = true;
    } catch (e) {
      this.ok = false;  // the server restarts: keep the last view (and the lock) a little while …
      this._staleCheck();
    }
    return this.view;
  }

  /** … but never hold the shutdown / sleep lock on a view nobody has confirmed for ``staleMs`` (the Studio server
      gone, a project switch, a hung server): that is how a finished upload kept "Uploading … 82%" locked. */
  _staleCheck() {
    if (this.now() - this.lastOk < this.staleMs) return;
    if (this.inhibitor && this.busy && !this.staleLogged) this.staleLogged = true, this.log(`jobs window: no answer from the Studio server for ${Math.round((this.now() - this.lastOk) / 1000)} s — shutdown / sleep lock released`);
    if (this.inhibitor) this.inhibitor.update("");
  }

  apply(view) {
    this.lastOk = this.now(); this.staleLogged = false;
    this.view = view || { jobs: [] };
    const ids = this.running.map((j) => j.id);
    const fresh = this.known ? ids.filter((id) => !this.known.has(id)) : ids;
    this.known = new Set(ids);
    if (fresh.length && this.autoOpen) { this.log(`jobs window: new job(s) ${fresh.join(",")} — opening`); this.openWindow({ inactive: true }); }
    // the inhibitor is let go while the "When all jobs finish" countdown runs (nothing is active then), so the OS
    // may sleep / shut down when it ends
    if (this.inhibitor) this.inhibitor.update(reasonFor(this.jobs));
    const cd = view && view.afterJobs && view.afterJobs.countdown;
    if (cd && this.countdownAt !== cd.at) { this.countdownAt = cd.at; this.onNotify(cd); }
    if (!cd) this.countdownAt = null;
    try { this.onChange(this.view); } catch (_) {}
  }

  start() {
    const tick = async () => { await this.poll(); this.timer = setTimeout(tick, this.busy ? this.pollMs : this.pollMs * 2); };
    if (!this.timer) this.timer = setTimeout(tick, 300);
  }

  stop() { if (this.timer) clearTimeout(this.timer); this.timer = null; if (this.inhibitor) this.inhibitor.release(); }

  /** Resolves when no job is active any more (polls). */
  whenIdle(cb) {
    const check = async () => { await this.poll(); if (!this.busy) cb(); else setTimeout(check, this.pollMs); };
    setTimeout(check, this.pollMs);
  }
}

/** Should the app stay alive with no Studio window? (a Jobs window open, or a job still active) */
function keepAlive({ jobsWinOpen, busy, quitting }) {
  return !quitting && (jobsWinOpen || busy);
}

module.exports = { JobsWatch, describeClose, askClose, stopAll, pauseAll, resumeAll, keepAlive, active, paused, line, CLOSE_BUTTONS };
