"use strict";
/* Khordegir Studio — desktop app (Linux first).
   One window, no browser: starts the Studio server itself, runs on the NVIDIA GPU, and records the stage with
   its own NVENC recorder (no share picker) while taking the microphone raw from PipeWire / PulseAudio. */
const path = require("path");
const fs = require("fs");
// FIRST: a terminal that goes away must never crash the app (lib/safeio.js — the "write EIO" dialog). Main-process
// code writes to the terminal ONLY through safeio.out / safeio.err (test/no-raw-stdio.test.js enforces it).
const safeio = require("./lib/safeio");
safeio.install({ onBroken: (name, e) => { try { log(`terminal ${name} gone (${e && (e.code || e.message)}) — echo off, the log file keeps everything`); } catch (_) {} } });
const gpu = require("./lib/gpu");

const gpuEnv = gpu.applyGpuEnvironment(); // before Electron starts the GPU process

const { app, BrowserWindow, Menu, Tray, Notification, dialog, ipcMain, shell, session, desktopCapturer, powerSaveBlocker, powerMonitor, nativeTheme } = require("electron");
const { Servers } = require("./lib/servers");
const { NativeRecorder } = require("./lib/recorder");
const updater = require("./lib/update");
const { QuitGuard } = require("./lib/quitguard");
const { PowerMode } = require("./lib/powermode");
const { AcPower } = require("./lib/acpower");
const { CamClose } = require("./lib/camclose");
const camClose = new CamClose(); // camera-close prompter: native menu bar hidden + full screen while the strip shows
const themeLib = require("./lib/theme");
const { Inhibitor, cleanupStale, windowsShutdownBlock } = require("./lib/inhibit");
const { makeSessionEnd, attachWindow: attachSessionEnd } = require("./lib/sessionend");
const { JobsWatch, askClose, stopAll, pauseAll, resumeAll, keepAlive, active: activeJobs, paused: pausedJobs } = require("./lib/jobswindow");

gpu.applyChromiumSwitches(app);
app.setName("Khordegir Studio");

const IS_PACKAGED = app.isPackaged;
const REPO_ROOT = IS_PACKAGED ? path.join(process.resourcesPath, "app-root") : path.resolve(__dirname, "..");
const STUDIO_ROOT = IS_PACKAGED ? path.join(process.resourcesPath, "khordegir-studio") : path.join(REPO_ROOT, "khordegir-studio");

// ---------------------------------------------------------------- config + log
const CONFIG_FILE = () => path.join(app.getPath("userData"), "config.json");
function readConfig() { try { return JSON.parse(fs.readFileSync(CONFIG_FILE(), "utf8")); } catch (_) { return {}; } }
// atomic: a crash mid-write leaves the old config, never half a file
function writeConfig(c) {
  try {
    fs.mkdirSync(path.dirname(CONFIG_FILE()), { recursive: true });
    const tmp = CONFIG_FILE() + ".tmp";
    fs.writeFileSync(tmp, JSON.stringify(c, null, 1));
    fs.renameSync(tmp, CONFIG_FILE());
  } catch (e) { log(`config: ${e.message}`); }
}
// the Python studio's own last-state store (khordegir/prefs_store.py): the project last open in ANY studio window
function lastStudioProject() {
  try {
    const dir = process.env.KHORDEGIR_CONFIG_DIR || path.join(app.getPath("home"), ".khordegir");
    const st = JSON.parse(fs.readFileSync(path.join(dir, "state.json"), "utf8"));
    return st.lastProject && isProject(st.lastProject) ? st.lastProject : "";
  } catch (_) { return ""; }
}
const RECENT_MAX = 10;
function addRecent(dir, title) {
  if (!dir) return;
  config.recent = [{ dir, title: title || path.basename(dir), at: Date.now() }].concat((config.recent || []).filter((r) => r && r.dir !== dir)).slice(0, RECENT_MAX);
}
let config = {};
let logStream = null, logStreamFailed = false;
function openLogStream() {
  if (logStream || logStreamFailed) return logStream;
  try {
    const d = path.join(app.getPath("userData"), "logs"); fs.mkdirSync(d, { recursive: true });
    logStream = fs.createWriteStream(path.join(d, "khordegir-studio.log"), { flags: "a" });
    // a full disk / removed folder: stop file logging instead of an uncaught 'error' event
    logStream.on("error", (e) => { logStream = null; logStreamFailed = true; safeio.err(`log file: ${e.message}\n`); });
  } catch (_) { logStreamFailed = true; }
  return logStream;
}
function log(line) {
  const s = `${new Date().toISOString()} ${line}\n`;
  const st = openLogStream();
  if (st) { try { st.write(s); } catch (_) {} }
  if (!IS_PACKAGED) safeio.out(s);  // never throws, never crashes when the terminal is gone
}
// errors are printed on the terminal the app runs in even when packaged (and kept in the log file)
function logError(text) {
  const lines = String(text || "").replace(/\s+$/, "").split("\n").map((l) => (l.startsWith("[studio error]") ? l : `[studio error] ${l}`));
  const s = `${new Date().toISOString()} ${lines.join("\n")}\n`;
  const st = openLogStream();
  if (st) { try { st.write(s); } catch (_) {} }
  safeio.err(s);  // stderr: also when packaged (log() echoes only in a dev checkout)
}

// ---------------------------------------------------------------- automatic bug reports (lib/crashreport.js → GitHub Issues)
const { CrashReporter, gitCommit } = require("./lib/crashreport");
let crash = null;
function crashReporter() {
  if (crash) return crash;
  const off = process.env.KHORDEGIR_CRASH_REPORT === "0" || (config && config.crashReport === false);
  crash = new CrashReporter({
    dir: path.join(app.getPath("userData"), "crash-reports"),
    tokenFile: path.join(app.getPath("userData"), "github-token"),
    log, enabled: !off,
    env: { version: app.getVersion(), commit: IS_PACKAGED ? "" : gitCommit(REPO_ROOT), packaged: IS_PACKAGED, platform: process.platform, arch: process.arch, electron: process.versions.electron, node: process.versions.node },
  });
  return crash;
}
function reportBug(kind, error, extra) {
  try { return crashReporter().report(kind, error, extra); } catch (_) { return ""; }
}
// A main-process exception is logged + reported and the app keeps running (Electron's default would show a modal
// dialog and leave the app in the same state). A broken terminal is not a bug: safeio already turned echo off.
let errorDialogOpen = false;
process.on("uncaughtException", (e) => {
  if (safeio.isBrokenPipe(e)) return;
  logError(`main process: ${(e && e.stack) || e}`);
  const sig = reportBug("main-uncaught", e);
  if (app.isReady() && !errorDialogOpen) {
    errorDialogOpen = true;
    dialog.showMessageBox({ type: "error", title: "Khordegir Studio — error", message: "An error occurred in the app.", detail: `${(e && e.message) || e}\n\nIt was logged${sig ? " and reported automatically (" + sig + ")" : ""}. The app keeps running.` })
      .catch(() => {}).finally(() => { errorDialogOpen = false; });
  }
});
process.on("unhandledRejection", (e) => {
  if (safeio.isBrokenPipe(e)) return;
  logError(`main process (unhandled rejection): ${(e && e.stack) || e}`);
  reportBug("main-unhandled-rejection", e instanceof Error ? e : new Error(String(e)));
});

