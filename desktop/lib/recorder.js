"use strict";
/* Native stage recorder: no share picker, no MediaRecorder, no canvas.

   An off-screen BrowserWindow renders /stage at exactly 1920x1080 (GPU-accelerated, kept warm, synced to the
   current beat over the same SSE feed the studio uses). While recording, its frames are pushed at a steady 30 fps
   into ffmpeg, which encodes them with NVENC and records the microphone straight from PulseAudio / PipeWire
   (24-bit, lossless FLAC; 16-bit if this ffmpeg / sound server refuses 24-bit capture). */
const fs = require("fs");
const path = require("path");
const { spawn, execFile } = require("child_process");
const { BrowserWindow } = require("electron");
const { buildRecordArgs, buildFinalizeArgs, concatList, encoderProbeArgs, ENCODERS, inputOptionProbeArgs, isOptionError, startLadder } = require("./ffargs");
const devices = require("./devices");

const FPS = 30;
// Version of the recorder <-> Studio page contract. 2: start() confirms the project the off-screen stage really shows
// (stageProject) and stop() reports it again (stageProjectEnd); the Studio page refuses to record without it, so an app
// that was left running across an update (its old main process kept a stale stage) can never bake another project's
// slides into a take again.
const RECORDER_API = 2;

function probeEncoder(ffmpeg, encoder) {
  return new Promise((resolve) => {
    execFile(ffmpeg, encoderProbeArgs(encoder), { timeout: 15000 }, (err) => resolve(!err));
  });
}

function stageUrlFor(baseUrl, project) {
  return `${baseUrl}/stage?studio=1&mute=1&capture=1${project ? "&project=" + encodeURIComponent(path.resolve(project)) : ""}`;
}
function samePath(a, b) {
  const n = (x) => path.resolve(String(x || "")).replace(/[\\/]+$/, "");
  return process.platform === "win32" ? n(a).toLowerCase() === n(b).toLowerCase() : n(a) === n(b);
}

class NativeRecorder {
  constructor({ ffmpeg = "ffmpeg", log = () => {}, forceEncoder = "" } = {}) {
    this.ffmpeg = ffmpeg;
    this.log = log;
    this.forceEncoder = forceEncoder;
    this.caps = null;
    this.stageWin = null;
    this.stageUrl = "";
    this.latest = null;
    this.frameSize = null;
    this.job = null; // { opts, parts: [], seg: {proc, pump}, state }
  }

  async capabilities() {
    if (this.caps) return this.caps;
    const caps = { ok: false, encoder: "", gpu: false, ffmpeg: this.ffmpeg, error: "", api: RECORDER_API };
    const okFf = await new Promise((r) => execFile(this.ffmpeg, ["-hide_banner", "-version"], { timeout: 5000 }, (e) => r(!e)));
    if (!okFf) { caps.error = "ffmpeg not found — sudo apt install ffmpeg"; this.caps = caps; return caps; }
    const order = this.forceEncoder ? [this.forceEncoder] : ENCODERS;
    for (const enc of order) {
      if (await probeEncoder(this.ffmpeg, enc)) { caps.encoder = enc; break; }
    }
    if (!caps.encoder) { caps.error = "no working H.264 encoder in ffmpeg"; this.caps = caps; return caps; }
    caps.gpu = caps.encoder !== "libx264";
    // input tuning options this ffmpeg refuses are left out of every take (see ffargs.js TUNING_OPTIONS)
    caps.drop = [];
    for (const [name, value] of [["thread_queue_size", 64], ["use_wallclock_as_timestamps", 1]]) {
      const ok = await new Promise((r) => execFile(this.ffmpeg, inputOptionProbeArgs(name, value), { timeout: 10000 }, (e) => r(!e)));
      if (!ok) caps.drop.push(name);
    }
    if (caps.drop.length) this.log(`recorder: this ffmpeg refuses input option(s) ${caps.drop.join(", ")} — recording without them`);
    caps.ok = true;
    this.caps = caps;
    this.log(`recorder: encoder ${caps.encoder}`);
    return caps;
  }

