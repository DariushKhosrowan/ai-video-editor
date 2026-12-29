"use strict";
/* The Jobs window's bridge (window.khordegirJobs): open a finished file / its folder; the window's own poll is handed to
   the app too, so the tray, the progress on the taskbar icon and the shutdown block follow it without a second poll. */
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("khordegirJobs", {
  platform: process.platform,
  openFile: (p) => ipcRenderer.invoke("kd:jobs:open-file", String(p || "")),
  showInFolder: (p) => ipcRenderer.invoke("kd:jobs:show-in-folder", String(p || "")),
  report: (view) => { try { ipcRenderer.send("kd:jobs:report", view); } catch (_) {} },
});
