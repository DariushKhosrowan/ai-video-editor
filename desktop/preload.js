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
  // the update's progress (0..1, 2 = busy with unknown size, -1 = done) on the taskbar / dock icon
  updateProgress: (p) => ipcRenderer.invoke("kd:update-progress", p).catch(() => {}),
  // the window was minimised/hidden (false) or shown again (true): the page keeps running in the background
  // (backgroundThrottling off for recording), so the Studio pauses its stage preview itself
  onWindowState: (cb) => { ipcRenderer.on("kd:window", (_e, s) => { try { cb(!!(s && s.visible)); } catch (_) {} }); },
  recorder: {
    start: (opts) => ipcRenderer.invoke("kd:rec:start", opts),
    pause: () => ipcRenderer.invoke("kd:rec:pause"),
    resume: () => ipcRenderer.invoke("kd:rec:resume"),
    stop: () => ipcRenderer.invoke("kd:rec:stop"),
  },
});