  /** Keep the off-screen stage loaded so Record starts instantly. Keyed by server AND project: the server is restarted
   *  on the same port for another project (and File → Open project switches it in place), so a URL without the project
   *  kept the FIRST project's slides loaded and every take recorded them under the new project's voice and beats. */
  async warmStage(baseUrl, project = "") {
    const url = stageUrlFor(baseUrl, project);
    if (this.stageWin && !this.stageWin.isDestroyed() && this.stageUrl === url) return;
    this.disposeStage();
    const win = new BrowserWindow({
      show: false, width: 1920, height: 1080, useContentSize: true, frame: false, transparent: false,
      backgroundColor: "#000000", paintWhenInitiallyHidden: true,
      webPreferences: { offscreen: true, backgroundThrottling: false, contextIsolation: true, sandbox: true, zoomFactor: 1 },
    });
    win.setContentSize(1920, 1080);
    win.webContents.setFrameRate(FPS);
    win.webContents.setAudioMuted(true);
    win.webContents.on("paint", (_e, _dirty, image) => {
      if (!this.job || image.isEmpty()) return;
      const s = image.getSize();
      if (!s.width || !s.height) return;
      if (this.frameSize && (s.width !== this.frameSize.w || s.height !== this.frameSize.h) && this.job.seg) return; // size is fixed per segment
      // keep the image only; its pixels are copied out once per written frame (paints can outrun 30 fps)
      this.latestImage = image;
      if (!this.latest) this.latest = image.toBitmap();
      else this.dirty = true;
      if (this.job) this.job.paints = (this.job.paints || 0) + 1;
      this.frameSize = { w: s.width, h: s.height };
      if (this.firstFrame) { const f = this.firstFrame; this.firstFrame = null; f(); }
    });
    win.webContents.on("render-process-gone", (_e, d) => { this.log(`stage renderer gone: ${d.reason}`); this.stageWin = null; });
    this.stageWin = win; this.stageUrl = url;
    await win.loadURL(url).catch((e) => this.log(`stage load: ${e.message}`));
    win.webContents.stopPainting(); // idle: no GPU work until Record
    await this._stageAnimate(false); // … and no frame loop either (a stage that loops unseen still costs CPU)
  }

  /** Run or park the off-screen stage's frame loop (Stage.setPreview paused). Parked between takes: the page keeps
   *  following the beats, but draws nothing. Before a take it resumes on the real clock, so the first painted frame is
   *  already at the right time in the beat; while recording it is never capped (fps 0 = every frame). */
  _stageAnimate(on) {
    const w = this.stageWin;
    if (!w || w.isDestroyed()) return Promise.resolve();
    const js = `(window.Stage && Stage.setPreview) ? (Stage.setPreview({ paused: ${on ? "false" : "true"}, fps: 0, ambientFps: 0 }), true) : false`;
    try { return Promise.resolve(w.webContents.executeJavaScript(js, true)).catch(() => {}); } catch (_) { return Promise.resolve(); }
  }

  disposeStage() {
    if (this.stageWin && !this.stageWin.isDestroyed()) this.stageWin.destroy();
    this.stageWin = null; this.stageUrl = "";
  }

  /** The project whose slides the off-screen stage has loaded ("" = unknown: an older stage page). */
  async stageProject(waitMs = 4000) {
    const until = Date.now() + waitMs;
    for (;;) {
      if (!this.stageWin || this.stageWin.isDestroyed()) return "";
      let v = "";
      try { v = String(await this.stageWin.webContents.executeJavaScript("(window.liveStage && window.liveStage.project) || ''", true) || ""); }
      catch (_) { v = ""; }
      if (v || Date.now() >= until) return v; // the page fetches its beats right after load
      await new Promise((r) => setTimeout(r, 100));
    }
  }