// ---------------------------------------------------------------- projects
const isProject = (d) => { try { return fs.existsSync(path.join(d, "video.yaml")) || fs.existsSync(path.join(d, "video.yml")); } catch (_) { return false; } };
function defaultProject() {
  const home = path.join(app.getPath("home"), "KhordegirStudio", "videos");
  if (IS_PACKAGED) {
    // the AppImage is read-only: projects live in ~/KhordegirStudio/videos (seeded with the starter project once)
    const seed = path.join(STUDIO_ROOT, "videos", "_new-video");
    try { if (!fs.existsSync(path.join(home, "_new-video")) && fs.existsSync(seed)) fs.cpSync(seed, path.join(home, "_new-video"), { recursive: true }); } catch (e) { log(`seed project: ${e.message}`); }
  }
  const roots = IS_PACKAGED ? [home] : [path.join(STUDIO_ROOT, "videos"), home];
  for (const r of roots) {
    let dirs = [];
    try { dirs = fs.readdirSync(r).map((n) => path.join(r, n)).filter(isProject); } catch (_) { continue; }
    dirs.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs);
    const real = dirs.filter((d) => !path.basename(d).startsWith("_"));
    if (real.length || dirs.length) return (real[0] || dirs[0]);
  }
  return "";
}
async function chooseProject(parent) {
  const r = await dialog.showOpenDialog(parent || undefined, {
    title: "Open a Khordegir project (the folder that holds video.yaml)",
    defaultPath: config.project ? path.dirname(config.project) : path.join(STUDIO_ROOT, "videos"),
    properties: ["openDirectory"],
  });
  if (r.canceled || !r.filePaths[0]) return "";
  if (!isProject(r.filePaths[0])) { dialog.showErrorBox("Not a project", "That folder has no video.yaml."); return ""; }
  return r.filePaths[0];
}

// ---------------------------------------------------------------- app state
let servers = null;
let recorder = null;
let mainWin = null, editorWin = null, jobsWin = null;
let quitting = false;
// the quit guard (lib/quitguard.js): an export / upload running in the Studio server is never killed by closing the
// window, App → Quit, Ctrl+Q, an update restart or a server restart without asking first. ``guardPassed``: the user
// already answered (or nothing ran) for this quit; ``forceQuit``: a signal (SIGINT/SIGTERM) — never asks.
let guardPassed = false, forceQuit = false;
let tray = null, jobText = "";
let theme = null; // lib/theme.js: Preferences → Appearance → Theme (nativeTheme + window colours, before the first paint)
const quitGuard = new QuitGuard({
  getBase: () => (servers && servers.studio && servers.studio.alive() ? servers.studioUrl : ""),
  dialog, getWin: () => mainWin, log,
  onHide: () => hideToTray(),
  // "… when finished": tell the page (a banner) and keep the tray tooltip honest; the menu can drop it again
  onDefer: (p) => { log(`quit guard: ${p.action} queued until the running export is finished`); buildMenu(); notifyPage(p); },
});
function notifyPage(p) {
  try { if (mainWin && !mainWin.isDestroyed()) mainWin.webContents.send("kd:deferred", { action: p.action, since: p.since }); } catch (_) {}
}
// "Hide window, keep running": a tray icon brings it back (where the desktop has no tray: minimised instead)
function trayMenu() {
  return Menu.buildFromTemplate([
    { label: "Show Khordegir Studio", click: showMain },
    { label: "Exports & Uploads…", click: () => openJobsWindow() },
    { type: "separator" },
    ...pauseMenu(),
    afterJobsMenu(),
    { type: "separator" },
    { label: "Release shutdown block", click: releaseShutdownBlock },
    { type: "separator" },
    { label: "Quit", click: () => app.quit() },
  ]);
}
// Pause all / Resume all: every export / upload stops at its next safe point and stays paused (also over a restart)
function pauseMenu() {
  const jobs = (jobsWatch && jobsWatch.jobs) || [];
  const base = servers && servers.studio && servers.studio.alive() ? servers.studioUrl : "";
  const nA = activeJobs(jobs).length, nP = pausedJobs(jobs).length;
  const run = (fn, what) => async () => {
    try { await fn(base); log(`tray: ${what}`); } catch (e) { log(`tray: ${what} failed: ${e.message}`); }
    try { await jobsWatch.poll(); } catch (_) {}
    if (tray) tray.setContextMenu(trayMenu());
  };
  const items = [];
  if (nA) items.push({ label: `Pause all (${nA})`, enabled: !!base, click: run(pauseAll, "pause all") });
  if (nP) items.push({ label: `Resume all (${nP} paused)`, enabled: !!base, click: run(resumeAll, "resume all") });
  if (items.length) items.push({ type: "separator" });
  return items;
}
// the tray icon: there while a job runs or a window is hidden; it carries the jobs' progress in its tooltip
function ensureTray() {
  try {
    if (!tray) {
      tray = new Tray(windowIcon() || path.join(__dirname, "build", "icon.png"));
      tray.on("click", () => (mainWin && !mainWin.isDestroyed() ? showMain() : openJobsWindow()));
    }
    tray.setToolTip("Khordegir Studio — " + (jobText || "export / upload running"));
    tray.setContextMenu(trayMenu());
    return true;
  } catch (e) { log(`tray: ${e.message}`); return false; }
}
function hideToTray() {
  if (!mainWin || mainWin.isDestroyed()) return;
  if (ensureTray()) mainWin.hide(); else { log("tray: none here — minimising instead"); mainWin.minimize(); }
}
function showMain() {
  if (!mainWin || mainWin.isDestroyed()) {
    // the Studio window was closed while jobs ran: open it again
    if (servers && servers.studio && servers.studio.alive()) { createMainWindow(); mainWin.loadURL(`${servers.studioUrl}/studio`).catch(() => {}); }
    return;
  }
  mainWin.show(); if (mainWin.isMinimized()) mainWin.restore(); mainWin.focus();
  if (tray && !jobsWatch.busy) { try { tray.destroy(); } catch (_) {} tray = null; }
}

