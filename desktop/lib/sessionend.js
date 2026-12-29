"use strict";
/* The OS is shutting down / logging off: quit promptly, never veto.

   Windows sends 'query-session-end' then 'session-end' to every window; logind sends PrepareForShutdown (lib/inhibit.js
   monitor) and systemd SIGTERM; macOS powerMonitor 'shutdown'. All of them end here: the jobs are resumable (their
   workers save as they go and continue on the next start), so the app stops its children (the recorder's ffmpeg, the
   Python Studio server and what it runs), lets every shutdown / sleep lock go and exits — within ``deadlineMs`` even when
   a step hangs. Nothing here ever calls preventDefault. */

/** ``steps``: async functions run in order (each may throw or hang; a throw never stops the rest);
    ``exit(code)``: the app's exit. Returns ``end(why)``, which runs once. */
function makeSessionEnd({ steps = [], exit, log = () => {}, deadlineMs = 4000, setTimer = setTimeout, clearTimer = clearTimeout, onStart = () => {} } = {}) {
  let started = null;
  return function end(why) {
    if (started) return started;
    try { onStart(why); } catch (_) {}
    log(`session end (${why}): saving and quitting now`);
    let exited = false;
    const finish = (how) => { if (exited) return; exited = true; log(`session end: exit (${how})`); exit(0); };
    started = new Promise((resolve) => {
      const hard = setTimer(() => { finish("deadline"); resolve("deadline"); }, deadlineMs);
      (async () => {
        for (const s of steps) { try { await s(); } catch (e) { log(`session end: ${e && e.message || e}`); } }
        clearTimer(hard);
        finish("clean"); resolve("clean");
      })();
    });
    return started;
  };
}

/** Windows: a window's session events. The query is answered "yes" (never preventDefault); the end quits. */
function attachWindow(win, end, log = () => {}) {
  win.on("query-session-end", (e) => { log(`session end asked (${(e && e.reasons || []).join(",") || "shutdown"}): allowed`); });
  win.on("session-end", () => { end("windows session-end"); });
}

module.exports = { makeSessionEnd, attachWindow };