  /** Before a take: the stage must show `project`'s slides — reload it otherwise. Returns the project the stage
   *  confirmed; refuses (nothing is recorded) when it shows another project or cannot say which one it shows. */
  async ensureStage(baseUrl, project) {
    if (!project) throw new Error("the Studio page did not say which project it records — reload the Studio");
    if (baseUrl) await this.warmStage(baseUrl, project);
    if (!this.stageWin) throw new Error("stage window unavailable");
    const have = await this.stageProject();
    if (have && samePath(have, project)) return have;
    this.log(`stage showed ${have || "an unknown project"}, not ${project} — reloading it`);
    this.disposeStage();
    await this.warmStage(baseUrl, project);
    const now = await this.stageProject();
    if (!now) throw new Error(`the recording stage did not report which project it shows (expected ${project}) — restart the Studio`);
    if (!samePath(now, project)) throw new Error(`the recording stage shows ${now}, not ${project} — restart the Studio`);
    return now;
  }

  async _waitFirstFrame() {
    const wc = this.stageWin.webContents;
    await this._stageAnimate(true);
    wc.startPainting();
    if (this.latest && this.frameSize) return; // resume: last frame is still valid
    await new Promise((resolve) => { this.firstFrame = resolve; wc.invalidate(); setTimeout(() => { if (this.firstFrame) { this.firstFrame = null; resolve(); } }, 2000); });
    if (!this.frameSize || !this.latest) throw new Error("the stage did not paint — is the studio server running?");
  }

  /**
   * opts: { file, video, stage, micLabel, micChannel ("auto" | "left" | "right"), cam, camLabel, camPos, camSize, mbps, baseUrl }
   */
  async start(opts) {
    if (this.job) throw new Error("already recording");
    const caps = await this.capabilities();
    if (!caps.ok) throw new Error(caps.error);
    if (!opts || !opts.file) throw new Error("no take file");
    const mic = await devices.resolveMic(opts.micLabel);
    const camDevice = opts.cam ? devices.resolveCam(opts.camLabel) : null;
    if (opts.cam && !camDevice) this.log("recorder: webcam requested but no /dev/video* found — recording without it");
    const partsDir = path.join(path.dirname(opts.file), ".parts", path.basename(opts.file).replace(/\.[^.]+$/, ""));
    fs.mkdirSync(partsDir, { recursive: true });
    this.job = { opts: Object.assign({}, opts, { mic, camDevice, micFormat: this.micFormat || "s24", drop: this.drop || caps.drop || [] }), parts: [], partsDir, seg: null, state: "starting", dropped: 0, written: 0 };
    try {
      let stageProject = "";
      if (opts.stage) {
        stageProject = await this.ensureStage(opts.baseUrl, opts.project || "");
        if (!this.stageWin) throw new Error("stage window unavailable");
        await this._waitFirstFrame();
        // once more right before the first frame is written: the frames recorded are this project's slides
        const now = await this.stageProject(0);
        if (!now || !samePath(now, opts.project)) throw new Error(`the recording stage switched to ${now || "an unknown project"} — nothing was recorded`);
        this.job.stageProject = stageProject = now;
      }
      // every capture setting this machine might need, best first; the first that starts is kept for the next takes
      const ladder = startLadder(this.job.opts.micFormat, this.job.opts.drop);
      let lastErr = null;
      for (let i = 0; i < ladder.length; i += 1) {
        const step = ladder[i];
        if (i && step.why === "option" && lastErr && !isOptionError(lastErr.message)) continue; // not an option problem
        Object.assign(this.job.opts, { micFormat: step.micFormat, drop: step.drop });
        try { await this._startSegment(); lastErr = null; break; }
        catch (e) {
          lastErr = e;
          this.log(`recorder: start failed (${step.micFormat}${step.drop.length ? ", without " + step.drop.join("/") : ""}): ${e.message}`);
          await this._dropFailedSegment();
        }
      }
      if (lastErr) throw new Error(`the recording could not start — ${lastErr.message}`);
      this.micFormat = this.job.opts.micFormat; this.drop = this.job.opts.drop; // remember for the next takes of this run
      this.job.state = "recording";
      return { ok: true, api: RECORDER_API, encoder: caps.encoder, mic: mic.description, micMatched: mic.matched, micChannel: this.job.opts.micChannel || "auto",
        audio: `FLAC ${this.job.opts.micFormat === "s16" ? 16 : 24}-bit 48 kHz mono`, cam: camDevice || "", frame: this.frameSize,
        stageProject };
    } catch (e) {
      await this._abort();
      throw e;
    }
  }