// ---------------------------------------------------------------- Exports & Uploads (lib/jobswindow.js)
// held only while a job is active; never vetoes a shutdown (Linux: a logind DELAY lock, see lib/inhibit.js)
const inhibitor = new Inhibitor({ blocker: powerSaveBlocker, log, winBlock: process.platform === "win32" ? windowsShutdownBlock(() => jobsWin || mainWin) : null,
  onPrepareForShutdown: () => sessionEndQuit("logind PrepareForShutdown") });
// last resort: whatever way the process ends, no inhibitor child is left behind (the watchdog covers kill -9)
process.on("exit", () => { try { inhibitor.killAllNow(); } catch (_) {} });
/** "Release shutdown block" (App menu, tray): drops every lock now, also ones an earlier run left behind. */
function releaseShutdownBlock() {
  const r = inhibitor.forceRelease();
  log(`release shutdown block: done (${r.stale} stale)`);
  if (Notification.isSupported()) { try { new Notification({ title: "Shutdown block released", body: "Khordegir Studio holds no shutdown or sleep lock now. Running jobs go on and resume after a restart.", icon: windowIcon() }).show(); } catch (_) {} }
  return r;
}
/** The OS is shutting down / logging off (Windows session-end, logind PrepareForShutdown, macOS powerMonitor
    'shutdown'): never veto, never ask. The jobs are resumable (their workers save as they go and continue on the next
    start); stop the recorder and the Studio server (killing their children), let every lock go, and exit — within a
    few seconds whatever happens. */
const sessionEndQuit = makeSessionEnd({
  log, exit: (c) => app.exit(c), deadlineMs: 4000,
  onStart: () => { forceQuit = true; guardPassed = true; quitWhenIdle = false; quitting = true; },
  steps: [
    async () => powerMode.dispose(),
    async () => jobsWatch.stop(),                        // releases the inhibitor
    async () => { if (recorder) await recorder.shutdown(); },   // its ffmpeg
    async () => { if (servers) await servers.stopAll(); },      // the Python Studio server (SIGTERM, then SIGKILL)
    async () => inhibitor.killAllNow(),
  ],
});
let lastPauseSig = "";
const jobsWatch = new JobsWatch({
  getBase: () => (servers && servers.studio && servers.studio.alive() ? servers.studioUrl : ""),
  inhibitor, log,
  openWindow: (o) => openJobsWindow(o),
  onChange: (v) => {
    const a = (v.jobs || []).filter((j) => j.state === "running" || j.state === "queued");
    const r = a.find((j) => j.state === "running") || a[0];
    jobText = r ? `${r.kind === "upload" ? "Uploading" : "Exporting"} ${r.out || r.title} — ${r.state === "running" ? Math.floor(r.pct || 0) + "%" : "queued"}${a.length > 1 ? ` (+${a.length - 1})` : ""}` : "";
    if (a.length) ensureTray();
    const nWait = (v.jobs || []).filter((j) => j.state === "waiting").length;  // Export when plugged in, on battery
    if (tray) { try { tray.setToolTip("Khordegir Studio — " + (jobText || "idle") + (nWait ? ` · ${nWait} waiting for power` : "")); } catch (_) {} }
    const aj = v.afterJobs && v.afterJobs.action;
    if (aj !== lastAfter) { lastAfter = aj; if (tray) tray.setContextMenu(trayMenu()); buildMenu(); }
    const ps = `${a.length}/${pausedJobs(v.jobs).length}`;  // Pause all / Resume all follow the jobs
    if (ps !== lastPauseSig) { lastPauseSig = ps; if (tray) tray.setContextMenu(trayMenu()); }
    if (jobsWin && !jobsWin.isDestroyed()) updater.showProgress(jobsWin, r && r.state === "running" ? Math.max(0.01, (r.pct || 0) / 100) : a.length ? 2 : -1);
  },
  onNotify: (cd) => {  // "When all jobs finish": the 60-second countdown, also as a notification
    if (!Notification.isSupported()) return;
    const n = new Notification({ title: `${cd.label} in ${Math.round((cd.at - cd.started))} s`, body: `Every export and upload has finished${cd.failed && cd.failed.length ? ` (${cd.failed.length} failed)` : ""}. Click to cancel.`,
      icon: windowIcon(), actions: [{ type: "button", text: "Cancel" }], urgency: "critical", timeoutType: "never" });
    const cancel = () => fetch(`${servers.studioUrl}/live/after-jobs`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ cancel: true }) }).catch(() => {});
    n.on("action", cancel); n.on("click", () => { cancel(); openJobsWindow(); });
    n.show();
  },
});
let lastAfter = null;
function afterJobsMenu() {
  const cur = (jobsWatch.view.afterJobs || {}).action || "none";
  const avail = (jobsWatch.view.afterJobs || {}).available || ["none"];
  const set = (action) => fetch(`${servers.studioUrl}/live/after-jobs`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) })
    .then(() => jobsWatch.poll()).catch((e) => log(`after jobs: ${e.message}`));
  return { label: "When all jobs finish", submenu: [["none", "Do nothing"], ["sleep", "Sleep"], ["shutdown", "Shut down"], ["hibernate", "Hibernate"]]
    .filter(([k]) => k === "none" || avail.includes(k)).map(([k, label]) => ({ label, type: "radio", checked: cur === k, click: () => set(k) })) };
}
function openJobsWindow(opts) {
  const base = servers && servers.studioUrl;
  if (!base) return;
  if (jobsWin && !jobsWin.isDestroyed()) {
    if (opts && opts.inactive) { if (!jobsWin.isVisible()) jobsWin.showInactive(); } else { jobsWin.show(); jobsWin.focus(); }
    return;
  }
  const b = config.jobsBounds && config.jobsBounds.width > 300 ? config.jobsBounds : { width: 880, height: 640 };
  jobsWin = new BrowserWindow({
    ...b, minWidth: 360, minHeight: 300, show: false, title: "Exports & Uploads — Khordegir Studio", icon: windowIcon(), backgroundColor: winBg() /* the Studio theme (lib/theme.js) */,
    autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, "preload-jobs.js"), contextIsolation: true, sandbox: true, backgroundThrottling: true, spellcheck: false },
  });
  // its own taskbar entry on Windows (another AppUserModelID than the Studio window)
  if (process.platform === "win32") { try { jobsWin.setAppDetails({ appId: "ir.khosrowan.khordegir.studio.jobs", relaunchDisplayName: "Exports & Uploads" }); } catch (_) {} }
  jobsWin.once("ready-to-show", () => { if (opts && opts.inactive) jobsWin.showInactive(); else jobsWin.show(); });
  jobsWin.on("close", (e) => {
    try { if (!jobsWin.isMaximized()) { config.jobsBounds = jobsWin.getBounds(); writeConfig(config); } } catch (_) {}
    if (quitting || guardPassed || forceQuit || !jobsWatch.busy) return;
    e.preventDefault();
    closeWarning("close");
  });
  // Windows log-off / shut down: never refused (no preventDefault) — the app saves and quits at once
  attachSessionEnd(jobsWin, sessionEndQuit, log);
  jobsWin.on("closed", () => {
    jobsWin = null;
    if (!quitting && !keepAlive({ jobsWinOpen: false, busy: jobsWatch.busy }) && (!mainWin || mainWin.isDestroyed())) app.quit();
  });
  jobsWin.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  jobsWin.loadURL(`${base}/jobs`);
}
// closing the Jobs window / the tray's Quit / Ctrl+Q while a job runs: Keep open · Hide to tray · Quit when finished · Stop and quit
let closeAsking = null;
async function closeWarning(what) {
  if (closeAsking) return closeAsking;
  await jobsWatch.poll();
  if (!jobsWatch.busy) { if (what === "quit") { guardPassed = true; app.quit(); } else if (jobsWin) jobsWin.destroy(); return "go"; }
  const win = jobsWin && !jobsWin.isDestroyed() && jobsWin.isVisible() ? jobsWin : mainWin;
  closeAsking = askClose(dialog, win, jobsWatch.jobs, what);
  let choice;
  try { choice = await closeAsking; } finally { closeAsking = null; }
  log(`close warning (${what}): ${choice}`);
  if (choice === "hide") {
    if (ensureTray()) { if (jobsWin && !jobsWin.isDestroyed()) jobsWin.hide(); if (mainWin && !mainWin.isDestroyed() && what === "quit") mainWin.hide(); }
    else if (jobsWin && !jobsWin.isDestroyed()) jobsWin.minimize();
  } else if (choice === "later") {
    quitWhenIdle = true; buildMenu();
    if (jobsWin && !jobsWin.isDestroyed()) jobsWin.minimize();
    jobsWatch.whenIdle(() => { if (!quitWhenIdle) return; log("quit when finished → now"); guardPassed = true; app.quit(); });
  } else if (choice === "stop") {
    await stopAll(servers.studioUrl, jobsWatch.jobs);
    guardPassed = true; app.quit();
  }
  return choice;
}
let quitWhenIdle = false;
// ask before anything that would end the Studio server's jobs; ``then`` runs only when it may go on
// (or, with "… when finished", by itself once the export ends)
async function guarded(action, then) {
  if (forceQuit) return then();
  if (await quitGuard.check(action, then)) return then();
  return undefined;
}

