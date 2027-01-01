"use strict";
/* The only bridge the Studio page gets: window.khordegirDesktop (the native recorder). No Node in the page. */
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("khordegirDesktop", {
  platform: process.platform,
  caps: () => ipcRenderer.invoke("kd:caps"),
  mics: () => ipcRenderer.invoke("kd:mics"),
  // the Studio page tells the app which project it has open (also after File → Open / Open recent), so the next launch
  // reopens it and App → Open Recent lists it
  projectOpened: (info) => ipcRenderer.invoke("kd:project", info),
  // after Help → Update…: relaunch the app so main.js, the recorder and the Studio server run the new code
  restartApp: () => ipcRenderer.invoke("kd:restart"),
  // Preferences → Appearance → Theme ("system" | "light" | "dark"): nativeTheme + window colours (desktop/lib/theme.js)
  setTheme: (choice) => ipcRenderer.invoke("kd:theme", String(choice || "system")).catch(() => ({ ok: false })),
  // the update's progress (0..1, 2 = busy with unknown size, -1 = done) on the taskbar / dock icon
  updateProgress: (p) => ipcRenderer.invoke("kd:update-progress", p).catch(() => {}),
  // a running export / upload's progress (0..1, 2 = busy, -1 = none) on the taskbar / dock icon + a one-line state
  jobProgress: (p, text) => ipcRenderer.invoke("kd:job-progress", p, text).catch(() => {}),
  // a system notification (an export / upload finished or failed while its panel was minimised or the app hidden)
  notify: (title, body) => ipcRenderer.invoke("kd:notify", { title, body }).catch(() => {}),
  // an error a dialog / the page showed (error-report.js): printed on the app's terminal + its log file
  reportError: (text) => { try { ipcRenderer.send("kd:renderer-error", String(text || "").slice(0, 20000)); } catch (_) {} },
  // the window was minimised/hidden (false) or shown again (true): the page keeps running in the background
  // (backgroundThrottling off for recording), so the Studio pauses its stage preview itself
  onWindowState: (cb) => { ipcRenderer.on("kd:window", (_e, s) => { try { cb(!!(s && s.visible)); } catch (_) {} }); },
  // View → Upload-only mode (true) / Resume app (false): the app throttles the window, parks its hidden recording stage
  // and keeps the computer awake only while jobs run (desktop/lib/powermode.js); resolves { ok, on, blocking, parked }
  powerMode: (on) => ipcRenderer.invoke("kd:power-mode", !!on).catch((e) => ({ ok: false, error: String(e && e.message) })),
  // Camera-close prompter: hide the native menu bar + go full screen while the script is docked under the webcam
  camClose: (on, opts) => ipcRenderer.invoke("kd:camclose", { on: !!on, fullscreen: !(opts && opts.fullscreen === false) }).catch(() => ({ ok: false })),
  // Export → Exports & Uploads window…: the app's own Jobs window (lib/jobswindow.js)
  openJobsWindow: () => ipcRenderer.invoke("kd:jobs:open").catch(() => {}),
  recorder: {
    start: (opts) => ipcRenderer.invoke("kd:rec:start", opts),
    pause: () => ipcRenderer.invoke("kd:rec:pause"),
    resume: () => ipcRenderer.invoke("kd:rec:resume"),
    stop: () => ipcRenderer.invoke("kd:rec:stop"),
  },
});