  async _startSegment() {
    const j = this.job, o = j.opts;
    const out = path.join(j.partsDir, `part-${String(j.parts.length + 1).padStart(3, "0")}.mkv`);
    const args = buildRecordArgs({
      out, encoder: this.caps.encoder, fps: FPS, mbps: o.mbps, mic: o.mic.source, micChannel: o.micChannel, micFormat: o.micFormat, drop: o.drop,
      frame: o.stage ? this.frameSize : null,
      cam: o.camDevice ? { device: o.camDevice, pos: o.camPos, size: o.camSize } : null,
    });
    this.log(`ffmpeg ${args.join(" ")}`);
    const proc = spawn(this.ffmpeg, args, { stdio: [o.stage ? "pipe" : "ignore", "ignore", "pipe"] });
    let errTail = "", started = false;
    const seg = { proc, out, pump: null, exited: null, errTail: () => errTail };
    seg.exited = new Promise((resolve) => proc.on("exit", (code, sig) => resolve({ code, sig })));
    const ready = new Promise((resolve, reject) => {
      const t = setTimeout(() => { started = true; resolve(); }, 3000);
      proc.stderr.on("data", (d) => {
        const s = String(d); errTail = (errTail + s).slice(-4000);
        if (!started && /frame=|size=|time=/.test(s)) { started = true; clearTimeout(t); resolve(); }
      });
      proc.on("error", (e) => { clearTimeout(t); reject(e); });
      seg.exited.then(({ code }) => { if (!started) { clearTimeout(t); reject(new Error(`ffmpeg exited (${code}): ${errTail.trim().split("\n").slice(-3).join(" | ")}`)); } });
    });
    if (o.stage) {
      proc.stdin.on("error", () => {});
      seg.pump = this._pump(proc);
    }
    j.seg = seg;
    j.parts.push(out);
    await ready;
  }

  /** Steady 30 fps: write the newest stage frame every 1/30 s; drop (never queue) if ffmpeg is behind. */
  _pump(proc) {
    const j = this.job;
    const frameMs = 1000 / FPS;
    let next = performance.now(), busy = false, alive = true;
    const tick = () => {
      if (!alive) return;
      const now = performance.now();
      if (this.latest && !busy && proc.stdin.writable) {
        if (this.dirty && this.latestImage) { this.latest = this.latestImage.toBitmap(); this.dirty = false; }
        const ok = proc.stdin.write(this.latest);
        j.written += 1;
        if (!ok) { busy = true; proc.stdin.once("drain", () => { busy = false; }); }
      } else if (busy) j.dropped += 1;
      next += frameMs;
      if (now - next > 500) next = now + frameMs; // fell far behind (suspend?) — resync, ffmpeg's wall clock keeps A/V aligned
      setTimeout(tick, Math.max(0, next - performance.now()));
    };
    tick();
    return { stop() { alive = false; } };
  }

  /** Forget a segment whose ffmpeg never started (its process has exited; the empty file is removed). */
  async _dropFailedSegment() {
    const j = this.job, seg = j && j.seg;
    if (!seg) return;
    j.seg = null;
    if (seg.pump) seg.pump.stop();
    try { seg.proc.kill("SIGKILL"); } catch (_) {}
    j.parts = j.parts.filter((p) => p !== seg.out);
    try { fs.rmSync(seg.out, { force: true }); } catch (_) {}
  }