function windowIcon() {
  const p = path.join(__dirname, "build", "icon.png");
  return fs.existsSync(p) ? p : undefined;
}

// the saved bounds, if they are still on a connected screen (a monitor unplugged since → default size, centred)
function savedBounds() {
  const b = config.bounds;
  if (!b || !(b.width > 300 && b.height > 200)) return { width: 1600, height: 960 };
  try {
    const { screen } = require("electron");
    const wa = screen.getDisplayMatching(b).workArea;
    const visible = b.x < wa.x + wa.width - 80 && b.x + b.width > wa.x + 80 && b.y < wa.y + wa.height - 80 && b.y + b.height > wa.y;
    return visible ? b : { width: Math.min(b.width, wa.width), height: Math.min(b.height, wa.height) };
  } catch (_) { return b; }
}

function createMainWindow() {
  const b = savedBounds();
  mainWin = new BrowserWindow({
    ...b, minWidth: 960, minHeight: 600, show: false, backgroundColor: winBg(), title: "Khordegir Studio", icon: windowIcon(),
    autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, sandbox: false, backgroundThrottling: false, spellcheck: false },
  });
  if (config.maximized) mainWin.maximize();
  mainWin.once("ready-to-show", () => mainWin.show());
  const saveBounds = () => { if (!mainWin || mainWin.isDestroyed()) return; config.maximized = mainWin.isMaximized(); if (!config.maximized && !mainWin.isFullScreen()) config.bounds = mainWin.getBounds(); writeConfig(config); };
  mainWin.on("close", saveBounds);
  // × on the window: asks first while an export / upload runs (the answer then quits, hides, or does nothing)
  mainWin.on("close", (e) => {
    if (quitting || guardPassed || forceQuit) return;
    // a job runs (or the Jobs window is open): only the Studio window closes — the app, the Studio server and the
    // jobs go on, shown by the Jobs window (and the tray)
    if (jobsWatch.busy || (jobsWin && !jobsWin.isDestroyed())) {
      if (jobsWatch.busy) { openJobsWindow(); ensureTray(); }
      return;
    }
    e.preventDefault();
    guarded("quit", () => { guardPassed = true; app.quit(); });
  });
  attachSessionEnd(mainWin, sessionEndQuit, log);
  // also while the app runs (a crash or a kill still remembers the window), at most twice a second
  let boundsTimer = null;
  const saveSoon = () => { clearTimeout(boundsTimer); boundsTimer = setTimeout(saveBounds, 500); };
  for (const ev of ["resize", "move", "maximize", "unmaximize"]) mainWin.on(ev, saveSoon);
  // minimised / hidden: tell the Studio page, which stops drawing its stage preview (the recorder has its own stage)
  const winState = (visible) => () => { try { if (mainWin && !mainWin.isDestroyed()) mainWin.webContents.send("kd:window", { visible }); } catch (_) {} };
  mainWin.on("minimize", winState(false)); mainWin.on("hide", winState(false));
  mainWin.on("restore", winState(true)); mainWin.on("show", winState(true));
  mainWin.on("closed", () => { mainWin = null; if (!quitting && !keepAlive({ jobsWinOpen: !!jobsWin, busy: jobsWatch.busy })) app.quit(); });
  // Upload-only mode lives in the page: a reload / another project / the splash ends it, so the app undoes its part too
  mainWin.webContents.on("did-start-navigation", (d) => { if (d && d.isMainFrame && !d.isSameDocument && powerMode.on) powerMode.exit("page reloaded").catch(() => {}); });
  // the camera-close strip lives in the page too: a reload gives the window its menu bar / size back
  mainWin.webContents.on("did-start-navigation", (d) => { if (d && d.isMainFrame && !d.isSameDocument && camClose.on) camClose.apply(mainWin, false); });
  mainWin.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith(servers.studioUrl) || url.startsWith(servers.editorUrl || "\0")) {
      return { action: "allow", overrideBrowserWindowOptions: { autoHideMenuBar: true, backgroundColor: winBg(), icon: windowIcon(), webPreferences: { backgroundThrottling: false } } };
    }
    shell.openExternal(url); return { action: "deny" };
  });
  mainWin.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(splashHtml("Starting the Studio…"))}`);
}

function splashHtml(msg) { return themeLib.splashHtml(msg, theme ? theme.choice() : config.theme, nativeTheme.shouldUseDarkColors); }
// every window opens in the theme's colour (no dark flash under a light page)
function winBg() { return theme ? theme.bg() : themeLib.colors(config.theme, nativeTheme.shouldUseDarkColors).bg; }

async function openProject(dir, opts) {
  if (!dir) return;
  if (recorder && recorder.job) { dialog.showErrorBox("Recording", "Stop the recording before switching projects."); return; }
  // another project while the server runs: switched in place (POST /live/open-dir) — every running or queued export /
  // upload of any project goes on. Only Restart Studio server (or a server that is not running) starts a new one.
  if (!(opts && opts.restart) && servers && servers.studio.alive() && mainWin) {
    try {
      const r = await fetch(`${servers.studioUrl}/live/open-dir`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: dir }) });
      const j = await r.json();
      if (j && j.ok) {
        config.project = dir; addRecent(dir, j.meta && j.meta.title); writeConfig(config); buildMenu();
        await mainWin.loadURL(`${servers.studioUrl}/studio`);
        await recorder.warmStage(servers.studioUrl, dir).catch((e) => log(`warm stage: ${e.message}`));
        return;
      }
      log(`open in place: ${j && j.error} — restarting the Studio server`);
    } catch (e) { log(`open in place: ${e.message} — restarting the Studio server`); }
  }
  // a server restart ends its running exports / uploads: ask first
  if (!(opts && opts.guarded) && servers && servers.studio.alive()) return guarded("server", () => openProject(dir, Object.assign({}, opts, { guarded: true })));
  config.project = dir; addRecent(dir); writeConfig(config); buildMenu();
  if (mainWin) mainWin.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(splashHtml("Opening " + path.basename(dir) + "…"))}`);
  try {
    const base = await servers.startStudio(dir);
    if (acPower) acPower.send(acPower.read());  // Export when plugged in: the new server knows the power source at once
    log(`studio at ${base} for ${dir}`);
    if (jobsWin && !jobsWin.isDestroyed()) jobsWin.loadURL(`${base}/jobs`).catch(() => {});
    await mainWin.loadURL(`${base}/studio`);
    await recorder.warmStage(base, dir).catch((e) => log(`warm stage: ${e.message}`));
    if (process.env.KHORDEGIR_E2E_RECORD) selfTest(Number(process.env.KHORDEGIR_E2E_RECORD) || 4);
  } catch (e) {
    log(e.message);
    const r = await dialog.showMessageBox(mainWin, { type: "error", title: "Studio did not start", message: "The Studio server did not start.", detail: e.message, buttons: ["Open another project…", "Retry", "Quit"], defaultId: 1 });
    if (r.response === 0) return openProject(await chooseProject(mainWin));
    if (r.response === 1) return openProject(dir);
    app.quit();
  }
}

