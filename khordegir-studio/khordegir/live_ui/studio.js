/* Khordegir studio (served by `khordegir live` at /studio): record the stage + your voice inside the browser.
   Main view = stage + prompter + Record / Next. Everything else lives in the menu bar and Preferences.
   Recording: getDisplayMedia(this tab, cropped to the stage) or a picked window, or voice only; mic via
   getUserMedia; optional webcam PiP; all composed on a 1920x1080 canvas → MediaRecorder (webm) → streamed in
   1-s chunks to POST /live/rec/append (fallback: browser download). Beat sidecar: every beat change on the
   recording clock (pauses removed) → POST /live/rec/stop → recordings/<take>.beats.json.
   Flags (retake from a flag): A / ⚑ Flag marks "good up to here". With flags set, Record continues from the latest
   flag (or the one you click): the stage jumps back to that beat and everything after the flag is replaced by the
   new part. Parts + flags live in recordings/<session>.session.json; Export → Finish session stitches them.
   Preferences → Recording → "Flags" turns the whole feature on/off (off = every Record is a fresh, separate take).
   Logo watermark (Preferences → Logo, Export menu): bottom-right, adjustable opacity/size/margin, burned in only by
   Export → Finish … → MP4 (khordegir finish --logo …); the stage shows a live preview of it, hidden while recording.
   Sound (podcast): raw mic (no browser AGC / echo cancel / noise suppression), Mic channel Left/Right for a stereo
   interface, peak + RMS meter with the -12…-6 dBFS target band and clip hold, warnings for clipping / silence / a level
   that stays too low, optional headphone monitoring, Record → Sound check (room tone + advice, khordegir/soundcheck.py),
   Export → Podcast-ready setup (one click).
   Podcast voice (Preferences → Voice, Export menu): smart AI + DSP voice enhancement (khordegir enhance-voice /
   finish --voice): on/off for Finish, preset, every stage (Auto or manual: noise, AI mix, echo, high-pass, warmth, presence,
   air, de-esser, compression, breaths), target loudness + true peak, "Reset to best"; Enhance voice of a take and a
   15-second before/after preview with players + spectrograms.
   Background music (Preferences → Music, Record + Export menus): pick a track or a playlist before recording (bundled CC BY
   library + your own files in <project>/music/), preview it, set level / ducking / fades; Finish → MP4 lays it under the
   voice (khordegir finish --music …), or add it to any take afterwards (khordegir music <video>). */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const DEFAULTS = {
    fs: 52, mirror: false, nextLine: true, thumb: false, layout: "side", split: 38,
    font: "Inter, 'Segoe UI', Arial, sans-serif", lh: 1.32, fg: "#f4f1ea", bg: "#0b0b0d", acc: "#ffcc4d",
    keys: { next: "", prev: "", blank: "", record: "r, R", pause: "k, K, Pause", flag: "a, A", flagPrev: "[", flagNext: "]", retake: "x, X", timeline: "t, T" },
    source: "tab", mic: "", micChannel: "auto", monitor: false, clean: false, cam: false, camDev: "", camPos: "br", camSize: 22,
    countdown: 3, mbps: 0, prefix: "take", folder: "", sfx: false, flags: true,
    keepLive: true, autoFlag: false, retakeCountdown: 2, preroll: 0, levelWarn: true,
    quality: "1080p30", encoder: "auto", direct: true, perfWarn: true, perfV: 1, labels: false,
    logo: true, logoFile: "", logoOpacity: 0.35, logoSize: 12, logoMargin: 2.5,
    voice: false, voicePreset: "podcast", voiceStrength: "auto", voiceLufs: -16,
    voiceTruePeak: -1, voiceDenoise: "auto", voiceAiMix: "auto", voiceDereverb: "auto", voiceHighpass: "auto", voiceWarmth: 0, voicePresence: 0,
    voiceAir: 0, voiceDeess: "auto", voiceCompress: "auto", voiceBreath: "auto", voicePlosive: "auto", voiceHum: "auto", voiceRepair: "auto", voiceLevel: "auto", voiceTube: "auto",
    music: false, musicTracks: "dark-secret", musicLevel: -14, musicDuck: 9, musicFadeIn: 1.5, musicFadeOut: 4,
  };
  const LS = "khordegir_studio_prefs";
  let prefs = load();
  let beats = [], meta = {}, state = null, live = null, skew = 0, startedAt = Date.now() / 1000;
  window.studio = { ready: false, beat: 0, rec: null, prefs: () => prefs, lastTake: null, errors: [], session: null };
  // Desktop app (desktop/ — Electron): the stage is recorded by a native NVENC recorder instead of the share picker +
  // canvas + MediaRecorder. Same takes, same beat sidecar, same flags; only the capture path changes.
  const desk = window.khordegirDesktop || null;
  let deskCaps = null;
  const nativeRec = () => !!(desk && deskCaps && deskCaps.ok) && prefs.source !== "window";

  function load() {
    let p = {};
    try { p = JSON.parse(localStorage.getItem(LS) || "{}") || {}; } catch (_) { p = {}; }
    if (!p.perfV && p.mbps === 12) p.mbps = 0; // the old fixed 12 Mbps default → Auto (sized to the quality)
    return Object.assign({}, DEFAULTS, p, { keys: Object.assign({}, DEFAULTS.keys, p.keys || {}), perfV: 1 });
  }
  function save(sync = true) {
    try { localStorage.setItem(LS, JSON.stringify(prefs)); } catch (_) {}
    if (sync) fetch("/live/prefs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(prefs) }).catch(() => {});
    applyPrefs();
  }
  const keyList = (s) => String(s || "").split(",").map((k) => (k.trim() === "Space" || k === " " ? " " : k.trim())).filter((k, i, a) => k || (a.length === 1 && false));
  const keyIs = (ev, name) => keyList(prefs.keys[name]).includes(ev.key);

  function applyPrefs() {
    const r = document.documentElement.style;
    r.setProperty("--fs", prefs.fs + "px"); r.setProperty("--lh", prefs.lh); r.setProperty("--font", prefs.font);
    r.setProperty("--fg", prefs.fg); r.setProperty("--bg", prefs.bg); r.setProperty("--acc", prefs.acc); r.setProperty("--split", prefs.split + "%");
    document.body.classList.toggle("mirror", !!prefs.mirror);
    document.body.classList.toggle("no-nextline", !prefs.nextLine);
    ["side", "stack", "stage", "prompter"].forEach((l) => document.body.classList.toggle("layout-" + l, prefs.layout === l));
    $("nextThumb").hidden = !prefs.thumb;
    if (prefs.thumb && !$("thNext").src) $("thNext").src = "/stage?thumb=1&offset=1";
    document.body.classList.toggle("no-flags", !prefs.flags); $("mFlags").checked = !!prefs.flags;
    if (typeof renderFlags === "function" && window.studio.ready) renderFlags();
    $("mLogo").checked = !!prefs.logo; $("mVoice").checked = !!prefs.voice; $("mMusic").checked = !!prefs.music; $("mMonitor").checked = !!prefs.monitor;
    $("mMirror").checked = !!prefs.mirror; $("mThumb").checked = !!prefs.thumb; $("mNextLine").checked = !!prefs.nextLine; $("mWebcam").checked = !!prefs.cam;
    document.querySelectorAll('input[name=mlayout]').forEach((i) => { i.checked = i.value === prefs.layout; });
    document.querySelectorAll('input[name=msrc]').forEach((i) => { i.checked = i.value === prefs.source; });
    const custom = {};
    ["next", "prev", "blank"].forEach((a) => { const l = keyList(prefs.keys[a]); if (l.length) custom[a] = l; });
    if (window.KhordegirLive && KhordegirLive.setBindings) KhordegirLive.setBindings(Object.keys(custom).length ? custom : null);
    const sf = $("stageFrame");
    const want = "/stage?studio=1" + (prefs.sfx ? "" : "&mute=1") + (prefs.labels ? "&labels=1" : "");
    $("mLabels").checked = !!prefs.labels;
    if (sf.getAttribute("src") !== want) sf.setAttribute("src", want);
    requestAnimationFrame(fit);
  }

  // ---------------------------------------------------------------- stage fit
  function fit() {
    const area = $("stageArea"), box = $("stageBox");
    if (!area.clientWidth) return;
    const s = Math.min(area.clientWidth / 1920, area.clientHeight / 1080);
    box.style.width = Math.floor(1920 * s) + "px"; box.style.height = Math.floor(1080 * s) + "px";
    $("stageFrame").style.transform = `scale(${s})`;
    const cam = $("camPreview"), w = Math.round(1920 * s * prefs.camSize / 100), m = Math.round(24 * s);
    Object.assign(cam.style, { width: w + "px", height: Math.round(w * 9 / 16) + "px", left: "", right: "", top: "", bottom: "" });
    const bx = box.offsetLeft, by = box.offsetTop, bw = box.offsetWidth, bh = box.offsetHeight;
    cam.style.left = (prefs.camPos.includes("r") ? bx + bw - w - m : bx + m) + "px";
    cam.style.top = (prefs.camPos.includes("b") ? by + bh - Math.round(w * 9 / 16) - m : by + m) + "px";
    placeLogo();
  }
  window.addEventListener("resize", fit);

  // ---------------------------------------------------------------- logo watermark preview (what Finish → MP4 burns in)
  let logoDraft = null; // unsaved values while Preferences → Logo is open, so the sliders preview live
  const logoSrc = (file, bust) => "/live/logo" + (file ? "?file=" + encodeURIComponent(file) : "") + (bust ? (file ? "&" : "?") + "v=" + bust : "");
  function placeLogo() {
    const L = logoDraft || prefs, img = $("logoPreview"), box = $("stageBox");
    const want = logoSrc(L.logoFile, L.logoBust);
    if (img.getAttribute("src") !== want) { img.setAttribute("src", want); img.onload = placeLogo; }
    img.hidden = !L.logo || !box.offsetWidth;
    if (img.hidden) return;
    const bw = box.offsetWidth, bh = box.offsetHeight, w = Math.round(bw * L.logoSize / 100), m = Math.round(bw * L.logoMargin / 100);
    const h = img.naturalWidth ? Math.round(w * img.naturalHeight / img.naturalWidth) : w;
    Object.assign(img.style, { width: w + "px", left: (box.offsetLeft + bw - w - m) + "px", top: (box.offsetTop + bh - h - m) + "px", opacity: String(L.logoOpacity) });
  }

  // ---------------------------------------------------------------- prompter
  const esc = (t) => String(t).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const fmtSay = (t) => esc(t || "(no narration — visual beat)").replace(/\(pause\)/gi, '<span class="pause">⏸ pause</span>');
  const firstLine = (t) => { const m = String(t || "").match(/^.*?[.!?](\s|$)/); return (m ? m[0] : String(t || "")).replace(/\(pause\)/gi, "").trim(); };
  let lastCue = null;
  function render(s) {
    const prevBeat = state ? state.beat : null, prevBlank = state ? state.blank : null;
    const cue = s.cue || { n: 0, kind: "" };
    const fireCue = lastCue !== null && cue.n !== lastCue ? cue.kind : ""; lastCue = cue.n;
    state = s; startedAt = s.startedAt; skew = s.now ? Date.now() / 1000 - s.now : skew;
    const b = beats[s.beat - 1]; if (!b) return;
    const nb = beats[s.beat];
    $("beatNo").textContent = `${s.beat} / ${s.total}`;
    $("chapter").textContent = [b.chapter, b.note ? `📝 ${b.note}` : ""].filter(Boolean).join("  ·  "); // note = writer-only, never on video
    $("now").innerHTML = fmtSay(b.say);
    $("next").textContent = nb ? firstLine(nb.say) || "(visual beat)" : "— end —";
    document.body.classList.toggle("is-blank", !!s.blank);
    $("read").scrollTop = 0;
    window.studio.beat = s.beat;
    document.title = `studio ${s.beat}/${s.total} · ${meta.title || ""}`;
    if (rec && (s.beat !== prevBeat || !!s.blank !== !!prevBlank)) rec.mark(s);
    // Preferences → "Flag every beat": each step forward marks everything before it as good
    if (rec && rec.seg != null && prefs.flags && prefs.autoFlag && prevBeat != null && s.beat > prevBeat && rec.mr.state !== "inactive") {
      if (makeFlag(rec.seg, +rec.clock().toFixed(3), s.beat, !!s.blank, "auto").isNew) saveSession();
    }
    if (fireCue === "flag") addFlag(); else if (fireCue === "retake") retakeBeat(); // from the phone prompter / another window
    markBeatList();
  }
  setInterval(() => {
    const t = Math.max(0, Math.floor(Date.now() / 1000 - skew - startedAt));
    $("timer").textContent = mmss(t);
    if (rec) { $("recTime").textContent = mmss(Math.floor(rec.clock())); }
  }, 250);
  const mmss = (t) => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`;

  // ---------------------------------------------------------------- mic meter
  // Peak + RMS, -48…0 dBFS. Podcast target: the loudest words peak in the green band (-12…-6 dBFS) — room for a laugh,
  // far above the noise. The analyser window (4096 samples ≥ 85 ms at 48 kHz) is longer than the 50 ms poll, so no
  // sample — and no clip — falls between two reads. Peak bar falls back at 24 dB/s, a tick holds the peak for 1.5 s
  // (red for 2 s after a clip).
  const METER_FLOOR = -48;
  const meterPos = (db) => Math.max(0, Math.min(100, (db - METER_FLOOR) / -METER_FLOOR * 100));
  let meterCtx = null, meterSrc = null, meterRaf = 0, testStream = null, meterStream = null;
  const meter = { peakDb: -120, holdDb: -120, holdAt: 0, clipAt: 0, last: 0, maxDb: -120, clips: 0 };
  window.studio.meter = meter;
  function meterOn(stream) {
    meterOff();
    if (!stream || !stream.getAudioTracks().length) return;
    // "playback" latency: the meter needs no low-latency audio thread, and a relaxed one leaves the CPU to the recorder
    try { meterCtx = meterCtx || new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "playback" }); }
    catch (_) { meterCtx = meterCtx || new (window.AudioContext || window.webkitAudioContext)(); }
    if (meterCtx.state === "suspended") meterCtx.resume().catch(() => {});
    meterSrc = meterCtx.createMediaStreamSource(stream); meterStream = stream;
    const an = meterCtx.createAnalyser(); an.fftSize = meterCtx.sampleRate > 50000 ? 8192 : 4096; meterSrc.connect(an);
    const buf = new Float32Array(an.fftSize), fill = $("meterFill"), rmsBar = $("meterRms"), hold = $("meterHold"), box = $("meter");
    let lastW = "", lastR = "", lastTitleAt = 0;
    Object.assign(meter, { peakDb: -120, holdDb: -120, holdAt: 0, last: performance.now() });
    const tick = () => {
      if (document.hidden) return;
      an.getFloatTimeDomainData(buf); // one read gives both the level and the peak
      let sum = 0, peak = 0;
      for (let i = 0; i < buf.length; i += 1) { const v = buf[i]; sum += v * v; const a = v < 0 ? -v : v; if (a > peak) peak = a; }
      const db = 20 * Math.log10(Math.sqrt(sum / buf.length) + 1e-6), pdb = 20 * Math.log10(peak + 1e-6);
      const now = performance.now(), dt = Math.min(0.5, (now - meter.last) / 1000); meter.last = now;
      meter.peakDb = Math.max(pdb, meter.peakDb - 24 * dt);
      if (pdb >= meter.holdDb || now - meter.holdAt > 1500) { meter.holdDb = pdb; meter.holdAt = now; }
      if (peak >= 0.985) { meter.clipAt = now; meter.clips += 1; }
      meter.maxDb = Math.max(meter.maxDb, pdb);
      const w = meterPos(meter.peakDb).toFixed(0) + "%", r = meterPos(db).toFixed(0) + "%";
      if (w !== lastW) { fill.style.width = w; lastW = w; }
      if (r !== lastR) { rmsBar.style.width = r; lastR = r; }
      const clipped = now - meter.clipAt < 2000;
      hold.style.left = `calc(${meterPos(meter.holdDb).toFixed(1)}% - 2px)`;
      hold.classList.toggle("on", meter.holdDb > METER_FLOOR); hold.classList.toggle("clip", clipped);
      box.classList.toggle("clip", clipped);
      if (now - lastTitleAt > 500) {
        box.title = `microphone: peak ${pdb.toFixed(0)} dBFS · level ${db.toFixed(0)} dBFS${clipped ? " · CLIPPED" : ""} — aim for peaks in the green band (-12 to -6 dBFS)`;
        lastTitleAt = now;
      }
      levelWatch(peak, db, pdb);
    };
    meterRaf = setInterval(tick, 50); // 20 Hz is smooth for a meter and a fraction of the work of every frame
    tick();
    if (prefs.monitor) monitorOn(stream);
  }
  // Preferences → "Warn about clipping / silence / a level that stays too low" while recording
  let clipMsgAt = 0, silentSince = 0, silenceWarned = false, lowMsgAt = 0;
  const lowWin = { start: 0, active: 0, max: -120 };
  function levelWatch(peak, db, pdb) {
    if (!rec || rec.mr.state !== "recording") { silentSince = 0; lowWin.start = 0; return; }
    const now = performance.now();
    if (rec.level) { rec.level.maxPeak = Math.max(rec.level.maxPeak, pdb); if (peak >= 0.985) rec.level.clips += 1; }
    if (!prefs.levelWarn) return;
    if (peak >= 0.985 && now - clipMsgAt > 5000) { clipMsgAt = now; setStatus("⚠ Microphone is clipping — lower the input gain (or move the mic a little further away) until your loudest words peak around -6 dBFS", "warn"); }
    if (db < -55) {
      if (!silentSince) silentSince = now;
      else if (!silenceWarned && now - silentSince > 8000) { silenceWarned = true; setStatus("⚠ No sound from the microphone for 8 s — muted, or the wrong device?", "warn"); }
    } else { silentSince = 0; silenceWarned = false; }
    // too quiet for a while: over 15 s with ≥ 3 s of voice, the loudest word stayed under -24 dBFS
    if (!lowWin.start) Object.assign(lowWin, { start: now, active: 0, max: -120 });
    if (db > -50) { lowWin.active += 0.05; lowWin.max = Math.max(lowWin.max, pdb); }
    if (now - lowWin.start > 15000) {
      if (lowWin.active >= 3 && lowWin.max < -24 && now - lowMsgAt > 30000) {
        lowMsgAt = now;
        setStatus(`⚠ Your voice is quiet (peaks ≈ ${Math.round(lowWin.max)} dBFS) — raise the mic gain, or move the lav closer (about one hand below the chin). Target: peaks -12 to -6 dBFS`, "warn");
      }
      lowWin.start = 0;
    }
  }
  function meterOff() {
    clearInterval(meterRaf); if (meterSrc) try { meterSrc.disconnect(); } catch (_) {} meterSrc = null; meterStream = null;
    $("meterFill").style.width = "0"; $("meterRms").style.width = "0"; $("meterHold").classList.remove("on", "clip"); $("meter").classList.remove("clip");
    monitorOff();
  }
  // ---------------------------------------------------------------- headphone monitoring (optional, off by default)
  // The mic straight to the output on a low-latency audio context. Browsers add their input + output buffers, typically
  // 20-60 ms (shown when it starts): fine for checking the sound, distracting to talk over for some people — a receiver
  // with a headphone jack monitors with zero delay. Never through speakers: the mic would pick them up.
  let monCtx = null, monSrc = null;
  function monitorOn(stream) {
    monitorOff();
    if (!stream || !stream.getAudioTracks().length) return;
    try {
      monCtx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" });
      monSrc = monCtx.createMediaStreamSource(stream);
      monSrc.connect(monCtx.destination);
      if (monCtx.state === "suspended") monCtx.resume().catch(() => {});
      const ms = Math.round(((monCtx.baseLatency || 0) + (monCtx.outputLatency || 0)) * 1000);
      window.studio.monitorLatencyMs = ms;
      setStatus(`🎧 Headphone monitoring on${ms ? ` (~${ms} ms output delay + the mic's input buffer)` : ""} — headphones only, speakers would feed back into the mic`);
    } catch (e) { monitorOff(); setStatus("Headphone monitoring is not available here: " + e.message, true); }
  }
  function monitorOff() {
    if (monSrc) try { monSrc.disconnect(); } catch (_) {}
    if (monCtx) monCtx.close().catch(() => {});
    monSrc = null; monCtx = null;
  }
  // ---------------------------------------------------------------- microphone
  // Raw voice: no browser echo cancel / noise suppression / auto-gain unless Preferences says so (Podcast voice cleans
  // far better from the untouched signal), mono, the mic's native sample rate (forcing 48 kHz on a 44.1 kHz mic adds a
  // resampler, a common source of clicks). Mic channel Left/Right: a stereo interface with the mic on one input is read
  // on that side only — no -6 dB downmix and no hiss from the empty input.
  function micConstraints(channels) {
    const c = !!prefs.clean;
    return { deviceId: prefs.mic ? { exact: prefs.mic } : undefined, echoCancellation: c, noiseSuppression: c, autoGainControl: c,
      channelCount: { ideal: channels } };
  }
  async function micStream() {
    const side = prefs.micChannel === "left" ? 0 : prefs.micChannel === "right" ? 1 : -1;
    const raw = await navigator.mediaDevices.getUserMedia({ audio: micConstraints(side >= 0 ? 2 : 1) });
    const at = raw.getAudioTracks()[0];
    raw.micLabel = at ? at.label : "";
    if (side < 0 || !at || (at.getSettings().channelCount || 1) < 2) return raw; // mono device: nothing to pick
    return pickChannel(raw, side);
  }
  function pickChannel(raw, side) {
    const at = raw.getAudioTracks()[0], st = at.getSettings();
    const ctx = new (window.AudioContext || window.webkitAudioContext)(Object.assign({ latencyHint: "interactive" }, st.sampleRate ? { sampleRate: st.sampleRate } : {}));
    const src = ctx.createMediaStreamSource(raw), split = ctx.createChannelSplitter(2);
    const dst = ctx.createMediaStreamDestination(); dst.channelCount = 1; dst.channelCountMode = "explicit";
    src.connect(split); split.connect(dst, side);
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    const out = new MediaStream(dst.stream.getAudioTracks()), ot = out.getAudioTracks()[0], stop0 = ot.stop.bind(ot);
    ot.stop = () => { stop0(); raw.getTracks().forEach((t) => t.stop()); ctx.close().catch(() => {}); };
    at.addEventListener("ended", () => ot.stop()); // unplugged: the picked track ends too (devices are re-acquired)
    out.micLabel = at.label; out.micChannel = side ? "right" : "left";
    return out;
  }
  const micLabelOf = (st) => (st && (st.micLabel || (st.getAudioTracks()[0] || {}).label)) || "";
  async function testMic() {
    try {
      window.studio.phase = "devices-ok";
    if (testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; meterOff(); setStatus("Mic test off"); return; }
      testStream = await micStream(); meterOn(testStream);
      setStatus("Mic test on — talk as you will in the podcast: your loudest words should reach the green band (-12 to -6 dBFS) and never the red. Record → Test microphone again to stop.");
      fillDevices();
    } catch (e) { setStatus("Microphone: " + e.message, true); }
  }


  // ---------------------------------------------------------------- sound check (Record → Sound check…)
  // 5 s of silence (room tone) + 10 s of normal speech, captured raw as PCM (the same mic settings as a take, both
  // channels of a stereo input so a one-sided mic shows), analysed by the server (khordegir/soundcheck.py): noise floor,
  // peak / headroom, clipping, hum, room echo, loudness → plain advice. The silence is saved as the room tone, the
  // noise profile Podcast voice's denoiser uses when no AI is installed; takes recorded after it name it in their sidecar.
  let lastRoomTone = "", scBusy = false;
  const SC = { silence: 5, speech: 10 };
  function openSoundCheck() {
    if (rec || window.studio.countingDown) { setStatus("Stop the recording first", true); return; }
    $("scPhase").textContent = "Ready"; $("scClock").textContent = ""; $("scProgress").style.width = "0"; $("scProgress").classList.remove("speech");
    if (!scBusy) $("scResult").innerHTML = "";
    $("dlgSound").showModal();
  }
  function wavFloat(chs, rate) { // 32-bit float WAV, interleaved
    const n = chs[0].length, nc = chs.length, b = new ArrayBuffer(44 + n * nc * 4), v = new DataView(b);
    const str = (o, t) => { for (let i = 0; i < t.length; i += 1) v.setUint8(o + i, t.charCodeAt(i)); };
    str(0, "RIFF"); v.setUint32(4, 36 + n * nc * 4, true); str(8, "WAVE"); str(12, "fmt "); v.setUint32(16, 16, true);
    v.setUint16(20, 3, true); v.setUint16(22, nc, true); v.setUint32(24, rate, true); v.setUint32(28, rate * nc * 4, true);
    v.setUint16(32, nc * 4, true); v.setUint16(34, 32, true); str(36, "data"); v.setUint32(40, n * nc * 4, true);
    let o = 44;
    for (let i = 0; i < n; i += 1) for (let c = 0; c < nc; c += 1) { v.setFloat32(o, chs[c][i], true); o += 4; }
    return new Blob([b], { type: "audio/wav" });
  }
  async function runSoundCheck() {
    if (scBusy) return;
    if (rec || window.studio.countingDown) { setStatus("Stop the recording first", true); return; }
    const T = Object.assign({}, SC, window.studio.scTiming || {}), total = T.silence + T.speech;
    scBusy = true; $("scStart").disabled = true; $("scResult").innerHTML = "";
    if (testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; }
    let stream = null, ctx = null, proc = null;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: micConstraints(2) });
      const at = stream.getAudioTracks()[0], st = at.getSettings();
      meterOn(stream);
      ctx = new (window.AudioContext || window.webkitAudioContext)(st.sampleRate ? { sampleRate: st.sampleRate } : {});
      if (ctx.state === "suspended") await ctx.resume().catch(() => {});
      const nc = Math.min(2, st.channelCount || 1), rate = ctx.sampleRate, want = Math.round(total * rate);
      const src = ctx.createMediaStreamSource(stream);
      proc = ctx.createScriptProcessor(4096, nc, 1);
      const parts = Array.from({ length: nc }, () => []);
      let got = 0;
      const done = new Promise((resolve) => {
        proc.onaudioprocess = (ev) => {
          if (got >= want) return;
          for (let c = 0; c < nc; c += 1) parts[c].push(new Float32Array(ev.inputBuffer.getChannelData(c)));
          got += ev.inputBuffer.length;
          const t = got / rate, speech = t >= T.silence;
          $("scPhase").textContent = speech ? "Now talk normally — as loud as you will in the podcast" : "Stay silent — recording the room tone";
          $("scClock").textContent = speech ? `${Math.max(0, Math.ceil(total - t))} s` : `${Math.max(0, Math.ceil(T.silence - t))} s`;
          $("scProgress").style.width = Math.min(100, (t / total) * 100).toFixed(1) + "%"; $("scProgress").classList.toggle("speech", speech);
          if (got >= want) resolve();
        };
      });
      src.connect(proc); proc.connect(ctx.destination); // a processor only runs while connected; it outputs silence
      await done;
      const chs = parts.map((list) => { const out = new Float32Array(want); let o = 0; for (const a of list) { out.set(a.subarray(0, Math.min(a.length, want - o)), o); o += a.length; if (o >= want) break; } return out; });
      $("scPhase").textContent = "Analysing…"; $("scClock").textContent = "";
      const r = await fetch(`/live/soundcheck?silence=${T.silence}&channel=${encodeURIComponent(prefs.micChannel || "auto")}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: wavFloat(chs, rate) });
      const rep = await r.json();
      if (!rep.ok) throw new Error(rep.error || "analysis failed");
      if (rep.room_tone_name) lastRoomTone = rep.room_tone_name;
      window.studio.soundCheck = rep;
      showSoundCheck(rep);
      setStatus("Sound check: " + rep.verdict, rep.status === "ok" ? false : "warn");
    } catch (e) {
      $("scPhase").textContent = "Sound check failed";
      $("scResult").innerHTML = `<p class="sc-verdict bad">${esc(e.message)}</p>`;
      setStatus("Sound check: " + e.message, true);
    } finally {
      if (proc) try { proc.disconnect(); } catch (_) {}
      if (ctx) ctx.close().catch(() => {});
      if (stream) stream.getTracks().forEach((t) => t.stop());
      if (!rec) meterOff();
      scBusy = false; $("scStart").disabled = false; $("scStart").textContent = "Run it again";
    }
  }
  function showSoundCheck(rep) {
    const icon = { ok: "✓", warn: "!", bad: "✗" };
    $("scPhase").textContent = "Done";
    const side = rep.one_side && (rep.channel || "auto") !== rep.one_side ? rep.one_side : "";
    $("scResult").innerHTML = `<p class="sc-verdict ${rep.status}">${esc(rep.verdict)}</p><ul class="sc-checks">` +
      rep.checks.map((c) => `<li data-check="${esc(c.id)}" class="s-${c.status}"><span class="i-${c.status}">${icon[c.status]}</span><b>${esc(c.label)}</b><span>${esc(c.advice)} <span class="v">${esc(c.value)}</span></span></li>`).join("") + "</ul>" +
      `<p class="hint">Peak ${rep.peak} dBFS (headroom ${rep.headroom} dB) · noise floor ${rep.noise_floor} dBFS · SNR ${rep.snr} dB${rep.rt60 ? ` · RT60 ≈ ${rep.rt60} s` : ""}${rep.lufs != null && rep.lufs > -70 ? ` · ${rep.lufs} LUFS` : ""}` +
      `${rep.room_tone_name ? ` · room tone saved (<code>${esc(rep.room_tone_name)}</code>) — Podcast voice uses it as the noise profile` : ""}</p>` +
      (side ? `<p><button type="button" class="btn" id="scUseSide">Use the ${side} channel</button></p>` : "");
    const b = $("scUseSide");
    if (b) b.onclick = () => { prefs.micChannel = side; save(); releaseDevices(true); b.disabled = true; b.textContent = `Mic channel: ${side} ✓ — run the check again`; setStatus(`Mic channel set to ${side}`); };
  }
  $("scStart").onclick = runSoundCheck;
  $("scPodcast").onclick = () => podcastReady();
  $("pSoundCheck").onclick = () => { $("dlgPrefs").close(); openSoundCheck(); };

  // ---------------------------------------------------------------- Podcast-ready setup (one click)
  // Everything recommended for a podcast at once — and nothing the user did not ask for: Podcast voice on Finish
  // (Podcast preset, every stage Auto, -16 LUFS, true peak -1 dBTP), raw mic (no browser processing), level warnings
  // on, and if background music is on, its ducking on (≥ 6 dB). Music itself stays as it is (on/off, track, level).
  function podcastSettings(p) {
    const o = Object.assign({}, voiceBest(), { voice: true, clean: false, levelWarn: true });
    if (p.music && !(p.musicDuck >= 6)) o.musicDuck = DEFAULTS.musicDuck;
    return o;
  }
  function podcastReady() {
    const o = podcastSettings(prefs), changed = Object.keys(o).filter((k) => JSON.stringify(prefs[k]) !== JSON.stringify(o[k]));
    Object.assign(prefs, o); save();
    setStatus(changed.length ? "Podcast-ready: Podcast voice on (Auto, -16 LUFS, -1 dBTP), raw mic, level warnings on" + (o.musicDuck ? ", music ducking on" : "") + " — Export → Finish now gives a podcast-ready MP4"
      : "Already podcast-ready: Podcast voice on (Auto, -16 LUFS, -1 dBTP), raw mic, level warnings on");
    return changed;
  }
  window.studio.podcastSettings = podcastSettings;
  // ---------------------------------------------------------------- recorder
  let rec = null;
  // ---------------------------------------------------------------- performance: quality, encoder, health
  const QUALITY = { "1080p30": [1920, 1080, 30], "720p30": [1280, 720, 30], "1080p24": [1920, 1080, 24], "720p24": [1280, 720, 24], "1080p60": [1920, 1080, 60], "720p60": [1280, 720, 60] };
  const quality = () => QUALITY[prefs.quality] || QUALITY["1080p30"];
  const autoMbps = (w, h, fps) => Math.max(2, Math.round(8 * (w * h * fps) / (1920 * 1080 * 30) * 10) / 10); // 8 Mbps at 1080p30
  const videoMbps = () => { const [w, h, f] = quality(); return prefs.mbps > 0 ? prefs.mbps : autoMbps(w, h, f); };
  // cheapest first when there is no hardware encoder: H.264 (OpenH264) and VP8 are far lighter than VP9 in software
  const ENCODERS = {
    h264: { label: "H.264 (MP4)", mimes: ["video/mp4;codecs=avc1.640028,mp4a.40.2", "video/mp4;codecs=avc1,mp4a.40.2", "video/mp4"], probe: 'video/mp4;codecs="avc1.640028"' },
    h264webm: { label: "H.264 (WebM)", mimes: ["video/webm;codecs=h264,opus", "video/webm;codecs=avc1,opus"], probe: 'video/mp4;codecs="avc1.640028"' },
    vp8: { label: "VP8", mimes: ["video/webm;codecs=vp8,opus"], probe: 'video/webm;codecs="vp8"' },
    vp9: { label: "VP9", mimes: ["video/webm;codecs=vp9,opus"], probe: 'video/webm;codecs="vp09.00.40.08"' },
  };
  const encCache = {};
  async function chooseEncoder(hasVideo) {
    if (!hasVideo) return { mime: pickMime(false), label: "audio", hw: null };
    const [w, h, fps] = quality(), key = [prefs.encoder, w, h, fps].join("|");
    if (encCache[key]) return encCache[key];
    const supported = (e) => e.mimes.find((m) => window.MediaRecorder && MediaRecorder.isTypeSupported(m));
    const order = prefs.encoder !== "auto" && ENCODERS[prefs.encoder] ? [prefs.encoder] : ["h264", "h264webm", "vp8", "vp9"];
    const found = [];
    for (const id of order) {
      const e = ENCODERS[id], mime = supported(e);
      if (!mime) continue;
      let info = null;
      try {
        if (navigator.mediaCapabilities && navigator.mediaCapabilities.encodingInfo)
          info = await navigator.mediaCapabilities.encodingInfo({ type: "record", video: { contentType: e.probe, width: w, height: h, bitrate: videoMbps() * 1e6, framerate: fps } });
      } catch (_) { info = null; }
      found.push({ id, mime, label: e.label, hw: info ? !!info.powerEfficient : null, smooth: info ? !!info.smooth : null });
    }
    const pick = found.find((f) => f.hw) || found.find((f) => f.smooth) || found[0] || { id: "", mime: pickMime(true), label: "browser default", hw: null };
    encCache[key] = pick;
    return pick;
  }
  async function checkComputer() {
    const out = [], [w, h, fps] = quality();
    for (const id of Object.keys(ENCODERS)) {
      const e = ENCODERS[id], mime = e.mimes.find((m) => window.MediaRecorder && MediaRecorder.isTypeSupported(m));
      if (!mime) { out.push(`${e.label}: not available`); continue; }
      let info = null;
      try { info = await navigator.mediaCapabilities.encodingInfo({ type: "record", video: { contentType: e.probe, width: w, height: h, bitrate: videoMbps() * 1e6, framerate: fps } }); } catch (_) {}
      out.push(`${e.label}: ${info ? (info.powerEfficient ? "hardware ✓" : "software") + (info.smooth ? ", smooth" : ", may stutter") : "available"}`);
    }
    Object.keys(encCache).forEach((k) => delete encCache[k]);
    const pick = await chooseEncoder(true);
    const cores = navigator.hardwareConcurrency || "?", mem = navigator.deviceMemory ? `${navigator.deviceMemory} GB+` : "?";
    let gl = "unknown";
    try {
      const c = document.createElement("canvas").getContext("webgl", { powerPreference: "high-performance" });
      const dbg = c && c.getExtension("WEBGL_debug_renderer_info");
      gl = (dbg ? c.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : c && c.getParameter(c.RENDERER)) || "unknown";
    } catch (_) {}
    let sys = null;
    try { sys = await (await fetch("/live/system")).json(); } catch (_) {}
    let gpuLine = `Drawing on: ${gl}`;
    if (sys) {
      gpuLine += ` · NVIDIA: ${sys.nvidia || "none found"} · power: ${sys.power} · Finish/export encodes with ${sys.encoder === "h264_nvenc" ? "NVENC (NVIDIA)" : "the CPU (x264)"}`;
      if (sys.nvidia && !/nvidia|geforce|rtx|quadro/i.test(gl)) gpuLine += `\n⚠ The studio is drawing on the integrated GPU, not your ${sys.nvidia} — start it with "khordegir studio <project>" (or "khordegir live <project> --open") to use the NVIDIA card`;
    }
    const tip = pick.hw ? "" : (h > 720 || fps > 30 ? " — no hardware encoder at this quality: 720p 30 will run much lighter." : " — software encoding: keep the webcam off for the lightest recording.");
    return `${prefs.quality.replace("p", "p ")} fps · ${videoMbps()} Mbps · ${cores} CPU threads · memory ${mem}\n${gpuLine}\n${out.join(" · ")}\nWill use: ${pick.label}${pick.hw ? " (hardware)" : pick.hw === false ? " (software)" : ""}${tip}`;
  }
  window.studio.checkComputer = checkComputer;
  // live health check while recording: dropped video frames, lost audio, a blocked page
  function healthWatch(stream) {
    // stream is null for the desktop app's native recorder (it captures outside the page): only page stalls are watched
    const at = stream ? stream.getAudioTracks()[0] : null, vt = stream ? stream.getVideoTracks()[0] : null;
    const h = { videoFrames: 0, videoDropped: 0, audioLostMs: 0, stalls: 0, worstStallMs: 0 };
    const snap = () => {
      const a = at && at.stats, v = vt && vt.stats;
      return { a: a ? { tot: a.totalFramesDuration || 0, del: a.deliveredFramesDuration || 0 } : null,
               v: v ? { tot: v.totalFrames || 0, del: v.deliveredFrames || 0, dis: v.discardedFrames || 0 } : null };
    };
    let base = snap(), last = performance.now(), warnedAt = 0;
    const lag = setInterval(() => { // event-loop stall: the page could not run for a while
      const now = performance.now(), d = now - last - 250; last = now;
      if (d > 120) { h.stalls += 1; h.worstStallMs = Math.max(h.worstStallMs, Math.round(d)); }
    }, 250);
    const check = setInterval(() => {
      if (!rec || rec.mr.state !== "recording") { base = snap(); return; }
      const cur = snap();
      let dropFrac = 0, lostMs = 0;
      if (cur.v && base.v) {
        const tot = cur.v.tot - base.v.tot, bad = (cur.v.tot - cur.v.del) - (base.v.tot - base.v.del) + (cur.v.dis - base.v.dis);
        h.videoFrames += Math.max(0, tot); h.videoDropped += Math.max(0, bad); dropFrac = tot > 0 ? bad / tot : 0;
      }
      if (cur.a && base.a) { lostMs = Math.max(0, ((cur.a.tot - cur.a.del) - (base.a.tot - base.a.del)) * 1000); h.audioLostMs += lostMs; }
      base = cur;
      const now = performance.now();
      if (prefs.perfWarn && now - warnedAt > 12000 && (dropFrac > 0.08 || lostMs > 40)) {
        warnedAt = now;
        const what = lostMs > 40 ? `audio dropped ${Math.round(lostMs)} ms` : `${Math.round(dropFrac * 100)}% of video frames dropped`;
        setStatus(`⚠ This computer is struggling (${what}) — Preferences → Recording → Quality 720p 30 and webcam off make it much lighter`, "warn");
      }
    }, 2000);
    return { h, stop() { clearInterval(lag); clearInterval(check); return h; } };
  }

  function pickMime(hasVideo) {
    // MP4 first (Chrome/Edge 126+ record H.264/AAC natively); WebM only as fallback.
    const c = hasVideo ? ["video/mp4;codecs=avc1.640028,mp4a.40.2", "video/mp4;codecs=avc1,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"]
                       : ["audio/mp4;codecs=mp4a.40.2", "audio/mp4", "audio/webm;codecs=opus", "audio/webm"];
    return c.find((m) => window.MediaRecorder && MediaRecorder.isTypeSupported(m)) || "";
  }
  function extFor(m) { return /mp4/.test(m || "") ? "mp4" : "webm"; }
  async function startRecording() {
    if (rec || window.studio.countingDown) return;
    const src = prefs.source;
    const from = resumeFlag(); // null = a fresh session
    if (!prefs.flags && session) { session.closed = true; saveSession(); session = null; window.studio.session = null; } // flags off: plain separate takes
    let display = null, cam = null, mic = null;
    // Preferences → "Keep mic, camera & screen share live between takes": the next take (or a retake) starts at once,
    // without the browser's share picker. Re-acquired whenever a device setting changed or a track ended.
    if (devs && (devs.key !== devKey() || ![devs.mic, devs.cam, devs.display].every(streamAlive))) releaseDevices(true);
    if (devs) ({ mic, cam, display } = devs);
    else {
      const cleanup = [];
      try {
        setStatus("Starting…");
        mic = await micStream(); cleanup.push(mic);
        if (prefs.cam && !nativeRec()) {
          // a picture-in-picture only needs a small frame; full frame only when the camera is the whole picture
          const [qw, qh, qf] = quality(), pip = src === "tab" || src === "window";
          cam = await navigator.mediaDevices.getUserMedia({ video: { deviceId: prefs.camDev ? { exact: prefs.camDev } : undefined,
            width: { ideal: pip ? 960 : qw }, height: { ideal: pip ? 540 : qh }, frameRate: { ideal: Math.min(qf, 30) } } });
          cleanup.push(cam);
        }
        if (!nativeRec() && (src === "tab" || src === "window")) {
          const [qw, qh, qf] = quality();
          const vopts = { frameRate: { ideal: qf, max: qf }, width: { ideal: qw }, height: { ideal: qh } };
          if (src === "tab") vopts.displaySurface = "browser";
          display = await navigator.mediaDevices.getDisplayMedia({ video: vopts, audio: false, preferCurrentTab: src === "tab",
            selfBrowserSurface: src === "tab" ? "include" : "exclude", surfaceSwitching: "exclude", monitorTypeSurfaces: src === "tab" ? "exclude" : "include" });
          cleanup.push(display);
          const vt = display.getVideoTracks()[0];
          if (src === "tab") {
            // crop the tab to the stage (Region Capture). Element Capture would also drop overlays; crop is enough here.
            try {
              let done = false;
              if (window.RestrictionTarget && vt.restrictTo) {
                try { await vt.restrictTo(await RestrictionTarget.fromElement($("stageBox"))); done = true; } catch (_) { done = false; }
              }
              if (!done && window.CropTarget && vt.cropTo) { await vt.cropTo(await CropTarget.fromElement($("stageBox"))); done = true; }
              if (!done) setStatus("This browser cannot crop to the stage — use Chrome or Edge, or View → Stage only (F)", true);
            } catch (e) { setStatus("Stage crop unavailable (" + e.message + ") — recording the whole tab; View → Stage only (F) helps", true); }
          }
          const ds = display;
          vt.addEventListener("ended", () => { if (rec) stopRecording(); if (devs && devs.display === ds) releaseDevices(true); });
        }
      } catch (e) {
        cleanup.forEach((st) => st.getTracks().forEach((t) => t.stop()));
        window.studio.retakeChain = false;
        setStatus("Could not start: " + e.message + (from ? " — press R to continue from the flag" : ""), true);
        return;
      }
      devs = { key: devKey(), mic, cam, display };
    }
    window.studio.phase = "devices-ok";
    if (testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; }
    meterOn(mic);
    meter.clips = 0; meter.maxDb = -120;
    if (from) {
      // put the stage + prompter back on the beat the flag was set on, so the countdown shows the right line
      if (live) { live.go("goto", from.beat); if (state && !!state.blank !== !!from.blank) live.go("blank"); }
      setStatus(`Continuing from ⚑${flagNo(from)} (${mmss(Math.floor(flagAbs(from)))} · beat ${from.beat}) — everything after it is replaced`);
    }
    if (cam) { const v = $("camPreview"); if (v.srcObject !== cam) v.srcObject = cam; v.hidden = false; v.play().catch(() => {}); fit(); }
    // pre-roll (retakes only): hear the last seconds before the flag, then recording starts as it ends
    window.studio.countingDown = true;
    const prerolled = from && prefs.preroll > 0 ? await playPreroll(from) : false;
    // countdown (the capture is already live so the first frame is the stage, not the share picker)
    const cdSecs = prerolled ? 0 : from ? Math.round(prefs.retakeCountdown) : Math.round(prefs.countdown);
    if (cdSecs > 0 && !window.studio.cancelCountdown) {
      const cd = $("countdown"); cd.hidden = false;
      for (let n = cdSecs; n >= 1; n -= 1) {
        $("cdNum").textContent = n;
        await new Promise((r) => setTimeout(r, 1000));
        if (window.studio.cancelCountdown) break;
      }
      cd.hidden = true;
    }
    window.studio.countingDown = false;
    if (window.studio.cancelCountdown) {
      window.studio.cancelCountdown = false;
      if (!prefs.keepLive) releaseDevices(true);
      setStatus("Recording cancelled"); return;
    }
    window.studio.phase = "compose";
    // compose
    let stream;
    const nat = nativeRec();
    const hasVideo = src !== "voice" || !!cam || (nat && !!prefs.cam);
    let canvas = null, drawTimer = 0, direct = false;
    const [QW, QH, QF] = quality();
    // Fastest path: one picture and no picture-in-picture → hand the capture track straight to the encoder.
    // No canvas, no per-frame copy on the page's thread; Finish scales it to 1920×1080 anyway.
    const only = nat ? null : display && !cam ? display.getVideoTracks()[0] : cam && !display ? cam.getVideoTracks()[0] : null;
    if (nat) {
      window.studio.captureSize = !hasVideo ? "voice" : src === "voice" ? "camera (native)" : `stage 1920x1080 (native ${deskCaps.encoder})`;
    } else if (hasVideo && only && prefs.direct) {
      try { await only.applyConstraints({ frameRate: { ideal: QF, max: QF }, width: { max: QW }, height: { max: QH } }); } catch (_) { /* keep the track as it is */ }
      stream = new MediaStream([only, ...mic.getAudioTracks()]);
      direct = true;
      const st = only.getSettings();
      window.studio.captureSize = `${st.width || "?"}x${st.height || "?"}`;
    } else if (hasVideo) {
      canvas = document.createElement("canvas"); canvas.width = QW; canvas.height = QH;
      const g = canvas.getContext("2d", { alpha: false, desynchronized: true }) || canvas.getContext("2d");
      const dv = display ? Object.assign(document.createElement("video"), { muted: true, playsInline: true, srcObject: display }) : null;
      const cv = cam ? Object.assign(document.createElement("video"), { muted: true, playsInline: true, srcObject: cam }) : null;
      const playQ = (v) => Promise.race([v.play().catch(() => {}), new Promise((r) => setTimeout(r, 1500))]);
      if (dv) await playQ(dv);
      if (cv) await playQ(cv);
      const k = QW / 1920; // layout below is in 1920-wide units
      const draw = () => {
        if (dv && dv.videoWidth) {
          const sc = Math.min(QW / dv.videoWidth, QH / dv.videoHeight), w = dv.videoWidth * sc, h = dv.videoHeight * sc;
          if (w < QW || h < QH) { g.fillStyle = "#000"; g.fillRect(0, 0, QW, QH); }
          g.drawImage(dv, (QW - w) / 2, (QH - h) / 2, w, h);
        } else { g.fillStyle = "#000"; g.fillRect(0, 0, QW, QH); }
        if (cv && cv.videoWidth) {
          const full = !dv, W = full ? QW : Math.round(QW * prefs.camSize / 100), H = full ? QH : Math.round(W * 9 / 16), m = Math.round(36 * k);
          const x = full ? 0 : (prefs.camPos.includes("r") ? QW - W - m : m), y = full ? 0 : (prefs.camPos.includes("b") ? QH - H - m : m);
          const sr = Math.max(W / cv.videoWidth, H / cv.videoHeight), sw = W / sr, sh = H / sr;
          g.save(); if (!full) { g.beginPath(); (g.roundRect ? g.roundRect(x, y, W, H, Math.round(18 * k)) : g.rect(x, y, W, H)); g.clip(); }
          g.drawImage(cv, (cv.videoWidth - sw) / 2, (cv.videoHeight - sh) / 2, sw, sh, x, y, W, H); g.restore();
        }
      };
      draw(); drawTimer = setInterval(draw, 1000 / QF); // interval, not rAF: keeps drawing if the window loses focus
      stream = canvas.captureStream(QF);
      mic.getAudioTracks().forEach((t) => stream.addTrack(t));
      window.studio.captureSize = display ? (() => { const st = display.getVideoTracks()[0].getSettings(); return `${st.width}x${st.height}`; })() : "camera";
    } else {
      stream = new MediaStream(mic.getAudioTracks());
      window.studio.captureSize = "voice";
    }
    window.studio.directCapture = direct;
    // enc is used after this block too (sidecar + status line), so it lives at function scope on both paths
    let mr, mime, enc;
    if (nat) {
      mime = hasVideo ? "video/mp4" : "audio/mp4";
      mr = nativeRecorder({ hasVideo, stage: src !== "voice", mic, mime });
      enc = { label: `native ${deskCaps.encoder || ""}`.trim(), mime, hw: true };
      window.studio.encoder = enc;
    } else {
      enc = await chooseEncoder(hasVideo);
      window.studio.encoder = enc;
      mime = enc.mime;
      // 192 kb/s: transparent for a mono voice in Opus and AAC (and a bitrate every platform AAC encoder accepts)
      try { mr = new MediaRecorder(stream, Object.assign({ audioBitsPerSecond: 192000 }, mime ? { mimeType: mime } : {}, hasVideo ? { videoBitsPerSecond: Math.round(videoMbps() * 1e6) } : {})); }
      catch (e) { mr = new MediaRecorder(stream); } // a codec the browser advertised but refused: its default still records
    }
    window.studio.phase = "server";
    // server take (fallback: keep chunks for a browser download)
    let take = null;
    try {
      const sname = from ? session.name : stampName();
      const part = from ? (session.counter || session.segments.length) + 1 : 1;
      const r = await fetch("/live/rec/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ext: extFor(mime), name: `${sname}-p${part}`, folder: prefs.folder }) });
      const j = await r.json(); if (j.ok) take = j;
      if (take && prefs.flags) {
        if (from) cutAtFlag(from);
        else session = { name: sname, counter: 0, segments: [], flags: [], started: new Date().toISOString() };
        session.counter = part;
        session.segments.push({ name: take.name, duration: null, keep: null });
      }
    } catch (_) { take = null; }
    if (!take && from) setStatus("Studio server not reachable — this take is saved on its own, not continued from the flag", true);
    const local = [];
    let chain = Promise.resolve(), uploadFailed = !take, bytes = 0;
    const t0 = { at: performance.now(), pausedAt: 0, paused: 0 };
    rec = {
      mr, mime: mr.mimeType || mime, take, events: [], pauses: [], src, from: take ? from : null, seg: take && session && prefs.flags ? session.segments.length - 1 : null,
      clock() { const now = t0.pausedAt || performance.now(); return Math.max(0, (now - t0.at - t0.paused) / 1000); },
      mark(s) { this.events.push({ t: +this.clock().toFixed(3), beat: s.beat, blank: !!s.blank }); },
      stopAll() { clearInterval(drawTimer); if (!prefs.keepLive) releaseDevices(true); },
      health: healthWatch(nat ? null : stream),
      level: { maxPeak: -120, clips: 0 },
    };
    window.studio.rec = rec;
    if (nat) mr.onstarted = () => { if (!t0.pausedAt) t0.at = performance.now(); };
    mr.ondataavailable = (ev) => {
      if (!ev.data || !ev.data.size) return;
      bytes += ev.data.size;
      if (uploadFailed) { local.push(ev.data); return; }
      const blob = ev.data;
      chain = chain.then(async () => {
        for (let a = 0; a < 3; a += 1) {
          try { const r = await fetch(`/live/rec/append?id=${take.id}`, { method: "POST", body: blob }); if (r.ok) return; } catch (_) {}
          await new Promise((r) => setTimeout(r, 400));
        }
        uploadFailed = true; local.push(blob);
        setStatus("Server not reachable — the rest of this take is kept in the browser and downloaded when you stop", true);
      });
    };
    mr.onstop = async () => {
      await chain;
      let duration = +rec.clock().toFixed(3);
      if (rec.mr.fileDuration && Math.abs(duration - rec.mr.fileDuration) < 5) {
        // native recorder: the encoder needs a moment to open the mic and the stage, so the file starts a little after
        // the studio clock — shift the beat times by that start-up gap so they match the file exactly
        const gap = duration - rec.mr.fileDuration;
        rec.events.forEach((e) => { e.t = +Math.max(0, e.t - gap).toFixed(3); });
        rec.pauses.forEach((p) => { p.at = +Math.max(0, p.at - gap).toFixed(3); });
        if (session && rec.seg != null) session.flags.forEach((f) => { if (f.seg === rec.seg) f.t = +Math.max(0, f.t - gap).toFixed(3); });
        duration = +rec.mr.fileDuration.toFixed(3);
      }
      const sidecar = { version: 1, project: meta.project, title: meta.title, started: new Date(Date.now() - duration * 1000).toISOString(),
        mime: rec.mime, source: src, capture: window.studio.captureSize, webcam: !!cam, width: hasVideo ? QW : 0, height: hasVideo ? QH : 0, fps: QF,
        encoder: enc.label + (enc.hw ? " (hardware)" : enc.hw === false ? " (software)" : ""), direct, health: rec.health.stop(),
        mic: { label: micLabelOf(mic), channel: prefs.micChannel || "auto", raw: !prefs.clean, peak: +rec.level.maxPeak.toFixed(1), clips: rec.level.clips },
        ...(lastRoomTone ? { room_tone: lastRoomTone } : {}),
        total: meta.total, duration, events: rec.events, pauses: rec.pauses,
        note: "t = seconds on the recording clock (pauses removed) when the stage showed `beat`." };
      let result = null;
      if (take) {
        try { const r = await fetch(`/live/rec/stop?id=${take.id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sidecar }) }); result = await r.json(); } catch (_) { result = null; }
      }
      if (!take || uploadFailed || !result || !result.ok) {
        const ext = "." + extFor(rec.mime); const base = take ? take.name.replace(/\.(webm|mp4)$/, "") + (take && uploadFailed ? "-tail" : "") : stampName();
        dl(new Blob(local, { type: rec.mime || "video/webm" }), base + ext);
        dl(new Blob([JSON.stringify(sidecar, null, 1)], { type: "application/json" }), base + ".beats.json");
        setStatus(`Saved by browser download: ${base}${ext} + .beats.json (${(bytes / 1e6).toFixed(1)} MB)`);
      } else {
        window.studio.lastTake = { name: take.name, file: result.file, sidecar: result.sidecar, bytes: result.bytes, session: session && session.name };
        if (!prefs.flags) setStatus(`Saved ${result.file} (${(result.bytes / 1e6).toFixed(1)} MB) + beat sidecar — Export → Finish last take → MP4`);
        else if (session && session.segments.length > 1) setStatus(`Saved part ${session.segments.length} of the session (${(result.bytes / 1e6).toFixed(1)} MB) — A flags the end as good · R retakes from the last ⚑ · Export → Finish session → MP4`);
        else setStatus(`Saved ${result.file} (${(result.bytes / 1e6).toFixed(1)} MB) + beat sidecar — A flags it as good up to the end · Export → Finish last take → MP4`);
      }
      if (rec.seg != null && session && session.segments[rec.seg]) {
        const sg = session.segments[rec.seg];
        sg.duration = duration; sg.lastBeat = state ? state.beat : null; sg.lastBlank = !!(state && state.blank);
        saveSession();
      }
      window.studio.lastSidecar = sidecar;
      const hl = sidecar.health;
      if (hl && (hl.audioLostMs > 40 || (hl.videoFrames && hl.videoDropped / hl.videoFrames > 0.05)))
        setStatus(`Saved — but this take lost ${hl.audioLostMs > 40 ? Math.round(hl.audioLostMs) + " ms of audio" : Math.round(100 * hl.videoDropped / hl.videoFrames) + "% of video frames"}. Preferences → Recording → Quality 720p 30 is much lighter`, "warn");
      rec.stopAll(); rec = null; window.studio.rec = null;
      document.body.classList.remove("recording"); $("recBadge").hidden = true; $("bPause").hidden = true; $("recLabel").textContent = "Record";
      if (!devs) { $("camPreview").hidden = true; meterOff(); }
      renderFlags();
      window.studio.saved = (window.studio.saved || 0) + 1;
      if (window.studio.retakeChain) { window.studio.retakeChain = false; setTimeout(startRecording, 30); } // X: record again from the beat's start
    };
    mr.start(1000);
    rec.mark(from ? { beat: from.beat, blank: !!from.blank } : state || { beat: 1, blank: false }); // the goto may not have echoed back yet
    document.body.classList.add("recording"); $("recBadge").hidden = false; $("bPause").hidden = false; $("recLabel").textContent = "Stop";
    setStatus(`Recording ${hasVideo ? `${QW}×${QH} ${QF} fps (capture ${window.studio.captureSize}${direct ? ", direct" : ", composed"})` : "voice + beat timings"} · ${enc.label}${enc.hw ? " hardware" : enc.hw === false ? " software" : ""}`);
    rec.togglePause = () => {
      if (mr.state === "recording") { mr.pause(); t0.pausedAt = performance.now(); rec.pauses.push({ at: +rec.clock().toFixed(3) }); $("recBadge").classList.add("paused"); $("bPause").textContent = "▶"; setStatus("Paused — K to resume"); }
      else if (mr.state === "paused") { const d = performance.now() - t0.pausedAt; t0.paused += d; t0.pausedAt = 0; rec.pauses[rec.pauses.length - 1].dur = +(d / 1000).toFixed(3); mr.resume(); $("recBadge").classList.remove("paused"); $("bPause").textContent = "❚❚"; setStatus("Recording"); }
    };
  }
  // MediaRecorder-shaped wrapper around the desktop app's native recorder, so the take / flags / sidecar code is shared.
  function nativeRecorder(o) {
    const a = {
      state: "inactive", mimeType: o.mime, ondataavailable: null, onstop: null, onstarted: null,
      start() {
        const take = rec && rec.take;
        a.state = "recording";
        (async () => {
          if (!take) throw new Error("the Studio server is not reachable");
          let camLabel = "";
          if (prefs.cam && prefs.camDev && navigator.mediaDevices) {
            try { const d = (await navigator.mediaDevices.enumerateDevices()).find((x) => x.deviceId === prefs.camDev); camLabel = d ? d.label : ""; } catch (_) {}
          }
          const r = await desk.recorder.start({ file: take.file, video: o.hasVideo, stage: o.stage, micLabel: micLabelOf(o.mic), micChannel: prefs.micChannel || "auto",
            cam: !!prefs.cam, camLabel, camPos: prefs.camPos, camSize: prefs.camSize, mbps: prefs.mbps });
          if (!r || !r.ok) throw new Error((r && r.error) || "native recorder failed");
          if (a.onstarted) a.onstarted();
          if (a.state === "inactive") return;
          setStatus(`Recording ${o.stage ? "the stage 1920×1080" : o.hasVideo ? "the camera" : "your voice"} · ${r.encoder || deskCaps.encoder}${r.mic ? " · mic: " + r.mic : ""}${r.micMatched === false ? " (system default)" : ""}`);
        })().catch((e) => {
          a.state = "inactive";
          setStatus("Native recorder: " + e.message, true);
          if (a.onstop) a.onstop();
        });
      },
      pause() { if (a.state !== "recording") return; a.state = "paused"; desk.recorder.pause(); },
      resume() { if (a.state !== "paused") return; a.state = "recording"; desk.recorder.resume(); },
      stop() {
        if (a.state === "inactive") return;
        a.state = "inactive";
        desk.recorder.stop().then((r) => {
          if (r && r.ok && r.duration) a.fileDuration = r.duration;
          if (r && !r.ok) setStatus("Native recorder: " + r.error, true);
          else if (r && r.dropped > 30) console.warn("native recorder dropped frames:", r.dropped);
        }).catch((e) => setStatus("Native recorder: " + e.message, true)).finally(() => { if (a.onstop) a.onstop(); });
      },
    };
    return a;
  }
  function stopRecording() { if (rec && rec.mr.state !== "inactive") { setStatus("Saving…"); rec.mr.stop(); } }

  // ---------------------------------------------------------------- flags (retake from a flag)
  // session = { name, counter, segments: [{ name, duration, keep }], flags: [{ id, seg, t, beat, blank }] }
  // A flag is a point inside a part (seg = part index, t = seconds on that part's clock). Recording from a flag cuts
  // that part at t (keep = t), drops the later parts and flags, and appends the new part.
  let session = null, pickedFlag = null;
  const segLen = (sg) => (sg.keep != null ? sg.keep : sg.duration != null ? sg.duration : 0);
  function flagAbs(f) { let t = 0; for (let i = 0; i < f.seg; i += 1) t += segLen(session.segments[i]); return t + f.t; }
  const sortedFlags = () => (session ? session.flags.slice().sort((a, b) => flagAbs(a) - flagAbs(b)) : []);
  const flagNo = (f) => sortedFlags().indexOf(f) + 1;
  function resumeFlag() {
    if (!prefs.flags) return null;
    const fl = sortedFlags(); if (!fl.length) return null;
    return fl.find((f) => f.id === pickedFlag) || fl[fl.length - 1];
  }
  function cutAtFlag(f) {
    const sg = session.segments[f.seg];
    sg.keep = +f.t.toFixed(3);
    session.flags = session.flags.filter((x) => x.seg < f.seg || (x.seg === f.seg && x.t <= f.t + 1e-6));
    session.segments.splice(f.seg + 1);
    pickedFlag = null;
  }
  // one flag at (part, t); returns the existing one when a flag already sits within 0.3 s of it
  let newestFlag = null;
  function makeFlag(seg, t, beat, blank, kind) {
    const near = session.flags.find((x) => x.seg === seg && Math.abs(x.t - t) < 0.3);
    if (near) return Object.assign(near, { isNew: false });
    const f = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 5), seg, t: +(+t).toFixed(3), beat, blank: !!blank, kind: kind || "flag", at: new Date().toISOString() };
    session.flags.push(f); newestFlag = f.id;
    return Object.assign(f, { isNew: true });
  }
  // X while recording: "that beat went wrong" — stop, and record again from the moment the current beat started
  function retakeBeat() {
    if (!prefs.flags) { setStatus("Flags are off — turn them on in Record → Flags, or File → Preferences → Recording", true); return; }
    if (!rec || rec.seg == null || window.studio.retakeChain) { if (!rec) setStatus("Retake works while recording — press X right after a slip, or R to record on from the latest flag"); return; }
    const cur = state ? state.beat : 1, ev = rec.events;
    let i = ev.length - 1; while (i >= 0 && ev[i].beat === cur) i -= 1; // ev[i + 1] = when this beat came on screen
    let f = null;
    if (i >= 0) f = makeFlag(rec.seg, ev[i + 1].t, cur, !!ev[i + 1].blank, "beat");
    else if (rec.from) f = session.flags.find((x) => x.id === rec.from.id) || null; // the beat started before this part
    if (!f) f = makeFlag(rec.seg, 0, cur, false, "beat"); // the very start of the session
    pickedFlag = f.id; window.studio.retakeChain = true; saveSession();
    setStatus(`↺ Retaking beat ${cur} from ${mmss(Math.floor(flagAbs(f)))}…`);
    stopRecording();
  }
  async function playPreroll(f) {
    const sg = session && session.segments[f.seg];
    if (!sg || f.t < 0.3) return false;
    try {
      const r = await fetch(`/live/preroll?part=${encodeURIComponent(sg.name)}&t=${f.t}&n=${prefs.preroll}`);
      if (!r.ok) return false;
      const url = URL.createObjectURL(await r.blob()), a = new Audio(url);
      $("countdown").hidden = false; $("cdNum").textContent = "▶"; $("countdown").classList.add("preroll");
      setStatus(`Pre-roll: the last ${prefs.preroll} s before ⚑${flagNo(f)} — recording starts when it ends (R cancels)`);
      await new Promise((res) => { window.studio.stopPreroll = () => { a.pause(); res(); }; a.onended = res; a.onerror = res; a.play().catch(res); });
      URL.revokeObjectURL(url);
      return !window.studio.cancelCountdown;
    } catch (_) { return false; } finally {
      window.studio.stopPreroll = null; $("countdown").hidden = true; $("countdown").classList.remove("preroll");
    }
  }
  function addFlag() {
    if (!prefs.flags) { setStatus("Flags are off — turn them on in Record → Flags, or File → Preferences → Recording", true); return; }
    if (window.studio.countingDown) return;
    let f = null;
    if (rec && rec.seg != null) {
      f = { seg: rec.seg, t: +rec.clock().toFixed(3), beat: state ? state.beat : 1, blank: !!(state && state.blank) };
    } else if (!rec && session && session.segments.length) {
      const i = session.segments.length - 1, sg = session.segments[i];
      if (sg.duration == null) { setStatus("The last part is still saving — flag again in a moment", true); return; }
      f = { seg: i, t: segLen(sg), beat: sg.lastBeat || (state ? state.beat : 1), blank: !!sg.lastBlank };
    } else { setStatus(rec ? "Flags need the studio server (this take is being kept in the browser)" : "Record first — then press A wherever everything so far is good", true); return; }
    const made = makeFlag(f.seg, f.t, f.beat, f.blank, "flag");
    if (!made.isNew) { made.kind = "flag"; saveSession(); setStatus(`⚑${flagNo(made)} is already here`); return; }
    f = made; pickedFlag = null;
    saveSession();
    setStatus(`⚑${flagNo(f)} at ${mmss(Math.floor(flagAbs(f)))} (beat ${f.beat}) — good up to here. ${rec ? "Keep going; " : ""}R ${rec ? "then R again " : ""}continues from the latest flag`);
    const bf = $("bFlag"); bf.classList.remove("flash"); void bf.offsetWidth; bf.classList.add("flash");
  }
  function pickFlag(dir) { // [ / ]: choose an earlier / later flag as the point the next Record continues from
    if (!prefs.flags || rec || window.studio.countingDown) return;
    const fl = sortedFlags(); if (!fl.length) { setStatus("No flags yet — press A where everything so far is good"); return; }
    const cur = resumeFlag(), i = Math.max(0, Math.min(fl.length - 1, fl.indexOf(cur) + dir));
    pickedFlag = i === fl.length - 1 ? null : fl[i].id; renderFlags();
    setStatus(`Next Record continues from ⚑${i + 1} (${mmss(Math.floor(flagAbs(fl[i])))} · beat ${fl[i].beat})${i < fl.length - 1 ? " — the flags after it will be replaced" : ""}`);
  }
  function deleteLastFlag() {
    const fl = sortedFlags(); if (!fl.length) { setStatus("No flags to delete"); return; }
    const f = fl[fl.length - 1]; deleteFlag(f.id); setStatus(`Deleted ⚑${fl.length}`);
  }
  function deleteFlag(id) {
    if (!session) return;
    session.flags = session.flags.filter((f) => f.id !== id);
    if (pickedFlag === id) pickedFlag = null;
    saveSession();
  }
  function openTimeline(at) {
    if (!prefs.flags) { setStatus("Flags are off — turn them on in Record → Flags", true); return; }
    if (window.KhordegirTimeline) window.KhordegirTimeline.open(at);
  }
  // the timeline (timeline.js) works on the session through this
  window.studio.api = {
    session: () => session, beats: () => beats, sortedFlags, flagAbs, flagNo, resumeFlag, makeFlag, deleteFlag, saveSession, setStatus,
    pick: (id) => { pickedFlag = id; renderFlags(); },
    recording: () => !!rec || !!window.studio.countingDown,
    startRecording: () => startRecording(),
  };
  function newSession() {
    if (rec || window.studio.countingDown) { setStatus("Stop the recording first", true); return; }
    if (session) { session.closed = true; saveSession(); }
    session = null; pickedFlag = null; window.studio.session = null; renderFlags();
    setStatus("New session — the next Record starts a fresh take (earlier parts stay in recordings/)");
  }
  // ---------------------------------------------------------------- devices kept live between takes
  let devs = null; // { key, mic, cam, display }
  const devKey = () => [prefs.source, prefs.mic, prefs.micChannel, prefs.clean, prefs.cam, prefs.camDev, prefs.quality, nativeRec()].join("|");
  const streamAlive = (st) => !st || st.getTracks().every((t) => t.readyState === "live");
  function releaseDevices(quiet) {
    if (devs) [devs.mic, devs.cam, devs.display].forEach((st) => st && st.getTracks().forEach((t) => t.stop()));
    const had = !!devs; devs = null;
    if (!rec) { $("camPreview").hidden = true; meterOff(); }
    if (!quiet) setStatus(had ? "Microphone, camera and screen share released" : "Nothing to release");
  }
  function saveSession() {
    window.studio.session = session;
    renderFlags();
    if (!session) return;
    fetch("/live/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ session }) })
      .catch(() => setStatus("Could not save the session file — flags are only in this window", true));
  }
  function renderFlags() {
    const bar = $("flagBar"), fl = sortedFlags(), cur = resumeFlag();
    bar.innerHTML = fl.map((f, i) => `<span class="flag-chip k-${f.kind || "flag"}${cur && f.id === cur.id ? " on" : ""}${f.id === newestFlag ? " fresh" : ""}" data-id="${f.id}" title="${f.kind === "auto" ? "Auto flag (beat change)" : f.kind === "beat" ? "Beat retake point" : "Flag"} · click: continue the next recording from here · ×: delete">${f.kind === "beat" ? "↺" : "⚑"}${i + 1} <b>${mmss(Math.floor(flagAbs(f)))}.${Math.floor((flagAbs(f) % 1) * 10)}</b> <i>beat ${f.beat}</i><button type="button" class="x" data-del="${f.id}" aria-label="delete flag">×</button></span>`).join("");
    bar.hidden = !fl.length || !prefs.flags;
    $("bTimeline").disabled = !session || !session.segments.length || !!rec;
    newestFlag = null;
    if (cur) { const on = bar.querySelector(".flag-chip.on"); if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest", inline: "nearest" }); }
    $("recFlags").textContent = prefs.flags && fl.length ? ` ⚑${fl.length}` : "";
    if (!rec) $("recLabel").textContent = cur ? `Record from ⚑${flagNo(cur)}` : "Record";
    $("bRecord").title = cur ? `Record (R) — continues from flag ${flagNo(cur)}, replacing everything after it` : "Record (R)";
  }
  function toggleRecord() {
    if (window.studio.countingDown) { window.studio.cancelCountdown = true; if (window.studio.stopPreroll) window.studio.stopPreroll(); return; }
    if (rec) stopRecording(); else startRecording();
  }
  const stampName = () => { const d = new Date(), p = (n) => String(n).padStart(2, "0"); return `${(prefs.prefix || "take").replace(/[^\w.-]+/g, "-")}-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`; };
  function dl(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 5000); }

  // ---------------------------------------------------------------- devices
  async function fillDevices() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    const ds = await navigator.mediaDevices.enumerateDevices();
    const fill = (sel, kind, cur) => {
      sel.innerHTML = '<option value="">System default</option>' + ds.filter((d) => d.kind === kind).map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || kind + " " + (i + 1))}</option>`).join("");
      sel.value = cur || "";
    };
    fill($("pMic"), "audioinput", prefs.mic); fill($("pCamDev"), "videoinput", prefs.camDev);
  }

  // ---------------------------------------------------------------- dialogs
  function setStatus(t, bad) { $("status").textContent = t; $("status").title = t; $("status").style.color = bad === "warn" ? "#ffb74d" : bad ? "#ff8a80" : ""; if (bad === true) window.studio.errors.push(t); }
  function openPrefs(tab) {
    const p = prefs;
    $("pFs").value = p.fs; $("pMirror").checked = p.mirror; $("pNextLine").checked = p.nextLine; $("pThumb").checked = p.thumb; $("pLayout").value = p.layout; $("pSplit").value = p.split;
    $("pFont").value = p.font; $("pLh").value = p.lh; $("pFg").value = p.fg; $("pBg").value = p.bg; $("pAcc").value = p.acc;
    $("kNext").value = p.keys.next; $("kPrev").value = p.keys.prev; $("kBlank").value = p.keys.blank; $("kRecord").value = p.keys.record; $("kPause").value = p.keys.pause; $("kFlag").value = p.keys.flag; $("kFlagPrev").value = p.keys.flagPrev; $("kFlagNext").value = p.keys.flagNext; $("pFlags").checked = !!p.flags; $("kRetake").value = p.keys.retake; $("kTimeline").value = p.keys.timeline || "t, T";
    $("pKeepLive").checked = !!p.keepLive; $("pAutoFlag").checked = !!p.autoFlag; $("pRetakeCd").value = p.retakeCountdown; $("pPreroll").value = p.preroll; $("pLevelWarn").checked = !!p.levelWarn;
    $("pSource").value = p.source; $("pClean").checked = p.clean; $("pMicChannel").value = p.micChannel || "auto"; $("pMonitor").checked = !!p.monitor; $("pCam").checked = p.cam; $("pCamPos").value = p.camPos; $("pCamSize").value = p.camSize;
    $("pCountdown").value = p.countdown; $("pMbps").value = p.mbps || 0;
    $("pQuality").value = p.quality; $("pEncoder").value = p.encoder; $("pDirect").checked = !!p.direct; $("pPerfWarn").checked = !!p.perfWarn; $("perfHint").textContent = ""; $("pPrefix").value = p.prefix; $("pFolder").value = p.folder; $("pSfx").checked = p.sfx;
    logoDraft = { logo: !!p.logo, logoFile: p.logoFile || "", logoOpacity: p.logoOpacity, logoSize: p.logoSize, logoMargin: p.logoMargin };
    $("pLogo").checked = !!p.logo; $("pLogoOpacity").value = p.logoOpacity; $("pLogoSize").value = p.logoSize; $("pLogoMargin").value = p.logoMargin;
    logoInputs();
    $("pVoice").checked = !!p.voice; $("pVoicePreset").value = p.voicePreset || "podcast";
    $("pVoiceLufs").value = String(p.voiceLufs || -16); if (!$("pVoiceLufs").value) $("pVoiceLufs").value = "-16";
    voiceFill(p); voiceStatus();
    musicFill(p);
    $("folderHint").textContent = "Takes are saved in: " + (meta.recordings || "recordings/") + " — a relative folder is inside the project.";
    fillDevices();
    showTab(tab || "prompter");
    $("dlgPrefs").showModal();
  }
  function showTab(t) {
    document.querySelectorAll("#dlgPrefs .tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === t));
    document.querySelectorAll("#dlgPrefs [data-pane]").forEach((s) => { s.hidden = s.dataset.pane !== t; });
  }
  document.querySelectorAll("#dlgPrefs .tabs button").forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  function logoInputs() {
    const d = logoDraft;
    Object.assign(d, { logo: $("pLogo").checked, logoOpacity: +$("pLogoOpacity").value, logoSize: +$("pLogoSize").value, logoMargin: +$("pLogoMargin").value });
    $("pLogoOpacityVal").textContent = Math.round(d.logoOpacity * 100) + "%";
    $("pLogoSizeVal").textContent = d.logoSize + "%";
    $("pLogoMarginVal").textContent = d.logoMargin + "%";
    $("pLogoName").textContent = d.logoFile ? "Logo: " + d.logoFile + " (in the project folder)" : "Logo: English Convey (built in)";
    $("pLogoImg").src = logoSrc(d.logoFile, d.logoBust);
    $("pLogoImg").style.opacity = d.logo ? "" : ".35";
    placeLogo();
  }
  ["pLogo", "pLogoOpacity", "pLogoSize", "pLogoMargin"].forEach((id) => { $(id).addEventListener("input", logoInputs); });
  $("pLogoDefault").onclick = () => { logoDraft.logoFile = ""; logoInputs(); };
  $("pLogoUpload").onchange = async () => {
    const f = $("pLogoUpload").files[0]; if (!f) return;
    try {
      const r = await (await fetch("/live/logo?name=" + encodeURIComponent(f.name), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      Object.assign(logoDraft, { logoFile: r.file, logoBust: Date.now(), logo: true }); $("pLogo").checked = true; logoInputs();
    } catch (e) { setStatus("Logo: " + e.message, true); }
    $("pLogoUpload").value = "";
  };
  $("dlgPrefs").addEventListener("close", () => { logoDraft = null; placeLogo(); });
  // ---------------------------------------------------------------- Podcast voice (Preferences → Voice)
  // every stage of the chain (mirrors voice_enhance.CONTROLS): amount/value = "auto" or a number, offset = dB on Auto
  const VOICE_CONTROLS = [
    ["denoise", "voiceDenoise", "amount", "Noise reduction", 0, 100, 5, "%", "how far the noise is pulled down (AI wet amount / FFT denoise)"],
    ["aiMix", "voiceAiMix", "amount", "AI clean-up mix (wet/dry)", 0, 100, 5, "%", "AI output blended with the original: lower = more natural timbre"],
    ["dereverb", "voiceDereverb", "amount", "Echo / room reduction", 0, 100, 5, "%", "WPE dereverb + expander on the tails"],
    ["highpass", "voiceHighpass", "value", "High-pass (rumble)", 40, 200, 5, " Hz", "cuts rumble, handling noise and chest boom"],
    ["warmth", "voiceWarmth", "offset", "Warmth (low-mids)", -6, 6, 0.5, " dB", "+ body, - boom/boxiness (150-800 Hz)"],
    ["presence", "voicePresence", "offset", "Presence / clarity", -6, 6, 0.5, " dB", "around 4 kHz"],
    ["air", "voiceAir", "offset", "Air (top end)", -6, 6, 0.5, " dB", "above 10 kHz"],
    ["deess", "voiceDeess", "amount", "De-esser", 0, 100, 5, "%", "harsh s and sh"],
    ["compress", "voiceCompress", "amount", "Compression / levelling", 0, 100, 5, "%", "evens out loud and quiet words (slow, no pumping)"],
    ["breath", "voiceBreath", "amount", "Breaths & mouth clicks", 0, 100, 5, "%", "breaths lowered (never removed), clicks repaired"],
    ["plosive", "voicePlosive", "amount", "De-plosive (p/b pops)", 0, 100, 5, "%", "dips the low end only while a p/b pop hits the lav"],
    ["hum", "voiceHum", "amount", "Hum removal (50/60 Hz)", 0, 100, 5, "%", "notches mains hum + harmonics; Auto only when hum is measured"],
    ["repair", "voiceRepair", "amount", "Clicks & crackle repair", 0, 100, 5, "%", "mouth clicks, cable crackle and short impulses"],
    ["level", "voiceLevel", "amount", "Level riding (auto leveller)", 0, 100, 5, "%", "evens out head turns and lav distance before the compressor"],
    ["tube", "voiceTube", "amount", "Tube warmth (saturation)", 0, 100, 5, "%", "gentle 2nd-harmonic warmth; Auto = off on Podcast"],
  ];
  const voiceMid = (c) => (c[2] === "offset" ? 0 : c[2] === "value" ? 80 : 50);
  (function buildVoiceControls() {
    $("pVoiceControls").innerHTML = VOICE_CONTROLS.map((c) => `<div class="vc" data-key="${c[0]}" title="${c[8]}">
      <span class="vc-l">${c[3]}</span>${c[2] === "offset" ? '<span class="vc-a"></span>' : `<label class="vc-a"><input type="checkbox" id="vcAuto_${c[0]}"> Auto</label>`}
      <input type="range" id="vc_${c[0]}" min="${c[4]}" max="${c[5]}" step="${c[6]}"><output id="vcVal_${c[0]}"></output></div>`).join("");
    VOICE_CONTROLS.forEach((c) => { ["vc_", "vcAuto_"].forEach((p) => { const el = $(p + c[0]); if (el) el.addEventListener("input", voiceInputs); }); });
  })();
  function voiceInputs() {
    VOICE_CONTROLS.forEach((c) => {
      const r = $("vc_" + c[0]), a = $("vcAuto_" + c[0]), v = +r.value;
      if (a) r.disabled = a.checked;
      $("vcVal_" + c[0]).textContent = a && a.checked ? "auto" : c[2] === "offset" ? (v === 0 ? "auto" : (v > 0 ? "+" : "") + v + c[7]) : v + c[7];
    });
    $("pVoiceTpVal").textContent = (+$("pVoiceTp").value).toFixed(1) + " dBTP";
  }
  $("pVoiceTp").addEventListener("input", voiceInputs);
  function voiceFill(p) {
    VOICE_CONTROLS.forEach((c) => {
      let v = p[c[1]];
      if (c[0] === "aiMix" && (v === undefined || v === "auto") && Number.isFinite(parseFloat(p.voiceStrength))) v = Math.round(parseFloat(p.voiceStrength) * 100); // v1 prefs
      const num = parseFloat(v), a = $("vcAuto_" + c[0]);
      if (a) a.checked = !Number.isFinite(num);
      $("vc_" + c[0]).value = Number.isFinite(num) ? num : voiceMid(c);
    });
    $("pVoiceTp").value = Number.isFinite(parseFloat(p.voiceTruePeak)) ? p.voiceTruePeak : -1;
    voiceInputs();
  }
  // "Reset to best": Auto on every stage, Podcast preset, -16 LUFS, -1 dBTP (the on/off switch for Finish is kept)
  const voiceBest = () => Object.fromEntries(Object.entries(DEFAULTS).filter(([k]) => /^voice./.test(k)));
  $("pVoiceBest").onclick = () => { const b = voiceBest(); $("pVoicePreset").value = b.voicePreset; $("pVoiceLufs").value = String(b.voiceLufs); voiceFill(b); setStatus("Podcast voice: every stage back to Auto (best). Save to keep it"); };
  $("pPodcastReady").onclick = () => { // fills the dialog; Save keeps it (like Reset to best)
    const o = podcastSettings(Object.assign({}, prefs, musicSettings()));
    $("pVoice").checked = true; $("pVoicePreset").value = o.voicePreset; $("pVoiceLufs").value = String(o.voiceLufs); voiceFill(o);
    $("pClean").checked = false; $("pLevelWarn").checked = true;
    if (o.musicDuck) { $("pMusicDuck").value = o.musicDuck; musicShow(); }
    setStatus("Podcast-ready settings filled in: Podcast voice on, every stage Auto, -16 LUFS, -1 dBTP, raw mic, level warnings — Save to keep them");
  };
  let voiceInfo = null;
  async function voiceStatus() {
    const el = $("pVoiceStatus");
    try {
      if (!voiceInfo) { el.textContent = "Checking the AI voice models…"; voiceInfo = await (await fetch("/live/voice/status")).json(); }
      const v = voiceInfo;
      if (!v.ok) throw new Error(v.error);
      const names = { mossformer2: "MossFormer2 48 kHz", isolator: "Inworld Voice Isolator" };
      el.textContent = v.backends && v.backends.length
        ? "AI voice models: " + v.backends.map((b) => names[b] || b).join(", ") + (v.restore ? " + super-resolution" : "") + (v.dereverb ? " · WPE dereverb" : " · dereverb: expander only (pip install nara-wpe)") + " · " + (v.cuda ? "GPU " + v.gpu + (v.gpu_mem_gb ? " (" + v.gpu_mem_gb + " GB)" : "") : "CPU (no CUDA GPU found)")
        : "No AI voice models installed — Podcast voice uses the ffmpeg denoiser + podcast chain. For the AI clean-up run once: bash khordegir-studio/install-voice.sh";
    } catch (e) { el.textContent = "Voice status: " + e.message; }
  }
  const voiceSettings = () => {
    const o = { voice: $("pVoice").checked, voicePreset: $("pVoicePreset").value, voiceStrength: "auto", voiceLufs: parseFloat($("pVoiceLufs").value) || -16,
      voiceTruePeak: Math.max(-3, Math.min(-0.5, parseFloat($("pVoiceTp").value) || -1)) };
    VOICE_CONTROLS.forEach((c) => {
      const a = $("vcAuto_" + c[0]), v = Math.max(c[4], Math.min(c[5], +$("vc_" + c[0]).value));
      o[c[1]] = a && a.checked ? "auto" : v;
    });
    return o;
  };
  // the preview/run buttons use the settings on screen: save them first so the server-side job reads them
  $("pVoicePreview").onclick = () => { Object.assign(prefs, voiceSettings()); save(); $("dlgPrefs").close(); voiceLast("voice_preview"); };
  // ---- Background music (Preferences → Music)
  let musicTracks = [], musicDraft = [];
  const musicTitle = (id) => { const t = musicTracks.find((x) => x.id === id); return t ? t.title : id.replace(/^project:/, ""); };
  async function musicLoad() {
    try { musicTracks = (await (await fetch("/live/music")).json()).tracks || []; } catch (_) { musicTracks = []; }
    $("pMusicPick").innerHTML = musicTracks.map((t) => `<option value="${esc(t.id)}">${esc(t.title)}${t.mood ? " — " + esc(t.mood) : ""}${t.use ? " (" + esc(t.use) + ")" : ""}${t.source === "project" ? " · your file" : ""}</option>`).join("");
  }
  function musicShow() {
    $("pMusicList").textContent = musicDraft.length ? musicDraft.map(musicTitle).join(" → ") : "(none — pick a track)";
    $("pMusicLevelVal").textContent = $("pMusicLevel").value + " dB";
    $("pMusicDuckVal").textContent = +$("pMusicDuck").value ? "−" + $("pMusicDuck").value + " dB while you speak" : "off";
    const t = musicTracks.find((x) => x.id === $("pMusicPick").value);
    $("pMusicInfo").textContent = t ? [t.artist && "by " + t.artist, t.license, t.use && "best for: " + t.use].filter(Boolean).join(" · ") : "";
    const src = t ? "/live/music/file?id=" + encodeURIComponent(t.id) : "";
    if (src && $("pMusicPlayer").dataset.id !== t.id) { $("pMusicPlayer").src = src; $("pMusicPlayer").dataset.id = t.id; }
  }
  async function musicFill(p) {
    $("pMusic").checked = !!p.music;
    musicDraft = String(p.musicTracks || "").split(",").map((x) => x.trim()).filter(Boolean);
    $("pMusicLevel").value = p.musicLevel; $("pMusicDuck").value = p.musicDuck; $("pMusicFadeIn").value = p.musicFadeIn; $("pMusicFadeOut").value = p.musicFadeOut;
    await musicLoad();
    if (musicDraft[0] && musicTracks.some((t) => t.id === musicDraft[0])) $("pMusicPick").value = musicDraft[0];
    musicShow();
  }
  function musicSettings() {
    const n = (id, d) => (Number.isFinite(parseFloat($(id).value)) ? parseFloat($(id).value) : d);
    return { music: $("pMusic").checked, musicTracks: musicDraft.join(",") || "dark-secret", musicLevel: Math.max(-36, Math.min(-4, n("pMusicLevel", -14))),
      musicDuck: Math.max(0, Math.min(18, n("pMusicDuck", 9))), musicFadeIn: Math.max(0, Math.min(20, n("pMusicFadeIn", 1.5))), musicFadeOut: Math.max(0, Math.min(30, n("pMusicFadeOut", 4))) };
  }
  ["pMusicLevel", "pMusicDuck"].forEach((id) => $(id).addEventListener("input", musicShow));
  $("pMusicPick").onchange = musicShow;
  $("pMusicAdd").onclick = () => { if ($("pMusicPick").value) musicDraft.push($("pMusicPick").value); $("pMusic").checked = true; musicShow(); };
  $("pMusicOne").onclick = () => { if ($("pMusicPick").value) musicDraft = [$("pMusicPick").value]; $("pMusic").checked = true; musicShow(); };
  $("pMusicClear").onclick = () => { musicDraft = []; musicShow(); };
  $("pMusicUpload").onchange = async () => {
    const f = $("pMusicUpload").files[0]; if (!f) return;
    try {
      const r = await (await fetch("/live/music/upload?name=" + encodeURIComponent(f.name), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      await musicLoad(); $("pMusicPick").value = r.id; musicDraft = [r.id]; $("pMusic").checked = true; musicShow();
    } catch (e) { setStatus("Music: " + e.message, true); }
    $("pMusicUpload").value = "";
  };
  $("pMusicRun").onclick = () => { Object.assign(prefs, musicSettings()); save(); $("dlgPrefs").close(); finishLast("music"); };
  $("pVoiceRun").onclick = () => { Object.assign(prefs, voiceSettings()); save(); $("dlgPrefs").close(); voiceLast("voice"); };
  $("prefsSave").onclick = (ev) => {
    ev.preventDefault();
    const n = (id, d) => (Number.isFinite(parseFloat($(id).value)) ? parseFloat($(id).value) : d);
    Object.assign(prefs, {
      fs: n("pFs", 52), mirror: $("pMirror").checked, nextLine: $("pNextLine").checked, thumb: $("pThumb").checked, layout: $("pLayout").value, split: n("pSplit", 38),
      font: $("pFont").value, lh: n("pLh", 1.32), fg: $("pFg").value, bg: $("pBg").value, acc: $("pAcc").value,
      keys: { next: $("kNext").value, prev: $("kPrev").value, blank: $("kBlank").value, record: $("kRecord").value || "r, R", pause: $("kPause").value || "k, K, Pause", flag: $("kFlag").value || "a, A", flagPrev: $("kFlagPrev").value || "[", flagNext: $("kFlagNext").value || "]", retake: $("kRetake").value || "x, X", timeline: $("kTimeline").value || "t, T" },
      source: $("pSource").value, mic: $("pMic").value, micChannel: $("pMicChannel").value || "auto", monitor: $("pMonitor").checked, clean: $("pClean").checked, cam: $("pCam").checked, camDev: $("pCamDev").value, camPos: $("pCamPos").value, camSize: n("pCamSize", 22),
      countdown: Math.round(n("pCountdown", 3)), mbps: Math.max(0, n("pMbps", 0)), quality: $("pQuality").value, encoder: $("pEncoder").value, direct: $("pDirect").checked, perfWarn: $("pPerfWarn").checked, prefix: $("pPrefix").value || "take", folder: $("pFolder").value.trim(), sfx: $("pSfx").checked, flags: $("pFlags").checked,
      keepLive: $("pKeepLive").checked, autoFlag: $("pAutoFlag").checked, retakeCountdown: Math.max(0, Math.round(n("pRetakeCd", 2))),
      preroll: Math.max(0, Math.min(15, n("pPreroll", 0))), levelWarn: $("pLevelWarn").checked,
      logo: $("pLogo").checked, logoFile: logoDraft ? logoDraft.logoFile : prefs.logoFile, logoOpacity: Math.max(0, Math.min(1, n("pLogoOpacity", 0.35))),
      logoSize: Math.max(4, Math.min(30, n("pLogoSize", 12))), logoMargin: Math.max(0, Math.min(8, n("pLogoMargin", 2.5))),
      ...voiceSettings(),
      ...musicSettings(),
    });
    if (logoDraft && logoDraft.logoBust) prefs.logoBust = logoDraft.logoBust;
    if (!prefs.keepLive && devs && !rec) releaseDevices(true);
    save(); $("dlgPrefs").close(); setStatus("Preferences saved");
  };
  $("bPerfCheck").onclick = async (ev) => {
    ev.preventDefault(); $("perfHint").textContent = "Checking…";
    const keep = { quality: prefs.quality, encoder: prefs.encoder, mbps: prefs.mbps };
    Object.assign(prefs, { quality: $("pQuality").value, encoder: $("pEncoder").value, mbps: Math.max(0, parseFloat($("pMbps").value) || 0) });
    try { $("perfHint").textContent = await checkComputer(); } finally { Object.assign(prefs, keep); }
  };
  $("prefsReset").onclick = () => { prefs = JSON.parse(JSON.stringify(DEFAULTS)); save(); $("dlgPrefs").close(); openPrefs(); };

  function help() {
    const rows = [
      ["→ Space PageDown ↓ Enter", "Next beat (stage + prompter, one key)"], ["← PageUp ↑ Backspace", "Previous beat"],
      ["12 then Enter (or G)", "Jump to beat 12"], ["Home / End", "First / last beat"], ["B or .", "Blank stage (toggle)"],
      ["R", "Record: start (after the countdown) / stop · during the countdown: cancel"], ["K or Pause", "Pause / resume the recording"],
      ["A", "Flag: everything so far is good. With flags set, R records on from the latest flag (Preferences → Recording → Flags turns this on/off)"],
      ["[ / ]", "Pick an earlier / later flag for the next Record (or click a flag chip)"],
      ["T", "Timeline: scrub the session, see the waveform and beats, place or drag flags precisely, Record from here"],
      ["X", "Retake this beat: stop and record again from the moment the current beat came on screen"],
      ["M", "Mirror prompter"], ["+ / −", "Prompter text size"], ["T", "Next-beat thumbnail"], ["F", "Stage only (record view) ↔ your layout"],
      ["L", "Beat list / jump"], ["Ctrl + ,", "Preferences"], ["?", "This help"], ["Esc", "Close menu / dialog"],
      ["Click the prompter text", "Right half = next, left half = back (phone friendly)"], ["Click the timer", "Reset timer"],
    ];
    $("helpBody").innerHTML = '<div class="help-grid">' + rows.map(([k, v]) => `<div>${k.split(" ").map((x) => (/^(or|then|half|the|prompter|text|timer|Click|\(or|G\))$/.test(x) ? x : `<kbd>${esc(x)}</kbd>`)).join(" ")}</div><div>${esc(v)}</div>`).join("") + "</div>" +
      '<p class="hint">Custom keys: File → Preferences → Keys. The /prompter page (phone) and /stage window use the same keys.</p>';
    $("dlgHelp").showModal();
  }
  function workflow() {
    list("How to record a video here", `<ol>
      <li><b>Edit → Lint deck</b> — must say 0 errors.</li>
      <li><b>Record → Devices…</b> pick your microphone (and webcam if you want picture-in-picture). <b>Record → Sound check</b>: 5 s silent + 10 s talking → level, noise, hum and echo advice (and the room tone for the denoiser). <b>Record → Test microphone</b>: your loudest words should reach the green band (-12 to -6 dBFS), never the red.</li>
      <li>Press <kbd>R</kbd> (or the red Record button). Chrome/Edge asks to share <b>this tab</b> — choose it and click Share. After 3-2-1 you are recording the stage at 1920×1080 + your voice.</li>
      <li>Read the prompter; press <kbd>→</kbd> / <kbd>Space</kbd> / <kbd>PageDown</kbd> (or a clicker) once per beat. <kbd>K</kbd> pauses.</li>
      <li>Press <kbd>R</kbd> to stop. The take is saved in the project's <code>recordings/</code> folder with a beat-timing file.</li>
      <li><b>Retake from a flag:</b> whenever everything so far is good, press <kbd>A</kbd> (⚑ Flag) — while recording, or after stopping to flag the end. Press <kbd>R</kbd> and the stage jumps back to that flag's beat and you record on from there; everything after the flag is replaced. Not happy again? Press <kbd>R</kbd> again to retake from the same flag, click an earlier flag chip to go further back, or press <kbd>A</kbd> to add a new flag and continue from it. <b>Record → New session</b> starts over.</li>
      <li><b>Slipped on a line?</b> Press <kbd>X</kbd> (or ↺ Retake beat on the phone prompter): the take stops and recording starts again at the beginning of the current beat, after a short countdown. Turn on <b>Preferences → Recording → Pre-roll</b> to hear your last few seconds first, so your tone matches.</li>
      <li><b>Export → Finish last take → MP4</b> (or "slides re-rendered crisp" for pixel-perfect slides under your recorded voice). With flags it stitches the whole session: every part cut at its flag, then the last part to the end.</li></ol>
      <p class="hint">Tip: View → Stage only (F) makes the stage fill the window while recording — sharper capture. Put the prompter on your phone (View → Prompter on your phone).</p>`);
  }
  function list(title, html) { $("listTitle").textContent = title; $("listBody").innerHTML = html; $("dlgList").showModal(); }

  function beatsDlg() {
    const render = (q) => {
      q = (q || "").toLowerCase();
      $("beatList").innerHTML = beats.filter((b) => !q || (b.say + " " + b.template + " " + b.chapter).toLowerCase().includes(q))
        .map((b) => `<li data-n="${b.num}" class="${state && b.num === state.beat ? "cur" : ""}"><b>${b.num}</b><i>${esc(b.template || "")}</i><span>${esc(b.say || "(visual beat)")}</span></li>`).join("");
    };
    render(""); $("beatSearch").value = "";
    $("beatSearch").oninput = () => render($("beatSearch").value);
    $("dlgBeats").showModal();
    const cur = $("beatList").querySelector(".cur"); if (cur) cur.scrollIntoView({ block: "center" });
  }
  $("beatList").addEventListener("click", (ev) => { const li = ev.target.closest("li"); if (li) { live.go("goto", +li.dataset.n); $("dlgBeats").close(); } });
  function markBeatList() { if ($("dlgBeats").open) $("beatList").querySelectorAll("li").forEach((li) => li.classList.toggle("cur", state && +li.dataset.n === state.beat)); }

  async function runTool(tool, recording) {
    $("outTitle").textContent = "Running: " + tool + (recording ? " " + recording : ""); $("outBody").textContent = "…"; $("outLinks").innerHTML = "";
    $("dlgOut").showModal();
    try {
      const r = await fetch("/live/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tool, recording }) });
      const j = await r.json(); if (!j.ok) throw new Error(j.error);
      for (;;) {
        await new Promise((res) => setTimeout(res, 700));
        const s = await (await fetch("/live/run/" + j.job)).json();
        $("outBody").textContent = s.output || "…"; $("outBody").scrollTop = 1e9;
        if (s.status !== "running") {
          $("outTitle").textContent = `${tool}: ${s.status === "done" ? "✓ done" : "✗ failed (exit " + s.code + ")"}`;
          const links = { stills: [["contact-sheet.png", "/project/contact-sheet.png"], ["slides.pdf", "/project/slides.pdf"]], cues: [["cue sheet", "/project/out/reel-01-" + String(meta.total).padStart(2, "0") + ".cues.txt"]], build: [["steps.json", "/project/out/steps.json"], ["prompter.html", "/project/out/prompter.html"]] }[tool];
          if (links) $("outLinks").innerHTML = links.map(([n, h]) => `<a href="${h}" target="_blank">${n}</a>`).join(" · ");
          if (/^voice/.test(tool) && s.status === "done") showVoiceResult(tool, recording);
          if (tool === "music" && s.status === "done") {
            const m = (s.output || "").match(/✓ (.+)$/m), n = m ? m[1].trim().split(/[\\/]/).pop() : "";
            if (n) $("outLinks").innerHTML = `<a href="/recordings/${encodeURIComponent(n)}?v=${Date.now()}" target="_blank">open ${esc(n)}</a> · credits for the description: <a href="/recordings/${encodeURIComponent(n.replace(/\.[^.]+$/, "") + ".music-credits.txt")}" target="_blank">music-credits.txt</a>`;
          }
          if (/^finish/.test(tool) && s.status === "done") {
            const outName = /\.session\.json$/.test(recording) ? recording.replace(/\.session\.json$/, tool === "finish_rerender" ? "-crisp-final.mp4" : "-final.mp4")
              : /\.mp4$/.test(recording) ? recording.replace(/\.mp4$/, "-final.mp4") : recording.replace(/\.webm$/, ".mp4");
            $("outLinks").innerHTML = `<a href="/recordings/${encodeURIComponent(outName)}" target="_blank">open the MP4</a>`;
          }
          return s;
        }
      }
    } catch (e) { $("outBody").textContent = "✗ " + e.message; return null; }
  }
  function showVoiceResult(tool, recording) {
    const stem = recording.replace(/\.[^.]+$/, ""), ext = (recording.match(/\.[^.]+$/) || [".mp4"])[0], u = (n) => "/recordings/" + encodeURIComponent(n) + "?v=" + Date.now();
    if (tool === "voice") { $("outLinks").innerHTML = `<a href="${u(stem + "-voice" + ext)}" target="_blank">open ${esc(stem)}-voice${esc(ext)}</a> · finish it with Export → Recordings`; return; }
    $("outLinks").innerHTML = `<div class="voice-ab"><div><b>Before</b> (raw take, same loudness)<audio controls preload="auto" src="${u(stem + ".voice-before.wav")}"></audio></div>
      <div><b>After</b> (Podcast voice)<audio controls preload="auto" src="${u(stem + ".voice-after.wav")}"></audio></div>
      <p><a href="${u(stem + ".voice-ab.mp3")}" target="_blank">A/B mp3 (before, then after)</a> · <a href="${u(stem + ".voice-ab.png")}" target="_blank">spectrograms</a></p>
      <img alt="before/after spectrograms" src="${u(stem + ".voice-ab.png")}"></div>`;
    $("outBody").scrollTop = 1e9;  // the log is shorter now (players in view): keep its final ✓ lines visible
  }
  async function voiceLast(tool) {
    if (rec) { setStatus("Stop the recording first", true); return; }
    let name = window.studio.lastTake && window.studio.lastTake.name;
    if (!name || !/\.(webm|mp4)$/.test(name)) { const j = await (await fetch("/live/recordings")).json(); const r = j.recordings.find((x) => /\.(webm|mp4)$/.test(x.name)); name = r && r.name; }
    if (!name) { setStatus("No recording yet — press R to record a take first", true); return; }
    runTool(tool, name);
  }
  async function recordings() {
    const j = await (await fetch("/live/recordings")).json();
    const rows = j.recordings.map((r) => r.session ? `<div class="rec-row"><span class="nm">⚑ <b>${esc(r.name.replace(/\.session\.json$/, ""))}</b> · session: ${r.parts} part${r.parts === 1 ? "" : "s"}, ${r.flags} flag${r.flags === 1 ? "" : "s"} · ${(r.bytes / 1e6).toFixed(1)} MB${r.mp4 ? " · mp4 ✓" : ""}</span>
      <button type="button" class="btn" data-fin="finish" data-rec="${esc(r.name)}">→ MP4 (stitched)</button><button type="button" class="btn" data-fin="finish_rerender" data-rec="${esc(r.name)}">→ MP4 crisp slides</button><button type="button" class="btn" data-fin="music" data-rec="${esc(r.name)}" title="Background music under the finished session (Preferences → Music)">🎵 Music</button></div>`
      : `<div class="rec-row"><span class="nm"><a href="/recordings/${encodeURIComponent(r.name)}" target="_blank">${esc(r.name)}</a> · ${(r.bytes / 1e6).toFixed(1)} MB${r.sidecar ? " · beats ✓" : ""}${r.mp4 ? " · mp4 ✓" : ""}</span>
      ${/\.(webm|mp4)$/.test(r.name) ? `<button type="button" class="btn" data-fin="finish" data-rec="${esc(r.name)}">→ MP4</button>${r.sidecar ? `<button type="button" class="btn" data-fin="finish_rerender" data-rec="${esc(r.name)}">→ MP4 crisp slides</button>` : ""}<button type="button" class="btn" data-fin="voice" data-rec="${esc(r.name)}" title="Podcast voice: AI clean-up + EQ + loudness, video copied">🎙 Enhance voice${r.voice ? " ✓" : ""}</button><button type="button" class="btn" data-fin="voice_preview" data-rec="${esc(r.name)}" title="15-second before/after">A/B</button><button type="button" class="btn" data-fin="music" data-rec="${esc(r.name)}" title="Background music under this take's finished MP4 (or the take itself) — Preferences → Music">🎵 Music</button>` : ""}</div>`).join("");
    list("Recordings", `<p class="hint">Folder: ${esc(j.folder)}</p>` + (rows || "<p>No takes yet — press R.</p>"));
    $("listBody").querySelectorAll("[data-fin]").forEach((b) => { b.onclick = () => { $("dlgList").close(); runTool(b.dataset.fin, b.dataset.rec); }; });
  }
  async function finishLast(tool) {
    // a session with more than one part, or any flag, is finished as a whole (parts stitched at their flags)
    if (rec) { setStatus("Stop the recording first", true); return; }
    if (prefs.flags && session && session.segments.length && (session.segments.length > 1 || session.segments[0].keep != null)) { runTool(tool, session.name + ".session.json"); return; }
    let name = window.studio.lastTake && window.studio.lastTake.name;
    if (!name) { const j = await (await fetch("/live/recordings")).json(); const r = j.recordings.find((x) => /\.(webm|mp4)$/.test(x.name)); name = r && r.name; }
    if (!name) { setStatus("No recording yet — press R to record a take first", true); return; }
    runTool(tool, name);
  }
  async function openProject() {
    const j = await (await fetch("/live/projects")).json();
    list("Open project", j.projects.map((p) => `<div class="rec-row"><span class="nm">${p.current ? "▸ " : ""}${esc(p.name)}</span>${p.current ? "<i>open</i>" : `<button type="button" class="btn" data-open="${esc(p.name)}">Open</button>`}</div>`).join("") +
      '<p class="hint">Projects next to this one (videos/). New ones: File → New video from Master-Prompt package.</p>');
    $("listBody").querySelectorAll("[data-open]").forEach((b) => { b.onclick = async () => {
      const r = await (await fetch("/live/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: b.dataset.open }) })).json();
      if (r.ok) location.reload(); else setStatus(r.error, true);
    }; });
  }
  $("newGo").onclick = async () => {
    const r = await (await fetch("/quest/ingest", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: $("newName").value || "new-video", text: $("newText").value, force: $("newForce").checked }) })).json();
    $("dlgNew").close();
    if (r.ok) { setStatus("Created " + (r.dir || r.yaml || $("newName").value) + " — File → Open project to switch to it"); } else setStatus("New video: " + r.error, true);
  };
  async function copyPrompt() {
    try { const t = await (await fetch("/quest/prompt")).text(); await navigator.clipboard.writeText(t); setStatus(`Master prompt copied (${t.length.toLocaleString()} characters) — paste it into Gemini`); }
    catch (e) { setStatus("Copy failed (" + e.message + ") — open Create → Creator Quest and use its Copy button", true); }
  }
  async function checkImages() {
    try { const j = await (await fetch("/quest/images")).json(); list("Images", `<p>${j.expected - j.missing.length}/${j.expected} placed</p><pre>${j.missing.map((m) => "✗ img/" + esc(m)).join("\n") || "✓ every image is in place"}</pre>`); }
    catch (e) { setStatus("Images: " + e.message, true); }
  }
  function phone() {
    const u = `http://${meta.lan || location.hostname}:${location.port}/prompter`;
    list("Prompter on your phone", `<p>Same Wi-Fi, open:</p><p style="font-size:22px"><a href="${u}" target="_blank">${esc(u)}</a></p><p class="hint">It follows this studio beat for beat; tap right/left half = next/back. M = mirror.</p>`);
  }

  // ---------------------------------------------------------------- menus
  const menus = [...document.querySelectorAll(".menu")];
  const closeMenus = () => menus.forEach((m) => m.classList.remove("open"));
  menus.forEach((m) => {
    const top = m.querySelector(".mtop");
    top.addEventListener("click", (ev) => { ev.stopPropagation(); const was = m.classList.contains("open"); closeMenus(); if (!was) m.classList.add("open"); });
    top.addEventListener("mouseenter", () => { if (menus.some((x) => x.classList.contains("open")) && !m.classList.contains("open")) { closeMenus(); m.classList.add("open"); } });
  });
  document.addEventListener("click", (ev) => { if (!ev.target.closest(".drop")) closeMenus(); });
  const ACT = {
    openProject, newFromPackage: () => $("dlgNew").showModal(), prefs: (b) => openPrefs(b && b.dataset.tab), copyPrompt, checkImages,
    tool: (b) => runTool(b.dataset.tool), beats: beatsDlg, go: (b) => live && live.go(b.dataset.go), record: toggleRecord,
    pause: () => rec && rec.togglePause(), flag: addFlag, newSession, flagPrev: () => pickFlag(-1), flagNext: () => pickFlag(1), deleteLastFlag, retakeBeat, timeline: () => openTimeline(), releaseDevices: () => (rec ? setStatus("Stop the recording first", true) : releaseDevices(false)),
    toggleFlags: () => { prefs.flags = !prefs.flags; save(); setStatus(prefs.flags ? "Flags on — A marks a good point, R continues from it" : "Flags off — every Record is a fresh, separate take"); },
    finishSession: (b) => (rec ? setStatus("Stop the recording first", true) : session ? runTool(b.dataset.tool, session.name + ".session.json") : setStatus("No session yet — record, press A to flag, R to continue", true)), testMic, recordings, finishLast: (b) => finishLast(b.dataset.tool), voiceLast: (b) => voiceLast(b.dataset.tool), voiceBest: () => { Object.assign(prefs, voiceBest(), { voice: prefs.voice }); save(); setStatus("Podcast voice reset to best: Auto on every stage, Podcast preset, -16 LUFS, -1 dBTP"); }, font: (b) => { prefs.fs = Math.max(20, Math.min(160, prefs.fs + +b.dataset.d)); save(); },
    fullscreen: () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {}),
    open: (b) => window.open(b.dataset.href, "_blank"), download: (b) => { const a = document.createElement("a"); a.href = b.dataset.href; a.download = b.dataset.name || b.dataset.href.split("/").pop(); a.click(); },
    phone, help, workflow, soundCheck: openSoundCheck, podcastReady: () => { podcastReady(); },
  };
  window.studio.act = (name, el) => ACT[name](el);
  document.querySelectorAll("[data-act]").forEach((b) => b.addEventListener("click", () => { closeMenus(); ACT[b.dataset.act](b); }));
  document.querySelectorAll("input[name=mlayout]").forEach((i) => i.addEventListener("change", () => { prefs.layout = i.value; save(); }));
  document.querySelectorAll("input[name=msrc]").forEach((i) => i.addEventListener("change", () => { prefs.source = i.value; save(); }));
  $("mMirror").onchange = () => { prefs.mirror = $("mMirror").checked; save(); };
  $("mThumb").onchange = () => { prefs.thumb = $("mThumb").checked; save(); };
  $("mNextLine").onchange = () => { prefs.nextLine = $("mNextLine").checked; save(); };
  $("mLabels").onchange = () => { prefs.labels = $("mLabels").checked; save(); };
  $("mWebcam").onchange = () => { prefs.cam = $("mWebcam").checked; save(); };
  $("mFlags").onchange = () => ACT.toggleFlags();
  $("mVoice").onchange = () => { prefs.voice = $("mVoice").checked; save(); setStatus(prefs.voice ? "Podcast voice on — Finish → MP4 enhances the voice first" : "Podcast voice off — finished videos keep the voice as recorded"); };
  $("mMusic").onchange = () => { prefs.music = $("mMusic").checked; save(); setStatus(prefs.music ? "Background music on — Finish → MP4 lays " + String(prefs.musicTracks).split(",").join(" → ") + " under your voice" : "Background music off"); };
  $("mMonitor").onchange = () => {
    prefs.monitor = $("mMonitor").checked; save();
    if (prefs.monitor && meterStream) monitorOn(meterStream); else { monitorOff(); setStatus(prefs.monitor ? "Headphone monitoring on — you hear the mic while testing or recording (headphones only)" : "Headphone monitoring off"); }
  };
  $("mLogo").onchange = () => { prefs.logo = $("mLogo").checked; save(); setStatus(prefs.logo ? "Logo watermark on — Finish → MP4 burns it in bottom-right" : "Logo watermark off"); };
  $("bRecord").onclick = toggleRecord;
  $("bPause").onclick = () => rec && rec.togglePause();
  $("bFlag").onclick = addFlag;
  $("bTimeline").onclick = () => openTimeline();
  $("flagBar").addEventListener("click", (ev) => {
    const del = ev.target.closest("[data-del]");
    if (del) { ev.stopPropagation(); deleteFlag(del.dataset.del); return; }
    const chip = ev.target.closest(".flag-chip"); if (!chip || rec) return;
    if (ev.detail === 2) { const f = session && session.flags.find((x) => x.id === chip.dataset.id); if (f) openTimeline(flagAbs(f)); return; }
    pickedFlag = pickedFlag === chip.dataset.id ? null : chip.dataset.id; renderFlags();
    const f = resumeFlag(); if (f) setStatus(`Next Record continues from ⚑${flagNo(f)} (${mmss(Math.floor(flagAbs(f)))} · beat ${f.beat})`);
  });
  $("bNext").onclick = () => live && live.go("next");
  $("bPrev").onclick = () => live && live.go("prev");
  $("timer").onclick = () => live && live.go("reset_timer");
  $("read").addEventListener("click", (ev) => live && live.go(ev.clientX > $("read").getBoundingClientRect().left + $("read").clientWidth / 2 ? "next" : "prev"));
  document.addEventListener("khordegir-live-digits", (ev) => { $("jumpBuf").hidden = !ev.detail; $("jumpBuf").textContent = "→ beat " + ev.detail; });

  let lastLayout = null;
  window.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") { closeMenus(); return; }
    const tag = (ev.target && ev.target.tagName) || "";
    const typing = (tag === "INPUT" && !/^(checkbox|radio|button)$/i.test(ev.target.type || "")) || tag === "TEXTAREA" || tag === "SELECT";
    if (typing || document.querySelector("dialog[open]")) return; // a ticked menu checkbox must not swallow R / A / X
    if (tag === "INPUT") ev.target.blur();
    if ((ev.ctrlKey || ev.metaKey) && ev.key === ",") { ev.preventDefault(); openPrefs(); return; }
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    let hit = true;
    if (keyIs(ev, "record")) { if (!ev.repeat) toggleRecord(); }
    else if (keyIs(ev, "pause")) { if (rec) rec.togglePause(); }
    else if (keyIs(ev, "flag")) { if (!ev.repeat) addFlag(); }
    else if (keyIs(ev, "retake")) { if (!ev.repeat) retakeBeat(); }
    else if (prefs.flags && keyIs(ev, "timeline")) { if (!ev.repeat) openTimeline(); }
    else if (prefs.flags && keyIs(ev, "flagPrev")) pickFlag(-1);
    else if (prefs.flags && keyIs(ev, "flagNext")) pickFlag(1);
    else if (ev.key === "m" || ev.key === "M") { prefs.mirror = !prefs.mirror; save(); }
    else if (ev.key === "+" || ev.key === "=") { prefs.fs = Math.min(160, prefs.fs + 6); save(); }
    else if (ev.key === "-" || ev.key === "_") { prefs.fs = Math.max(20, prefs.fs - 6); save(); }
    else if (ev.key === "t" || ev.key === "T") { prefs.thumb = !prefs.thumb; save(); }
    else if (ev.key === "f" || ev.key === "F") { if (prefs.layout === "stage") { prefs.layout = lastLayout && lastLayout !== "stage" ? lastLayout : "side"; } else { lastLayout = prefs.layout; prefs.layout = "stage"; } save(false); }
    else if (ev.key === "l" || ev.key === "L") beatsDlg();
    else if (ev.key === "?") help();
    else hit = false;
    if (hit) ev.preventDefault(); // stops live-sync from also acting on a re-bound key
  }, true);

  // ---------------------------------------------------------------- boot
  async function boot() {
    try {
      const sp = await (await fetch("/live/prefs")).json();
      if (sp && Object.keys(sp).length && !localStorage.getItem(LS)) { prefs = Object.assign({}, DEFAULTS, sp, { keys: Object.assign({}, DEFAULTS.keys, sp.keys || {}) }); save(false); }
    } catch (_) {}
    applyPrefs();
    const data = await (await fetch("/live/beats")).json();
    beats = data.beats; meta = data.meta;
    live = KhordegirLive.create(render);
    window.studio.live = live;
    window.addEventListener("pagehide", () => releaseDevices(true));
    try {
      const js = (await (await fetch("/live/session")).json()).session;
      if (js && !js.closed && Array.isArray(js.segments) && js.segments.length) {
        session = Object.assign({ flags: [], counter: js.segments.length }, js); window.studio.session = session; renderFlags();
        if (session.flags.length && prefs.flags) setStatus(`Session ${session.name} restored: ${session.flags.length} flag(s) — R continues from ⚑${session.flags.length} · Record → New session starts over`);
      }
    } catch (_) {}
    if (desk) {
      try {
        deskCaps = await desk.caps();
        window.studio.desktop = deskCaps;
        document.body.classList.add("desktop-app");
        if (deskCaps.ok) {
          const lbl = `The stage — native recorder (${deskCaps.encoder}${deskCaps.gpu ? ", GPU" : ""}, no share picker)`;
          const o = $("pSource") && $("pSource").querySelector('option[value="tab"]'); if (o) o.textContent = lbl;
          const rd = document.querySelector('input[name=msrc][value="tab"]');
          if (rd && rd.parentElement) rd.parentElement.lastChild.textContent = " Source: the stage (native recorder)";
          if (!(session && session.flags.length)) setStatus(`Desktop app · ${deskCaps.gpuName || "GPU"} · stage recorder ${deskCaps.encoder}${deskCaps.gpu ? " (GPU)" : " (CPU)"} · mic recorded raw — R to record`);
        } else setStatus("Desktop app: native recorder unavailable (" + deskCaps.error + ") — using the browser recorder", "warn");
      } catch (e) { deskCaps = null; }
    }
    window.studio.ready = true;
  }
  boot().catch((e) => setStatus("Studio failed to start: " + e.message, true));
})();