  async _endSegment() {
    const seg = this.job && this.job.seg;
    if (!seg) return;
    this.job.seg = null;
    if (seg.pump) seg.pump.stop();
    try { if (seg.proc.stdin) seg.proc.stdin.end(); } catch (_) {}
    setTimeout(() => { try { seg.proc.kill("SIGINT"); } catch (_) {} }, 120);
    const killer = setTimeout(() => { try { seg.proc.kill("SIGKILL"); } catch (_) {} }, 10000);
    const r = await seg.exited;
    clearTimeout(killer);
    if (!fs.existsSync(seg.out) || fs.statSync(seg.out).size < 1024) {
      this.job.parts = this.job.parts.filter((p) => p !== seg.out);
      this.log(`segment empty (${r.code}/${r.sig}): ${seg.errTail().slice(-500)}`);
    }
  }

  async pause() {
    if (!this.job || this.job.state !== "recording") return { ok: false };
    this.job.state = "paused";
    await this._endSegment();
    if (this.stageWin && !this.stageWin.isDestroyed()) this.stageWin.webContents.stopPainting();
    this._stageAnimate(false);
    return { ok: true };
  }

  async resume() {
    if (!this.job || this.job.state !== "paused") return { ok: false };
    if (this.job.opts.stage) await this._waitFirstFrame();
    await this._startSegment();
    this.job.state = "recording";
    return { ok: true };
  }

  async stop() {
    const j = this.job;
    if (!j) return { ok: false, error: "not recording" };
    j.state = "stopping";
    // what the stage showed at the end of the take (a project switched mid-take shows up here)
    const stageProjectEnd = j.opts.stage ? await this.stageProject(0).catch(() => "") : "";
    await this._endSegment();
    if (this.stageWin && !this.stageWin.isDestroyed()) this.stageWin.webContents.stopPainting();
    this._stageAnimate(false);
    this.job = null; this.latest = null; this.latestImage = null; this.dirty = false; this.frameSize = null;
    if (!j.parts.length) return { ok: false, error: "nothing was recorded" };
    const listFile = path.join(j.partsDir, "parts.txt");
    fs.writeFileSync(listFile, concatList(j.parts));
    const tmp = path.join(path.dirname(j.opts.file), `.tmp-${path.basename(j.opts.file)}`);
    const args = buildFinalizeArgs(j.parts, listFile, tmp, !j.opts.stage && !j.opts.camDevice);
    const res = await new Promise((resolve) => execFile(this.ffmpeg, args, { timeout: 10 * 60 * 1000 }, (err, _o, se) => resolve({ err, se })));
    if (res.err) return { ok: false, error: `could not finalise the take (segments kept in ${j.partsDir}): ${String(res.se).slice(-300)}` };
    fs.renameSync(tmp, j.opts.file);
    fs.rmSync(j.partsDir, { recursive: true, force: true });
    try { fs.rmdirSync(path.dirname(j.partsDir)); } catch (_) {}
    const bytes = fs.statSync(j.opts.file).size;
    const ffprobe = /ffmpeg$/.test(this.ffmpeg) ? this.ffmpeg.replace(/ffmpeg$/, "ffprobe") : "ffprobe";
    const duration = await new Promise((resolve) => execFile(ffprobe, ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", j.opts.file], { timeout: 20000 },
      (err, out) => resolve(err ? null : Number(String(out).trim()) || null)));
    this.log(`take saved ${j.opts.file} (${bytes} bytes, frames ${j.written}, dropped ${j.dropped}, paints ${j.paints || 0})`);
    return { ok: true, file: j.opts.file, bytes, duration, frames: j.written, dropped: j.dropped, stageProject: j.stageProject || "", stageProjectEnd };
  }

  async _abort() {
    try { await this._endSegment(); } catch (_) {}
    this.job = null; this.latest = null; this.latestImage = null; this.dirty = false; this.frameSize = null;
    if (this.stageWin && !this.stageWin.isDestroyed()) this.stageWin.webContents.stopPainting();
    this._stageAnimate(false);
  }

  async shutdown() {
    if (this.job) { try { await this.stop(); } catch (_) {} }
    this.disposeStage();
  }
}

module.exports = { stageUrlFor, samePath, NativeRecorder, RECORDER_API };