/* `KHORDEGIR_E2E_RECORD=6 npm start` — record N seconds through the real Studio page (R, wait, next beat, R),
   print the take and its streams, and quit. Used by CI and by "does recording work on this machine?". */
async function selfTest(secs) {
  const wc = mainWin.webContents;
  const js = (code) => wc.executeJavaScript(code, true);
  const key = (k) => js(`window.dispatchEvent(new KeyboardEvent("keydown", { key: ${JSON.stringify(k)}, bubbles: true }))`);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let result = { ok: false };
  try {
    for (let i = 0; i < 100 && !(await js("!!(window.studio && window.studio.ready)")); i += 1) await sleep(100);
    // savedAt: newer than the server's copy, so the page keeps (and pushes) these test settings at reload
    await js('localStorage.setItem("khordegir_studio_prefs", JSON.stringify(Object.assign(JSON.parse(localStorage.getItem("khordegir_studio_prefs")||"{}"), {countdown:0, source:"tab", cam:false, savedAt: Date.now() / 1000 + 5})))');
    wc.reload();
    await sleep(500);
    for (let i = 0; i < 100 && !(await js("!!(window.studio && window.studio.ready)")); i += 1) await sleep(100);
    const saved0 = await js("window.studio.saved || 0");
    await key("r");
    await sleep(secs * 500);
    await js("window.studio.live && window.studio.live.go('next')");
    if (process.env.KHORDEGIR_E2E_PAUSE) { await key("k"); await sleep(1500); await key("k"); }
    await sleep(secs * 500);
    await key("r");
    for (let i = 0; i < 300 && (await js("window.studio.saved || 0")) === saved0; i += 1) await sleep(100);
    const take = await js("window.studio.lastTake");
    const errors = await js("window.studio.errors");
    const status = await js("document.getElementById('status').textContent");
    let probe = "";
    if (take && take.file) {
      probe = await new Promise((r) => require("child_process").execFile("ffprobe", ["-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration", "-of", "json", take.file], (e, o) => r(e ? String(e) : o)));
    }
    result = { ok: !!(take && take.bytes > 0), take, errors, status, probe: (() => { try { return JSON.parse(probe); } catch (_) { return probe; } })(), captureSize: await js("window.studio.captureSize") };
  } catch (e) { result.error = e.stack || String(e); }
  safeio.out("E2E_RESULT " + JSON.stringify(result) + "\n");
  app.quit();
}

