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
  recorder: {
    start: (opts) => ipcRenderer.invoke("kd:rec:start", opts),
    pause: () => ipcRenderer.invoke("kd:rec:pause"),
    resume: () => ipcRenderer.invoke("kd:rec:resume"),
    stop: () => ipcRenderer.invoke("kd:rec:stop"),
  },
});
