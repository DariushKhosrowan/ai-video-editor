"use strict";
/* Safe terminal output for the main process.

   Why this exists: the app echoes its log to the terminal it was started from. When that terminal goes away (closed
   tab, SSH drop, launched from a .desktop file whose pty is torn down, `| head`), writing to stdout/stderr fails with
   EIO / EPIPE / EBADF. Node reports that failure ASYNCHRONOUSLY as an 'error' event on the stream, so a try/catch
   around write() never sees it, and with no 'error' listener it becomes an uncaught exception: Electron's
   "A JavaScript error occurred in the main process — Error: write EIO" dialog (seen from NativeRecorder.stop → log).

   The rule (enforced by test/no-raw-stdio.test.js): the main process never calls process.stdout.write /
   process.stderr.write / console.* directly. It calls out() / err() from here. install() puts a permanent 'error'
   listener on both streams; the first broken-pipe error turns terminal echo off for that stream for the rest of
   the run (the log FILE keeps everything), and nothing is ever thrown. */

const BROKEN = new Set(["EIO", "EPIPE", "EBADF", "ECONNRESET", "ENOTCONN", "ERR_STREAM_DESTROYED", "ERR_STREAM_WRITE_AFTER_END"]);
const isBrokenPipe = (e) => !!(e && (BROKEN.has(e.code) || /\bwrite (EIO|EPIPE|EBADF)\b/.test(String(e.message || ""))));

const state = { installed: false, dead: { stdout: false, stderr: false }, onBroken: null };

function mark(name, e) {
  if (state.dead[name]) return;
  state.dead[name] = true;
  try { if (state.onBroken) state.onBroken(name, e); } catch (_) {}
}

function guardStream(name, stream) {
  if (!stream || typeof stream.on !== "function") { state.dead[name] = true; return; }
  stream.on("error", (e) => mark(name, e));  // never rethrow: a dead terminal is not an app error
  const fd = stream._handle || stream;
  if (fd && typeof fd.on === "function" && fd !== stream) { try { fd.on("error", (e) => mark(name, e)); } catch (_) {} }
}

/** Call once, as early as possible in main.js. onBroken(name, error) is told (once per stream) that echo stopped. */
function install({ onBroken, streams } = {}) {
  state.onBroken = onBroken || null;
  if (state.installed) return state;
  state.installed = true;
  const s = streams || { stdout: process.stdout, stderr: process.stderr };
  guardStream("stdout", s.stdout);
  guardStream("stderr", s.stderr);
  state.streams = s;
  return state;
}

function write(name, text) {
  if (state.dead[name]) return false;
  const stream = (state.streams || { stdout: process.stdout, stderr: process.stderr })[name];
  if (!stream || stream.destroyed || stream.writableEnded) { mark(name, new Error("stream closed")); return false; }
  try {
    stream.write(text, (e) => { if (e) mark(name, e); });
    return true;
  } catch (e) { mark(name, e); return false; }
}

const out = (text) => write("stdout", text);
const err = (text) => write("stderr", text);

/** For tests only: forget everything. */
function _reset() { state.installed = false; state.dead = { stdout: false, stderr: false }; state.onBroken = null; state.streams = null; }

module.exports = { install, out, err, isBrokenPipe, state, _reset };
