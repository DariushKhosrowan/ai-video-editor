"use strict";
/* The only bridge the Studio page gets: window.khordegirDesktop (the native recorder). No Node in the page. */
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("khordegirDesktop", {
  platform: process.platform,
  caps: () => ipcRenderer.invoke("kd:caps"),
  mics: () => ipcRenderer.invoke("kd:mics"),
  recorder: {
    start: (opts) => ipcRenderer.invoke("kd:rec:start", opts),
    pause: () => ipcRenderer.invoke("kd:rec:pause"),
    resume: () => ipcRenderer.invoke("kd:rec:resume"),
    stop: () => ipcRenderer.invoke("kd:rec:stop"),
  },
});