async function openEditor() {
  try {
    const base = await servers.startEditor();
    if (editorWin && !editorWin.isDestroyed()) { editorWin.focus(); return; }
    editorWin = new BrowserWindow({ width: 1500, height: 920, title: "Khordegir Editor", backgroundColor: "#0b0b0d" /* the Editor page is dark-only */, autoHideMenuBar: true, icon: windowIcon(), webPreferences: { backgroundThrottling: false, contextIsolation: true } });
    editorWin.on("closed", () => { editorWin = null; });
    editorWin.loadURL(`${base}/editor/`);
  } catch (e) { dialog.showErrorBox("Editor", e.message); }
}

let gpuCrashes = 0;
function gpuStatusLine() {
  try {
    const f = app.getGPUFeatureStatus();
    return `compositing ${f.gpu_compositing}, rasterization ${f.rasterization}, webgl ${f.webgl}`;
  } catch (_) { return "unknown"; }
}

// Chromium fell back to software compositing (GPU process crashed, blocklisted driver, SwiftShader): every frame of
// the stage is then drawn by the CPU, the usual cause of a GPU process at 80 %+ CPU
function softwareRendering() {
  try {
    const f = app.getGPUFeatureStatus();
    return !/^enabled/.test(String(f.gpu_compositing || "")) || /software|disabled/.test(String(f.rasterization || ""));
  } catch (_) { return false; }
}

async function showDiagnostics() {
  const caps = await recorder.capabilities();
  let gpuInfo = {};
  try { gpuInfo = await app.getGPUInfo("basic"); } catch (_) {}
  const mics = await require("./lib/devices").listMics();
  const detail = [
    `GPU (rendering): ${gpu.describeGpu(gpuInfo)}${gpuEnv.nvidia ? " — NVIDIA offload on" : ""} (${gpuEnv.why || gpuEnv.mode}; Preferences → Performance → App drawing GPU)`,
    `GPU compositing: ${gpuStatusLine()}${gpuCrashes ? ` — GPU process crashed ${gpuCrashes}×` : ""}`,
    `Recorder encoder: ${caps.ok ? caps.encoder + (caps.gpu ? " (GPU)" : " (CPU)") : "unavailable — " + caps.error}`,
    `Microphone (default source): ${mics.default || "?"}`,
    `Microphones: ${mics.sources.map((s) => s.description).join(", ") || "none found (is pactl installed?)"}`,
    `Python: ${servers.python}`,
    `Studio server: ${servers.studio.alive() ? servers.studioUrl : "stopped"}`,
    `Project: ${config.project || "—"}`,
    `Log: ${path.join(app.getPath("userData"), "logs", "khordegir-studio.log")}`,
  ].join("\n");
  dialog.showMessageBox(mainWin, { type: "info", title: "Diagnostics", message: "Khordegir Studio", detail, buttons: ["OK", "Open GPU report"] })
    .then((r) => { if (r.response === 1) { const w = new BrowserWindow({ width: 1000, height: 800, title: "GPU report" }); w.loadURL("chrome://gpu"); } });
}

function buildMenu() {
  const t = [
    { label: "App", submenu: [
      { label: "Open project…", accelerator: "CmdOrCtrl+O", click: async () => openProject(await chooseProject(mainWin)) },
      { label: "Open Recent", submenu: (() => {
        const items = (config.recent || []).filter((r) => r && isProject(r.dir));
        const list = items.map((r) => ({ label: `${r.title || path.basename(r.dir)}  —  ${r.dir}`, click: () => openProject(r.dir) }));
        return list.length ? list.concat([{ type: "separator" }, { label: "Clear Recent", click: () => { config.recent = []; writeConfig(config); buildMenu(); } }])
          : [{ label: "(nothing yet)", enabled: false }];
      })() },
      { label: "Slide editor", accelerator: "CmdOrCtrl+E", click: openEditor },
      { label: "Exports & Uploads…", accelerator: "CmdOrCtrl+J", click: () => openJobsWindow() },
      afterJobsMenu(),
      ...(quitWhenIdle ? [{ label: "Cancel “Quit when finished”", click: () => { quitWhenIdle = false; buildMenu(); } }] : []),
      { label: "Open recordings folder", click: () => { if (config.project) shell.openPath(path.join(config.project, "recordings")); } },
      { type: "separator" },
      { label: "Restart Studio server", click: () => openProject(config.project, { restart: true }) },  // asks first while a job runs
      ...(quitGuard.pending ? [{ label: `Cancel “${({ quit: "Quit", restart: "Restart", server: "Restart the server" })[quitGuard.pending.action] || "Quit"} when finished”`,
        click: () => { quitGuard.cancelPending(); log("quit guard: queued action cancelled"); buildMenu(); } }] : []),
      { label: "Diagnostics", click: showDiagnostics },
      { label: "Release shutdown block", click: releaseShutdownBlock },
      Object.assign(updater.menuItem(() => mainWin), { enabled: !IS_PACKAGED }),
      { type: "separator" },
      { role: "quit" },
    ] },
    { label: "View", submenu: [{ role: "reload" }, { role: "toggleDevTools" }, { type: "separator" }, { role: "resetZoom" }, { role: "zoomIn" }, { role: "zoomOut" }, { type: "separator" }, { role: "togglefullscreen" }] },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(t));
}

// ---------------------------------------------------------------- Upload-only mode (lib/powermode.js)
// window throttled, recording stage parked, the computer kept awake only while jobs run; Resume undoes it all
const powerMode = new PowerMode({
  blocker: powerSaveBlocker,
  getWin: () => mainWin,
  recorder: () => recorder,
  studioUrl: () => (servers && servers.studioUrl) || "",
  project: () => config.project || "",
  fetchJson: async (url) => { const r = await fetch(url); return r.json(); },
  log,
});

// ---------------------------------------------------------------- Export when plugged in (lib/acpower.js)
// powerMonitor on-ac / on-battery → POST /live/power: an export waiting for the charger starts the moment it is in
let acPower = null;
function startAcPower() {
  if (acPower) return;
  acPower = new AcPower({
    monitor: powerMonitor,
    getBase: () => (servers && servers.studio && servers.studio.alive() ? servers.studioUrl : ""),
    post: async (url, body) => { const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); return r.json(); },
    log,
  }).start();
}

// ---------------------------------------------------------------- IPC (window.khordegirDesktop)
const fromStudio = (e) => !!(servers && e.senderFrame && e.senderFrame.url.startsWith(servers.studioUrl));
function guard(fn) {
  return async (e, ...args) => {
    if (!fromStudio(e)) return { ok: false, error: "not allowed" };
    try { return await fn(...args); } catch (err) { log(`ipc error: ${err.stack || err}`); return { ok: false, error: err.message }; }
  };
}
// The app's own code is loaded ONCE, when it starts; the Studio server and page are reloaded on every Open project. An app
// left running across `git pull` keeps its old recorder (that is how a stale stage outlived the 1cc7d08 fix): the page
// is told, and asks for a restart.
const CODE_FILES = ["main.js", "lib/recorder.js", "lib/ffargs.js"].map((f) => path.join(__dirname, f));
const codeStamp = () => CODE_FILES.map((f) => { try { return fs.statSync(f).mtimeMs; } catch (_) { return 0; } }).join(",");
const CODE_AT_START = codeStamp();
// the page's error reports (error-report.js → preload reportError): dialogs, uncaught JS errors, unhandled rejections
ipcMain.on("kd:renderer-error", (e, text) => {
  if (!fromStudio(e)) return;
  logError(`page: ${String(text || "(no details)").slice(0, 20000)}`);
  reportBug("page-error", String(text || "(no details)").slice(0, 20000), { url: (e.senderFrame && e.senderFrame.url || "").replace(/\?.*$/, "") });
});
ipcMain.handle("kd:caps", guard(async () => {
  const caps = await recorder.capabilities();
  let gpuName = "";
  try { gpuName = gpu.describeGpu(await app.getGPUInfo("basic")); } catch (_) {}
  return Object.assign({}, caps, { gpuName, gpuSoftware: softwareRendering(), nvidia: gpuEnv.nvidia, appGpu: { mode: gpuEnv.mode, choice: gpuEnv.choice, why: gpuEnv.why }, version: app.getVersion(), codeStale: !IS_PACKAGED && codeStamp() !== CODE_AT_START });
}));
ipcMain.handle("kd:rec:start", guard((opts) => recorder.start(Object.assign({}, opts, { baseUrl: servers.studioUrl }))));
ipcMain.handle("kd:rec:pause", guard(() => recorder.pause()));
ipcMain.handle("kd:rec:resume", guard(() => recorder.resume()));
ipcMain.handle("kd:rec:stop", guard(() => recorder.stop()));
ipcMain.handle("kd:mics", guard(() => require("./lib/devices").listMics()));
// Preferences → Appearance → Theme (the page, theme.js): native menus / dialogs / title bar follow it; kept for the next launch
ipcMain.handle("kd:theme", guard((choice) => (theme ? theme.apply(choice) : { ok: false })));
// View → Upload-only mode in the page (true) / Resume app (false)
// Camera-close prompter (live_ui/camera-close.js): { on, fullscreen } → hide the native menu bar, go full screen; off restores
ipcMain.handle("kd:camclose", guard((o) => camClose.apply(mainWin, !!(o && o.on), { fullscreen: !(o && o.fullscreen === false) })));
ipcMain.handle("kd:power-mode", guard((on) => (on ? powerMode.enter() : powerMode.exit("resume"))));
// Help → Update… finished: restart the whole app on the new code (refused while a take is recording)
ipcMain.handle("kd:restart", guard(async () => {
  if (recorder && recorder.job) return { ok: false, error: "stop the recording first" };
  const restartNow = () => { log("restart requested after an update"); guardPassed = true; return updater.restartApp(app); };
  if (!(await quitGuard.check("restart", restartNow))) {
    if (quitGuard.pending && quitGuard.pending.action === "restart") return { ok: false, deferred: true, error: "the app restarts by itself when the running export is finished" };
    return { ok: false, error: "an export is running — restart when it is done" };
  }
  return restartNow();
}));
// a running export / upload: its progress on the taskbar / dock icon (the updater's pattern) + the tray's tooltip
ipcMain.handle("kd:job-progress", guard((p, text) => {
  jobText = typeof text === "string" ? text.slice(0, 120) : "";
  if (tray) { try { tray.setToolTip("Khordegir Studio — " + (jobText || "idle")); } catch (_) {} }
  return updater.showProgress(mainWin, p);
}));
// an export / upload ended while its window was minimised or hidden: a system notification (click shows the app)
ipcMain.handle("kd:notify", guard((n) => {
  if (!Notification.isSupported()) return { ok: false, error: "notifications are not supported here" };
  const note = new Notification({ title: String((n && n.title) || "Khordegir Studio").slice(0, 120), body: String((n && n.body) || "").slice(0, 400), icon: windowIcon() });
  note.on("click", showMain);
  note.show();
  return { ok: true };
}));
// Help → Update… is downloading / installing: mirror its progress on the taskbar / dock icon (-1 clears it)
ipcMain.handle("kd:update-progress", guard((p) => updater.showProgress(mainWin, p)));
ipcMain.handle("kd:project", guard((info) => {
  const dir = info && typeof info.dir === "string" ? info.dir : "";
  if (!dir || !isProject(dir)) return { ok: false };
  const changed = config.project !== dir;
  config.project = dir; addRecent(dir, info.title); writeConfig(config);
  if (changed) buildMenu();
  // File → Open project inside the page switches the server in place: the off-screen recording stage must follow, or
  // the next take records the previous project's slides
  // (Upload-only mode keeps it parked: Resume app warms it for the project open then)
  if (servers && servers.studioUrl && recorder && !recorder.job && !powerMode.parked) recorder.warmStage(servers.studioUrl, dir).catch((e) => log(`warm stage: ${e.message}`));
  return { ok: true };
}));

// the Jobs window: open a finished file / its folder — only a file one of the listed jobs wrote
const jobFile = (p) => (jobsWatch.jobs || []).some((j) => j.outPath && j.outPath === p) && fs.existsSync(p);
ipcMain.handle("kd:jobs:open-file", guard(async (p) => (jobFile(p) ? { ok: !(await shell.openPath(p)) } : { ok: false, error: "not a file of a listed job" })));
ipcMain.handle("kd:jobs:show-in-folder", guard(async (p) => { if (!jobFile(p)) return { ok: false, error: "not a file of a listed job" }; shell.showItemInFolder(p); return { ok: true }; }));
ipcMain.on("kd:jobs:report", (e, v) => { if (fromStudio(e) && v && Array.isArray(v.jobs)) jobsWatch.apply(v); });
ipcMain.handle("kd:jobs:open", guard(() => { openJobsWindow(); return { ok: true }; }));

// ---------------------------------------------------------------- lifecycle
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => showMain());  // also brings back a window hidden while a job runs

  app.whenReady().then(async () => {
    config = readConfig();
    theme = themeLib.install({ nativeTheme, BrowserWindow, config, writeConfig });
    log(`start v${app.getVersion()} packaged=${IS_PACKAGED} nvidia=${gpuEnv.nvidia} appGpu=${gpuEnv.mode} (${gpuEnv.why}) studioRoot=${STUDIO_ROOT}`);
    crashReporter().flush().catch(() => {});  // reports kept from earlier runs (offline / no token then)
    // a crashed / killed earlier run may have left its systemd-inhibit lock behind: let it go
    if (process.platform === "linux") { try { cleanupStale({ log }); } catch (e) { log(`inhibit: cleanup: ${e.message}`); } }
    // macOS: a logout / shutdown quits without the "a job runs" question (which would cancel it)
    if (process.platform === "darwin") { try { powerMonitor.on("shutdown", () => sessionEndQuit("macOS shutdown")); } catch (_) {} }
    app.on("render-process-gone", (_e, wc, d) => {
      if (d && ["crashed", "oom", "launch-failed", "integrity-failure"].includes(d.reason)) reportBug("renderer-gone", new Error(`renderer ${d.reason} (exit ${d.exitCode})`), { url: String((wc && wc.getURL && wc.getURL()) || "").replace(/\?.*$/, "") });
    });
    app.on("child-process-gone", (_e, d) => {
      if (d.type !== "GPU") return;
      gpuCrashes += 1;
      log(`GPU process gone (${d.reason}, code ${d.exitCode}) ×${gpuCrashes} — set KHORDEGIR_GPU=auto or KHORDEGIR_OZONE=wayland to try another mode`);
    });
    setTimeout(() => log(`gpu: ${gpuStatusLine()}`), 4000);
    servers = new Servers({ studioRoot: STUDIO_ROOT, repoRoot: REPO_ROOT, log, lan: config.lan !== false, onError: (name, text) => reportBug(`${name}-server-error`, text.replace(/^\[studio error\] ?/gm, "")) });
    recorder = new NativeRecorder({ ffmpeg: process.env.KHORDEGIR_FFMPEG || config.ffmpeg || "ffmpeg", log, forceEncoder: process.env.KHORDEGIR_ENCODER || config.encoder || "" });
    recorder.capabilities().catch(() => {});
    startAcPower();  // sends nothing until the Studio server answers; refreshed every minute

    // mic / camera for our own pages only; the share picker is replaced by the native recorder
    const ses = session.defaultSession;
    const ours = (url) => /^http:\/\/(127\.0\.0\.1|localhost):\d+\//.test(String(url || ""));
    // "speaker-selection": the vibe music's Output device (AudioContext.setSinkId / enumerateDevices audiooutput)
    ses.setPermissionRequestHandler((wc, perm, cb, details) => cb(ours(details.requestingUrl || wc.getURL()) && ["media", "display-capture", "clipboard-sanitized-write", "clipboard-read", "fullscreen", "notifications", "speaker-selection"].includes(perm)));
    ses.setPermissionCheckHandler((wc, perm, origin) => ours(origin) && ["media", "display-capture", "clipboard-sanitized-write", "clipboard-read", "fullscreen", "speaker-selection"].includes(perm));
    // "Pick a window / screen" source still works: the first screen, or the system picker where the desktop offers one (Wayland portal)
    ses.setDisplayMediaRequestHandler(async (req, cb) => {
      try {
        const sources = await desktopCapturer.getSources({ types: ["screen", "window"] });
        cb(sources[0] ? { video: sources[0] } : {});
      } catch (e) { log(`display media: ${e.message}`); cb({}); }
    }, { useSystemPicker: true });

    buildMenu();
    createMainWindow();
    jobsWatch.start();
    let project = process.argv.slice(IS_PACKAGED ? 1 : 2).find((a) => !a.startsWith("-") && isProject(path.resolve(a)));
    // reopen what was open last: the command line, else this app's last project, else the studio's own last project
    // (switched inside the page), else the newest project folder
    project = project ? path.resolve(project) : (config.project && isProject(config.project) ? config.project : lastStudioProject() || defaultProject());
    if (!project) project = await chooseProject(mainWin);
    if (!project) { dialog.showErrorBox("No project", "Choose a project folder (the one that holds video.yaml) to start."); app.quit(); return; }
    await openProject(project);
  });

  app.on("before-quit", (e) => {
    if (quitting) return;
    // App → Quit, Ctrl+Q, the tray's Quit: ask first while an export / upload runs
    if (!guardPassed && !forceQuit) {
      e.preventDefault();
      // a job runs (also in a background worker): the close warning — on macOS this also cancels a logout / shutdown
      if (jobsWatch.busy) { closeWarning("quit"); return; }
      guarded("quit", () => { guardPassed = true; app.quit(); });
      return;
    }
    quitting = true;
    e.preventDefault();
    (async () => {
      try { powerMode.dispose(); } catch (_) {}
      try { jobsWatch.stop(); } catch (_) {}
      try { if (recorder) await recorder.shutdown(); } catch (_) {}
      try { if (servers) await servers.stopAll(); } catch (_) {}
      app.exit(0);
    })();
  });
  // every window closed while a job runs: the app stays in the tray (the jobs keep their shutdown / sleep block)
  app.on("window-all-closed", () => { if (keepAlive({ jobsWinOpen: false, busy: jobsWatch.busy }) && ensureTray()) return; app.quit(); });
  app.on("activate", () => { if (!mainWin) showMain(); });
  // a signal (Ctrl+C in the terminal, the session ending) never asks: the Studio server stops its jobs cleanly itself
  // SIGTERM is also how systemd ends the session at poweroff: the same prompt exit as a session end
  process.on("SIGINT", () => { forceQuit = true; app.quit(); });
  process.on("SIGTERM", () => sessionEndQuit("SIGTERM"));
}
