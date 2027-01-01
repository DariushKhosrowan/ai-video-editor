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
   voice (khordegir finish --music …), or add it to any take afterwards (khordegir music <video>).
   Export… (Export menu, Ctrl/Cmd+Shift+E): every export option on one page — source (last take / any recording / the
   flagged session), video (as recorded or crisp, quality), voice, music (track picker sorted by neutral score + preview),
   logo, extras, output name/folder — run as ONE server job (POST /live/export). It edits the same prefs as Preferences.
   Settings + last state: the prefs live in ONE versioned store on the server (~/.khordegir/prefs.json, atomic writes,
   migrated, merged with defaults); localStorage is only a cache — the newer of the two wins at start (savedAt). Every
   change is saved a moment later (debounced), and flushed when the page closes. The last state of each project (beat,
   selected recording, open dialog / Preferences tab) is restored at start; File → Open recent lists recent projects
   and recordings (Clear; missing ones pruned). Preferences: Export settings / Import settings / Reset to defaults. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  // Visuals off (View menu, offered on battery): the stage is unloaded (no drawing, no CPU/GPU), Record takes your voice +
  // the beat timings only, and Export → Finish rebuilds every scene at full quality from those timings.
  const recSource = () => (prefs.visualsOff ? "voice" : prefs.source);
  const camOn = () => !!prefs.cam && !prefs.visualsOff;
  const DEFAULTS = {
    fs: 52, mirror: false, nextLine: true, thumb: false, layout: "side", split: 38, topH: 38,
    font: "Inter, 'Segoe UI', Arial, sans-serif", lh: 1.32, fg: "#f4f1ea", bg: "#0b0b0d", acc: "#ffcc4d",
    keys: { next: "", prev: "", blank: "", record: "r, R", pause: "k, K, Pause", flag: "a, A", flagPrev: "[", flagNext: "]", retake: "x, X", timeline: "t, T" },
    source: "tab", mic: "", micLabel: "", micChannel: "auto", monitor: false, clean: false, micEc: false, micNs: false, micAgc: false, micFormat: "lossless", micSides: {}, micDevices: {}, cam: false, camDev: "", camPos: "br", camSize: 22,
    countdown: 3, mbps: 0, prefix: "take", folder: "", sfx: false, flags: true,
    keepLive: true, autoFlag: false, retakeCountdown: 2, preroll: 0, levelWarn: true,
    quality: "1080p30", encoder: "auto", direct: true, perfWarn: true, perfV: 1, labels: false, visualsOff: false, batteryOffer: true, lowPower: false, lowPowerAuto: true, autoUpdate: true,
    readVoice: "", readRate: 0.9, readPitch: 1, readGap: 0.6, readStop: false,
    dictTap: true, dictLine: false, dictFa: false, // dictionary.js: tap a word → English definitions/synonyms/antonyms; dictFa: show Persian (meaning, phrase translation, line under the prompter)
    lensCue: true, // the "Look at the lens" cue on hook lines (lens-cue.js)
    dictSpeak: false, dictFirst: "simple", dictPics: true, // dictionary v2: read the word aloud when tapped; Simple or WordNet definitions first; sense pictures
    dictPronSource: "offline", // ▶ pronunciation: "offline" (the Studio voice, default, never the network) | "online" (a recorded sample when available)
    dictPronAccent: "us", // 🌐 online samples: the preferred accent ("us" default — the US IPA shown; "uk"; "any"), every recording stays offered
    dictPronOut: "@studio", dictPronOutLabel: "", // Pronunciation output: "@studio" = Same as Studio sound (default), "" = System default, else an output
    logo: true, logoFile: "", logoOpacity: 0.35, logoSize: 12, logoMargin: 2.5, logoPos: "br",
    readyBeforeTake: false, // ready-check.js: Run Ready check before every take
    framingGuide: false, camLock: false, antiFlicker: "off", roomClean: false, roomCleanAmount: "gentle", // natural-look.js
    brandIntro: false, brandLower: false, brandEnd: false, brandIntroSec: 2.5, brandEndSec: 10, brandLowerAt: 3, brandLowerSec: 6, // channel branding (branding-ui.js)
    voice: false, voicePreset: "podcast", voiceStrength: "auto", voiceLufs: -16,
    voiceTruePeak: -1, voiceDenoise: "auto", voiceAiMix: "auto", voiceDereverb: "auto", voiceHighpass: "auto", voiceWarmth: 0, voicePresence: 0,
    voiceAir: 0, voiceDeess: "auto", voiceCompress: "auto", voiceBreath: "auto", voicePlosive: "auto", voiceHum: "auto", voiceRepair: "auto", voiceLevel: "auto", voiceTube: "auto", voiceDepth: "auto",
    voiceFileLufs: true,
    music: false, musicTracks: "dark-secret", musicLevel: -14, musicDuck: 9, musicFadeIn: 1.5, musicFadeOut: 4,
    musicAuto: true, musicStrength: "balanced", // Smart mix (khordegir/smart_mix.py): Auto level + ducking + carve; Manual = level / duck
    exSecOpen: {}, // Export… sections folded / unfolded by hand (section id → true / false); unset = open while switched on
    exportSource: "auto", exportVideo: "recorded", exportQuality: "smallest", exportQualityV: 2, exportExtras: "", exportOpen: false, exportPublish: false, exportPubWhen: "slot",
    perfMode: "auto", perfAppGpu: "auto", // Preferences → Performance (perf.py: exports; desktop/lib/gpu.js: the app's own GPU)
    jobAutoClose: true, // job-autoclose.js: a job window / Export… closes itself a few seconds after its job ends well
    theme: "system", prompterAlwaysDark: false, // theme.js: Preferences → Appearance (System / Light / Dark; the prompter follows the theme unless "Prompter always dark")
    // Vibe music while recording (footer 🎧, vibe-music.js): only in your ears, never in the take; not an export setting
    vibe: false, vibeTrack: "audionautix-atlantis", vibeVolume: 35, vibeFade: 3, vibeDuck: true, vibeFollow: true, vibeLevel: true, vibeGuard: true, vibeGuardDb: -50,
    vibeOut: "", vibeOutLabel: "", vibeOutPicked: false, // its Output device ("" = System default, "speakers" = laptop speakers, "@studio" = Same as Studio sound); only the vibe music moves
    // Sound output device (Preferences → Recording, sound-output.js): every Studio playback sound; "" = System default
    soundOut: "", soundOutLabel: "",
    // Camera-close prompter (camera-close.js): the script docked at the top edge, under a webcam on top of the screen
    ccAuto: true, ccWidth: 100, ccFs: 40, ccLines: 3, ccMode: "auto", ccWpm: 150, ccFullscreen: true, ccAutoNext: false,
  };
  // the keys Export… shows; "Reset to recommended" / "Save as my default" act on exactly these
  const EXPORT_KEYS = Object.keys(DEFAULTS).filter((k) => /^(logo(?!Bust)|voice|music|export)/.test(k));
  const LS = "khordegir_studio_prefs";
  let prefs = load();
  let beats = [], meta = {}, state = null, live = null, skew = 0, startedAt = Date.now() / 1000;
  let reader = null; // Read aloud (practice): { beat, token, timer, once } while the computer is reading
  window.studio = { ready: false, beat: 0, rec: null, prefs: () => prefs, lastTake: null, errors: [], session: null };
  window.studio.beatAt = (n) => beats[n - 1] || null;
  // the beats' spoken text, in order (the Camera panel's Smart camera reads the script for hooks, key lines and dates)
  window.studio.beatTexts = () => beats.map((b) => (b && b.say) || "");
  window.studio.savePrefs = (apply) => save(apply); // camera-close.js keeps its strip settings with the rest
  // Upload-only mode (View menu, or offered while only uploads run): the Studio pauses itself — see "upload-only mode"
  const power = { on: false, since: 0 };
  let vibe = null; // the vibe music player (set up with its controls below); applyPrefs() may run before that line
  // Desktop app (desktop/ — Electron): the stage is recorded by a native NVENC recorder instead of the share picker +
  // canvas + MediaRecorder. Same takes, same beat sidecar, same flags; only the capture path changes.
  const desk = window.khordegirDesktop || null;
  let deskCaps = null;
  const nativeRec = () => !!(desk && deskCaps && deskCaps.ok) && prefs.source !== "window";
  // which project the stage that is being recorded really shows (the take's picture): the Studio's own stage frame
  // (tab capture) exposes it like every stage page; the desktop recorder confirms its off-screen stage's (api >= 2)
  const samePath = (a, b) => !!a && !!b && String(a).replace(/[\\/]+$/, "") === String(b).replace(/[\\/]+$/, "");
  const baseName = (p) => String(p || "").split(/[\\/]/).filter(Boolean).pop() || "";
  function stageFrameProject() {
    try { const w = $("stageFrame").contentWindow; return String((w && w.liveStage && w.liveStage.project) || ""); } catch (_) { return ""; }
  }
  async function waitStageProject(ms) { // the stage frame loads its beats right after the page: give it a moment
    const until = performance.now() + ms;
    for (;;) {
      const p = stageFrameProject();
      if (p || performance.now() >= until) return p;
      await new Promise((r) => setTimeout(r, 100));
    }
  }

  function load(from) {
    let p = from;
    if (!p) { try { p = JSON.parse(localStorage.getItem(LS) || "{}") || {}; } catch (_) { p = {}; } }
    p = Object.assign({}, p);
    if (!p.perfV && p.mbps === 12) p.mbps = 0; // the old fixed 12 Mbps default → Auto (sized to the quality)
    // Export → Quality: the earlier defaults ("high", then "upload") → Smallest upload, once; a level chosen since stays
    if ((!p.exportQualityV && p.exportQuality === "high") || ((p.exportQualityV || 0) < 2 && p.exportQuality === "upload")) p.exportQuality = "smallest";
    // saved before Smart mix: a level / duck moved off the old defaults (or the sleep bed) keeps its manual mix —
    // the same rule as music.auto_from_prefs on the server
    if (p.musicAuto === undefined && Object.keys(p).length) {
      const moved = (k, d) => p[k] !== undefined && p[k] !== null && Math.abs(+p[k] - d) > 0.05;
      if (moved("musicLevel", -14) || moved("musicDuck", 9) || String(p.musicTracks || "").trim().toLowerCase() === "sleep") p.musicAuto = false;
    }
    // one "clean" switch before the three separate ones: a saved "on" turns all three on, once
    if (p.clean === true && p.micEc === undefined && p.micNs === undefined && p.micAgc === undefined) Object.assign(p, { micEc: true, micNs: true, micAgc: true });
    // defaults fill only what is missing — a value you set is never replaced
    return Object.assign({}, DEFAULTS, p, { keys: Object.assign({}, DEFAULTS.keys, p.keys || {}), perfV: 1, exportQualityV: 2 });
  }
  // Every change: the localStorage cache at once, the server store (the truth) a moment later — one write per burst.
  let saving = Promise.resolve(), saveTimer = 0;
  // Per-project View + prompter settings (View → "Remember view & prompter for this project only"): while on, these
  // keys are this project's own (~/.khordegir/project-prefs.json) and the global prefs keep your defaults for them.
  const PROJECT_KEYS = ["layout", "split", "topH", "mirror", "nextLine", "thumb", "dictTap", "dictLine", "labels", "visualsOff", "fs", "font", "lh", "readRate", "readGap", "readStop"];
  let projOn = false, globalView = {}, projSent = "";
  const pick = (o, keys) => Object.fromEntries(keys.filter((k) => k in o).map((k) => [k, JSON.parse(JSON.stringify(o[k]))]));
  function globalBody() { return projOn ? Object.assign({}, prefs, globalView) : prefs; } // what the global store gets
  function pushProject(force) {
    if (!projOn && !force) return Promise.resolve();
    const view = projOn ? pick(prefs, PROJECT_KEYS) : {};
    const body = JSON.stringify({ view });
    if (body === projSent && !force) return Promise.resolve();
    projSent = body;
    // chained with the global writes: the server always gets them in the order they were made
    saving = saving.then(() => fetch("/live/prefs/project", { method: "POST", headers: { "Content-Type": "application/json" }, body })).catch(() => {});
    return saving;
  }
  function cache() { prefs.savedAt = Date.now() / 1000; if (!projOn) globalView = pick(prefs, PROJECT_KEYS); try { localStorage.setItem(LS, JSON.stringify(globalBody())); } catch (_) {} }
  function push() {
    clearTimeout(saveTimer); saveTimer = 0;
    pushProject();
    const body = JSON.stringify(globalBody());
    // chained: writes reach the server in order; tools (Finish, Export…) wait for the last one
    saving = saving.then(() => fetch("/live/prefs", { method: "POST", headers: { "Content-Type": "application/json" }, body })).catch(() => {});
    return saving;
  }
  function save(sync = true) {
    cache();
    if (sync) { clearTimeout(saveTimer); saveTimer = setTimeout(push, 250); }
    applyPrefs();
  }
  const saveSoon = () => { cache(); clearTimeout(saveTimer); saveTimer = setTimeout(push, 400); };
  window.studio.savePrefs = saveSoon; // Presenter Studio's Camera panel (presenter/camera-panel.js) keeps prefs.presenter
  function flushSave() { return saveTimer ? push() : saving; }
  // closing the window / reloading: the pending write must still reach the server
  window.addEventListener("pagehide", () => {
    if (!saveTimer) return;
    clearTimeout(saveTimer); saveTimer = 0;
    try { navigator.sendBeacon("/live/prefs", new Blob([JSON.stringify(globalBody())], { type: "application/json" })); } catch (_) {}
    if (projOn) { try { navigator.sendBeacon("/live/prefs/project", new Blob([JSON.stringify({ view: pick(prefs, PROJECT_KEYS) })], { type: "application/json" })); } catch (_) {} }
  });
  const keyList = (s) => String(s || "").split(",").map((k) => (k.trim() === "Space" || k === " " ? " " : k.trim())).filter((k, i, a) => k || (a.length === 1 && false));
  // "Prompter above stage": the script's share of the window height (Preferences → Prompter → Prompter height), 20–60 %
  const topHeight = (v) => (Number.isFinite(+v) && +v > 0 ? Math.max(20, Math.min(60, Math.round(+v))) : 38);
  const keyIs = (ev, name) => keyList(prefs.keys[name]).includes(ev.key);

  function applyPrefs() {
    const r = document.documentElement.style;
    r.setProperty("--fs", prefs.fs + "px"); r.setProperty("--lh", prefs.lh); r.setProperty("--font", prefs.font);
    r.setProperty("--split", prefs.split + "%");
    r.setProperty("--toph", topHeight(prefs.topH) + "%");
    // the prompter's own colours (Fonts & colours): kept as you picked them; the defaults follow the theme (theme.css)
    const ownColours = [["fg", "--p-fg"], ["bg", "--p-bg"], ["acc", "--p-acc"]].some(([k]) => String(prefs[k]).toLowerCase() !== DEFAULTS[k]);
    [["fg", "--p-fg"], ["bg", "--p-bg"], ["acc", "--p-acc"]].forEach(([k, v]) => { if (ownColours) r.setProperty(v, prefs[k]); else r.removeProperty(v); });
    if (window.KhordegirTheme) window.KhordegirTheme.set({ theme: prefs.theme, prompterDark: prefs.prompterAlwaysDark === true });
    document.body.classList.toggle("mirror", !!prefs.mirror);
    document.body.classList.toggle("no-nextline", !prefs.nextLine);
    if (window.studio && window.studio.fitPrompter) window.studio.fitPrompter();
    ["side", "stack", "stage", "prompter", "top"].forEach((l) => document.body.classList.toggle("layout-" + l, prefs.layout === l));
    $("nextThumb").hidden = !prefs.thumb;
    if (prefs.thumb && !prefs.visualsOff && !power.on && !$("thNext").src) $("thNext").src = "/stage?thumb=1&offset=1";
    if ((!prefs.thumb || power.on) && $("thNext").getAttribute("src")) $("thNext").removeAttribute("src"); // not shown: no page, no work
    document.body.classList.toggle("no-flags", !prefs.flags); $("mFlags").checked = !!prefs.flags;
    if (typeof renderFlags === "function" && window.studio.ready) renderFlags();
    $("mLogo").checked = !!prefs.logo; $("mVoice").checked = !!prefs.voice; $("mMusic").checked = !!prefs.music;
    if (window.KhBranding) window.KhBranding.show();
    if (window.KhNaturalLook) window.KhNaturalLook.show();
    if ($("mProjView")) $("mProjView").checked = projOn;
    if ($("pProjView")) { $("pProjView").checked = projOn; }
    if ($("mMonitor")) $("mMonitor").checked = !!prefs.monitor;
    if ($("mReadyBeforeTake")) $("mReadyBeforeTake").checked = !!prefs.readyBeforeTake;
    $("mMirror").checked = !!prefs.mirror; $("mThumb").checked = !!prefs.thumb; $("mNextLine").checked = !!prefs.nextLine; $("mWebcam").checked = !!prefs.cam;
    $("mDictTap").checked = prefs.dictTap !== false; $("mDictLine").checked = !!prefs.dictLine; $("mDictSpeak").checked = !!prefs.dictSpeak; $("mLensCue").checked = prefs.lensCue !== false;
    if (window.KhordegirDict) window.KhordegirDict.apply(prefs);
    document.querySelectorAll('input[name=mlayout]').forEach((i) => { i.checked = i.value === prefs.layout; });
    document.querySelectorAll('input[name=msrc]').forEach((i) => { i.checked = i.value === prefs.source; });
    const custom = {};
    ["next", "prev", "blank"].forEach((a) => { const l = keyList(prefs.keys[a]); if (l.length) custom[a] = l; });
    if (window.KhordegirLive && KhordegirLive.setBindings) KhordegirLive.setBindings(Object.keys(custom).length ? custom : null);
    const sf = $("stageFrame");
    document.body.classList.toggle("visuals-off", !!prefs.visualsOff); $("mVisualsOff").checked = !!prefs.visualsOff; voChip();
    if ($("pVisualsOff")) $("pVisualsOff").checked = !!prefs.visualsOff;
    if (typeof vibeApply === "function") vibeApply();
    if (prefs.visualsOff) { $("nextThumb").hidden = true; if ($("thNext").getAttribute("src")) $("thNext").removeAttribute("src"); }
    // Upload-only mode unloads the stage page: no WebGL / canvas / animation loop runs at all until Resume app
    const want = prefs.visualsOff || power.on ? "about:blank" : "/stage?studio=1" + (prefs.sfx ? "" : "&mute=1") + (prefs.labels ? "&labels=1" : "")
      + (recSource() === "voice" ? "&lite=1" : "");
    $("mLabels").checked = !!prefs.labels;
    if ($("mLowPower")) { $("mLowPower").checked = !!prefs.lowPower; $("mLowPowerAuto").checked = prefs.lowPowerAuto !== false; }
    if ($("mAutoUpdate")) $("mAutoUpdate").checked = prefs.autoUpdate !== false;
    if (sf.getAttribute("src") !== want) sf.setAttribute("src", want);
    requestAnimationFrame(fit);
    previewConfig();
  }

  // ---------------------------------------------------------------- preview budget (CPU while recording)
  // The embedded stage is a PREVIEW: the desktop app records its own off-screen 1920x1080 stage, a voice take records
  // no picture, and Export renders every scene again at full quality. So the preview draws only what is useful: at most
  // 30 fps (the export's rate), 24 fps with ambient drift at 12 fps in Low-power preview, and nothing at all while the
  // window is hidden/minimised or the stage is not on screen. The one exception: the browser recorder's tab/window
  // capture films THIS preview, so while such a capture is live it draws every frame, exactly as before.
  let winHidden = false, onBattery = false;
  const lowPowerOn = () => !!prefs.lowPower || (prefs.lowPowerAuto !== false && onBattery);
  const previewFilmed = () => { try { return !!(devs && devs.display && streamAlive(devs.display)); } catch (_) { return false; } };
  function previewConfig() { try { sendPreviewConfig(); } catch (_) { /* early in boot (before quality/devices exist): the frame's load event sends it */ } }
  function sendPreviewConfig() {
    const sf = $("stageFrame"), w = sf && sf.contentWindow;
    if (!w || prefs.visualsOff) return;
    const filmed = previewFilmed(), low = lowPowerOn() && !filmed;
    const shown = prefs.layout !== "prompter" && !winHidden;
    const cfg = filmed ? { fps: 0, ambientFps: 0, paused: false, lite: false } // filmed: exactly as before, every frame
      : { fps: low ? 24 : 30, ambientFps: low ? 12 : 0, paused: !shown, lite: low };
    window.studio.preview = Object.assign({ low, filmed }, cfg);
    try { w.postMessage(Object.assign({ cmd: "previewConfig" }, cfg), "*"); } catch (_) {}
  }
  window.studio.previewConfig = previewConfig;
  $("stageFrame").addEventListener("load", () => {
    previewConfig();
    // stage sound effects follow Preferences → Recording → Sound output device (same origin; the stage engine is untouched)
    try { if (window.KhordegirSound && KhordegirSound.installFrame) KhordegirSound.installFrame($("stageFrame").contentWindow); } catch (_) {}
  });
  let deskHidden = false; // desktop app: minimised/hidden (its page never reports hidden: background throttling is off)
  document.addEventListener("visibilitychange", () => { winHidden = document.hidden || deskHidden; previewConfig(); });
  if (window.khordegirDesktop && window.khordegirDesktop.onWindowState) {
    window.khordegirDesktop.onWindowState((visible) => { deskHidden = !visible; winHidden = document.hidden || deskHidden; previewConfig(); });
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

  // ---------------------------------------------------------------- prompter auto-fit: the whole beat always stays on screen
  // The chosen text size (View → bigger / smaller) is the most it ever uses; when a long beat or a small window would push
  // text out of view, the prompter shrinks it just enough to fit (never below 18 px), and grows back on the next shorter beat.
  let fitQueued = 0, fitting = false;
  function fitPrompter() {
    fitQueued = 0;
    const read = $("read"); if (!read || !read.clientHeight || fitting) return;
    fitting = true;
    try {
      read.style.removeProperty("--fs");
      const want = +prefs.fs || 52, min = Math.min(18, want);
      const fits = () => read.scrollHeight <= read.clientHeight + 1 && read.scrollWidth <= read.clientWidth + 1;
      if (fits()) { read.classList.remove("fitted"); return; }
      let lo = min, hi = want;
      for (let i = 0; i < 8 && hi - lo > 0.5; i++) {
        const mid = (lo + hi) / 2;
        read.style.setProperty("--fs", mid + "px");
        if (fits()) lo = mid; else hi = mid;
      }
      read.style.setProperty("--fs", Math.floor(lo) + "px");
      read.classList.add("fitted"); read.scrollTop = 0;
    } finally { fitting = false; }
  }
  const queueFit = () => { if (!fitQueued) fitQueued = requestAnimationFrame(fitPrompter); };
  window.studio.fitPrompter = queueFit;
  window.addEventListener("resize", queueFit);
  if (window.ResizeObserver) new ResizeObserver(queueFit).observe($("read"));
  // any new text in the prompter (a new beat, read-aloud highlighting, the Persian line) re-fits it
  if (window.MutationObserver) new MutationObserver(() => { if (!fitting) queueFit(); })
    .observe($("read"), { childList: true, subtree: true, characterData: true });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(queueFit);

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
    const pos = /^(br|bl|tr|tl)$/.test(L.logoPos || "") ? L.logoPos : "br";
    Object.assign(img.style, { width: w + "px", opacity: String(L.logoOpacity),
      left: (box.offsetLeft + (pos[1] === "l" ? m : bw - w - m)) + "px", top: (box.offsetTop + (pos[0] === "t" ? m : bh - h - m)) + "px" });
  }

  // ---------------------------------------------------------------- prompter
  const esc = (t) => String(t).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  // Stage directions in the narration — [pause 1s], [pause 500ms], (pause), [breath], [beat] … — are cues for the
  // speaker, never words: the prompter shows them as small chips, Read aloud waits a pause's length and skips the rest.
  const CUE = /^\[([a-z][a-z \-]{0,20})(?:\s+(\d+(?:\.\d+)?)\s*(ms|s|sec|secs|seconds?)?)?\s*\]$|^\(pause\)$/i;
  function cueOf(tok) {
    const m = CUE.exec(String(tok || "").trim()); if (!m) return null;
    const name = (m[1] || "pause").trim().toLowerCase();
    const n = m[2] != null ? +m[2] : null, ms = n == null ? null : /^ms$/i.test(m[3] || "") ? n : n * 1000;
    const pause = name === "pause" || name === "beat" || name === "silence";
    return { name, pause, ms: pause ? Math.min(10000, ms != null ? ms : 650) : 0, label: tok.trim().replace(/^[\[(]|[\])]$/g, "") };
  }
  const CUE_SPLIT = /(\[[a-z][a-z \-]{0,20}(?:\s+\d+(?:\.\d+)?\s*(?:ms|s|sec|secs|seconds?)?)?\s*\]|\(pause\))/i;
  const cueHtml = (c) => `<span class="pause" title="A cue for you — not read aloud">${c.pause ? "⏸ " : ""}${esc(c.label)}</span>`;
  const fmtSay = (t) => String(t || "").split(CUE_SPLIT).map((p, i) => { const c = i % 2 ? cueOf(p) : null; return c ? cueHtml(c) : esc(p); }).join("") || esc("(no narration — visual beat)");
  const firstLine = (t) => { const m = String(t || "").match(/^.*?[.!?](\s|$)/); return (m ? m[0] : String(t || "")).replace(/\(pause\)/gi, "").trim(); };
  let lastCue = null;
  // another window switched the project (File → Open project there, or the desktop app restarted the server on the same
  // port): this page still holds the old project's beats, session and timeline — confirm with the server, then reload
  let projectCheck = false;
  async function projectChanged(s) {
    if (projectCheck || !s.project || !meta.project || s.project === meta.project) return;
    projectCheck = true;
    try {
      const m = await (await fetch("/live/meta", { cache: "no-store" })).json();
      if (m.project && m.project !== meta.project) {
        if (rec) { setStatus(`Another project (${m.name || m.project}) was opened while recording — stop, then reload the Studio`, true); return; }
        await flushSave(); location.reload(); return;
      }
    } catch (_) { /* server unreachable: keep going */ }
    projectCheck = false;
  }
  function render(s, info) {
    if (s.project && meta.project && s.project !== meta.project) { projectChanged(s); return; }
    const prevBeat = state ? state.beat : null, prevBlank = state ? state.blank : null;
    const cue = s.cue || { n: 0, kind: "" };
    const fireCue = lastCue !== null && cue.n !== lastCue ? cue.kind : ""; lastCue = cue.n;
    state = s; startedAt = s.startedAt; skew = s.now ? Date.now() / 1000 - s.now : skew;
    const b = beats[s.beat - 1]; if (!b) return;
    const nb = beats[s.beat];
    $("beatNo").textContent = `${s.beat} / ${s.total}`;
    $("chapter").textContent = [b.chapter, b.note ? `📝 ${b.note}` : ""].filter(Boolean).join("  ·  "); // note = writer-only, never on video
    if (!(reader && reader.beat === s.beat)) $("now").innerHTML = fmtSay(b.say);
    if (window.KhLensCue) window.KhLensCue.onBeat(b, s.beat);   // eye contact on the hook lines
    if (window.KhCamClose && s.beat !== prevBeat) window.KhCamClose.onBeat(b, s.beat); // the camera-close strip follows the beat
    $("next").textContent = nb ? firstLine(nb.say) || "(visual beat)" : "— end —";
    document.body.classList.toggle("is-blank", !!s.blank);
    $("read").scrollTop = 0;
    window.studio.beat = s.beat;
    document.title = `studio ${s.beat}/${s.total} · ${meta.title || ""}`;
    if (rec && (s.beat !== prevBeat || !!s.blank !== !!prevBlank)) rec.mark(s, info && info.pressedAt);
    // Preferences → "Flag every beat": each step forward marks everything before it as good
    if (rec && rec.seg != null && prefs.flags && prefs.autoFlag && prevBeat != null && s.beat > prevBeat && rec.mr.state !== "inactive") {
      if (makeFlag(rec.seg, +rec.clock().toFixed(3), s.beat, !!s.blank, "auto").isNew) saveSession();
    }
    if (fireCue === "flag") addFlag(); else if (fireCue === "retake") retakeBeat(); // from the phone prompter / another window
    markBeatList();
    // reading aloud: a new slide (by the reader, a key, the phone) is read from its start once its entrance has begun
    if (reader && s.beat !== reader.beat) { clearTimeout(reader.timer); window.speechSynthesis.cancel(); reader.beat = s.beat; reader.timer = setTimeout(readBeat, 250); }
  }
  // 4 Hz keeps the seconds honest; the DOM is only touched when the text changes (once a second), so the page repaints
  // once a second instead of four times
  let timerTxt = "", recTxt = "";
  setInterval(() => {
    if (document.hidden || power.on) return;
    const t = mmss(Math.max(0, Math.floor(Date.now() / 1000 - skew - startedAt)));
    if (t !== timerTxt) { $("timer").textContent = t; timerTxt = t; }
    if (rec) { const r = mmss(Math.floor(rec.clock())); if (r !== recTxt) { $("recTime").textContent = r; recTxt = r; } } else recTxt = "";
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
  const meter = { peakDb: -120, holdDb: -120, holdAt: 0, clipAt: -1e9, last: 0, maxDb: -120, clips: 0 };
  window.studio.meter = meter;
  window.studio.micStream = () => meterStream; // the live mic (camera-close.js reads its level / words from it, never writes)
  function meterOn(stream) {
    meterOff();
    if (!stream || !stream.getAudioTracks().length) return;
    // "playback" latency: the meter needs no low-latency audio thread, and a relaxed one leaves the CPU to the recorder
    try { meterCtx = meterCtx || new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "playback" }); }
    catch (_) { meterCtx = meterCtx || new (window.AudioContext || window.webkitAudioContext)(); }
    if (meterCtx.state === "suspended") meterCtx.resume().catch(() => {});
    meterSrc = meterCtx.createMediaStreamSource(stream); meterStream = stream;
    const an = meterCtx.createAnalyser(); an.fftSize = meterCtx.sampleRate > 50000 ? 8192 : 4096; meterSrc.connect(an);
    an.smoothingTimeConstant = 0; // only the spectrum read below uses it (the echo guard); the level read is time-domain
    const spec = new Float32Array(an.frequencyBinCount), echo = window.KhordegirVibeEcho;
    const guard = echo ? echo.createGuard() : null; let micBands = null;
    window.studio.echoGuard = guard;
    const buf = new Float32Array(an.fftSize), fill = $("meterFill"), rmsBar = $("meterRms"), hold = $("meterHold"), box = $("meter");
    // Auto channel: a stereo input whose side is not known yet — listen to each side until the voice shows where it is
    const mt = stream.getAudioTracks()[0], mlabel = micLabelOf(stream), two = mt && (mt.getSettings().channelCount || 1) > 1;
    let sideAn = null, sideFrames = [], sideTick = 0;
    if (two && prefs.micChannel === "auto" && !autoSideOf(mlabel) && window.KhRawVoice) {
      const sp = meterCtx.createChannelSplitter(2); meterSrc.connect(sp);
      sideAn = [0, 1].map((i) => { const a = meterCtx.createAnalyser(); a.fftSize = 1024; sp.connect(a, i); return a; });
    }
    const sideBuf = new Float32Array(1024);
    let lastW = "", lastR = "", lastTitleAt = 0;
    Object.assign(meter, { peakDb: -120, holdDb: -120, holdAt: 0, last: performance.now() });
    const tick = () => {
      if (document.hidden) return;
      an.getFloatTimeDomainData(buf); // one read gives both the level and the peak
      let sum = 0, peak = 0;
      for (let i = 0; i < buf.length; i += 1) { const v = buf[i]; sum += v * v; const a = v < 0 ? -v : v; if (a > peak) peak = a; }
      const db = 20 * Math.log10(Math.sqrt(sum / buf.length) + 1e-6), pdb = 20 * Math.log10(peak + 1e-6);
      const now = performance.now(), dt = Math.min(0.5, (now - meter.last) / 1000); meter.last = now;
      // Vibe music self-detection (vibe-echo.js): the mic spectrum vs the music the player is sending out right now.
      // Only the part that is NOT the music counts — for the ducking and for the bar. Clip warnings stay raw.
      let vdb = db, vpdb = pdb, speaking;
      const ref = vibe && vibe.refBands ? vibe.refBands() : null;
      if (guard && ref) {
        an.getFloatFrequencyData(spec);
        micBands = echo.bandPowers(spec, meterCtx.sampleRate, an.fftSize, micBands);
        const g = guard.update(micBands, ref, db, dt);
        const off = 10 * Math.log10(Math.max(g.fraction, 1e-12));
        vdb = db + off; vpdb = pdb + off; speaking = g.speaking;
      } else if (guard && guard.last && guard.last.music) guard.update(new Float64Array(echo.BANDS), null, db, dt); // music stopped: forget the history
      meter.voiceDb = vdb;
      if (sideAn && (sideTick += 1) % 2 === 0) {
        const lv = sideAn.map((a) => { a.getFloatTimeDomainData(sideBuf); let q = 0; for (let i = 0; i < sideBuf.length; i += 1) q += sideBuf[i] * sideBuf[i]; return Math.sqrt(q / sideBuf.length); });
        sideFrames.push({ l: lv[0], r: lv[1] }); if (sideFrames.length > 300) sideFrames.shift();
        const sd = window.KhRawVoice.detectSide(sideFrames, 40);
        if (sd) { sideAn = null; if (rec) rememberSide(mlabel, sd, "heard on the meter; this take's lossless voice uses it too"); else rememberSide(mlabel, sd, "heard on the meter"); }
      }
      meter.peakDb = Math.max(vpdb, meter.peakDb - 24 * dt);
      if (vpdb >= meter.holdDb || now - meter.holdAt > 1500) { meter.holdDb = vpdb; meter.holdAt = now; }
      if (peak >= 0.985) { meter.clipAt = now; meter.clips += 1; }
      meter.maxDb = Math.max(meter.maxDb, pdb);
      const w = meterPos(meter.peakDb).toFixed(0) + "%", r = meterPos(vdb).toFixed(0) + "%";
      if (w !== lastW) { fill.style.width = w; lastW = w; }
      if (r !== lastR) { rmsBar.style.width = r; lastR = r; }
      const clipped = now - meter.clipAt < 2000;
      hold.style.left = `calc(${meterPos(meter.holdDb).toFixed(1)}% - 2px)`;
      hold.classList.toggle("on", meter.holdDb > METER_FLOOR); hold.classList.toggle("clip", clipped);
      box.classList.toggle("clip", clipped);
      if (now - lastTitleAt > 500) {
        box.title = `microphone: peak ${vpdb.toFixed(0)} dBFS · level ${vdb.toFixed(0)} dBFS${ref ? " (vibe music filtered out)" : ""}${clipped ? " · CLIPPED" : ""} — aim for peaks in the green band (-12 to -6 dBFS)`;
        lastTitleAt = now;
      }
      levelWatch(peak, vdb, pdb); // the voice level (music filtered out); clips use the raw peak
      if (vibe && prefs.vibeDuck) vibe.voice(vdb, speaking); // dips while YOU speak — the music the mic hears is ignored
      // the mic guard: how loud the MUSIC is in the microphone (the mic level × the music's share of it, from the echo
      // guard), smoothed; above the ceiling the player takes the music down until the mic hears it below it again
      if (vibe && vibe.guard && prefs.vibeGuard && guard && ref && guard.last && guard.last.music && !speaking) {
        const mdb = db + 10 * Math.log10(Math.max(1 - guard.last.fraction, 1e-12));
        meter.musicDb = meter.musicDb == null || mdb > meter.musicDb ? mdb : meter.musicDb + (mdb - meter.musicDb) * Math.min(1, dt / 0.6);
        vibe.guard(meter.musicDb, Number.isFinite(+prefs.vibeGuardDb) ? +prefs.vibeGuardDb : -50, dt);
      } else if (!ref) meter.musicDb = null;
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
  // Ready to record? (ready-check.js) listens through this same meter: started for the check when nothing runs it
  window.studio.meterRunning = () => !!meterSrc;
  window.studio.startTestMic = async () => { if (meterSrc) return; testStream = await micStream(); meterOn(testStream); };
  window.studio.stopTestMic = () => { if (!testStream || rec) return; testStream.getTracks().forEach((t) => t.stop()); testStream = null; meterOff(); };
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
  const micProc = () => ({ ec: !!prefs.micEc, ns: !!prefs.micNs, agc: !!prefs.micAgc });
  function micConstraints(channels, deviceId) {
    const pr = micProc(), id = deviceId === undefined ? prefs.mic : deviceId;
    return { deviceId: id ? { exact: id } : undefined, echoCancellation: pr.ec, noiseSuppression: pr.ns, autoGainControl: pr.agc,
      voiceIsolation: false, channelCount: { ideal: channels } };
  }
  // Auto: which side of a stereo input carries the voice, learned per microphone (meter / test / the take's raw voice)
  const autoSide = (label) => (prefs.micChannel === "auto" && label && prefs.micSides && prefs.micSides[label]) || "";
  const chosenSide = (label) => (prefs.micChannel === "left" || prefs.micChannel === "right" ? prefs.micChannel : autoSide(label));
  // the saved mic by id; an id that is gone (unplugged, renamed by the system) → the same mic by name → the default
  async function micRaw(channels) {
    try { return await navigator.mediaDevices.getUserMedia({ audio: micConstraints(channels) }); }
    catch (e) {
      if (!prefs.mic || !/Overconstrained|NotFound|NotReadable/.test(e.name || "")) throw e;
      let id = "";
      try { const d = (await navigator.mediaDevices.enumerateDevices()).find((x) => x.kind === "audioinput" && x.label && x.label === prefs.micLabel); id = d ? d.deviceId : ""; } catch (_) {}
      const st = await navigator.mediaDevices.getUserMedia({ audio: micConstraints(channels, id) });
      const lbl = (st.getAudioTracks()[0] || {}).label || "";
      if (id) { prefs.mic = id; save(); setStatus(`Microphone "${lbl}" found again under a new id — using it`); }
      else setStatus(`⚠ The saved microphone "${prefs.micLabel || "?"}" is not connected — using the system default (${lbl || "unnamed"}). Preferences → Recording → Microphone`, "warn");
      return st;
    }
  }
  async function micStream() {
    // Auto asks for both channels: a one-sided interface can only be detected (and the raw voice kept untouched) that way
    const raw = await micRaw(2);
    const at = raw.getAudioTracks()[0];
    raw.micLabel = at ? at.label : "";
    raw.rawTrack = at || null;
    if (at) watchMicEnd(at);
    const sd = chosenSide(raw.micLabel), side = sd === "left" ? 0 : sd === "right" ? 1 : -1;
    if (side < 0 || !at || (at.getSettings().channelCount || 1) < 2) return raw; // mono device: nothing to pick
    return pickChannel(raw, side);
  }
  // a mic unplugged (or taken by the system) during a take: stop and keep what was recorded, never record silence
  function watchMicEnd(at) {
    at.addEventListener("ended", () => {
      if (!rec || !rec.micTrack || rec.micTrack !== at) return;
      const t = rec.clock();
      setStatus(`⚠ The microphone stopped at ${mmss(Math.floor(t))} (unplugged?) — the take is saved up to there. Plug it back in and press R${prefs.flags ? " (or continue from a flag)" : ""}`, true);
      stopRecording(); releaseDevices(true);
    });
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
    out.micLabel = at.label; out.micChannel = side ? "right" : "left"; out.rawTrack = at;
    return out;
  }
  const micLabelOf = (st) => (st && (st.micLabel || (st.getAudioTracks()[0] || {}).label)) || "";
  // Auto found the voice on one side of a stereo input: remember it for this mic (the next takes, the meter and the
  // desktop recorder read that side only). Returns the line for the status bar about the take's raw voice.
  function rememberSide(label, side, why) {
    if (!label || prefs.micChannel !== "auto" || !(side === "left" || side === "right")) return false;
    prefs.micSides = Object.assign({}, prefs.micSides || {}); if (prefs.micSides[label] === side) return false;
    prefs.micSides[label] = side; save();
    if (!rec && devs) releaseDevices(true); // the next take opens the mic on that side
    if (!rec && testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; micStream().then((st) => { testStream = st; meterOn(st); }).catch(() => {}); }
    setStatus(`🎙 Your voice is on the ${side.toUpperCase()} input only (${why}) — Auto now records the ${side} side of "${label}" (no -6 dB mix, no hiss from the empty input)`, "warn");
    return true;
  }
  function learnSide(label, rv) {
    if (!rv) return null;
    if (rv.one_side) rememberSide(label, rv.one_side, "found in the last take");
    if (rv.pending) return { text: "lossless voice: merging into the take…" };
    if (rv.merged) return { text: `lossless voice ✓ (${rv.bits || 24}-bit ${Math.round((rv.rate || 48000) / 100) / 10} kHz FLAC, ${rv.channel === "mix" ? "both channels" : rv.channel === "mono" ? "mono" : rv.channel + " channel"})` };
    return { text: `raw voice kept beside the take (${rv.reason || "not merged"})`, warn: !/webm|compressed/.test(rv.reason || "") };
  }
  async function testMic() {
    try {
      window.studio.phase = "devices-ok";
    previewConfig();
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

  // ---------------------------------------------------------------- Microphone settings (Preferences → Recording → 🎙)
  // Record → Microphone settings… (Alt+M, or a click on the footer meter). The picker, a live peak + RMS meter with a
  // clip light and a level coach, a 5 s record-and-play-back test, the room-noise sound check, the channel, the format
  // and each browser processing switch — remembered per microphone (prefs.micDevices[label]).
  const MIC_TARGET = [-12, -6];
  // pure (tests): what to tell the speaker about a level. peak / noise in dBFS; clip = clipped recently
  function micCoach(peak, noise, clip) {
    if (clip || peak > -1) return { level: "clip", text: "🔴 Clipping — lower the input gain (or move the mic a little further away) until your loudest words peak around -6 dBFS" };
    if (peak <= -60) return { level: "silent", text: "No sound — is the mic muted, or is it the wrong device?" };
    if (peak < -40) return { level: "waiting", text: `Listening — talk as loud as you will on the recording${noise != null ? ` (room now ≈ ${Math.round(noise)} dBFS)` : ""}.` };
    const noisy = noise != null && noise > -50, snr = noise != null ? peak - noise : 99;
    const room = noisy ? ` The room is noisy (floor ${Math.round(noise)} dBFS) — close a window, stop fans, or get the mic closer.` : "";
    if (peak < -24) return { level: "quiet", text: `🟠 Too quiet (peaks ${Math.round(peak)} dBFS) — raise the mic gain or move the lav closer (one hand below the chin). Target: loudest words -12 to -6 dBFS.${room}` };
    if (peak < MIC_TARGET[0] - 6) return { level: "low", text: `🟡 A little low (peaks ${Math.round(peak)} dBFS) — usable; a bit more gain gives the cleaner signal.${room}` };
    if (peak < MIC_TARGET[0]) return { level: "ok", text: `🟢 Good (peaks ${Math.round(peak)} dBFS) — just under the target band.${room}` };
    if (peak <= MIC_TARGET[1]) return { level: "good", text: `🟢 Perfect level (peaks ${Math.round(peak)} dBFS, in the -12…-6 band).${room || (snr > 45 ? " Quiet room ✓" : "")}` };
    return { level: "hot", text: `🟠 Hot (peaks ${Math.round(peak)} dBFS) — a laugh or a loud word will clip; lower the gain a little.${room}` };
  }
  window.studio.micCoach = micCoach;
  const micSelLabel = () => { const o = $("pMic").selectedOptions && $("pMic").selectedOptions[0]; return o && o.value ? (o.dataset.label || o.textContent || "") : ""; };
  function micFillProc(p) { $("pMicEc").checked = !!p.micEc; $("pMicNs").checked = !!p.micNs; $("pMicAgc").checked = !!p.micAgc; }
  function micProcFromForm() { const ec = $("pMicEc").checked, ns = $("pMicNs").checked, agc = $("pMicAgc").checked; return { micEc: ec, micNs: ns, micAgc: agc, clean: ec || ns || agc }; }
  // per microphone: channel + processing follow the mic you pick
  function rememberDevice(label) {
    if (!label) return;
    prefs.micDevices = Object.assign({}, prefs.micDevices || {}, { [label]: { channel: prefs.micChannel, ec: !!prefs.micEc, ns: !!prefs.micNs, agc: !!prefs.micAgc } });
    save();
  }
  $("pMic").addEventListener("change", () => {
    const d = (prefs.micDevices || {})[micSelLabel()];
    if (d) { $("pMicChannel").value = d.channel || "auto"; micFillProc({ micEc: d.ec, micNs: d.ns, micAgc: d.agc }); $("micCoach").textContent = `Settings remembered for "${micSelLabel()}" loaded.`; }
    if (micLive) micListen(true);
  });
  ["pMicEc", "pMicNs", "pMicAgc", "pMicChannel"].forEach((id) => $(id).addEventListener("change", () => { if (micLive) micListen(true); }));
  // the dialog's own live meter: the mic picked in the dialog, with the dialog's processing switches
  let micLive = null;
  function micLiveStop() {
    if (!micLive) return;
    clearInterval(micLive.timer); try { micLive.ctx.close(); } catch (_) {}
    micLive.stream.getTracks().forEach((t) => t.stop()); micLive = null;
    $("micListen").textContent = "🎙 Listen"; $("mmPeak").style.width = "0"; $("mmRms").style.width = "0"; $("mmClip").classList.remove("on"); $("mmVal").textContent = "—";
  }
  async function micOpen(id) {
    const pr = micProcFromForm();
    return navigator.mediaDevices.getUserMedia({ audio: { deviceId: id ? { exact: id } : undefined, echoCancellation: pr.micEc, noiseSuppression: pr.micNs,
      autoGainControl: pr.micAgc, voiceIsolation: false, channelCount: { ideal: 2 } } });
  }
  async function micListen(restart) {
    if (micLive && !restart) { micLiveStop(); return; }
    micLiveStop();
    if (rec) { $("micCoach").textContent = "Recording — the footer meter shows the level of the take."; return; }
    let stream;
    try { stream = await micOpen($("pMic").value); }
    catch (e) { $("micCoach").textContent = "Microphone: " + (e.message || e.name); return; }
    fillDevices(true);
    const at = stream.getAudioTracks()[0], st = at.getSettings(), nc = Math.min(2, st.channelCount || 1);
    const ctx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "playback" });
    const src = ctx.createMediaStreamSource(stream), split = ctx.createChannelSplitter(2);
    const an = [0, 1].slice(0, nc).map(() => { const a = ctx.createAnalyser(); a.fftSize = 2048; return a; });
    src.connect(split); an.forEach((a, i) => split.connect(a, i));
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    const buf = new Float32Array(2048), L = { hold: -120, holdAt: 0, clipAt: -1e9, frames: [], noise: [], peakWin: [] };
    micLive = { stream, ctx, timer: 0, label: at.label, ticks: 0 };
    $("micListen").textContent = "■ Stop listening";
    const pos = (db) => Math.max(0, Math.min(100, ((db + 60) / 60) * 100));
    micLive.timer = setInterval(() => {
      if ((micLive.ticks += 1) <= 4) return; // the first 200 ms of a freshly opened mic can hold a start-up burst
      let peak = 0; const rms = [];
      for (const a of an) { // RMS of the sound only (a DC offset is not noise — the export's high-pass removes it)
        a.getFloatTimeDomainData(buf); let s1 = 0, s2 = 0;
        for (let i = 0; i < buf.length; i += 1) { const v = buf[i]; s1 += v; s2 += v * v; const av = v < 0 ? -v : v; if (av > peak) peak = av; }
        const m = s1 / buf.length; rms.push(Math.sqrt(Math.max(0, s2 / buf.length - m * m)));
      }
      const chosen = $("pMicChannel").value, useR = chosen === "right" || (chosen === "auto" && autoSideOf(at.label) === "right");
      const r = nc > 1 ? (chosen === "left" || (chosen === "auto" && autoSideOf(at.label) === "left") ? rms[0] : useR ? rms[1] : Math.max(rms[0], rms[1])) : rms[0];
      const pdb = 20 * Math.log10(peak + 1e-9), rdb = 20 * Math.log10(r + 1e-9), now = performance.now();
      if (pdb > L.hold || now - L.holdAt > 1500) { L.hold = pdb; L.holdAt = now; }
      if (peak >= 0.985) L.clipAt = now;
      L.peakWin.push(pdb); if (L.peakWin.length > 60) L.peakWin.shift(); // ~3 s
      L.noise.push(rdb); if (L.noise.length > 200) L.noise.shift();
      $("mmPeak").style.width = pos(pdb) + "%"; $("mmRms").style.width = pos(rdb) + "%"; $("mmHold").style.left = `calc(${pos(L.hold)}% - 1px)`;
      $("mmClip").classList.toggle("on", now - L.clipAt < 2000);
      $("mmVal").textContent = `peak ${pdb.toFixed(0)} · RMS ${rdb.toFixed(0)} dBFS`;
      const sorted = L.noise.slice().sort((a, b) => a - b), floor = sorted.length > 40 ? sorted[Math.floor(sorted.length * 0.1)] : null;
      const top = Math.max(...L.peakWin);
      $("micCoach").textContent = micCoach(top, floor, now - L.clipAt < 2000).text;
      if (nc > 1 && chosen === "auto" && !autoSideOf(at.label)) {
        L.frames.push({ l: rms[0], r: rms[1] }); if (L.frames.length > 400) L.frames.shift();
        const side = window.KhRawVoice ? window.KhRawVoice.detectSide(L.frames, 30) : "";
        if (side) rememberSide(at.label, side, "heard while listening");
      }
    }, 50);
  }
  const autoSideOf = (label) => (label && prefs.micSides && prefs.micSides[label]) || "";
  $("micListen").onclick = () => micListen();
  $("dlgPrefs").addEventListener("close", () => { micLiveStop(); micTestStop(); });
  // ⏺ Test: 5 s exactly as a take records it (raw), then played back, with the level, the noise and the input side
  let micTest = null;
  function micTestStop() { if (micTest) { micTest.stop(); micTest = null; } }
  async function micTest5() {
    if (rec) { $("micTestOut").textContent = "Stop the recording first."; return; }
    if (micTest) { micTestStop(); return; }
    micLiveStop();
    let stream, ctx, node;
    const btn = $("micTest5"), out = $("micTestOut"), secs = window.studio.micTestSeconds || 5;
    try {
      stream = await micOpen($("pMic").value);
      const at = stream.getAudioTracks()[0], st = at.getSettings(), nc = Math.min(2, st.channelCount || 1);
      ctx = new (window.AudioContext || window.webkitAudioContext)(st.sampleRate ? { sampleRate: st.sampleRate } : {});
      await ctx.audioWorklet.addModule("/live_ui/raw-voice-worklet.js?v=20270101a");
      const src = ctx.createMediaStreamSource(stream);
      node = new AudioWorkletNode(ctx, "kh-raw-voice", { channelCount: nc, channelCountMode: "explicit", channelInterpretation: "discrete", outputChannelCount: [1], processorOptions: { channels: nc, batchSec: 0.1 } });
      const mute = ctx.createGain(); mute.gain.value = 0; src.connect(node); node.connect(mute); mute.connect(ctx.destination);
      if (ctx.state === "suspended") await ctx.resume().catch(() => {});
      const want = Math.round(secs * ctx.sampleRate), parts = Array.from({ length: nc }, () => []); let got = 0, cancelled = false;
      micTest = { stop: () => { cancelled = true; } };
      btn.textContent = "■ Stop test";
      await new Promise((resolve) => {
        node.port.onmessage = (e) => {
          const d = e.data || {}; if (!d.chs) return;
          d.chs.forEach((c, i) => parts[i].push(c)); got += d.chs[0].length;
          out.textContent = `Recording… talk now (${Math.max(0, Math.ceil(secs - got / ctx.sampleRate))} s)`;
          if (got >= want || cancelled) resolve();
        };
        const t = setInterval(() => { if (cancelled) { clearInterval(t); resolve(); } }, 100);
      });
      stream.getTracks().forEach((t) => t.stop()); try { src.disconnect(); node.disconnect(); } catch (_) {}
      if (cancelled && got < ctx.sampleRate) { out.textContent = "Test cancelled."; return; }
      const chs = parts.map((list) => { const a = new Float32Array(got); let o = 0; for (const c of list) { a.set(c.subarray(0, Math.min(c.length, got - o)), o); o += c.length; } return a; });
      const fr = Math.round(ctx.sampleRate * 0.02), levels = [], rmsOf = (a, i) => { let s2 = 0; for (let k = i; k < i + fr; k += 1) s2 += a[k] * a[k]; return Math.sqrt(s2 / fr); };
      for (let i = 0; i + fr <= got; i += fr) levels.push({ l: rmsOf(chs[0], i), r: nc > 1 ? rmsOf(chs[1], i) : 0 });
      const side = nc > 1 ? ($("pMicChannel").value === "auto" ? window.KhRawVoice.detectSide(levels, 20) : $("pMicChannel").value) : "";
      const use = side === "right" ? chs[1] : side === "left" || nc < 2 ? chs[0] : chs[0].map((v, i) => (v + chs[1][i]) / 2);
      let peak = 0, clips = 0; for (const v of use) { const a = Math.abs(v); if (a > peak) peak = a; if (a >= 0.985) clips += 1; }
      const fdb = levels.map((f) => 20 * Math.log10((side === "right" ? f.r : side === "left" || nc < 2 ? f.l : Math.max(f.l, f.r)) + 1e-9)).sort((a, b) => a - b);
      const noise = fdb[Math.floor(fdb.length * 0.1)] || -120, pdb = 20 * Math.log10(peak + 1e-9), dc = use.reduce((a, v) => a + v, 0) / use.length;
      const coach = micCoach(pdb, noise, clips > 3);
      const onOne = nc > 1 && (side === "left" || side === "right") && $("pMicChannel").value === "auto";
      out.innerHTML = `<b>${esc(coach.text)}</b><br>peak ${pdb.toFixed(1)} dBFS · noise floor ${noise.toFixed(0)} dBFS · ${Math.round(ctx.sampleRate / 100) / 10} kHz · ${nc === 2 ? (onOne ? `voice on the <b>${side}</b> input only` : "stereo input, voice on both sides") : "mono input"}${Math.abs(dc) > 0.01 ? ` · DC offset ${dc.toFixed(3)} (the export's high-pass removes it)` : ""} — ▶ playing it back…`;
      window.studio.micTestResult = { peak: +pdb.toFixed(1), noise: +noise.toFixed(1), side, channels: nc, rate: ctx.sampleRate, level: coach.level, clips };
      if (onOne) rememberSide(stream.getAudioTracks()[0].label, side, "found by the 5 s test");
      // play back the channel the take will use (headphones or speakers — the mic is closed by now)
      const ab = ctx.createBuffer(1, got, ctx.sampleRate); ab.copyToChannel(use, 0);
      const pb = ctx.createBufferSource(); pb.buffer = ab; pb.connect(ctx.destination);
      await new Promise((resolve) => { pb.onended = resolve; pb.start(); micTest = { stop: () => { try { pb.stop(); } catch (_) {} resolve(); } }; });
      out.innerHTML = out.innerHTML.replace(" — ▶ playing it back…", " — played back ✓");
    } catch (e) {
      out.textContent = "Test failed: " + (e.message || e.name);
      if (stream) stream.getTracks().forEach((t) => t.stop());
    } finally {
      if (ctx) ctx.close().catch(() => {});
      micTest = null; btn.textContent = "⏺ Test: record 5 s & play back";
    }
  }
  $("micTest5").onclick = () => micTest5();
  $("micRoom").onclick = () => { $("dlgPrefs").close(); openSoundCheck(); };
  function micSettings() {
    openPrefs("recording");
    setTimeout(() => { const f = $("micSetup"); if (f && f.scrollIntoView) f.scrollIntoView({ block: "start" }); }, 30);
  }
  window.studio.micSettings = micSettings;
  $("meter").addEventListener("click", () => { if (!rec) micSettings(); });
  if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
    let dt = 0; // a mic plugged in / out: the picker shows it at once
    navigator.mediaDevices.addEventListener("devicechange", () => { clearTimeout(dt); dt = setTimeout(() => fillDevices(true).catch(() => {}), 500); });
  }

  // ---------------------------------------------------------------- Podcast-ready setup (one click)
  // Everything recommended for a podcast at once — and nothing the user did not ask for: Podcast voice on Finish
  // (Podcast preset, every stage Auto, -16 LUFS, true peak -1 dBTP), raw mic (no browser processing), level warnings
  // on, and if background music is on, its ducking on (≥ 6 dB). Music itself stays as it is (on/off, track, level).
  function podcastSettings(p) {
    const o = Object.assign({}, voiceBest(), { voice: true, clean: false, micEc: false, micNs: false, micAgc: false, levelWarn: true });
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
    // native desktop recorder: no page MediaStream exists (ffmpeg records), so there is nothing to sample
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
  async function startRecording(opts) {
    if (rec || window.studio.countingDown) return;
    // Preferences → Recording → "Run Ready check before every take" (off by default): the check opens first and its
    // ● Record now (or Record again while it is open) starts the take; X's automatic retake starts at once
    if (prefs.readyBeforeTake && window.KhReadyCheck && !(opts && opts.retake)) {
      if (window.studio.readyGo || window.KhReadyCheck.isOpen()) { window.studio.readyGo = false; if (window.KhReadyCheck.isOpen()) window.KhReadyCheck.close(); }
      else { window.KhReadyCheck.open(); setStatus("Ready to record? — check the lines, then ● Record now (Record → Run Ready check before every take)"); return; }
    }
    if (reader) readStop(); // the computer's voice must never reach the take
    const src = recSource();
    const cutout = !!(window.KhPresenterPanel && window.KhPresenterPanel.on()) && !prefs.visualsOff;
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
        if (cutout && !nativeRec()) {
          // Presenter Studio: the cutout is drawn inside the stage (the tab capture films it); the take only borrows
          // a clone of the Camera panel's stream for the raw camera file, never a rectangle picture-in-picture
          cam = null;
        } else if (camOn() && !nativeRec()) {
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
    previewConfig();
    if (testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; }
    meterOn(mic);
    meter.clips = 0; meter.maxDb = -120;
    window.studio.recCam = cam || null;   // the live health light (ready-check.js) watches the take's camera
    // the music leads in by the pre-roll / countdown, so that when the take starts it is exactly where it belongs
    const vibeLead = from ? (prefs.preroll > 0 && from.t >= 0.3 ? Math.min(prefs.preroll, from.t) : Math.round(prefs.retakeCountdown)) : Math.round(prefs.countdown);
    vibeOnRecord("start", { from, lead: vibeLead });
    if (from) {
      // put the stage + prompter back on the beat the flag was set on, so the countdown shows the right line
      if (live) { live.go("goto", from.beat); if (state && !!state.blank !== !!from.blank) live.go("blank"); }
      setStatus(`Continuing from ⚑${flagNo(from)} (${mmss(Math.floor(flagAbs(from)))} · beat ${from.beat}) — everything after it is replaced`);
    }
    if (cam) { const v = $("camPreview"); if (v.srcObject !== cam) v.srcObject = cam; v.hidden = false; v.play().catch(() => {}); fit(); }
    // pre-roll (retakes only): hear the last seconds before the flag, then recording starts as it ends
    window.studio.countingDown = true;
    if (window.KhCamClose) window.KhCamClose.onTake("countdown"); // the script docks under the camera before the first word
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
      vibeOnRecord("stop");
      if (window.KhCamClose) window.KhCamClose.onTake("stop");
      setStatus("Recording cancelled"); return;
    }
    window.studio.phase = "compose";
    const nat = nativeRec();
    // the picture must be THIS project's slides: the stage frame recorded by tab capture names its project
    let stageProject = "";
    if (!nat && src === "tab") {
      stageProject = await waitStageProject(8000);
      if (!samePath(stageProject, meta.project)) {
        if (!prefs.keepLive) releaseDevices(true);
        window.studio.retakeChain = false;
        setStatus(stageProject ? `Not recording: the stage shows "${baseName(stageProject)}", not "${meta.name || baseName(meta.project)}" — reload the Studio`
          : "Not recording: the stage has not loaded this project's slides yet — wait a moment (or reload the Studio) and press R again", true);
        return;
      }
    }
    // compose
    let stream;
    const hasVideo = src !== "voice" || !!cam || (nat && camOn());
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
    // what the take hears: the microphone's own tracks, nothing else (the vibe music has no MediaStream at all)
    window.studio.recAudio = { recorded: stream ? stream.getAudioTracks().map((t) => t.id) : [], mic: mic.getAudioTracks().map((t) => t.id), native: nat };
    let mr, mime, enc;
    if (nat) {
      mime = hasVideo ? "video/mp4" : "audio/mp4";
      mr = nativeRecorder({ hasVideo, stage: src !== "voice", mic, mime });
      enc = { label: `native ${deskCaps.encoder || ""}`.trim(), mime, hw: !!deskCaps.gpu };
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
      const r = await fetch("/live/rec/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ext: extFor(mime), name: `${sname}-p${part}`, folder: prefs.folder, project: meta.project || "" }) });
      const j = await r.json(); if (j.ok) take = j;
      else if (j.error) take = { refused: j.error };
      if (take && prefs.flags) {
        if (from) cutAtFlag(from);
        else session = { name: sname, counter: 0, segments: [], flags: [], started: new Date().toISOString() };
        session.counter = part;
        session.segments.push({ name: take.name, duration: null, keep: null });
      }
    } catch (_) { take = null; }
    if (take && take.refused) { // the server has another project open: recording now would mix two projects
      clearInterval(drawTimer); if (!prefs.keepLive) releaseDevices(true); window.studio.retakeChain = false;
      setStatus("Not recording: " + take.refused, true);
      return;
    }
    if (!take && from) setStatus("Studio server not reachable — this take is saved on its own, not continued from the flag", true);
    const local = [];
    let chain = Promise.resolve(), uploadFailed = !take, bytes = 0, sent = 0, seq = 0;
    // crash safety: chunks the server could not take are also kept in IndexedDB (a closed tab / crashed browser keeps
    // them); a journal of the beats so far goes to the server every few seconds (a crashed Studio keeps them)
    const idbKey = (take ? take.name : stampName()) + "@" + Date.now();
    const t0 = { at: performance.now(), pausedAt: 0, paused: 0 };
    rec = {
      mr, mime: mr.mimeType || mime, take, events: [], pauses: [], src, stageProject, stageProjectEnd: "", from: take ? from : null, seg: take && session && prefs.flags ? session.segments.length - 1 : null,
      clock() { const now = t0.pausedAt || performance.now(); return Math.max(0, (now - t0.at - t0.paused) / 1000); },
      // the beat change is stamped at the key press / click (pressedAt), not when the answer arrived: lag between the two
      // (a busy laptop, a slow server) never moves a slide in the export. Clamped to stay in order and never in the future.
      clockAt(at) { if (!(at > 0) || t0.pausedAt) return this.clock(); return Math.max(0, (at - t0.at - t0.paused) / 1000); },
      mark(s, pressedAt) {
        const now = this.clock(), prev = this.events.length ? this.events[this.events.length - 1].t : 0;
        const t = Math.min(now, Math.max(prev, pressedAt ? this.clockAt(pressedAt) : now));
        this.events.push({ t: +t.toFixed(3), beat: s.beat, blank: !!s.blank, ...(pressedAt && now - t > 0.0005 ? { lag: +(now - t).toFixed(3) } : {}) });
        if (this.journal) this.journal();
      },
      stopAll() { clearInterval(drawTimer); if (!prefs.keepLive) releaseDevices(true); },
      health: healthWatch(stream),
      level: { maxPeak: -120, clips: 0 },
      micTrack: nat ? null : (mic.rawTrack || mic.getAudioTracks()[0] || null),
    };
    window.studio.rec = rec;
    // Presenter Studio: the raw camera beside the take (<take>.camera.webm + <take>.presenter.json) so Export can redo
    // the cutout at full quality; the switches made while recording go into its timeline
    if (cutout && take && window.KhPresenterPanel) window.KhPresenterPanel.rawStart(take, () => rec.clock()).catch(() => {});
    if (nat) mr.onstarted = () => { if (!t0.pausedAt) t0.at = performance.now(); };
    const keepLocal = (blob) => { local.push(blob); recIdb.put(idbKey, seq++, blob, rec && rec.partialSidecar()); };
    mr.ondataavailable = (ev) => {
      if (!ev.data || !ev.data.size) return;
      bytes += ev.data.size;
      if (uploadFailed) { keepLocal(ev.data); return; }
      const blob = ev.data, offset = sent;
      sent += blob.size;
      chain = chain.then(async () => {
        if (uploadFailed) { keepLocal(blob); return; }
        // idempotent: the server skips a chunk it already has (a retry after a lost answer), so a retry never duplicates
        for (let a = 0; a < 5; a += 1) {
          try {
            const r = await fetch(`/live/rec/append?id=${take.id}&offset=${offset}`, { method: "POST", body: blob });
            if (r.ok) return;
            if (r.status === 409 || r.status === 404) break; // a gap / unknown take: keep the rest locally
          } catch (_) {}
          await new Promise((r) => setTimeout(r, 300 * (a + 1)));
        }
        uploadFailed = true; keepLocal(blob);
        setStatus("Server not reachable — the rest of this take is kept in the browser (safe even if the tab closes) and downloaded when you stop", true);
      });
    };
    rec.partialSidecar = () => ({ version: 2, partial: true, project: meta.project, projectId: meta.projectId || "", title: meta.title,
      stageProject: rec.stageProject || "", stageVerified: !!rec.stageProject, mime: rec.mime, source: src, webcam: !!cam,
      width: hasVideo ? QW : 0, height: hasVideo ? QH : 0, fps: QF, total: meta.total, duration: +rec.clock().toFixed(3),
      events: rec.events, pauses: rec.pauses, note: "t = seconds on the recording clock (pauses removed) when the stage showed `beat`." });
    rec.journal = (beacon) => {
      if (!take || uploadFailed) return;
      const body = JSON.stringify({ sidecar: rec.partialSidecar() });
      if (beacon && navigator.sendBeacon) { navigator.sendBeacon(`/live/rec/journal?id=${take.id}`, new Blob([body], { type: "application/json" })); return; }
      fetch(`/live/rec/journal?id=${take.id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body }).catch(() => {});
    };
    rec.journalTimer = setInterval(() => rec && rec.journal(), 3000);
    mr.onstop = async () => {
      clearInterval(rec.journalTimer);
      const rawRes = rec.raw ? await rec.raw.stop().catch((e) => ({ failed: e.message })) : null;
      await chain;
      let duration = +rec.clock().toFixed(3);
      if (rec.mr.fileDuration && Math.abs(duration - rec.mr.fileDuration) < 5) {
        // native recorder: the encoder needs a moment to open the mic and the stage, so the file starts a little after
        // the studio clock — shift the beat times by that start-up gap so they match the file exactly
        const gap = duration - rec.mr.fileDuration;
        rec.events.forEach((e) => { e.t = +Math.max(0, e.t - gap).toFixed(3); });
        rec.pauses.forEach((p) => { p.at = +Math.max(0, p.at - gap).toFixed(3); });
        if (session && rec.seg != null) session.flags.forEach((f) => { if (f.seg === rec.seg) f.t = +Math.max(0, f.t - gap).toFixed(3); });
        if (rec.vibeLog) rec.vibeLog.forEach((v) => { v.t = +Math.max(0, v.t - gap).toFixed(3); });
        duration = +rec.mr.fileDuration.toFixed(3);
      }
      if (!nat && src === "tab") rec.stageProjectEnd = stageFrameProject();
      const sidecar = { version: 2, project: meta.project, projectId: meta.projectId || "", title: meta.title,
        // the project the recorded stage really showed (start / end of the take); "" = not confirmed (window capture,
        // voice only) — an as-recorded export of an unconfirmed take checks its frames first
        stageProject: rec.stageProject || "", stageProjectEnd: rec.stageProjectEnd || "", stageVerified: !!rec.stageProject,
        ...(rec.aborted ? { aborted: rec.aborted } : {}),
        started: new Date(Date.now() - duration * 1000).toISOString(),
        mime: rec.mime, source: src, capture: window.studio.captureSize, webcam: !!cam, width: hasVideo ? QW : 0, height: hasVideo ? QH : 0, fps: QF,
        encoder: enc.label + (enc.hw ? " (hardware)" : enc.hw === false ? " (software)" : ""), direct, health: rec.health.stop(),
        mic: { label: micLabelOf(mic), channel: prefs.micChannel || "auto", side: nat ? chosenSide(micLabelOf(mic)) : mic.micChannel || "", raw: !(prefs.micEc || prefs.micNs || prefs.micAgc), processing: micProc(),
               format: nat ? "flac (native)" : rawRes && !rawRes.failed && rawRes.frames ? "lossless" : "compressed", peak: +rec.level.maxPeak.toFixed(1), clips: rec.level.clips },
        ...(rawRes && !rawRes.failed && rawRes.frames ? { raw_voice: { file: rawRes.file ? rawRes.file.split(/[\\/]/).pop() : "", channel: mic.micChannel || (prefs.micChannel === "left" || prefs.micChannel === "right" ? prefs.micChannel : "auto"),
          rate: rawRes.rate, channels: rawRes.channels, frames: rawRes.frames, pauses: rawRes.pauses, lead: +rawRes.lead.toFixed(4), lost: rawRes.lost, merge: true } } : {}),
        ...(lastRoomTone ? { room_tone: lastRoomTone } : {}),
        total: meta.total, duration, events: rec.events, pauses: rec.pauses, ...(rec.vibeLog && rec.vibeLog.length ? { vibe: rec.vibeLog } : {}),
        note: "t = seconds on the recording clock (pauses removed) when the stage showed `beat`." };
      let result = null;
      if (window.KhPresenterPanel && window.KhPresenterPanel.recording()) {
        try { await window.KhPresenterPanel.rawStop({ duration }); } catch (_) {}
      }
      if (take) {
        try { const r = await fetch(`/live/rec/stop?id=${take.id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sidecar }) }); result = await r.json(); } catch (_) { result = null; }
      }
      if (!take || uploadFailed || !result || !result.ok) {
        const ext = "." + extFor(rec.mime); const base = take ? take.name.replace(/\.(webm|mp4)$/, "") + (take && uploadFailed ? "-tail" : "") : stampName();
        dl(new Blob(local, { type: rec.mime || "video/webm" }), base + ext);
        dl(new Blob([JSON.stringify(sidecar, null, 1)], { type: "application/json" }), base + ".beats.json");
        setStatus(`Saved by browser download: ${base}${ext} + .beats.json (${(bytes / 1e6).toFixed(1)} MB)`);
        recIdb.drop(idbKey);
      } else {
        recIdb.drop(idbKey);
        window.studio.lastTake = { name: take.name, file: result.file, sidecar: result.sidecar, bytes: result.bytes, session: session && session.name, rawVoice: result.raw_voice || null };
        const rawNote = learnSide(micLabelOf(mic), result.raw_voice);
        if (!prefs.flags) setStatus(`Saved ${result.file} (${(result.bytes / 1e6).toFixed(1)} MB) + beat sidecar — Export → Finish last take → MP4`);
        else if (session && session.segments.length > 1) setStatus(`Saved part ${session.segments.length} of the session (${(result.bytes / 1e6).toFixed(1)} MB) — A flags the end as good · R retakes from the last ⚑ · Export → Finish session → MP4`);
        else setStatus(`Saved ${result.file} (${(result.bytes / 1e6).toFixed(1)} MB) + beat sidecar — A flags it as good up to the end · Export → Finish last take → MP4`);
        if (result.picture && result.picture.verdict === "mismatch" && result.picture.by === "recorder")
          // the recorder failed (ffmpeg, a device…) — say THAT, never that the slides belong to another project
          setStatus(`⚠ The recording did not start properly: ${result.picture.detail || "the recorder failed"} — nothing usable was recorded, press Record again`, true);
        else if (result.picture && result.picture.verdict === "mismatch")
          setStatus(`⚠ This take's picture is NOT this project's slides (${result.picture.otherName || result.picture.detail || "another project"}) — Export re-renders the slides from ${meta.name || "this project"}`, true);
        else if (rawNote) setStatus($("status").textContent + " · " + rawNote.text, rawNote.warn ? "warn" : false);
      }
      if (rec.seg != null && session && session.segments[rec.seg]) {
        const sg = session.segments[rec.seg];
        sg.duration = duration; sg.lastBeat = state ? state.beat : null; sg.lastBlank = !!(state && state.blank);
        if (rec.vibeLog && rec.vibeLog.length) sg.vibe = rec.vibeLog; // the music's position during this part (resume from a flag)
        saveSession();
      }
      window.studio.lastSidecar = sidecar;
      const hl = sidecar.health;
      if (hl && (hl.audioLostMs > 40 || (hl.videoFrames && hl.videoDropped / hl.videoFrames > 0.05)))
        setStatus(`Saved — but this take lost ${hl.audioLostMs > 40 ? Math.round(hl.audioLostMs) + " ms of audio" : Math.round(100 * hl.videoDropped / hl.videoFrames) + "% of video frames"}. Preferences → Recording → Quality 720p 30 is much lighter`, "warn");
      clearInterval(rec.vibeTimer); rec.stopAll(); rec = null; window.studio.rec = null; window.studio.recCam = null;
      document.body.classList.remove("recording"); $("recBadge").hidden = true; $("bPause").hidden = true; $("recLabel").textContent = "Record";
      if (window.KhCamClose) window.KhCamClose.onTake("stop", { retake: !!window.studio.retakeChain });
      if (!devs) { $("camPreview").hidden = true; meterOff(); }
      renderFlags();
      window.studio.saved = (window.studio.saved || 0) + 1;
      if (window.studio.retakeChain) { window.studio.retakeChain = false; setTimeout(() => startRecording({ retake: true }), 30); } // X: record again from the beat's start
      else vibeOnRecord("stop");
    };
    // the lossless raw voice beside the take (raw-voice.js → <take>.voice.wav → FLAC in the take at Stop); the desktop
    // app's native recorder already records lossless FLAC itself
    if (!nat && take && take.id && prefs.micFormat !== "compressed" && window.KhRawVoice && rec.micTrack) {
      rec.raw = await window.KhRawVoice.start({ track: rec.micTrack, takeId: take.id, onError: (e) => { rec.rawError = e.message; } });
    }
    if (!nat && !rec.events.length) t0.at = performance.now(); // the take's clock starts with the file, after any set-up above
    mr.start(1000); rec.rolling = true;
    if (rec.raw) rec.raw.markStart();
    rec.mark(from ? { beat: from.beat, blank: !!from.blank } : state || { beat: 1, blank: false }); // the goto may not have echoed back yet
    vibeOnRecord("rolling", { from });
    document.body.classList.add("recording"); $("recBadge").hidden = false; $("bPause").hidden = false; $("recLabel").textContent = "Stop";
    if (window.KhCamClose) window.KhCamClose.onTake("rolling");
    setStatus(`Recording ${hasVideo ? `${QW}×${QH} ${QF} fps (capture ${window.studio.captureSize}${direct ? ", direct" : ", composed"})` : "voice + beat timings"} · ${enc.label}${enc.hw ? " hardware" : enc.hw === false ? " software" : ""}`);
    rec.togglePause = () => {
      if (window.KhPresenterPanel && window.KhPresenterPanel.rawPause) window.KhPresenterPanel.rawPause(mr.state === "recording");
      if (mr.state === "recording") { mr.pause(); if (rec.raw) rec.raw.pause(); t0.pausedAt = performance.now(); rec.pauses.push({ at: +rec.clock().toFixed(3) }); $("recBadge").classList.add("paused"); $("bPause").textContent = "▶"; setStatus("Paused — K to resume"); vibeOnRecord("pause"); }
      else if (mr.state === "paused") { const d = performance.now() - t0.pausedAt; t0.paused += d; t0.pausedAt = 0; rec.pauses[rec.pauses.length - 1].dur = +(d / 1000).toFixed(3); mr.resume(); if (rec.raw) rec.raw.resume(); $("recBadge").classList.remove("paused"); $("bPause").textContent = "❚❚"; setStatus("Recording"); vibeOnRecord("resume"); }
      if (window.KhCamClose) window.KhCamClose.onTake(mr.state === "paused" ? "pause" : "resume"); // the strip's scroll pauses with the take
    };
    if (rec.stopReq) stopRecording(); // Stop was pressed while it was setting up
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
          if (camOn() && prefs.camDev && navigator.mediaDevices) {
            try { const d = (await navigator.mediaDevices.enumerateDevices()).find((x) => x.deviceId === prefs.camDev); camLabel = d ? d.label : ""; } catch (_) {}
          }
          // project: the desktop app makes sure its off-screen recording stage shows THIS project's slides
          const r = await desk.recorder.start({ file: take.file, project: meta.project || "", video: o.hasVideo, stage: o.stage, micLabel: micLabelOf(o.mic), micChannel: chosenSide(micLabelOf(o.mic)) || prefs.micChannel || "auto",
            // with the Presenter Studio cutout on, the off-screen stage films the cutout itself: no ffmpeg PiP on top
            cam: camOn() && !(window.KhPresenterPanel && window.KhPresenterPanel.on()), camLabel, camPos: prefs.camPos, camSize: prefs.camSize, mbps: prefs.mbps });
          if (!r || !r.ok) throw new Error((r && r.error) || "native recorder failed");
          if (o.stage) {
            // the take's picture is the off-screen stage: it must confirm it shows THIS project. An app left running across an
            // update has an older recorder that confirms nothing (and kept the first project's stage) — refuse, never guess.
            const sp = String(r.stageProject || "");
            if (!sp || !samePath(sp, meta.project)) {
              await desk.recorder.stop().catch(() => {});
              throw new Error(!sp ? "this Khordegir Studio app is older than its Studio page — its recording stage does not confirm which project it shows (it can record another project's slides). Quit the app completely and open it again; nothing usable was recorded"
                : `the recording stage shows "${baseName(sp)}", not "${meta.name || baseName(meta.project)}" — nothing usable was recorded; reopen the project`);
            }
            if (rec) rec.stageProject = sp;
          }
          if (a.onstarted) a.onstarted();
          if (a.state === "inactive") return;
          setStatus(`Recording ${o.stage ? "the stage 1920×1080" : o.hasVideo ? "the camera" : "your voice"} · ${r.encoder || deskCaps.encoder}${r.mic ? " · mic: " + r.mic : ""}${r.micMatched === false ? " (system default)" : ""}`);
        })().catch((e) => {
          a.state = "inactive";
          if (rec) rec.aborted = e.message; // the sidecar says so: such a take is never exported as recorded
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
          if (r && rec && o.stage) rec.stageProjectEnd = String(r.stageProjectEnd || "");
          if (r && !r.ok) setStatus("Native recorder: " + r.error, true);
          else if (r && r.dropped > 30) console.warn("native recorder dropped frames:", r.dropped);
        }).catch((e) => setStatus("Native recorder: " + e.message, true)).finally(() => { if (a.onstop) a.onstop(); });
      },
    };
    return a;
  }
  function stopRecording() {
    // Stop pressed while the take is still setting up (the raw voice worklet loads before the recorder rolls): stop it
    // the moment it rolls, instead of dropping the key press and recording on
    if (rec && rec.mr.state === "inactive" && !rec.rolling) { rec.stopReq = true; setStatus("Stopping…"); return; }
    if (rec && rec.mr.state !== "inactive") { setStatus("Saving…"); rec.mr.stop(); }
  }

  // ---------------------------------------------------------------- flags (retake from a flag)
  // session = { name, counter, segments: [{ name, duration, keep }], flags: [{ id, seg, t, beat, blank }] }
  // A flag is a point inside a part (seg = part index, t = seconds on that part's clock). Recording from a flag cuts
  // that part at t (keep = t), drops the later parts and flags, and appends the new part.
  let session = null, pickedFlag = null;
  const segLen = (sg) => (sg.keep != null ? sg.keep : sg.duration != null ? sg.duration : 0);
  function flagAbs(f) {
    // with Timeline edits (trim / split / cut, timeline-edits.js) a flag sits where its moment plays in the edited video
    const TE = window.KhTimelineEdits, sg = session.segments[f.seg];
    if (session.edits && TE && sg) {
      try {
        const parts = TE.partsOf(session), ed = TE.normalize(session.edits, parts);
        if (ed && ed.clips.length) return TE.toProgramNearest(ed, parts, sg.name, f.t);
      } catch (_) { /* unreadable edits: the plain position */ }
    }
    let t = 0; for (let i = 0; i < f.seg; i += 1) t += segLen(session.segments[i]); return t + f.t;
  }
  // the session has Timeline edits that change the finished video (then Finish always exports the session)
  const sessionEdited = () => !!(session && session.edits && window.KhTimelineEdits && window.KhTimelineEdits.sessionEdits(session));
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
    session: () => session, beats: () => beats, project: () => meta.project || "", sortedFlags, flagAbs, flagNo, resumeFlag, makeFlag, deleteFlag, saveSession, setStatus,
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
  const devKey = () => [recSource(), prefs.mic, prefs.micChannel, JSON.stringify(micProc()), JSON.stringify(prefs.micSides || {}), camOn(), prefs.camDev, prefs.quality, nativeRec()].join("|");
  const streamAlive = (st) => !st || st.getTracks().every((t) => t.readyState === "live");
  function releaseDevices(quiet) {
    if (devs) [devs.mic, devs.cam, devs.display].forEach((st) => st && st.getTracks().forEach((t) => t.stop()));
    const had = !!devs; devs = null;
    previewConfig();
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
  // ---------------------------------------------------------------- Read aloud (practice the pronunciation)
  // The computer presents the deck: it reads each beat's script with the browser's own voices (Web Speech), the spoken
  // word lit on the prompter, then steps to the next slide like a presenter. Sentences and (pause) are separate
  // utterances (Chrome cuts long ones off, and a pause is a real silence). Never while recording.
  function readChunks(say) {
    const chunks = [{ text: "", spans: [], gap: 0 }];
    let html = "";
    const cur = () => chunks[chunks.length - 1];
    String(say || "").split(CUE_SPLIT).flatMap((part, pi) => (pi % 2 ? [part] : part.split(/(\s+)/))).forEach((tok) => {
      if (!tok) return;
      const cue = cueOf(tok);
      if (cue) { // never spoken: a pause waits its length, any other cue is skipped
        html += cueHtml(cue);
        if (cue.pause) { if (cur().text.trim()) chunks.push({ text: "", spans: [], gap: cue.ms }); else cur().gap = Math.max(cur().gap, cue.ms); }
        return;
      }
      if (/^\s+$/.test(tok)) { html += esc(tok); if (cur().text && !cur().text.endsWith(" ")) cur().text += " "; return; }
      const c = chunks.length - 1, i = cur().spans.length;
      cur().spans.push(cur().text.length); cur().text += tok;
      html += `<span class="rw" data-c="${c}" data-i="${i}">${esc(tok)}</span>`;
      if (/[.!?؟…]["'”’»)]*$/.test(tok)) chunks.push({ text: "", spans: [], gap: 300 }); // sentence end: a breath, as a person reads
    });
    chunks.html = html;
    return chunks;
  }
  const failedVoices = new Set();
  const allVoices = () => (window.speechSynthesis ? window.speechSynthesis.getVoices() : []);
  // Offline — Studio voice: English spoken by the live server itself (Piper, or espeak-ng; see offline_tts.py), for
  // browsers whose only voices are online ones that fail ("synthesis-failed") when their servers can't be reached.
  const OFFLINE = "__offline__";
  const tts = { status: null, sticky: false, cache: new Map(), audio: null, tick: 0 };
  // the background setup installed the offline voice: ask the server again (Read uses Piper without a restart)
  if (typeof window !== "undefined" && window.addEventListener) window.addEventListener("khordegir:setup-ready", (ev) => { if (((ev.detail && ev.detail.items) || []).includes("voice")) { tts.status = null; tts.cache.clear(); } });
  function ttsStatus() {
    if (!tts.status && typeof fetch === "function") tts.status = fetch("/live/tts/status", { cache: "no-store" }).then((r) => r.json()).catch(() => ({ ok: false, engine: null })).then((st) => { tts.st = st; return st; });
    return tts.status || Promise.resolve({ ok: false, engine: null });
  }
  const RATE_MIN = 0.5, RATE_MAX = 2;
  const ttsRate = (r) => Math.max(RATE_MIN, Math.min(RATE_MAX, +r || 0.9));
  // "__offline__" = the Studio voice's best (the natural Kokoro reader when installed); "__offline__:bm_george" = one of its voices
  const offVoiceOf = (want) => (String(want || "").startsWith(OFFLINE + ":") ? String(want).slice(OFFLINE.length + 1) : "");
  const isOffline = (want) => want === OFFLINE || String(want || "").startsWith(OFFLINE + ":");
  const naturalReady = () => !!(tts.st && tts.st.engine === "kokoro");
  const readPitch = () => Math.max(0.7, Math.min(1.4, +prefs.readPitch || 1));
  const ttsUrl = (text, rate, voice) => { const v = voice != null ? voice : offVoiceOf(prefs.readVoice); return `/live/tts?rate=${(Math.max(RATE_MIN, Math.min(RATE_MAX, +rate || 0.9))).toFixed(2)}${v ? "&voice=" + encodeURIComponent(v) : ""}&text=${encodeURIComponent(String(text || "").trim())}`; };
  function ttsFetch(text, rate, voice) { // a blob: URL of the WAV, memoised so the next chunk can be prefetched while one plays
    const url = ttsUrl(text, rate, voice);
    if (!tts.cache.has(url)) {
      const p = fetch(url).then(async (res) => {
        if (!res.ok) { let j = {}; try { j = await res.json(); } catch (_) {} const e = new Error(j.installing ? (j.hint || "Installing the offline voice…") : (j.error || `offline voice HTTP ${res.status}`)); e.hint = j.installing ? "" : (j.hint || ""); e.installing = !!j.installing; if (j.installing) { tts.status = null; if (window.khordegirSetupPoll) window.khordegirSetupPoll(); } throw e; }
        return URL.createObjectURL(await res.blob());
      });
      p.catch(() => tts.cache.delete(url));
      if (tts.cache.size > 60) { const k = tts.cache.keys().next().value; tts.cache.get(k).then((u) => setTimeout(() => URL.revokeObjectURL(u), 30000), () => {}); tts.cache.delete(k); }
      tts.cache.set(url, p);
    }
    return tts.cache.get(url);
  }
  function ttsHalt() { clearInterval(tts.tick); tts.tick = 0; if (tts.audio) { tts.audio.onended = tts.audio.onerror = null; try { tts.audio.pause(); } catch (_) {} } }
  // which word is being spoken, from the playhead: words weighted by their length (+1 for the gap after each)
  function ttsWordAt(words, frac) {
    const w = words.map((x) => x.replace(/[^\p{L}\p{N}]/gu, "").length + 1), tot = w.reduce((a, b) => a + b, 0) || 1;
    let acc = 0; for (let k = 0; k < w.length; k += 1) { acc += w[k]; if (frac * tot < acc) return k; }
    return Math.max(0, w.length - 1);
  }
  function wantOffline(name) { // the offline voice is English only
    if (meta.dir === "rtl") return false;
    const want = name != null ? name : prefs.readVoice;
    if (isOffline(want) || (tts.sticky && (!want || failedVoices.has(want)))) return true; // sticky: a browser voice already failed this session
    if (!want && naturalReady()) return true; // "Best": the natural Studio reader beats the browser's robotic voices
    const vs = allVoices().filter((v) => !failedVoices.has(v.name));
    return !vs.some((v) => /^en/i.test(v.lang)); // no (working) English browser voice: read offline
  }
  function pickVoice(name) {
    const vs = allVoices(); if (!vs.length) return null;
    const want = name != null ? name : prefs.readVoice;
    if (want && !isOffline(want) && !failedVoices.has(want)) { const v = vs.find((x) => x.name === want); if (v) return v; }
    const lang = meta.dir === "rtl" ? /^fa/i : /^en/i;
    // On-device voices first: online ones (Google, "Online (Natural)") need their servers and fail with
    // "synthesis-failed" when those are blocked or slow; a voice that failed this session is skipped.
    const score = (v) => (failedVoices.has(v.name) ? -100 : 0) + (v.localService ? 8 : 0) + (/natural|online|neural/i.test(v.name) ? 4 : 0) + (/google/i.test(v.name) ? 2 : 0) + (/^en-US/i.test(v.lang) ? 1 : 0);
    return vs.filter((v) => lang.test(v.lang)).sort((a, b) => score(b) - score(a))[0] || vs.find((v) => v.default) || vs[0];
  }
  function fillReadVoices() {
    const sel = $("pReadVoice"), vs = allVoices(), auto = wantOffline("") ? null : pickVoice("");
    const offLabel = (st) => "Offline — Studio voice (English)" + (!st ? "" : st.engine === "kokoro" ? " · natural (Heart)" : st.engine === "piper" && st.model_ready ? (st.kokoro ? " · natural reader downloads once (120 MB)" : " · install the natural reader: python3 -m khordegir setup") : st.engine === "espeak-ng" ? " · espeak-ng" : st.piper || st.kokoro ? " · downloads once" : " · not installed: python3 -m khordegir voices --install");
    const draw = (st) => {
      const keep = sel.value || prefs.readVoice;
      const nat = st && st.engine === "kokoro" ? (st.voices || []) : [];
      const best = !keep && nat.length ? "Natural Studio reader" : auto ? auto.name : "Offline — Studio voice";
      sel.innerHTML = (nat.length ? `<optgroup label="Natural Studio reader (offline, human-sounding)">` + nat.map((v) => `<option value="${OFFLINE}:${esc(v.id)}">${esc(v.label)}</option>`).join("") + `</optgroup><optgroup label="Other voices">` : "")
        + `<option value="${OFFLINE}">${esc(offLabel(st))}</option><option value="">Best for this project (${esc(best)})</option>` + vs
        .slice().sort((a, b) => a.lang.localeCompare(b.lang) || a.name.localeCompare(b.name))
        .map((v) => `<option value="${esc(v.name).replace(/"/g, "&quot;")}">${esc(v.name)} — ${esc(v.lang)}</option>`).join("");
      sel.innerHTML += nat.length ? "</optgroup>" : "";
      sel.value = keep === OFFLINE || (isOffline(keep) && nat.some((v) => OFFLINE + ":" + v.id === keep)) || vs.some((v) => v.name === keep) ? keep : "";
    };
    draw(null); ttsStatus().then(draw);
  }
  // The reader's speed, changed at any moment (the − / + chip, the ⚙ slider, the , and . keys): the offline voice
  // speeds up or slows down in place, no gap and no restart (the next sentences are made at the new speed); a browser
  // voice can't change mid-sentence, so it re-reads from the word it was on.
  let speedSave = 0, speedRestart = 0;
  function readSpeed(v) {
    const rate = Math.round(ttsRate(v) * 100) / 100;
    prefs.readRate = rate;
    paintSpeed();
    if (window.studio.readTuneFill) window.studio.readTuneFill();
    clearTimeout(speedSave); speedSave = setTimeout(() => save(false), 500);
    if (!reader) { setStatus(`Reader speed ${rate.toFixed(2)}×`); return; }
    const a = tts.audio, p = tts.playing;
    if (reader.at && reader.at.offline && a && p && !a.paused) {
      a.preservesPitch = a.mozPreservesPitch = a.webkitPreservesPitch = p.pitch === 1;
      a.playbackRate = Math.max(0.25, Math.min(4, p.pitch * (rate / readPitch()) / p.rate));
      setStatus(`Reader speed ${rate.toFixed(2)}×`);
      return;
    }
    clearTimeout(speedRestart);
    speedRestart = setTimeout(() => { if (reader && reader.at) readBeat({ c: reader.at.c, i: reader.at.i }); setStatus(`Reader speed ${rate.toFixed(2)}×`); }, 300);
  }
  function paintSpeed() { const o = $("readSpeedVal"); if (o) o.textContent = `${ttsRate(prefs.readRate).toFixed(2)}×`; }
  // Tap a word while Read is on: it reads again from that word and goes on with the rest
  function readFromWord(c, i) {
    if (!reader || !state) return;
    readBeat({ c: +c, i: +i });
    setStatus("Reading from the word you tapped — tap another word to jump again, S stops");
  }
  function readStart(once) {
    const synthOk = !!window.speechSynthesis && typeof SpeechSynthesisUtterance === "function";
    if (!synthOk && meta.dir === "rtl") { setStatus("This browser can't read aloud — open the Studio in Chrome or Edge", true); return; }
    if (rec || window.studio.countingDown) { setStatus("Stop the recording first — the computer's voice would be recorded", true); return; }
    if (!state) return;
    readStop();
    reader = { once: !!once, beat: state.beat, token: null, timer: 0 };
    document.body.classList.add("reading"); $("bReadAloud").classList.add("on"); $("bReadAloud").textContent = "■ Stop";
    setStatus(once ? "Reading this slide…" : "Reading aloud — S or Esc stops, → / ← jump and read from there");
    readBeat();
  }
  function readStop(msg) {
    if (!reader) return;
    clearTimeout(reader.timer); reader.token = null; reader = null;
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    ttsHalt();
    document.body.classList.remove("reading"); $("bReadAloud").classList.remove("on"); $("bReadAloud").textContent = "🔊 Read";
    const b = state && beats[state.beat - 1]; if (b) $("now").innerHTML = fmtSay(b.say);
    if (msg) setStatus(msg);
  }
  function readBeat(from) {
    const r = reader; if (!r || !state) return;
    const n = state.beat, b = beats[n - 1]; if (!b) { readStop(); return; }
    r.beat = n; clearTimeout(r.timer);
    const synth = window.speechSynthesis; if (synth) synth.cancel();
    ttsHalt();
    const chunks = readChunks(b.say), token = r.token = {};
    $("now").innerHTML = chunks.html || fmtSay(b.say); if (!from) $("read").scrollTop = 0;
    const spans = [...$("now").querySelectorAll(".rw")];
    let ci = 0;
    if (from && chunks[from.c] && from.i < chunks[from.c].spans.length) { // start from a tapped word: that chunk from the word on
      const ch = chunks[from.c], off = ch.spans[from.i];
      chunks[from.c] = { text: ch.text.slice(off), spans: ch.spans.slice(from.i).map((x) => x - off), gap: 0, base: from.i };
      ci = from.c;
      const first = $("now").querySelector(`.rw[data-c="${from.c}"][data-i="${from.i}"]`), at = spans.indexOf(first);
      spans.forEach((sp, j) => sp.classList.toggle("done", j < at));
    }
    let offline = wantOffline() || !synth || typeof SpeechSynthesisUtterance !== "function";
    let voice = offline ? null : pickVoice();
    const lit = (c, k) => {
      k += (chunks[c] && chunks[c].base) || 0;
      r.at = { c, i: k, offline };
      const el = $("now").querySelector(`.rw[data-c="${c}"][data-i="${k}"]`), at = spans.indexOf(el);
      spans.forEach((sp, j) => { sp.classList.toggle("spk", j === at); sp.classList.toggle("done", j < at); });
      if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest" });
    };
    const done = () => {
      spans.forEach((sp) => { sp.classList.remove("spk"); sp.classList.add("done"); });
      if (r.once || prefs.readStop) { readStop(r.once ? "Read — Shift+S again, or R to record it" : "Slide read — S reads on from the next slide"); if (!r.once && live && n < state.total) live.go("next"); return; }
      if (n >= state.total) { readStop("Read to the end — R records when you're ready"); return; }
      r.timer = setTimeout(() => { if (reader === r && r.token === token && live) live.go("next"); }, Math.max(0, +prefs.readGap || 0) * 1000);
    };
    const afterChunk = () => { if (r.token !== token) return; const nx = chunks.slice(ci).find((x) => x.text.trim()); r.timer = setTimeout(speakNext, nx ? Math.round(nx.gap / ttsRate(prefs.readRate)) : 0); };
    const speakOffline = (c, ch) => {
      // the tone: the offline voice is played faster / slower with its pitch following (preservesPitch off), and
      // synthesized correspondingly slower / faster, so the speed stays what you set
      const pitch = readPitch(), rate = Math.max(RATE_MIN, Math.min(RATE_MAX, ttsRate(prefs.readRate) / pitch));
      // prefetch what comes next: the next chunk of this slide, or the first line of the next slide
      const nx = chunks.slice(ci).find((x) => x.text.trim()) || (beats[n] && readChunks(beats[n].say).find((x) => x.text.trim()));
      ttsFetch(ch.text, rate).then((src) => {
        if (r.token !== token) return;
        tts.playing = { rate, pitch };
        if (nx) ttsFetch(nx.text, rate).catch(() => {});
        const a = tts.audio || (tts.audio = new Audio());
        a.onended = () => { clearInterval(tts.tick); tts.tick = 0; lit(c, ch.spans.length - 1); afterChunk(); };
        a.onerror = () => { if (r.token === token) offlineFailed(c, new Error("the offline voice's audio could not be played")); };
        a.src = src; a.preservesPitch = a.mozPreservesPitch = a.webkitPreservesPitch = pitch === 1; a.playbackRate = pitch; lit(c, 0);
        const words = ch.text.trim().split(/\s+/);
        clearInterval(tts.tick);
        tts.tick = setInterval(() => { if (r.token !== token) { clearInterval(tts.tick); return; } if (a.duration > 0) lit(c, ttsWordAt(words, a.currentTime / a.duration)); }, 60);
        const pl = a.play(); if (pl && pl.catch) pl.catch((e) => { if (r.token === token) offlineFailed(c, e); });
      }, (e) => { if (r.token === token) offlineFailed(c, e); });
    };
    const offlineFailed = (c, e) => { // the offline voice can't speak: back to a browser voice if one is left, else say how to install it
      clearInterval(tts.tick); tts.sticky = false;
      const nv = synth && typeof SpeechSynthesisUtterance === "function" ? pickVoice() : null;
      if (nv && !failedVoices.has(nv.name) && prefs.readVoice !== OFFLINE) { setStatus(`Offline voice unavailable (${e.message}) — reading with ${nv.name}`); offline = false; voice = nv; ci = c; r.timer = setTimeout(speakNext, 50); return; }
      readStop(`Offline voice: ${e.message}${e.hint ? " — " + e.hint : ""}`);
    };
    const speakNext = () => {
      if (reader !== r || r.token !== token) return;
      while (ci < chunks.length && !chunks[ci].text.trim()) ci += 1;
      if (ci >= chunks.length) { done(); return; }
      const c = ci, ch = chunks[ci]; ci += 1;
      if (offline) { speakOffline(c, ch); return; }
      const u = new SpeechSynthesisUtterance(ch.text.trim());
      if (voice) { u.voice = voice; u.lang = voice.lang; } else u.lang = meta.dir === "rtl" ? "fa-IR" : "en-US";
      u.rate = ttsRate(prefs.readRate); u.pitch = readPitch();
      u.onstart = () => { if (r.token === token) lit(c, 0); };
      u.onboundary = (ev) => {
        if (r.token !== token || (ev.name && ev.name !== "word")) return;
        let k = 0; while (k + 1 < ch.spans.length && ch.spans[k + 1] <= ev.charIndex) k += 1;
        lit(c, k);
      };
      u.onend = afterChunk;
      u.onerror = (ev) => {
        if (r.token !== token || ev.error === "interrupted" || ev.error === "canceled") return;
        // A voice that can't synthesize (usually an online voice whose server is unreachable): English goes to the
        // offline Studio voice (and stays there this session); otherwise the next best browser voice re-reads the chunk.
        if (voice && (ev.error === "synthesis-failed" || ev.error === "network" || ev.error === "synthesis-unavailable" || ev.error === "voice-unavailable")) {
          failedVoices.add(voice.name);
          if (meta.dir !== "rtl") { setStatus(`${voice.name} failed (${ev.error}) — reading with the offline Studio voice`); tts.sticky = true; offline = true; voice = null; ci = c; r.timer = setTimeout(speakNext, 50); return; }
          const nv = pickVoice("");
          if (nv && !failedVoices.has(nv.name)) { setStatus(`${voice.name} failed (${ev.error}) — reading with ${nv.name}`); voice = nv; ci = c; r.timer = setTimeout(speakNext, 50); return; }
        }
        readStop(`Read aloud stopped: ${ev.error || "the voice failed"} — pick another voice in Preferences → Prompter`);
      };
      synth.speak(u);
    };
    if (!chunks.some((x) => x.text.trim())) { r.timer = setTimeout(done, 1200); return; } // a visual beat: a short look, then on
    speakNext();
  }

  window.studio.record = () => toggleRecord();
  // the take crops this tab to #stageBox (Region/Element Capture): then its on-screen size IS the recording — never shrink it
  window.studio.stageCaptured = () => { try { return !nativeRec() && recSource() === "tab"; } catch (_) { return true; } };
  window.studio.isRecording = () => !!rec && rec.mr.state === "recording";
  function toggleRecord() {
    if (window.studio.countingDown) { window.studio.cancelCountdown = true; if (window.studio.stopPreroll) window.studio.stopPreroll(); return; }
    if (rec) stopRecording(); else startRecording();
  }
  const stampName = () => { const d = new Date(), p = (n) => String(n).padStart(2, "0"); return `${(prefs.prefix || "take").replace(/[^\w.-]+/g, "-")}-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`; };
  // ---- crash recovery of takes: IndexedDB copy of chunks the server could not take + the server's take journals
  const recIdb = (() => {
    let dbp = null;
    const db = () => dbp || (dbp = new Promise((res, rej) => {
      if (!window.indexedDB) { rej(new Error("no IndexedDB")); return; }
      const r = indexedDB.open("khordegir-takes", 1);
      r.onupgradeneeded = () => { r.result.createObjectStore("chunks", { keyPath: ["take", "seq"] }); r.result.createObjectStore("takes", { keyPath: "take" }); };
      r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
    }));
    const tx = async (stores, mode, fn) => { const d = await db(); return new Promise((res, rej) => { const t = d.transaction(stores, mode); const out = fn(t); t.oncomplete = () => res(out && out.result !== undefined ? out.result : out); t.onerror = () => rej(t.error); }); };
    return {
      put(take, seq, blob, sidecar) { tx(["chunks", "takes"], "readwrite", (t) => { t.objectStore("chunks").put({ take, seq, blob }); t.objectStore("takes").put({ take, sidecar: sidecar || null, at: Date.now(), mime: blob.type }); }).catch(() => {}); },
      drop(take) { tx(["chunks", "takes"], "readwrite", (t) => { t.objectStore("chunks").delete(IDBKeyRange.bound([take, 0], [take, Infinity])); t.objectStore("takes").delete(take); }).catch(() => {}); },
      async list() { try { return await tx(["takes"], "readonly", (t) => t.objectStore("takes").getAll()); } catch (_) { return []; } },
      async blobs(take) { try { const rows = await tx(["chunks"], "readonly", (t) => t.objectStore("chunks").getAll(IDBKeyRange.bound([take, 0], [take, Infinity]))); return (rows || []).sort((a, b) => a.seq - b.seq).map((r) => r.blob); } catch (_) { return []; } },
    };
  })();
  window.studio.recIdb = recIdb;
  addEventListener("pagehide", () => { if (rec && rec.journal) rec.journal(true); });
  async function checkInterruptedTakes() {
    const box = $("recRecover"); if (!box) return;
    let takes = [];
    try { takes = (await (await fetch("/live/rec/orphans")).json()).takes || []; } catch (_) {}
    const local = (await recIdb.list()).filter((x) => x && x.take);
    const rows = takes.filter((t) => t.exists && t.bytes > 0).map((t) => `<div class="rr-row"><span>⚠ Interrupted take <b>${esc(t.name)}</b>${t.duration ? " · " + mmss(Math.floor(t.duration)) : ""}${t.lastBeat ? " · up to beat " + t.lastBeat : ""} · ${(t.bytes / 1e6).toFixed(1)} MB</span>
        <button type="button" class="btn primary" data-rr="continue" data-name="${esc(t.name)}" title="Keep what was recorded and record on from where it stopped (a flagged session; Finish joins both parts)">Continue take</button>
        <button type="button" class="btn" data-rr="keep" data-name="${esc(t.name)}" title="Keep it as a finished take (exportable)">Keep as it is</button>
        <button type="button" class="btn" data-rr="discard" data-name="${esc(t.name)}">Discard</button></div>`)
      .concat(local.map((x) => `<div class="rr-row"><span>⚠ Part of a take kept in this browser (the server was not reachable): <b>${esc(x.take.split("@")[0])}</b></span>
        <button type="button" class="btn primary" data-rr="upload" data-name="${esc(x.take)}">Save it to the recordings folder</button>
        <button type="button" class="btn" data-rr="download" data-name="${esc(x.take)}">Download</button>
        <button type="button" class="btn" data-rr="drop" data-name="${esc(x.take)}">Discard</button></div>`));
    box.innerHTML = rows.join(""); box.hidden = !rows.length;
    box.querySelectorAll("button[data-rr]").forEach((b) => { b.onclick = () => recoverTake(b.dataset.rr, b.dataset.name); });
  }
  async function recoverTake(mode, name) {
    if (mode === "upload" || mode === "download" || mode === "drop") {
      const rows = await recIdb.list(), row = rows.find((x) => x.take === name) || {};
      const blobs = mode === "drop" ? [] : await recIdb.blobs(name);
      const side = Object.assign({}, row.sidecar || {}, { partial: undefined, recovered: { from: "browser" } });
      const ext = /mp4/.test(row.mime || "") ? "mp4" : "webm";
      if (mode === "download") { dl(new Blob(blobs, { type: row.mime || "video/webm" }), name.split("@")[0] + "-recovered." + ext); dl(new Blob([JSON.stringify(side, null, 1)], { type: "application/json" }), name.split("@")[0] + "-recovered.beats.json"); }
      if (mode === "upload") {
        try {
          const st = await (await fetch("/live/rec/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ext, name: name.split("@")[0].replace(/\.(webm|mp4)$/, "") + "-recovered", folder: prefs.folder, project: meta.project || "" }) })).json();
          if (!st.ok) throw new Error(st.error || "could not start");
          let off = 0;
          for (const b of blobs) { const r = await fetch(`/live/rec/append?id=${st.id}&offset=${off}`, { method: "POST", body: b }); if (!r.ok) throw new Error("upload failed"); off += b.size; }
          await fetch(`/live/rec/journal?id=${st.id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sidecar: side }) });
          const k = await (await fetch("/live/rec/recover", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: st.name, mode: "keep" }) })).json();
          if (!k.ok) throw new Error(k.error);
          setStatus("Saved " + st.name + " to the recordings folder");
        } catch (e) { setStatus("Could not save it to the server (" + e.message + ") — use Download instead; it stays in this browser", true); return; }
      }
      recIdb.drop(name); checkInterruptedTakes(); return;
    }
    let r;
    try { r = await (await fetch("/live/rec/recover", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, mode }) })).json(); }
    catch (e) { r = { ok: false, error: e.message }; }
    if (!r.ok) { setStatus("Recover: " + r.error, true); checkInterruptedTakes(); return; }
    if (mode === "discard") setStatus("Discarded " + name);
    else if (mode === "keep") setStatus(`Kept ${r.name}${r.duration ? " (" + mmss(Math.floor(r.duration)) + ")" : ""} — Export → Finish it like any take`);
    else if (mode === "continue" && r.session) {
      if (!prefs.flags) { prefs.flags = true; save(); }
      const sel = r.session.pickedFlag; delete r.session.pickedFlag;
      session = Object.assign({ flags: [], counter: r.session.segments.length }, r.session); window.studio.session = session;
      pickedFlag = sel; renderFlags();
      setStatus(`Continue take: ${r.name} is kept up to beat ${r.lastBeat}. Press R to record on from there — Export → Finish session joins both parts`);
    }
    checkInterruptedTakes();
  }
  window.studio.recoverTake = recoverTake;
  window.studio.checkInterruptedTakes = checkInterruptedTakes;
  function dl(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 5000); }

  // ---------------------------------------------------------------- devices
  async function fillDevices(keepForm) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    const ds = await navigator.mediaDevices.enumerateDevices();
    const fill = (sel, kind, cur) => {
      const mine = ds.filter((d) => d.kind === kind && d.deviceId !== "default" && d.deviceId !== "communications");
      sel.innerHTML = '<option value="">System default</option>' + mine.map((d, i) => `<option value="${esc(d.deviceId)}" data-label="${esc(d.label).replace(/"/g, "&quot;")}">${esc(d.label || (kind === "audioinput" ? "Microphone " : "Camera ") + (i + 1) + " (allow access to see its name)")}</option>`).join("");
      // the saved device by id, else by name (ids can change), else System default
      const byId = mine.find((d) => d.deviceId === cur), byName = !byId && kind === "audioinput" && prefs.micLabel ? mine.find((d) => d.label === prefs.micLabel) : null;
      sel.value = byId ? cur : byName ? byName.deviceId : "";
    };
    const keepMic = keepForm ? $("pMic").value : null, keepCam = keepForm ? $("pCamDev").value : null;
    fill($("pMic"), "audioinput", keepMic != null ? keepMic : prefs.mic); fill($("pCamDev"), "videoinput", keepCam != null ? keepCam : prefs.camDev);
  }

  // ---------------------------------------------------------------- dialogs
  window.studio.setStatus = (t, bad) => setStatus(t, bad);
  function setStatus(t, bad) { $("status").textContent = t; $("status").title = t; $("status").style.color = bad === "warn" ? "var(--k-warn)" : bad ? "var(--k-danger-text)" : ""; if (bad === true) window.studio.errors.push(t); }
  function openPrefs(tab) {
    const p = prefs;
    fillReadVoices(); $("pReadRate").value = p.readRate; $("pReadRateVal").textContent = `${(+p.readRate).toFixed(2)}×`; $("pReadGap").value = p.readGap; $("pReadStop").checked = !!p.readStop; $("pDictFa").checked = !!p.dictFa;
    $("pDictSpeak").checked = !!p.dictSpeak; $("pDictFirst").value = p.dictFirst === "wordnet" ? "wordnet" : "simple"; $("pDictPics").checked = p.dictPics !== false; $("pDictPron").value = p.dictPronSource === "online" ? "online" : "offline";
    $("pDictAccent").value = ["us", "uk", "any"].indexOf(p.dictPronAccent) >= 0 ? p.dictPronAccent : "us"; soundOutList();
    $("pFs").value = p.fs; $("pMirror").checked = p.mirror; $("pNextLine").checked = p.nextLine; $("pThumb").checked = p.thumb; $("pLayout").value = p.layout; $("pSplit").value = p.split; $("pTopH").value = topHeight(p.topH);
    $("pFont").value = p.font; $("pLh").value = p.lh; $("pFg").value = p.fg; $("pBg").value = p.bg; $("pAcc").value = p.acc;
    $("kNext").value = p.keys.next; $("kPrev").value = p.keys.prev; $("kBlank").value = p.keys.blank; $("kRecord").value = p.keys.record; $("kPause").value = p.keys.pause; $("kFlag").value = p.keys.flag; $("kFlagPrev").value = p.keys.flagPrev; $("kFlagNext").value = p.keys.flagNext; $("pFlags").checked = !!p.flags; $("kRetake").value = p.keys.retake; $("kTimeline").value = p.keys.timeline || "t, T";
    $("pKeepLive").checked = !!p.keepLive; $("pAutoFlag").checked = !!p.autoFlag; $("pRetakeCd").value = p.retakeCountdown; $("pPreroll").value = p.preroll; $("pLevelWarn").checked = !!p.levelWarn;
    $("pSource").value = p.source; micFillProc(p); $("pMicFormat").value = p.micFormat === "compressed" ? "compressed" : "lossless"; $("pMicChannel").value = p.micChannel || "auto"; $("pMonitor").checked = !!p.monitor; $("pCam").checked = p.cam; $("pCamPos").value = p.camPos; $("pCamSize").value = p.camSize;
    $("pCountdown").value = p.countdown; $("pMbps").value = p.mbps || 0;
    $("pQuality").value = p.quality; $("pEncoder").value = p.encoder; $("pDirect").checked = !!p.direct; $("pPerfWarn").checked = !!p.perfWarn; $("pJobAutoClose").checked = p.jobAutoClose !== false; $("perfHint").textContent = ""; $("pPrefix").value = p.prefix; $("pFolder").value = p.folder; $("pSfx").checked = p.sfx;
    logoDraft = { logo: !!p.logo, logoFile: p.logoFile || "", logoOpacity: p.logoOpacity, logoSize: p.logoSize, logoMargin: p.logoMargin, logoPos: p.logoPos || "br" };
    $("pLogoPos").value = p.logoPos || "br"; $("pLogo").checked = !!p.logo; $("pLogoOpacity").value = p.logoOpacity; $("pLogoSize").value = p.logoSize; $("pLogoMargin").value = p.logoMargin;
    logoInputs();
    $("pVoice").checked = !!p.voice; $("pVoicePreset").value = p.voicePreset || "podcast";
    $("pVoiceLufs").value = String(p.voiceLufs || -16); if (!$("pVoiceLufs").value) $("pVoiceLufs").value = "-16";
    voiceFill(p); voiceStatus(); voiceModeShow();
    musicFill(p);
    $("folderHint").textContent = "Takes are saved in: " + (meta.recordings || "recordings/") + " — a relative folder is inside the project.";
    fillDevices();
    prefsProfilesFill();
    if ($("pProjView")) $("pProjView").checked = projOn;
    $("pTheme").value = ["light", "dark"].includes(p.theme) ? p.theme : "system"; $("pPrompterDark").checked = p.prompterAlwaysDark === true;
    $("pPerfMode").value = p.perfMode || "auto"; $("pAppGpu").value = p.perfAppGpu || "auto"; perfShow(false);
    $("dlgPrefs").showModal();
    showTab(tab || snapshot.prefsTab || "prompter");
  }
  function showTab(t) {
    if ($("dlgPrefs").open || t) remember({ prefsTab: t, dialog: "prefs" });
    document.querySelectorAll("#dlgPrefs .tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === t));
    document.querySelectorAll("#dlgPrefs [data-pane]").forEach((s) => { s.hidden = s.dataset.pane !== t; });
  }
  document.querySelectorAll("#dlgPrefs .tabs button").forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  function logoInputs() {
    const d = logoDraft;
    Object.assign(d, { logo: $("pLogo").checked, logoOpacity: +$("pLogoOpacity").value, logoSize: +$("pLogoSize").value, logoMargin: +$("pLogoMargin").value, logoPos: $("pLogoPos").value || "br" });
    $("pLogoOpacityVal").textContent = Math.round(d.logoOpacity * 100) + "%";
    $("pLogoSizeVal").textContent = d.logoSize + "%";
    $("pLogoMarginVal").textContent = d.logoMargin + "%";
    $("pLogoName").textContent = d.logoFile ? "Logo: " + d.logoFile + " (in the project folder)" : "Logo: Asho History (built in)";
    $("pLogoImg").src = logoSrc(d.logoFile, d.logoBust);
    $("pLogoImg").style.opacity = d.logo ? "" : ".35";
    placeLogo();
  }
  ["pLogo", "pLogoOpacity", "pLogoSize", "pLogoMargin", "pLogoPos"].forEach((id) => { $(id).addEventListener("input", logoInputs); });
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
  $("dlgPrefs").addEventListener("close", () => { logoDraft = null; placeLogo(); remember({ dialog: "" }); });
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
    ["depth", "voiceDepth", "amount", "Depth (deep, full voice)", 0, 100, 5, "%", "puts back the chest and low end a lav misses (EQ only: no pitch change, no distortion); Auto = none on a boomy take"],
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
    $("pVoiceTpVal").textContent = (+$("pVoiceTp").value).toFixed(1) + " dBTP" + ($("pVoicePreset").value === "normalize" && +$("pVoiceTp").value > -1.5 ? " (Normalize only: -1.5)" : "");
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
  $("pVoiceBest").onclick = () => { const b = voiceBest(); $("pVoicePreset").value = b.voicePreset; $("pVoiceLufs").value = String(b.voiceLufs); voiceFill(b); voiceModeShow(); setStatus("Podcast voice: every stage back to Auto (best). Save to keep it"); };
  $("pPodcastReady").onclick = () => { // fills the dialog; Save keeps it (like Reset to best)
    const o = podcastSettings(Object.assign({}, prefs, musicSettings()));
    $("pVoice").checked = true; $("pVoicePreset").value = o.voicePreset; $("pVoiceLufs").value = String(o.voiceLufs); voiceFill(o);
    $("pMicEc").checked = false; $("pMicNs").checked = false; $("pMicAgc").checked = false; $("pLevelWarn").checked = true;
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
  // ---- Normalize only: instant A/B of an excerpt of the take (Preferences → Voice, Export → Podcast voice).
  // The server measures the whole take once, then renders only the excerpt: Original (untouched) and Normalized (the
  // whole take's gain + limiter, exactly what the export does). Both play on one playhead; the toggle only switches
  // which one you hear, so A/B is instant and at the same spot.
  const vnT = (s) => Math.floor((+s || 0) / 60) + ":" + String(Math.floor((+s || 0) % 60)).padStart(2, "0");
  const vnDb = (x, d = 1) => (Number.isFinite(+x) ? (+x > 0 ? "+" : "") + (+x).toFixed(d) : "—");
  function normPanel(root, opts) {
    root.innerHTML = `<div class="vn-row"><b>Hear it first</b> <label>from <input type="number" class="vn-start" min="0" step="1" placeholder="auto" title="Start of the excerpt in seconds — empty = the part of the take with the most speech"> s</label>
      <button type="button" class="btn primary vn-run" title="Renders 25 seconds of the take with Normalize only — usually in a second or two">▶ Preview normalized (25 s)</button> <span class="hint vn-busy" aria-live="polite"></span></div>
      <div class="vn-res" hidden>
        <div class="vn-row"><span class="vn-ab" role="group" aria-label="Which version you hear"><button type="button" class="btn vn-orig" aria-pressed="false" title="Your take exactly as recorded">Original</button><button type="button" class="btn vn-norm" aria-pressed="true" title="Normalize only: the same sound, at the target loudness">Normalized</button></span>
          <button type="button" class="btn vn-play">▶ Play</button><input type="range" class="vn-pos" min="0" max="25" step="0.05" value="0" aria-label="Position in the excerpt"><span class="vn-time">0:00</span></div>
        <label class="check"><input type="checkbox" class="vn-match"> Level-matched: play both at the same loudness, to hear that only the volume changed</label>
        <p class="hint vn-meter"></p></div>
      <audio class="vn-a-orig" preload="auto" hidden></audio><audio class="vn-a-norm" preload="auto" hidden></audio>`;
    const q = (c) => root.querySelector(c);
    const A = { orig: q(".vn-a-orig"), norm: q(".vn-a-norm") };
    let which = "norm", res = null, raf = 0;
    const busy = (t, bad) => { q(".vn-busy").textContent = t || ""; q(".vn-busy").style.color = bad ? "var(--k-danger-text)" : ""; if (bad) setStatus(t, true); };
    function setWhich(w) {
      which = w;
      q(".vn-orig").setAttribute("aria-pressed", String(w === "orig")); q(".vn-norm").setAttribute("aria-pressed", String(w === "norm"));
      A.orig.muted = w !== "orig"; A.norm.muted = w !== "norm";
    }
    function levels() { // level-matched: the louder one is turned down by the gain (an <audio> can only attenuate)
      const g = res ? +res.plan.gain_db || 0 : 0, m = q(".vn-match").checked;
      A.orig.volume = m && g < 0 ? Math.pow(10, g / 20) : 1;
      A.norm.volume = m && g > 0 ? Math.pow(10, -g / 20) : 1;
    }
    function stop() { A.orig.pause(); A.norm.pause(); q(".vn-play").textContent = "▶ Play"; cancelAnimationFrame(raf); }
    function tick() { // the Normalized player is the clock; the Original follows it
      const t = A.norm.currentTime;
      if (Math.abs(A.orig.currentTime - t) > 0.08) A.orig.currentTime = t;
      q(".vn-pos").value = t; q(".vn-time").textContent = vnT(t) + " / " + vnT(res ? res.seconds : 0);
      if (!A.norm.paused) raf = requestAnimationFrame(tick);
    }
    async function play() {
      if (!res) return;
      if (!A.norm.paused) { stop(); return; }
      A.orig.currentTime = A.norm.currentTime; setWhich(which); levels();
      try { await Promise.all([A.orig.play(), A.norm.play()]); } catch (e) { busy("Playback: " + e.message, true); return; }
      q(".vn-play").textContent = "❚❚ Pause"; tick();
    }
    A.norm.addEventListener("ended", () => { stop(); A.norm.currentTime = 0; A.orig.currentTime = 0; tick(); });
    q(".vn-orig").onclick = () => setWhich("orig");
    q(".vn-norm").onclick = () => setWhich("norm");
    q(".vn-play").onclick = play;
    q(".vn-match").onchange = levels;
    q(".vn-pos").oninput = () => { const t = +q(".vn-pos").value; A.norm.currentTime = t; A.orig.currentTime = t; q(".vn-time").textContent = vnT(t) + " / " + vnT(res ? res.seconds : 0); };
    function meter(r) {
      const b = r.before, a = r.after, p = r.plan, tk = r.take || {};
      const ok = a.true_peak <= p.true_peak + 0.05;
      return `This excerpt (${vnT(r.start)}–${vnT(r.start + r.seconds)}): <b>Original</b> ${b.lufs.toFixed(1)} LUFS · true peak ${b.true_peak.toFixed(1)} dBTP → <b class="ok">Normalized</b> ${a.lufs.toFixed(1)} LUFS · true peak <b class="${ok ? "ok" : "warn"}">${a.true_peak.toFixed(1)} dBTP</b><br>`
        + (p.silent ? "The take is silent — nothing to normalize. " : `Whole take: ${(+tk.lufs).toFixed(1)} LUFS · true peak ${(+tk.true_peak).toFixed(1)} dBTP → gain <b>${vnDb(p.gain_db)} dB</b> → ${p.target_lufs} LUFS, true peak ≤ ${p.true_peak} dBTP `
        + (p.limiter ? `(a true-peak limiter catches only the loudest peaks, up to ${p.limited_db.toFixed(1)} dB). ` : "(gain only, no limiter needed). "))
        + `The export sets the whole take to the target; one excerpt can read a little louder or quieter. ${r.cached ? "From the cache." : "Rendered in " + (r.ms / 1000).toFixed(1) + " s."}`;
    }
    async function run() {
      const name = await opts.recording();
      if (!name) { busy("No take yet — record one first", true); return; }
      const s = opts.settings(), st = q(".vn-start").value.trim();
      stop(); busy("Rendering 25 s of " + name + " …"); q(".vn-run").disabled = true;
      try {
        const r = await (await fetch("/live/voice/normalize-preview", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ recording: name, start: st === "" ? "auto" : +st, seconds: 25, lufs: s.lufs, truePeak: s.truePeak }) })).json();
        if (!r.ok) throw new Error(r.error);
        res = r;
        A.orig.src = r.original; A.norm.src = r.normalized;
        q(".vn-pos").max = r.seconds; q(".vn-pos").value = 0; q(".vn-time").textContent = "0:00 / " + vnT(r.seconds);
        if (st === "") q(".vn-start").placeholder = "auto (" + Math.round(r.start) + ")";
        q(".vn-meter").innerHTML = meter(r); q(".vn-res").hidden = false;
        setWhich("norm"); levels(); busy("");
      } catch (e) { busy("Normalize preview: " + e.message, true); }
      finally { q(".vn-run").disabled = false; }
    }
    q(".vn-run").onclick = run;
    let warmed = "";
    async function warm() { // measure the whole take in the background while the user reads the panel
      const name = await opts.recording();
      if (!name || name === warmed || !/\.(webm|mp4|mov|mkv)$/i.test(name)) return;
      warmed = name;
      fetch("/live/voice/normalize-preview", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ recording: name, seconds: 25, warm: true }) }).catch(() => { warmed = ""; });
    }
    root._vn = { stop, run, warm, stale() { if (res) { stop(); busy("Settings changed — press Preview again"); } } };
    return root._vn;
  }
  const lastTakeName = async () => {
    let name = window.studio.lastTake && window.studio.lastTake.name;
    if (!name || !/\.(webm|mp4|mov|mkv)$/.test(name)) { try { const j = await (await fetch("/live/recordings")).json(); const r = j.recordings.find((x) => /\.(webm|mp4|mov|mkv)$/.test(x.name)); name = r && r.name; } catch (_) { name = ""; } }
    return name || "";
  };
  const pNorm = normPanel($("pVoiceNorm"), { recording: lastTakeName,
    settings: () => ({ lufs: parseFloat($("pVoiceLufs").value) || -16, truePeak: parseFloat($("pVoiceTp").value) || -1 }) });
  function voiceModeShow() { // Normalize only has no stages: they are hidden, the explanation + the instant A/B shown
    const norm = $("pVoicePreset").value === "normalize";
    $("pVoiceNormHint").hidden = !norm; $("pVoiceNorm").hidden = !norm;
    document.querySelector("#dlgPrefs fieldset.voice-ctl").hidden = norm;
    if (!norm) pNorm.stop(); else pNorm.warm();
    voiceInputs();
  }
  $("pVoicePreset").addEventListener("change", voiceModeShow);
  ["pVoiceLufs", "pVoiceTp"].forEach((id) => $(id).addEventListener("change", () => pNorm.stale()));
  $("dlgPrefs").addEventListener("close", () => pNorm.stop());
  // ---- Background music (Preferences → Music)
  let musicTracks = [], musicDraft = [];
  // named presets (music.py PRESETS): picked like a track, expanded by the mixer
  const MUSIC_PRESETS = { sleep: "Sleep preset — calm piano bed, constant level, long fades, seamless loop" };
  const musicTitle = (id) => { if (MUSIC_PRESETS[id]) return "Sleep preset"; const t = musicTracks.find((x) => x.id === id); return t ? t.title : id.replace(/^project:/, ""); };
  async function musicLoad() {
    try { musicTracks = (await (await fetch("/live/music")).json()).tracks || []; } catch (_) { musicTracks = []; }
    $("pMusicPick").innerHTML = musicOptions(musicDraft);
  }
  // <option>s for a track picker: quietest-under-speech first (neutral score), then the mood tracks, then your files.
  // A saved id that is not in the library (a deleted file …) still gets an option, so showing the picker never
  // silently swaps the saved choice for the first track.
  function musicOptions(keep) {
    const opt = (t) => `<option value="${esc(t.id)}">${t.sleep && t.tag ? "[" + esc(t.tag) + "] " : ""}${Number.isFinite(t.neutral) ? "◎ " + Math.round(t.neutral) + " · " : ""}${esc(t.title)}${t.mood ? " — " + esc(t.mood) : ""}${t.use && !Number.isFinite(t.neutral) ? " (" + esc(t.use) + ")" : ""}${t.source === "project" ? " · your file" : ""}</option>`;
    const neutral = musicTracks.filter((t) => Number.isFinite(t.neutral) && t.source !== "project").sort((a, b) => b.neutral - a.neutral);
    const sleep = musicTracks.filter((t) => t.sleep && t.source !== "project");
    const mood = musicTracks.filter((t) => !Number.isFinite(t.neutral) && !t.sleep && t.source !== "project");
    const own = musicTracks.filter((t) => t.source === "project");
    const missing = (keep || []).filter((id, i, a) => a.indexOf(id) === i && !MUSIC_PRESETS[id] && !musicTracks.some((t) => t.id === id));
    return (missing.length ? `<optgroup label="Saved choice (not found now)">${missing.map((id) => `<option value="${esc(id)}">${esc(id)} (missing)</option>`).join("")}</optgroup>` : "")
      + (neutral.length ? `<optgroup label="Quiet beds — sorted by neutral score (sits best under speech)">${neutral.map(opt).join("")}</optgroup>` : "")
      + (mood.length ? `<optgroup label="Mood tracks">${mood.map(opt).join("")}</optgroup>` : "")
      + `<optgroup label="Sleep stories (long, calm, loop to any length)">${Object.entries(MUSIC_PRESETS).map(([id, label]) => `<option value="${esc(id)}">${esc(label)}</option>`).join("")}${sleep.map(opt).join("")}</optgroup>`
      + (own.length ? `<optgroup label="Your own files (project music/)">${own.map(opt).join("")}</optgroup>` : "");
  }
  const musicPlaylist = (p) => String((p || prefs).musicTracks || "").split(",").map((x) => x.trim()).filter(Boolean);
  // The music choice is saved the moment it changes (it used to wait for Preferences → Save, and picking a track in
  // the list never reached the playlist at all — so Save wrote the old playlist back, the default "dark-secret").
  function commitMusic(tracks, why) {
    prefs.musicTracks = tracks.length ? tracks.join(",") : DEFAULTS.musicTracks;
    save();
    if (why) setStatus("Music saved: " + tracks.map(musicTitle).join(" → ") + (prefs.music ? "" : " (switch Background music on to use it)"));
  }
  function musicShow() {
    $("pMusicList").textContent = musicDraft.length ? musicDraft.map(musicTitle).join(" → ") : "(empty — the selected track is used)";
    $("pMusicLevelVal").textContent = $("pMusicLevel").value + " dB";
    $("pMusicDuckVal").textContent = +$("pMusicDuck").value ? "−" + $("pMusicDuck").value + " dB while you speak" : "off";
    const manual = $("pMusicAuto").value === "manual";
    document.querySelectorAll("#dlgPrefs .p-music-manual").forEach((el) => { el.hidden = !manual; });
    $("pMusicStrength").hidden = manual;
    const t = musicTracks.find((x) => x.id === $("pMusicPick").value);
    $("pMusicInfo").textContent = t ? [t.artist && "by " + t.artist, t.license, t.use && "best for: " + t.use, Number.isFinite(t.neutral) && "neutral score " + Math.round(t.neutral) + "/100"].filter(Boolean).join(" · ") : "";
    const src = t ? "/live/music/file?id=" + encodeURIComponent(t.id) : "";
    if (src && $("pMusicPlayer").dataset.id !== t.id) { $("pMusicPlayer").src = src; $("pMusicPlayer").dataset.id = t.id; }
  }
  async function musicFill(p) {
    $("pMusic").checked = !!p.music;
    musicDraft = String(p.musicTracks || "").split(",").map((x) => x.trim()).filter(Boolean);
    $("pMusicLevel").value = p.musicLevel; $("pMusicDuck").value = p.musicDuck; $("pMusicFadeIn").value = p.musicFadeIn; $("pMusicFadeOut").value = p.musicFadeOut;
    $("pMusicAuto").value = p.musicAuto === false ? "manual" : "auto"; $("pMusicStrength").value = musicStrength(p);
    await musicLoad();
    if (musicDraft[0]) $("pMusicPick").value = musicDraft[0];
    musicShow();
  }
  function musicSettings() {
    const n = (id, d) => (Number.isFinite(parseFloat($(id).value)) ? parseFloat($(id).value) : d);
    return { music: $("pMusic").checked, musicTracks: musicDraft.join(",") || $("pMusicPick").value || DEFAULTS.musicTracks, musicLevel: Math.max(-36, Math.min(-4, n("pMusicLevel", -14))),
      musicDuck: Math.max(0, Math.min(18, n("pMusicDuck", 9))), musicFadeIn: Math.max(0, Math.min(20, n("pMusicFadeIn", 1.5))), musicFadeOut: Math.max(0, Math.min(30, n("pMusicFadeOut", 4))),
      musicAuto: $("pMusicAuto").value !== "manual", musicStrength: $("pMusicStrength").value || "balanced" };
  }
  // Smart mix strength as stored (subtle / balanced / forward); anything else reads Balanced
  var STRENGTHS = ["subtle", "balanced", "forward"], STRENGTH_IDX = { subtle: 0, balanced: 1, forward: 2 };
  var STRENGTH_LABEL = { subtle: "Subtle", balanced: "Balanced", forward: "Music-forward" };
  function musicStrength(p) { const v = String((p || prefs).musicStrength || ""); return ["subtle", "balanced", "forward"].includes(v) ? v : "balanced"; }
  $("pMusicAuto").addEventListener("change", musicShow);
  ["pMusicLevel", "pMusicDuck"].forEach((id) => $(id).addEventListener("input", musicShow));
  // picking a track = that track (a playlist of several keeps its order; "+ Add" appends the picked one)
  $("pMusicPick").onchange = () => { const v = $("pMusicPick").value; if (v && musicDraft.length <= 1) { musicDraft = [v]; commitMusic(musicDraft, true); } musicShow(); };
  $("pMusicAdd").onclick = () => { if ($("pMusicPick").value) musicDraft.push($("pMusicPick").value); $("pMusic").checked = true; commitMusic(musicDraft, true); musicShow(); };
  $("pMusicOne").onclick = () => { if ($("pMusicPick").value) musicDraft = [$("pMusicPick").value]; $("pMusic").checked = true; commitMusic(musicDraft, true); musicShow(); };
  $("pMusicClear").onclick = () => { musicDraft = []; musicShow(); };
  $("pMusicUpload").onchange = async () => {
    const f = $("pMusicUpload").files[0]; if (!f) return;
    try {
      const r = await (await fetch("/live/music/upload?name=" + encodeURIComponent(f.name), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      musicDraft = [r.id]; await musicLoad(); $("pMusicPick").value = r.id; $("pMusic").checked = true; commitMusic(musicDraft, true); musicShow();
    } catch (e) { setStatus("Music: " + e.message, true); }
    $("pMusicUpload").value = "";
  };
  $("pMusicRun").onclick = () => { Object.assign(prefs, musicSettings()); save(); $("dlgPrefs").close(); finishLast("music"); };
  $("pVoiceRun").onclick = () => { Object.assign(prefs, voiceSettings()); save(); $("dlgPrefs").close(); voiceLast("voice"); };
  $("prefsSave").onclick = (ev) => {
    ev.preventDefault();
    const n = (id, d) => (Number.isFinite(parseFloat($(id).value)) ? parseFloat($(id).value) : d);
    Object.assign(prefs, {
      readVoice: $("pReadVoice").value, readRate: Math.max(0.5, Math.min(2, n("pReadRate", 0.9))), readGap: Math.max(0, Math.min(5, n("pReadGap", 0.6))), readStop: $("pReadStop").checked, dictFa: $("pDictFa").checked,
      dictSpeak: $("pDictSpeak").checked, dictFirst: $("pDictFirst").value === "wordnet" ? "wordnet" : "simple", dictPics: $("pDictPics").checked, dictPronSource: $("pDictPron").value === "online" ? "online" : "offline",
      fs: n("pFs", 52), mirror: $("pMirror").checked, nextLine: $("pNextLine").checked, thumb: $("pThumb").checked, layout: $("pLayout").value, split: n("pSplit", 38), topH: topHeight(n("pTopH", 38)),
      font: $("pFont").value, lh: n("pLh", 1.32), fg: $("pFg").value, bg: $("pBg").value, acc: $("pAcc").value,
      keys: { next: $("kNext").value, prev: $("kPrev").value, blank: $("kBlank").value, record: $("kRecord").value || "r, R", pause: $("kPause").value || "k, K, Pause", flag: $("kFlag").value || "a, A", flagPrev: $("kFlagPrev").value || "[", flagNext: $("kFlagNext").value || "]", retake: $("kRetake").value || "x, X", timeline: $("kTimeline").value || "t, T" },
      source: $("pSource").value, mic: $("pMic").value, micLabel: micSelLabel(), micChannel: $("pMicChannel").value || "auto", monitor: $("pMonitor").checked, ...micProcFromForm(), micFormat: $("pMicFormat").value === "compressed" ? "compressed" : "lossless", cam: $("pCam").checked, camDev: $("pCamDev").value, camPos: $("pCamPos").value, camSize: n("pCamSize", 22),
      countdown: Math.round(n("pCountdown", 3)), mbps: Math.max(0, n("pMbps", 0)), quality: $("pQuality").value, encoder: $("pEncoder").value, direct: $("pDirect").checked, perfWarn: $("pPerfWarn").checked, jobAutoClose: $("pJobAutoClose").checked, prefix: $("pPrefix").value || "take", folder: $("pFolder").value.trim(), sfx: $("pSfx").checked, flags: $("pFlags").checked,
      keepLive: $("pKeepLive").checked, autoFlag: $("pAutoFlag").checked, retakeCountdown: Math.max(0, Math.round(n("pRetakeCd", 2))),
      preroll: Math.max(0, Math.min(15, n("pPreroll", 0))), levelWarn: $("pLevelWarn").checked,
      logo: $("pLogo").checked, logoFile: logoDraft ? logoDraft.logoFile : prefs.logoFile, logoOpacity: Math.max(0, Math.min(1, n("pLogoOpacity", 0.35))),
      logoSize: Math.max(4, Math.min(30, n("pLogoSize", 12))), logoMargin: Math.max(0, Math.min(8, n("pLogoMargin", 2.5))), logoPos: $("pLogoPos").value || "br",
      ...voiceSettings(),
      ...musicSettings(),
    });
    rememberDevice(prefs.micLabel);
    if (logoDraft && logoDraft.logoBust) prefs.logoBust = logoDraft.logoBust;
    if (!prefs.keepLive && devs && !rec) releaseDevices(true);
    save(); $("dlgPrefs").close(); setStatus("Preferences saved");
  };
  // Appearance: applies (and is saved) the moment you pick it — no Save needed, Cancel does not undo it
  $("pTheme").onchange = () => { prefs.theme = $("pTheme").value; save(); };
  $("pPrompterDark").onchange = () => { prefs.prompterAlwaysDark = $("pPrompterDark").checked; save(); };
  // Pronunciation source: saved the moment you pick it too (↺ Reset this section brings back Offline)
  $("pDictAccent").onchange = () => { prefs.dictPronAccent = $("pDictAccent").value; save(); setStatus(`🌐 Online samples prefer ${{ us: "US", uk: "UK", any: "any" }[prefs.dictPronAccent] || "US"} English — saved`); };
  $("pDictPron").onchange = () => { prefs.dictPronSource = $("pDictPron").value === "online" ? "online" : "offline"; save(); setStatus(prefs.dictPronSource === "online" ? "▶ plays the online sample when there is one (else the offline voice) — saved" : "▶ plays the offline voice; 🌐 fetches the online sample — saved"); };
  // Performance: saved the moment you pick it (the background exporter reads it before each step)
  function perfText(sm) {
    if (!sm || !sm.decision) return "Could not read this computer's GPUs.";
    const pw = sm.power || {}, lines = [];
    lines.push("Power: " + (pw.on_ac ? "AC" : pw.on_ac === false ? "battery" : "unknown") + (pw.battery != null ? ` · battery ${pw.battery}%` : "") + (pw.battery_temp != null ? ` · ${Math.round(pw.battery_temp)} °C` : ""));
    const bs = (sm.probe && sm.probe.backends) || [];
    if (!bs.length) lines.push("GPU encoders: none in this ffmpeg — exports use the CPU");
    bs.forEach((b) => lines.push(`${b.ok && !(sm.failed || {})[b.id] ? "✓" : "✗"} ${b.api} · ${b.gpu || ""} (${b.kind === "discrete" ? "graphics card" : "onboard"})` +
      ((sm.failed || {})[b.id] ? " — failed during an export, skipped for now" : b.ok ? "" : " — " + (b.error || "test encode failed"))));
    if (sm.probe && (sm.probe.hwaccels || []).length) lines.push("Hardware decoding: " + sm.probe.hwaccels.join(", "));
    lines.push("An export now: " + sm.decision.label);
    if (sm.worker && sm.worker.label) lines.push("Running now: " + sm.worker.label);
    return lines.join("\n");
  }
  async function perfShow(action) {
    $("perfDetected").textContent = action === "probe" ? "Testing the GPU encoders…" : ($("perfDetected").textContent || "…");
    let sm = null;
    try { sm = await (await (action ? fetch("/live/perf", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) }) : fetch("/live/perf", { cache: "no-store" }))).json(); } catch (_) {}
    $("perfDetected").textContent = perfText(sm);
    $("bPerfRetryGpu").hidden = !(sm && sm.failed && Object.keys(sm.failed).length);
    if (desk && deskCaps && deskCaps.appGpu) $("perfAppHint").textContent = `The app draws on: ${deskCaps.gpuName || "?"} — ${deskCaps.appGpu.why || deskCaps.appGpu.mode}. A change applies when the app starts again.`;
  }
  $("pPerfMode").onchange = async () => { prefs.perfMode = $("pPerfMode").value; save(); await Promise.resolve(flushSave()).catch(() => {}); perfShow(false); setStatus("Performance: " + $("pPerfMode").selectedOptions[0].textContent.split(" — ")[0] + " — the next export step uses it"); };
  $("pAppGpu").onchange = async () => { prefs.perfAppGpu = $("pAppGpu").value; save(); await Promise.resolve(flushSave()).catch(() => {}); setStatus("App drawing GPU saved — it applies the next time the desktop app starts"); };
  $("bPerfProbe").onclick = () => perfShow("probe");
  $("bPerfRetryGpu").onclick = () => perfShow("clear-failures");
  $("bPerfCheck").onclick = async (ev) => {
    ev.preventDefault(); $("perfHint").textContent = "Checking…";
    const keep = { quality: prefs.quality, encoder: prefs.encoder, mbps: prefs.mbps };
    Object.assign(prefs, { quality: $("pQuality").value, encoder: $("pEncoder").value, mbps: Math.max(0, parseFloat($("pMbps").value) || 0) });
    try { $("perfHint").textContent = await checkComputer(); } finally { Object.assign(prefs, keep); }
  };
  $("prefsReset").onclick = async () => {
    if (!confirm("Reset every preference to its default? (Your current settings are kept as a backup — Import settings can bring an exported copy back.)")) return;
    let doc = null;
    try { doc = (await (await fetch("/live/prefs/reset", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json()).prefs; } catch (_) {}
    prefs = load(Object.assign({}, doc || {}, { savedAt: undefined })); save(); $("dlgPrefs").close(); openPrefs(); setStatus("Preferences reset to defaults");
  };
  $("prefsExport").onclick = () => { const a = document.createElement("a"); a.href = "/live/prefs/export"; a.download = "khordegir-studio-settings.json"; flushSave().then(() => a.click()); };
  $("prefsImport").onchange = async () => {
    const f = $("prefsImport").files[0]; if (!f) return;
    try {
      const doc = JSON.parse(await f.text());
      const r = await (await fetch("/live/prefs/import", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(doc) })).json();
      if (!r.ok) throw new Error(r.error);
      prefs = load(r.prefs); save(); $("dlgPrefs").close(); openPrefs(); setStatus("Settings imported from " + f.name);
    } catch (e) { setStatus("Import settings: " + e.message, true); }
    $("prefsImport").value = "";
  };

  function help() {
    const rows = [
      ["→ Space PageDown ↓ Enter", "Next beat (stage + prompter, one key)"], ["← PageUp ↑ Backspace", "Previous beat"],
      ["12 then Enter (or G)", "Jump to beat 12"], ["Home / End", "First / last beat"], ["B or .", "Blank stage (toggle)"],
      ["R", "Record: start (after the countdown) / stop · during the countdown: cancel"], ["K or Pause", "Pause / resume the recording"],
      ["A", "Flag: everything so far is good. With flags set, R records on from the latest flag (Preferences → Recording → Flags turns this on/off)"],
      ["[ / ]", "Pick an earlier / later flag for the next Record (or click a flag chip)"],
      ["T", "Timeline: scrub the session, see the waveform and beats, place or drag flags precisely, Record from here"],
      ["X", "Retake this beat: stop and record again from the moment the current beat came on screen"],
      ["C", "Camera-close prompter: menu bar hidden, the script docked at the top edge under the webcam (on by itself while recording)"],
      ["Space (strip shown)", "Pause / resume its scroll"], ["+ / − (strip shown)", "Scroll speed (words per minute)"], ["↑ / ↓ or U / D (strip shown)", "One line back / on (wheel over the strip too; a foot pedal can send D / U)"],
      ["V (strip shown)", "Voice follow → voice pace → manual"], ["Esc (strip shown)", "Leave the strip — the take keeps recording; mouse to the top edge shows the menu bar"],
      ["M", "Mirror prompter"], ["+ / −", "Prompter text size"], ["T", "Next-beat thumbnail"], ["F", "Stage only (record view) ↔ your layout"],
      ["L", "Beat list / jump"], ["J", "Jobs & queue: every export / upload — a panel beside the stage (J again closes it)"], ["S", "Read aloud: the computer presents the slides, reading each script with the word highlighted (S or Esc stops)"], ["Shift + S", "Read this slide again"], ["Ctrl + Shift + O", "Open project (search, filter, pin, archive)"], ["Ctrl + ,", "Preferences"], ["?", "This help"], ["Esc", "Close menu / dialog"],
      ["Click the prompter text", "Right half = next, left half = back (phone friendly)"], ["Click the timer", "Reset timer"],
    ];
    $("helpBody").innerHTML = '<div class="help-grid">' + rows.map(([k, v]) => `<div>${k.split(" ").map((x) => (/^(or|then|half|the|prompter|text|timer|Click|\(or|G\)|\(strip|shown\))$/.test(x) ? x : `<kbd>${esc(x)}</kbd>`)).join(" ")}</div><div>${esc(v)}</div>`).join("") + "</div>" +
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
    await flushSave(); // the server reads the prefs file: the last change must be on disk first
    $("outTitle").textContent = "Running: " + tool + (recording ? " " + recording : ""); $("outBody").textContent = "…"; $("outLinks").innerHTML = "";
    $("dlgOut").showModal();
    try {
      const r = await fetch("/live/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tool, recording }) });
      const j = await r.json(); if (!j.ok) throw new Error(j.error);
      if (window.JobPanel) JobPanel.track(j.job); // resumable tools: steps, %, ETA and Resume / Retry step / Start over in the dock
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
    if (prefs.flags && session && session.segments.length && (session.segments.length > 1 || session.segments[0].keep != null || sessionEdited())) { runTool(tool, session.name + ".session.json"); return; }
    let name = window.studio.lastTake && window.studio.lastTake.name;
    if (!name) { const j = await (await fetch("/live/recordings")).json(); const r = j.recordings.find((x) => /\.(webm|mp4)$/.test(x.name)); name = r && r.name; }
    if (!name) { setStatus("No recording yet — press R to record a take first", true); return; }
    runTool(tool, name);
  }
  // ---------------------------------------------------------------- Export… (every export option on one page)
  // Every control edits `prefs` directly (saved a moment later), so Preferences → Logo / Voice / Music, the Export menu
  // toggles and this page always show the same settings. Source and file name belong to one export and are not saved.
  const ex = { recs: [], nameTouched: false, job: null, poll: 0, autoName: "" };
  const exSessionUsable = () => !!(prefs.flags && session && session.segments.length && (session.segments.length > 1 || session.segments[0].keep != null || sessionEdited()));
  const exIsTake = (n) => /\.(webm|mp4)$/i.test(n || "");
  function exLastTake() {
    const n = window.studio.lastTake && window.studio.lastTake.name;
    if (n && ex.recs.some((r) => r.name === n)) return n;
    const r = ex.recs.find((x) => !x.session && exIsTake(x.name));
    return r ? r.name : "";
  }
  function exSource() { return (document.querySelector("input[name=exSource]:checked") || {}).value || "last"; }
  function exRecording() {
    const s = exSource();
    if (s === "session") return session ? session.name + ".session.json" : "";
    if (s === "pick") return $("exRec").value || "";
    const last = exLastTake();
    // the last take was edited on the Timeline (trimmed / cut / cropped): export it as edited, through its session
    if (last && sessionEdited() && session.segments.some((sg) => sg.name === last)) return session.name + ".session.json";
    return last;
  }
  function exHasBeats(name) {
    if (!name) return false;
    if (/\.session\.json$/.test(name)) return true;
    const r = ex.recs.find((x) => x.name === name);
    return !!(r && r.sidecar);
  }
  function exDefaultName(name, crisp) {
    if (!name) return "";
    // the same names Finish uses by default (Recordings… and "Add music" find the finished MP4 by them)
    if (/\.session\.json$/.test(name)) return name.replace(/\.session\.json$/, crisp ? "-crisp-final" : "-final");
    return name.replace(/\.[^.]+$/, "") + (/\.mp4$/i.test(name) ? "-final" : "");
  }
  const exExtras = () => ["exStills", "exCues", "exBuild", "exGolden"].filter((id) => $(id).checked).map((id) => $(id).value);
  // the take being recorded right now (its file is still growing) — any other take exports while you record
  function exRecBusy(name) {
    if (!rec) return false;
    const t = rec.take && rec.take.name;
    if (!t) return true;
    return !name || name === t || (session && session.name && String(name).startsWith(session.name));
  }
  function exAvailability() {
    const last = exLastTake(), takes = ex.recs.filter((r) => r.session || exIsTake(r.name));
    const set = (id, why, off) => { $(id + "Why").textContent = why ? "— " + why : ""; const i = $(id); i.disabled = !!off; i.closest("label").classList.toggle("disabled", !!off); };
    set("exSrcLast", last ? last : "no take recorded yet", !last);
    set("exSrcPick", takes.length ? "" : "no recordings in " + (meta.recordings || "recordings/"), !takes.length);
    $("exRec").disabled = !takes.length;
    set("exSrcSession", exSessionUsable() ? `${session.name}: ${session.segments.length} part(s), ${session.flags.length} flag(s)${sessionEdited() ? ", edited on the Timeline" : ""}` : !prefs.flags ? "flags are off (Record menu)" : "no flagged session — press A while recording to flag", !exSessionUsable());
    const cur = document.querySelector("input[name=exSource]:checked");
    if (!cur || cur.disabled) {
      const pick = exSessionUsable() && prefs.exportSource !== "last" ? "session" : last ? "last" : takes.length ? "pick" : "last";
      const el = document.querySelector(`input[name=exSource][value=${pick}]`); if (el) el.checked = true;
    }
    const rname = exRecording(), beatsOk = exHasBeats(rname);
    $("exVidCrisp").disabled = !beatsOk; $("exVidCrisp").closest("label").classList.toggle("disabled", !beatsOk);
    $("exVidCrispWhy").textContent = beatsOk || !rname ? "" : "— this take has no beat timings (.beats.json)";
    if (!beatsOk && $("exVidCrisp").checked) $("exVidRecorded").checked = true;
    exVoiceRefresh();
    exProvRefresh(rname);
    const crispOn = $("exVidCrisp").checked && !$("exVidCrisp").disabled;
    const pv = ex.prov && ex.prov.recording === rname ? ex.prov : null;
    const blocked = pv && (pv.conflict || (!crispOn && pv.picture && pv.picture.verdict === "mismatch"));
    // several exports / uploads at once (any project): another one queues behind the running ones (Jobs & queue);
    // only the take that is being recorded right now cannot be exported yet
    const busy = exRecBusy(rname);
    $("exGo").disabled = !rname || busy || !!blocked;
    $("exGo").title = busy ? "This take is being recorded — stop it first" : !rname ? "Record a take first" : blocked ? "This take's recorded picture is another project's slides" : ex.job ? "Another export is running — this one joins the queue" : "";
    $("exGoWhy").textContent = busy ? "This take is being recorded — stop it first" : !rname ? "Nothing to export yet — record a take (R)" : ex.job ? "Exporting — you can start another (it queues)"
      : blocked ? (pv.conflict ? pv.error : "The recorded picture shows another project — re-render the slides from this project") : "";
  }
  // ---- provenance: the take's own project (from its sidecar) + whether its recorded picture is that project's slides
  ex.prov = null; ex.provFor = ""; ex.provDeep = "";
  function exProvShow() {
    const pv = ex.prov, rname = exRecording();
    const nameEl = $("exProvName"), badge = $("exProvBadge"), msg = $("exProvMsg"), fixRow = $("exProvFixRow");
    badge.hidden = true; msg.hidden = true; fixRow.hidden = true; badge.className = "ex-badge";
    if (!rname) { nameEl.textContent = ""; return; }
    if (!pv || pv.recording !== rname) { nameEl.textContent = "Project: …"; return; }
    if (pv.ok === false && !pv.projectTitle) { nameEl.textContent = "Project: unknown"; badge.hidden = false; badge.classList.add("bad"); badge.textContent = "⚠ no project recorded"; msg.hidden = false; msg.textContent = pv.error || ""; return; }
    nameEl.innerHTML = `Project: <b>${esc(pv.projectTitle || pv.projectName || "")}</b> <span class="hint">(${esc(pv.projectName || "")})</span>`;
    const v = (pv.picture && pv.picture.verdict) || "";
    const crispOn = $("exVidCrisp").checked && !$("exVidCrisp").disabled;
    const show = (cls, text) => { badge.hidden = false; if (cls) badge.classList.add(cls); badge.textContent = text; };
    if (pv.conflict) { show("bad", "⚠ another project"); msg.hidden = false; msg.textContent = pv.error || ""; return; }
    if (v === "mismatch") {
      show("bad", "⚠ picture from " + (pv.picture.otherName || "another project"));
      msg.hidden = false; msg.textContent = pv.message || pv.picture.detail || "";
      if (!crispOn && exHasBeats(rname)) { fixRow.hidden = false; $("exProvFix").textContent = `Re-render slides from ${pv.projectName}`; }
    } else if (v === "ok") show("", pv.picture.by === "stage" ? "✓ stage confirmed" : "✓ picture matches");
    else if (v === "voice") show("", "voice take — slides rendered");
    else if (v === "legacy") show("warn", ex.provDeep === rname ? "checking the picture…" : "older take — picture not confirmed");
    else if (v === "unverified") show("warn", "picture not confirmed");
  }
  async function exProvRefresh(rname, force) {
    if (!rname) { ex.prov = null; exProvShow(); return; }
    if (!force && ex.provFor === rname) { exProvShow(); return; }
    ex.provFor = rname;
    let pv = null;
    try { pv = await (await fetch("/live/provenance?recording=" + encodeURIComponent(rname))).json(); } catch (_) { pv = null; }
    if (ex.provFor !== rname) return;
    ex.prov = pv && (pv.recording || pv.ok === false) ? Object.assign({ recording: rname }, pv) : null;
    exProvShow(); exAvailability();
    // an older take (no stage confirmation): check its frames against this and the other projects' slides, once (cached)
    if (ex.prov && ex.prov.picture && ex.prov.picture.verdict === "legacy" && ex.provDeep !== rname) {
      ex.provDeep = rname; exProvShow();
      try { pv = await (await fetch("/live/provenance?deep=1&recording=" + encodeURIComponent(rname))).json(); } catch (_) { pv = null; }
      if (ex.provFor !== rname) return;
      ex.provDeep = "";
      if (pv && pv.recording) ex.prov = Object.assign({ recording: rname }, pv);
      exProvShow(); exAvailability();
    }
  }
  function exFill() {
    const p = prefs;
    $("exVidRecorded").checked = p.exportVideo !== "crisp"; $("exVidCrisp").checked = p.exportVideo === "crisp";
    $("exQuality").value = ["best", "high", "upload", "smallest", "small"].includes(p.exportQuality) ? p.exportQuality : "smallest";
    $("exVoice").checked = !!p.voice; $("exVoicePreset").value = p.voicePreset || "podcast"; $("exVoiceLufs").value = String(p.voiceLufs || -16);
    if (!$("exVoiceLufs").value) $("exVoiceLufs").value = "-16";
    $("exMusic").checked = !!p.music;
    $("exMusicPick").innerHTML = musicOptions(musicPlaylist(p));
    const pl = musicPlaylist(p); if (pl[0]) $("exMusicPick").value = pl[0];
    $("exMusicLevel").value = p.musicLevel; $("exMusicDuck").value = p.musicDuck; $("exMusicFadeIn").value = p.musicFadeIn; $("exMusicFadeOut").value = p.musicFadeOut;
    $("exMusicAuto").value = p.musicAuto === false ? "manual" : "auto"; $("exMusicStrength").value = String(STRENGTH_IDX[musicStrength(p)]);
    $("exLogo").checked = !!p.logo; $("exLogoPos").value = p.logoPos || "br"; $("exLogoOpacity").value = p.logoOpacity; $("exLogoSize").value = p.logoSize;
    const extras = String(p.exportExtras || "").split(",");
    ["exStills", "exCues", "exBuild", "exGolden"].forEach((id) => { $(id).checked = extras.includes($(id).value); });
    $("exOpenAfter").checked = !!p.exportOpen;
    $("exPublish").checked = !!p.exportPublish; $("exPubWhen").value = p.exportPubWhen === "custom" ? "custom" : "slot";
    $("exPubAtRow").hidden = $("exPubWhen").value !== "custom";
    ["exPubWhen", "exPubAt", "exPubForce"].forEach((id) => { $(id).disabled = !p.exportPublish; });
    exUpShow();
    $("exVoiceFileLufs").checked = p.voiceFileLufs !== false;
    $("exLoadDefault").hidden = !(p.exportMyDefault && typeof p.exportMyDefault === "object");
    exShow();
  }
  // everything derived from prefs: labels, values, the summary line
  function exShow() {
    if (window.KhBranding) window.KhBranding.exShow(prefs);
    const p = prefs, pl = musicPlaylist(p);
    $("exMusicList").textContent = pl.length ? pl.map(musicTitle).join(" → ") : "(none)";
    const t = musicTracks.find((x) => x.id === $("exMusicPick").value);
    $("exMusicInfo").textContent = t ? [Number.isFinite(t.neutral) && "neutral score " + Math.round(t.neutral) + "/100", t.mood, t.artist && "by " + t.artist, t.license, t.duration && Math.round(t.duration) + " s"].filter(Boolean).join(" · ") : "";
    $("exMusicLevelVal").textContent = p.musicLevel + " dB";
    $("exMusicDuckVal").textContent = +p.musicDuck ? "−" + p.musicDuck + " dB" : "off";
    const smartOn = p.musicAuto !== false, strL = STRENGTH_LABEL[musicStrength(p)];
    document.querySelectorAll("#exSecMusic .ex-music-auto").forEach((el) => { el.hidden = !smartOn; });
    document.querySelectorAll("#exSecMusic .ex-music-manual").forEach((el) => { el.hidden = smartOn; });
    $("exMusicStrengthVal").textContent = strL; $("exMusicStrength").setAttribute("aria-valuetext", strL);
    $("exLogoOpacityVal").textContent = Math.round(p.logoOpacity * 100) + "%";
    $("exLogoSizeVal").textContent = p.logoSize + "%";
    $("exLogoName").textContent = p.logoFile ? p.logoFile + " (project folder)" : "Built-in logo";
    const ls = logoSrc(p.logoFile, p.logoBust); if ($("exLogoImg").getAttribute("src") !== ls) $("exLogoImg").setAttribute("src", ls);
    $("exVoiceNorm").hidden = $("exVoicePreset").value !== "normalize"; if ($("exVoiceNorm")._vn) { if ($("exVoiceNorm").hidden) $("exVoiceNorm")._vn.stop(); else if ($("dlgExport").open) $("exVoiceNorm")._vn.warm(); }
    $("exSecVoice").classList.toggle("off", !p.voice); $("exSecVoice").classList.toggle("replaced", exUseVoiceFile()); $("exSecMusic").classList.toggle("off", !p.music); $("exSecLogo").classList.toggle("off", !p.logo);
    $("exFolder").value = meta.recordings || "recordings/";
    const rname = exRecording(), crisp = $("exVidCrisp").checked && !$("exVidCrisp").disabled;
    const auto = exDefaultName(rname, crisp);
    if (!ex.nameTouched || !$("exName").value) { $("exName").value = auto; ex.nameTouched = false; }
    ex.autoName = auto;
    const POS = { br: "bottom-right", bl: "bottom-left", tr: "top-right", tl: "top-left" };
    const out = ($("exName").value.trim() || auto || "…").replace(/\.mp4$/i, "") + ".mp4";
    const parts = [`<b>${esc(out)}</b> from ${rname ? esc(/\.session\.json$/.test(rname) ? "the session " + rname.replace(/\.session\.json$/, "") : rname) : "<i>no recording yet</i>"}`,
      `1080p30 ${$("exQuality").value === "smallest" ? "AV1/HEVC" : "H.264"}, slides ${crisp ? "re-rendered crisp" : "as recorded"}, ${{ best: "best", high: "high", upload: "Upload (H.264, smaller file, same look)", smallest: "Smallest upload (AV1/HEVC, same look)", small: "smaller-file" }[$("exQuality").value]} quality`,
      exUseVoiceFile() ? `your enhanced voice (${esc(ex.vf.enhanced)}${p.voiceFileLufs !== false ? ", -16 LUFS" : ""})`
        : p.voice ? `podcast voice (${$("exVoicePreset").selectedOptions[0].text.split(" (")[0]}, ${p.voiceLufs} LUFS)` : "voice as recorded",
      p.music ? (smartOn ? `music: ${esc(pl.map(musicTitle).join(" → ") || "—")}, Smart mix (${strL})`
        : `music: ${esc(pl.map(musicTitle).join(" → ") || "—")} at ${p.musicLevel} dB${+p.musicDuck ? ", ducked " + p.musicDuck + " dB" : ""}`) : "no music",
      p.logo ? `logo ${POS[p.logoPos] || "bottom-right"} ${Math.round(p.logoOpacity * 100)}%` : "no logo"];
    const extras = exExtras().map((x) => ({ stills: "contact sheet + PDF", cues: "cue sheet", build: "slide clips", golden: "golden check" }[x]));
    $("exSummary").innerHTML = "Will produce " + parts.join(" · ") + (extras.length ? " · then " + extras.join(", ") : "") + (p.music ? " · + music-credits.txt" : "");
    if (typeof exMix !== "undefined" && exMix) exMix.refresh();
    if (typeof foldShow === "function") foldShow();
  }
  function exSet(patch, soon) {
    Object.assign(prefs, patch); if (soon) saveSoon(); else save(); exShow();
    // a setting the export profile manages is remembered for THIS project (profile = defaults, project on top)
    const keys = (ex.prof && ex.prof.keys) || [];
    Object.keys(patch).filter((k) => keys.includes(k)).forEach((k) => profPost({ action: "override", key: k, value: patch[k] }, true));
  }
  // ---- export profiles (brand presets): Auto from the language, or chosen and remembered per project
  async function profPost(body, quiet) {
    let r;
    try { r = await (await fetch("/live/profiles", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json(); }
    catch (e) { r = { ok: false, error: e.message }; }
    if (!r.ok) { setStatus("Profile: " + r.error, true); return null; }
    if (!quiet) exProfShow(r, true); else ex.prof = r;
    return r;
  }
  async function exProfiles() {
    try { exProfShow(await (await fetch("/live/profiles")).json(), true); } catch (_) {}
  }
  function exProfShow(info, apply) {
    ex.prof = info;
    const cur = info.current || {};
    $("exProfile").innerHTML = `<option value="auto">Auto (from the video's language)</option>` +
      info.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.name)}${p.builtin ? "" : " (yours)"}</option>`).join("");
    $("exProfile").value = cur.chosen || "auto";
    $("exProfileBadge").textContent = cur.badge || "";
    const p = info.profiles.find((x) => x.id === cur.id) || {};
    $("exProfileNote").textContent = [p.note, p.theme ? "theme " + p.theme : "", p.captionsDirection ? "captions " + p.captionsDirection.toUpperCase() + (p.captionsFont ? " · " + p.captionsFont : "") : "",
      p.channelName ? "channel " + p.channelName + (p.channelHandle ? " " + p.channelHandle : "") : "",
      Object.keys(info.overrides || {}).length ? "this project changes: " + Object.keys(info.overrides).join(", ") : ""].filter(Boolean).join(" · ");
    $("exProfDelete").disabled = !!p.builtin;
    $("exProfLangTo").innerHTML = info.profiles.map((x) => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join("");
    $("exProfLangTo").value = info.map[$("exProfLang").value] || "";
    if (apply && info.effective) { Object.assign(prefs, info.effective); exFill(); exAvailability(); exShow(); }
  }
  $("exProfile").onchange = () => profPost({ action: "use", id: $("exProfile").value });
  $("exProfDup").onclick = () => { const p = ex.prof && ex.prof.current; const n = prompt("Name of the copy", ""); if (p && n) profPost({ action: "duplicate", id: p.id, name: n }).then((r) => r && profPost({ action: "use", id: r.id })); };
  $("exProfRename").onclick = () => { const p = ex.prof && ex.prof.current; const n = p && prompt("New name", ""); if (n) profPost({ action: "rename", id: p.id, name: n }); };
  $("exProfDelete").onclick = () => { const p = ex.prof && ex.prof.current; if (p && confirm("Delete this profile?")) profPost({ action: "delete", id: p.id }); };
  $("exProfReset").onclick = () => profPost({ action: "reset" });
  $("exProfExport").onclick = async () => { const p = ex.prof && ex.prof.current; const r = p && await profPost({ action: "export", id: p.id }, true); if (r && r.file) dl(new Blob([JSON.stringify(r.file, null, 1)], { type: "application/json" }), p.id + ".khordegir-profile.json"); };
  $("exProfImport").onchange = async () => { const f = $("exProfImport").files[0]; if (!f) return; try { await profPost({ action: "import", data: JSON.parse(await f.text()) }); setStatus("Profile imported"); } catch (e) { setStatus("Import: " + e.message, true); } $("exProfImport").value = ""; };
  $("exProfLogo").onchange = async () => {
    const f = $("exProfLogo").files[0], p = ex.prof && ex.prof.current; if (!f || !p) return;
    const ext = (f.name.match(/\.[a-z]+$/i) || [".png"])[0];
    const r = await (await fetch(`/live/profiles/logo?id=${encodeURIComponent(p.id)}&ext=${encodeURIComponent(ext)}`, { method: "POST", body: f })).json();
    if (r.ok) { exProfShow(r, true); setStatus("Logo set for the profile"); } else setStatus("Logo: " + r.error, true);
    $("exProfLogo").value = "";
  };
  $("exProfLang").onchange = () => { if (ex.prof) $("exProfLangTo").value = ex.prof.map[$("exProfLang").value] || ""; };
  $("exProfLangTo").onchange = () => profPost({ action: "map", lang: $("exProfLang").value, id: $("exProfLangTo").value });
  // one opening at a time (the restored dialog at start-up and a click on a chip must not both fill it)
  function openExport() { return ex.opening || (ex.opening = openExportNow().finally(() => { ex.opening = null; })); }
  // the panel shows another export's progress / result (a job still running, or one of another episode): that job
  // goes on in the Jobs dock + its chip, and the panel becomes a fresh Export page for THIS project's takes
  function exDetach() {
    if (!ex.job && $("exProgress").hidden) return false;
    const was = ex.job;
    ex.gen = (ex.gen || 0) + 1; clearTimeout(ex.poll);
    ex.job = null; ex.unseen = false; ex.sawRun = "";
    if (window.KhAutoClose && KhAutoClose.disarm) KhAutoClose.disarm($("dlgExport"), false);
    exReset(); $("exProgress").hidden = true; $("exProgress").classList.remove("ok", "bad");
    if (was && was.job && window.JobPanel) window.JobPanel.track(was.job);  // stays in the Jobs dock / queue
    return !!was;
  }
  async function openExportNow() {
    if ($("dlgExport").open) {  // already on screen (or minimised to its chip)
      const running = !!ex.job;
      if (exDetach() || !ex.recs || ex.recsFor !== meta.project) { await exRefreshTakes(); exFill(); exAvailability(); exShow(); }
      if (exFloat) exFloat.show();
      if (running) setStatus("The other export goes on in Jobs & queue — set this one up; Export queues it after that one");
      return;
    }
    closeMenus();
    if (rec) setStatus("Recording — set the export up now; Export starts it once the take is saved", "warn");
    await exRefreshTakes();
    if (!musicTracks.length) { try { musicTracks = (await (await fetch("/live/music")).json()).tracks || []; } catch (_) { musicTracks = []; } }
    await exProfiles();
    // a result you have not seen yet (it ended while the panel was minimised or closed) stays: the report, Copy details,
    // Resume; otherwise a fresh page. An export still running (or of another episode) is not shown here: it is in Jobs.
    if (ex.job && !exMine(ex.job)) exDetach();
    if (!ex.job && !ex.unseen) { $("exProgress").hidden = true; }
    ex.unseen = false;
    exFill(); exAvailability(); exShow();
    // a floating panel, not a modal: the Studio stays usable (record, flag, next slide, menus) while it is open
    if (exFloat) exFloat.show(); else $("dlgExport").showModal();
    if (!$("exVoiceNorm").hidden) $("exVoiceNorm")._vn.warm(); // Normalize only: measure the take while the dialog is read
    remember({ dialog: "export" });
  }
  // the take list of the OPEN project (a new take recorded since the panel opened is in it)
  async function exRefreshTakes() {
    try { ex.recs = (await (await fetch("/live/recordings", { cache: "no-store" })).json()).recordings || []; } catch (_) { ex.recs = []; }
    ex.recsFor = meta.project;
    const takes = ex.recs.filter((r) => r.session || exIsTake(r.name));
    $("exRec").innerHTML = takes.map((r) => `<option value="${esc(r.name)}">${esc(r.session ? "⚑ " + r.name.replace(/\.session\.json$/, "") + " (session)" : r.name)} · ${(r.bytes / 1e6).toFixed(1)} MB${r.mp4 ? " · mp4 ✓" : ""}</option>`).join("");
    // the recording selected last time in THIS project (session restore, Open recent → a recording)
    const want = snapshot.recording && takes.some((r) => r.name === snapshot.recording) ? snapshot.recording : "";
    if (want) $("exRec").value = want;
    document.querySelectorAll("input[name=exSource]").forEach((i) => { i.checked = false; });
    if (want && (snapshot.exportSource === "pick" || want !== exLastTake())) $("exSrcPick").checked = true;
    else if (prefs.exportSource === "pick" && takes.length) $("exSrcPick").checked = true;
    ex.nameTouched = false; $("exName").value = ""; ex.provFor = "";
  }
  /** Is this export job of the project open now? (a job of the previous episode lives in Jobs & queue, not here) */
  function exMine(j) { return !j || !j.project || !meta.project || samePath(j.project, meta.project); }
  // 🎧 Listen to the mix: an excerpt of the chosen take with exactly the export's sound chain (voice preset + loudness or
  // your enhanced voice file, music, limiter) — renders again by itself when one of those settings changes
  const exMixSig = () => JSON.stringify([exRecording(), exUseVoiceFile(),
    Object.keys(prefs).filter((k) => /^(voice|music)/.test(k)).sort().map((k) => [k, prefs[k]])]);
  const exMix = window.KhMixPreview ? window.KhMixPreview.make($("exMix"), {
    request: () => { const r = exRecording(); return r ? { recording: r, prefs, voiceFile: exUseVoiceFile(), voiceFileLufs: prefs.voiceFileLufs !== false ? -16 : "off" } : null; },
    signature: exMixSig, onStatus: setStatus,
    target: () => (exUseVoiceFile() ? (prefs.voiceFileLufs !== false ? -16 : NaN) : prefs.voice ? +prefs.voiceLufs : NaN),
    // the "Mix" row: the same Smart mix switch + strength as Export → Background music (one shared setting)
    mix: { get: () => ({ music: !!prefs.music, auto: prefs.musicAuto !== false, strength: musicStrength(prefs) }),
      set: (patch) => { const o = {}; if ("auto" in patch) o.musicAuto = !!patch.auto; if ("strength" in patch) o.musicStrength = patch.strength; exSet(o, true); exFill(); } },
    onResult: () => { if (typeof foldShow === "function") foldShow(); },
  }) : null;
  window.studio.exMix = exMix;
  function exStopPreview() { if (exMix) exMix.stop(); const a = $("exMusicAudio"); a.pause(); $("exMusicPlay").textContent = "▶ Play"; $("exMusicPlay").setAttribute("aria-pressed", "false"); }
  $("exClose").onclick = () => $("dlgExport").close();
  // Export… floats (float-window.js): drag by its title bar, resize from its corner, minimise to a chip (bottom left:
  // step, %, ETA; green / red when done / failed). Where it is, its size and whether it is minimised are in the prefs.
  const exFloat = window.KhFloat ? window.KhFloat.make($("dlgExport"), {
    key: "export", label: "Export", handle: $("exHead"), minButton: $("exMin"),
    load: () => (prefs.floatWin && prefs.floatWin.export) || {},
    save: (st) => { prefs.floatWin = Object.assign({}, prefs.floatWin, { export: st }); saveSoon(); },
    reopen: () => openExport(), owns: (job) => !!job && job.id === ex.cur,  // the job it started last
  }) : null;
  window.studio.exportFloat = exFloat;
  // floating panels' places (Jobs & queue …) and the queue switches, kept in the prefs like Export…'s
  window.studio.saveFloat = (key, st) => { prefs.floatWin = Object.assign({}, prefs.floatWin, { [key]: st }); saveSoon(); };
  window.studio.saveQueue = (lanes) => { prefs.queue = { export: { parallel: !!lanes.export.parallel, limit: lanes.export.limit }, upload: { parallel: !!lanes.upload.parallel, limit: lanes.upload.limit } }; saveSoon(); };
  $("dlgExport").addEventListener("close", () => { exStopPreview(); flushSave(); remember({ dialog: "" }); });
  document.querySelectorAll("input[name=exSource]").forEach((i) => i.addEventListener("change", () => { prefs.exportSource = i.value === "session" ? "auto" : i.value; saveSoon(); exAvailability(); exShow(); }));
  $("exRec").onchange = () => { $("exSrcPick").checked = true; prefs.exportSource = "pick"; saveSoon(); remember({ recording: $("exRec").value, exportSource: "pick" }); exAvailability(); exShow(); };
  ["exVidRecorded", "exVidCrisp"].forEach((id) => $(id).addEventListener("change", () => { exSet({ exportVideo: $("exVidCrisp").checked ? "crisp" : "recorded" }, true); exAvailability(); }));
  // one click: re-render the slides from the take's own project (voice + beat timings kept) and export
  $("exProvFix").onclick = () => { $("exVidCrisp").checked = true; exSet({ exportVideo: "crisp" }, true); exAvailability(); if (!$("exGo").disabled) $("exGo").click(); };
  $("exQuality").onchange = () => exSet({ exportQuality: $("exQuality").value }, true);
  $("exVoice").onchange = () => exSet({ voice: $("exVoice").checked });
  $("exVoicePreset").onchange = () => exSet({ voicePreset: $("exVoicePreset").value });
  $("exVoiceLufs").onchange = () => { exSet({ voiceLufs: parseFloat($("exVoiceLufs").value) || -16 }); exNorm.stale(); };
  // Normalize only: instant A/B of the take chosen above (Original / Normalized at the same spot, before/after LUFS + true peak)
  const exNorm = normPanel($("exVoiceNorm"), { recording: async () => { const r = exRecording(); return exIsTake(r) ? r : exLastTake(); },
    settings: () => ({ lufs: parseFloat($("exVoiceLufs").value) || -16, truePeak: +prefs.voiceTruePeak || -1 }) });
  $("dlgExport").addEventListener("close", () => exNorm.stop());
  $("exVoicePreview").onclick = async () => {
    const r = exRecording(), name = exIsTake(r) ? r : exLastTake();
    if (!name) { setStatus("No take to preview — record one first", true); return; }
    runTool("voice_preview", name);
  };
  $("exVoiceMore").onclick = () => { $("dlgExport").close(); openPrefs("voice"); };
  $("exMusic").onchange = () => exSet({ music: $("exMusic").checked });
  $("exMusicPick").onchange = () => {
    const v = $("exMusicPick").value, pl = musicPlaylist();
    if (v && pl.length <= 1) commitMusic([v], false);
    if ($("exMusicPlay").getAttribute("aria-pressed") === "true") exPlay(true);
    exShow();
  };
  $("exMusicOne").onclick = () => { const v = $("exMusicPick").value; if (v) { prefs.music = true; $("exMusic").checked = true; commitMusic([v], false); } exShow(); };
  $("exMusicAdd").onclick = () => { const v = $("exMusicPick").value; if (v) { prefs.music = true; $("exMusic").checked = true; commitMusic(musicPlaylist().concat(v), false); } exShow(); };
  $("exMusicClear").onclick = () => { const v = $("exMusicPick").value; commitMusic(v ? [v] : [], false); exShow(); };
  function exPlay(restart) {
    const a = $("exMusicAudio"), id = $("exMusicPick").value;
    if (!id) return;
    if (!restart && !a.paused) { exStopPreview(); return; }
    if (exMix) exMix.stop();  // one sound at a time
    const src = "/live/music/file?id=" + encodeURIComponent(id);
    if (a.dataset.id !== id) { a.src = src; a.dataset.id = id; }
    a.volume = 0.8;
    a.play().then(() => { $("exMusicPlay").textContent = "■ Stop"; $("exMusicPlay").setAttribute("aria-pressed", "true"); })
      .catch((e) => { setStatus("Music preview: " + e.message, true); exStopPreview(); });
  }
  $("exMusicPlay").onclick = () => exPlay(false);
  $("exMusicAudio").addEventListener("ended", exStopPreview);
  $("exMusicUpload").onchange = async () => {
    const f = $("exMusicUpload").files[0]; if (!f) return;
    try {
      const r = await (await fetch("/live/music/upload?name=" + encodeURIComponent(f.name), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      musicTracks = (await (await fetch("/live/music")).json()).tracks || [];
      prefs.music = true; commitMusic([r.id], true); exFill();
    } catch (e) { setStatus("Music: " + e.message, true); }
    $("exMusicUpload").value = "";
  };
  const exNum = (id, d, lo, hi) => { const v = parseFloat($(id).value); return Math.max(lo, Math.min(hi, Number.isFinite(v) ? v : d)); };
  $("exMusicAuto").onchange = () => exSet({ musicAuto: $("exMusicAuto").value !== "manual" });
  $("exMusicStrength").oninput = () => exSet({ musicStrength: STRENGTHS[+$("exMusicStrength").value] || "balanced" }, true);
  $("exMusicLevel").oninput = () => exSet({ musicLevel: exNum("exMusicLevel", -14, -36, -4) }, true);
  $("exMusicDuck").oninput = () => exSet({ musicDuck: exNum("exMusicDuck", 9, 0, 18) }, true);
  $("exMusicFadeIn").onchange = () => exSet({ musicFadeIn: exNum("exMusicFadeIn", 1.5, 0, 20) }, true);
  $("exMusicFadeOut").onchange = () => exSet({ musicFadeOut: exNum("exMusicFadeOut", 4, 0, 30) }, true);
  $("exLogo").onchange = () => exSet({ logo: $("exLogo").checked });
  $("exLogoPos").onchange = () => exSet({ logoPos: $("exLogoPos").value });
  $("exLogoOpacity").oninput = () => exSet({ logoOpacity: exNum("exLogoOpacity", 0.35, 0, 1) }, true);
  $("exLogoSize").oninput = () => exSet({ logoSize: exNum("exLogoSize", 12, 4, 30) }, true);
  $("exLogoDefault").onclick = () => exSet({ logoFile: "", logoBust: Date.now() });
  $("exLogoUpload").onchange = async () => {
    const f = $("exLogoUpload").files[0]; if (!f) return;
    try {
      const r = await (await fetch("/live/logo?name=" + encodeURIComponent(f.name), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      $("exLogo").checked = true; exSet({ logo: true, logoFile: r.file, logoBust: Date.now() });
    } catch (e) { setStatus("Logo: " + e.message, true); }
    $("exLogoUpload").value = "";
  };
  ["exStills", "exCues", "exBuild", "exGolden"].forEach((id) => $(id).addEventListener("change", () => exSet({ exportExtras: exExtras().join(",") }, true)));
  $("exOpenAfter").onchange = () => exSet({ exportOpen: $("exOpenAfter").checked }, true);
  $("exPublish").onchange = () => { exSet({ exportPublish: $("exPublish").checked }, true); exUpShow(); };
  // the upload fields (title, description, tags, playlist, AI content) right here when Upload is ticked; edits are saved
  const exUp = window.KhUploadFields ? KhUploadFields.make($("exUpFields"), {}) : null;
  window.studio.exUp = exUp;
  function exUpShow() {
    const on = $("exPublish").checked && !!exUp;
    $("exUpFields").hidden = !on;
    if (on) exUp.load();
  }
  // ---- Export… sections fold (tidy page): each optional section is one header row — its switch and a one-line
  // summary of its settings — and shows its details only while it is switched on. Clicking the header (or its ▸
  // button: Enter / Space) folds / unfolds it by hand; that choice is remembered per section in prefs.exSecOpen.
  // A section that is switched off always stays folded. Sections without a switch fold by hand only.
  var FOLD_POS = { br: "bottom right", bl: "bottom left", tr: "top right", tl: "top left" };
  var FOLD = {  // var: exShow (hoisted, may run before this line) checks it is set
    exSecListen: { open: true, sum: () => {
      const st = exMix && exMix.state(), r = st && st.res;
      if (r && r.smart && r.smart.line) return r.smart.line;
      if (r && r.loudness && r.loudness.mix) return "Final mix " + (+r.loudness.mix.lufs).toFixed(1) + " LUFS";
      return "Hear an excerpt of the finished sound before you export";
    } },
    exSecVoice: { toggle: "exVoice", sum: () => (exUseVoiceFile() ? "Replaced by your enhanced voice file"
      : ($("exVoicePreset").selectedOptions[0] || { text: "" }).text.split(" (")[0] + " · " + prefs.voiceLufs + " LUFS") },
    exSecExtVoice: { open: () => exUseVoiceFile(), sum: () => {
      const f = ex.vf && ex.vf.enhanced;
      if (exUseVoiceFile()) return "Using " + f + (prefs.voiceFileLufs !== false ? " · normalised to -16 LUFS" : " · as delivered");
      return f ? f + " is ready — not used" : "Not used — export the voice, enhance it (Adobe Podcast …), drop it back";
    } },
    exSecMusic: { toggle: "exMusic", sum: () => {
      const pl = musicPlaylist(prefs).map(musicTitle).join(" → ") || "—";
      return (prefs.musicAuto !== false ? "Auto (smart) · " + STRENGTH_LABEL[musicStrength(prefs)]
        : "Manual · " + prefs.musicLevel + " dB" + (+prefs.musicDuck ? " · ducks " + prefs.musicDuck + " dB" : " · no ducking")) + " · " + pl;
    } },
    exSecLogo: { toggle: "exLogo", sum: () => (FOLD_POS[prefs.logoPos] || "bottom right") + " · " + Math.round(prefs.logoOpacity * 100) + "% opacity · size " + prefs.logoSize + "%" },
    exSecBrand: { toggle: "exBrand", sum: () => (window.KhBranding ? window.KhBranding.summary(prefs, window.KhBranding.who()) : "") },
    exSecExtras: { open: false, sum: () => {
      const x = exExtras().map((v) => ({ stills: "contact sheet + PDF", cues: "cue sheet + edit list", build: "slide clips + prompter", golden: "golden check" }[v]));
      return x.length ? x.join(", ") : "None";
    } },
    exSecPublish: { toggle: "exPublish", sum: () => ($("exPubWhen").value === "custom"
      ? ($("exPubAt").value ? "Publishes " + $("exPubAt").value.replace("T", " ") : "At a time you choose") : "Next free slot (channel.yaml)") + " · uploaded private until then" },
  };
  const foldSwitchOn = (id) => { const f = FOLD[id]; return !f.toggle || ($(f.toggle) && $(f.toggle).checked); };
  function foldOpen(id) {
    const f = FOLD[id], st = prefs.exSecOpen || {};
    if (!foldSwitchOn(id)) return false;
    if (Object.prototype.hasOwnProperty.call(st, id)) return !!st[id];
    if (typeof f.open !== "function") return f.open !== false;
    try { return !!f.open(); } catch (_) { return false; }  // a helper defined further down is not there yet at start-up
  }
  function foldToggle(id) {
    if (!foldSwitchOn(id)) return;  // a section that is off stays folded: its switch is the way in
    prefs.exSecOpen = Object.assign({}, prefs.exSecOpen, { [id]: !foldOpen(id) });
    saveSoon(); foldShow();
  }
  function foldShow() {
    if (!FOLD) return;
    Object.keys(FOLD).forEach((id) => {
      const fs = $(id), btn = $(id + "Fold"), sum = $(id + "Sum"); if (!fs || !btn) return;
      const on = foldSwitchOn(id), open = foldOpen(id);
      fs.classList.toggle("folded", !open);
      btn.setAttribute("aria-expanded", String(open));
      btn.setAttribute("aria-disabled", String(!on));
      btn.title = !on ? "Switch it on to see its settings" : open ? "Hide the details" : "Show the details";
      $(id + "Body").inert = !open;
      let t = "";
      try { t = on ? FOLD[id].sum() : "Off"; } catch (_) { t = ""; }
      if (sum.textContent !== t) sum.textContent = t;
      sum.title = t;
    });
  }
  (function foldInit() {
    Object.entries(FOLD).forEach(([id, f]) => {
      const fs = $(id); if (!fs || fs.querySelector(":scope > .ex-body")) return;
      const lg = fs.querySelector(":scope > legend");
      const body = document.createElement("div"); body.className = "ex-body"; body.id = id + "Body";
      const inner = document.createElement("div"); inner.className = "ex-body-in"; body.appendChild(inner);
      [...fs.childNodes].forEach((n) => { if (n !== lg) inner.appendChild(n); });
      fs.appendChild(body);
      const btn = document.createElement("button"); btn.type = "button"; btn.className = "ex-fold"; btn.id = id + "Fold";
      btn.setAttribute("aria-controls", body.id); btn.setAttribute("aria-expanded", "false");
      const chev = '<span class="ex-chev" aria-hidden="true">▸</span>';
      if (f.toggle) {  // [▸] [☑ Background music] summary
        btn.innerHTML = chev; btn.setAttribute("aria-label", "Details: " + lg.textContent.trim());
        lg.prepend(btn);
      } else {         // [▸ Extras (after the MP4)] summary — the title is the button
        btn.innerHTML = chev; [...lg.childNodes].forEach((n) => btn.appendChild(n)); lg.appendChild(btn);
      }
      const sum = document.createElement("span"); sum.className = "ex-sum"; sum.id = id + "Sum";
      lg.appendChild(sum);
      fs.classList.add("ex-fold-sec");
      btn.addEventListener("click", (ev) => { ev.preventDefault(); foldToggle(id); });
      // the rest of the header row (the summary, the empty space) folds too; the switch itself only switches
      lg.addEventListener("click", (ev) => { if (ev.target.closest("button, input, label, select, a")) return; foldToggle(id); });
      // switched on → opens (a fold by hand is forgotten), switched off → folds
      if (f.toggle) $(f.toggle).addEventListener("change", () => {
        if (prefs.exSecOpen && id in prefs.exSecOpen) { const o = Object.assign({}, prefs.exSecOpen); delete o[id]; prefs.exSecOpen = o; saveSoon(); }
        foldShow();
      });
    });
    ["exPubAt", "exPubWhen", "exVoiceFileUse", "exVoiceFileLufs"].forEach((x) => $(x) && $(x).addEventListener("change", foldShow));
    foldShow();
  })();
  window.studio.exFold = { open: foldOpen, toggle: foldToggle, show: foldShow };
  $("exPubWhen").onchange = () => exSet({ exportPubWhen: $("exPubWhen").value }, true);
  // what Export → Upload + schedule sends: {when: ISO (UTC) or "" = next free channel slot, force}
  function exPublishBody() {
    if (!$("exPublish").checked) return null;
    let when = "";
    if ($("exPubWhen").value === "custom") {
      const v = $("exPubAt").value;
      if (!v) throw new Error("choose the publish date + time, or pick “Next free slot”");
      const d = new Date(v);
      if (!(d > new Date())) throw new Error("the publish time is in the past");
      when = d.toISOString().replace(/\.\d{3}Z$/, "Z");
    }
    return { when, force: $("exPubForce").checked };
  }
  $("exName").addEventListener("input", () => { ex.nameTouched = !!$("exName").value.trim(); exShow(); });
  $("exOpenFolder").onclick = async () => {
    try { const r = await (await fetch("/live/reveal", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json(); setStatus(r.ok ? "Opened " + r.folder : r.error, !r.ok); }
    catch (e) { setStatus("Open folder: " + e.message, true); }
  };
  $("exReset").onclick = () => {
    const keep = { logoFile: prefs.logoFile }; // your uploaded logo file stays; everything else back to recommended
    EXPORT_KEYS.forEach((k) => { prefs[k] = JSON.parse(JSON.stringify(DEFAULTS[k])); });
    Object.assign(prefs, keep); save(); exFill(); exAvailability(); exShow();
    setStatus("Export settings reset to recommended (podcast voice off, no music, logo on bottom-right, high quality)");
  };
  $("exSaveDefault").onclick = () => {
    prefs.exportMyDefault = Object.fromEntries(EXPORT_KEYS.map((k) => [k, prefs[k]]));
    save(); $("exLoadDefault").hidden = false; setStatus("Saved these export settings as your default");
  };
  $("exLoadDefault").onclick = () => {
    const d = prefs.exportMyDefault; if (!d || typeof d !== "object") return;
    EXPORT_KEYS.forEach((k) => { if (k in d) prefs[k] = d[k]; });
    save(); exFill(); exAvailability(); exShow(); setStatus("Your default export settings are back");
  };
  $("exForm").addEventListener("submit", (ev) => { if (ev.submitter !== $("exGo")) return; ev.preventDefault(); });
  $("exGo").onclick = async () => {
    let body = null;
    try { await exGo((b) => { body = b; }); }
    catch (e) { exFailed(window.KhError ? KhError.fromException(e, "Export dialog (exGo)", body) : { message: String(e && e.message || e) }); }
  };
  async function exGo(keep) {
    const recording = exRecording();
    if (exRecBusy(recording)) { setStatus("This take is being recorded — stop it first (another take can be exported now)", true); return; }
    if (!recording) { setStatus("No recording yet — press R to record a take first", true); return; }
    exStopPreview();
    const name = $("exName").value.trim();
    const body = { prefs, recording, crisp: $("exVidCrisp").checked && !$("exVidCrisp").disabled, quality: $("exQuality").value,
      name: name.replace(/\.mp4$/i, "") === ex.autoName ? "" : name, extras: exExtras(),
      voiceFile: exUseVoiceFile(), voiceFileLufs: prefs.voiceFileLufs !== false ? -16 : "off" };
    keep(body);
    try { body.publish = exPublishBody(); } catch (e) { setStatus("Upload after export: " + e.message, true); $("exPubAt").focus(); return; }
    if (body.publish && exUp) {  // your last edit is saved before the export starts; a field YouTube would refuse stops it now
      await exUp.flush();
      const bad = exUp.errors();
      if (bad.length) { setStatus("Upload after export: fix the upload details first — " + bad.join("; "), true); $("exUpFields").scrollIntoView({ block: "center" }); return; }
    }
    clearTimeout(saveTimer); saveTimer = 0;
    try { localStorage.setItem(LS, JSON.stringify(prefs)); } catch (_) {}
    await saving;
    exReset();
    $("exError").dataset.khBusy = "1";  // an uncaught page error while starting shows up here too
    $("exProgress").hidden = false; $("exProgress").classList.remove("ok", "bad"); $("exBar").removeAttribute("value");
    $("exStep").textContent = "Starting…";
    const r = await KhError.fetchJSON("/live/export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }, body);
    if (!r.ok) {
      r.report.title = "Export could not start";
      exFailed(r.report);
      return;
    }
    exWatch(r, body);
  }
  // ---- the job strip: the running export in one line (title · bar · % · step · ETA · Pause · Details · Jobs), so the
  // form above keeps its room and stays editable; Details opens the steps + log in their own capped scroll area
  const EX_DET = "kh.export.details";
  function exDetails(open, remember) {
    const pr = $("exProgress");
    pr.classList.toggle("collapsed", !open);
    $("exSDetails").setAttribute("aria-expanded", String(!!open));
    $("exSDetails").textContent = open ? "Details ▴" : "Details ▾";
    if (remember) { try { localStorage.setItem(EX_DET, open ? "1" : ""); } catch (_) {} }
  }
  const exDetailsPref = () => { try { return localStorage.getItem(EX_DET) === "1"; } catch (_) { return false; } };
  function exStrip(s, m) {
    const st = !s ? "starting" : s.status === "running" ? (s.pause_req ? "pausing" : "running") : s.status;
    const exj = (s && s.export) || ex.job || {};
    const name = exj.outName || (ex.job && ex.job.outName) || "";
    $("exSTitle").textContent = (exj.publish || (ex.job && ex.job.publish) ? "Export + upload " : "Export ") + name;
    $("exSIco").innerHTML = st === "done" ? "✓" : st === "failed" ? "✗" : st === "paused" ? "⏸" : '<i class="fl-spin"></i>';
    const pct = m ? Math.floor(m.overall) : 0;
    $("exSPct").textContent = m && st !== "failed" ? pct + "%" : "";
    $("exSEta").textContent = m && m.eta != null ? "ETA " + window.JobPanel.fmtTime(m.eta) : "";
    $("exSBar").querySelector("i").style.width = (st === "done" ? 100 : pct) + "%";
    $("exSBar").setAttribute("aria-valuenow", String(pct));
    $("exSLine").textContent = m ? m.line : "Starting…";
    $("exProgress").dataset.state = st;
    $("exSPause").hidden = !(s && s.status === "running" && !s.pause_req && (s.spec || s.queue || s.chain));
    $("exSPause")._job = s || null;
    $("exNextNote").hidden = !(s && s.status === "running");
    // paused: its Resume / Start over are in the details — open them once
    if (st === "paused" && $("exProgress").dataset.openedFor !== (s && s.id)) { $("exProgress").dataset.openedFor = s.id; exDetails(true, false); }
  }
  $("exSDetails").onclick = () => exDetails($("exProgress").classList.contains("collapsed"), true);
  $("exSJobs").onclick = () => { if (window.KhJobs) window.KhJobs.openQueue(); };
  $("exSPause").onclick = async () => {
    const j = $("exSPause")._job; if (!j || !window.JobPanel) return;
    $("exSPause").disabled = true;
    try { await window.JobPanel.act(j, "pause", null); } finally { $("exSPause").disabled = false; }
  };
  function exReset() {
    exDetails(exDetailsPref(), false);
    $("exSTitle").textContent = "Export"; $("exSIco").innerHTML = '<i class="fl-spin"></i>'; $("exSPct").textContent = ""; $("exSEta").textContent = "";
    $("exSLine").textContent = "Starting…"; $("exSBar").querySelector("i").style.width = "0%"; $("exSPause").hidden = true; $("exNextNote").hidden = true;
    delete $("exProgress").dataset.state;
    $("exStep").hidden = true; $("exStep").classList.remove("ex-err");
    $("exError").hidden = true; $("exError").innerHTML = ""; $("exError").dataset.khBusy = "";
    $("exResult").innerHTML = ""; $("exLog").textContent = ""; $("exJob").innerHTML = "";
  }
  // a failed export: red, the full report (message, where + HTTP status, server traceback, request, JS stack, Copy
  // details) in the dialog, the same on the console + the Studio's terminal + the desktop app's terminal — never empty
  function exFailed(report, log) {
    const r = window.KhError ? KhError.make(report) : report;
    if (!log) $("exJob").innerHTML = "";  // not a job's failure: no earlier job's card under it
    $("exProgress").hidden = false; $("exProgress").classList.remove("ok"); $("exProgress").classList.add("bad"); $("exBar").value = 0;
    $("exStep").textContent = "✗ " + KhError.headline(r); $("exStep").hidden = false; $("exStep").classList.add("ex-err");
    $("exSIco").textContent = "✗"; $("exSLine").textContent = "✗ " + KhError.headline(r); $("exSPct").textContent = ""; $("exSEta").textContent = "";
    $("exSPause").hidden = true; $("exNextNote").hidden = true; $("exProgress").dataset.state = "failed";
    exDetails(true, false);  // the report, Copy details and Resume are right there
    if (window.KhError) { KhError.show($("exError"), r); KhError.report(r); }
    $("exError").dataset.khBusy = "1";
    $("exLog").textContent = log || (window.KhError ? KhError.text(r) : "✗ " + r.message);
    const det = $("exLog").closest("details"); if (det) det.open = true;
    setStatus(KhError.headline(r), true);
    ex.job = null; exAvailability();
    ex.unseen = !(exFloat && exFloat.expanded());
    return r;
  }
  // the log of a failed job, or — when its log is empty — the failed steps' own error + fix (never an empty log)
  function exJobLog(s) {
    if (s.output && s.output.trim()) return s.output;
    if (s.status !== "failed") return s.output || "";
    const lines = [];
    ((s.inner && s.inner.steps) || []).forEach((x) => { if (x.status === "failed") lines.push(`✗ ${x.label}: ${x.error || "failed"}` + (x.hint ? `\n  fix: ${x.hint}` : "")); });
    (s.chain || []).forEach((c) => { if (c.status === "failed" && !lines.length) lines.push(`✗ ${c.label} failed`); });
    (s.results || []).forEach((x) => { if (x.code && !lines.length) lines.push(`✗ ${x.label} exited with code ${x.code}`); });
    return (lines.length ? lines.join("\n") : "✗ the job failed without writing a log") + "\n(the Studio's terminal may have more)";
  }
  // Live progress of an export job (the shared job panel, also docked over the Studio) + Resume / Retry step / Start over
  function exWatch(r, body) {
    ex.job = r; ex.cur = r.job; exAvailability();
    setStatus("Exporting " + r.outName + (r.publish ? " → then upload + schedule on YouTube" : "") + " …");
    clearTimeout(ex.poll);
    // a newer export took the panel over: this one goes on in its own window / chip (job-windows.js), not here
    const gen = ex.gen = (ex.gen || 0) + 1;
    const tick = async () => {
      if (gen !== ex.gen) return;
      const url = "/live/run/" + encodeURIComponent(r.job);
      // while it runs, the last 12 kB of the log are plenty (the whole log is re-read when it ends, for the report)
      const s = await KhError.fetchJSON(url + (ex.sawRun === r.job ? "?tail=12000" : ""), undefined, { job: r.job });
      if (gen !== ex.gen) return;
      if (s.ok === false && s.report && /did not answer/.test(s.report.message)) { ex.poll = setTimeout(tick, 1500); return; }  // a blip: poll again
      if (s.ok === false || !s.status || s.status === "missing") {  // the job is unknown to the Studio: say so, don't just go red
        const rep = s.report || KhError.make({ where: url, message: s.error || "", request: { job: r.job } });
        rep.title = "The export job cannot be read";
        exFailed(rep);
        return;
      }
      const steps = s.steps || 1, done = s.status !== "running";
      if (!done) ex.sawRun = r.job;
      $("exBar").value = done ? 1 : Math.max(0.02, (Math.max(1, s.step) - 1) / steps);
      $("exStep").textContent = done ? (s.status === "done" ? "✓ Done" : "✗ Failed — see the log") : `Step ${s.step || 1} of ${steps}: ${s.label || "…"}`;
      // the log only when it is open and has changed: a 60 kB text node re-laid out twice a second was a real source
      // of lag in the Studio while exporting
      if (done || ($("exLog").closest("details") || {}).open) { const lt = exJobLog(s); if (lt !== ex.logShown) { ex.logShown = lt; $("exLog").textContent = lt; } }
      const exCls = () => "ex-progress" + ($("exProgress").classList.contains("collapsed") ? " collapsed" : "");
      if (window.JobPanel) {
        const m = window.JobPanel.renderInto($("exJob"), s, { log: false, onAction: async (job, mode, failed) => {
          const nr = await window.JobPanel.act(job, mode, failed);
          if (nr && nr.ok) { $("exProgress").className = exCls(); exReset(); exWatch(Object.assign({}, r, nr, { job: nr.job }), body); }
        } });
        exStrip(s, m);
      }
      if (!done) { ex.poll = setTimeout(tick, window.JobPanel && window.JobPanel.pollMs ? window.JobPanel.pollMs() : 1000); return; }
      if (s.outputCut) {  // the end of the job: the whole log for the report and the Details box
        const full = await KhError.fetchJSON(url, undefined, { job: r.job });
        if (full && full.output) { s.output = full.output; $("exLog").textContent = ex.logShown = exJobLog(s); }
      }
      if (s.stopped) $("exStep").textContent = "■ Stopped — press Resume from failed step to continue";
      const finished = !!((s.chain || [])[0] && s.chain[0].status === "done");
      $("exProgress").className = exCls() + " " + (s.status === "done" ? "ok" : "bad");
      if (s.status !== "done") {  // the full report: the reason, the failed step's fix, the log tail, the request
        const log = exJobLog(s);
        const why = log.trim().split("\n").filter((x) => /^\s*✗/.test(x)).pop();
        const failed = ((s.inner && s.inner.steps) || []).find((x) => x.status === "failed");
        const tb = (log.match(/Traceback \(most recent call last\):[\s\S]*?(?=\n✗|\n\S[^\n]*Error:[^\n]*\n|$)/) || [""])[0];
        exFailed({ where: "export job " + r.job + (s.label ? " · " + s.label : ""), message: (why || "").replace(/^\s*✗\s*/, "").trim()
            || (failed && failed.error) || "", hint: (failed && failed.hint) || "", traceback: tb, request: body,
          extra: "job log (last lines):\n" + log.split("\n").slice(-40).join("\n") }, log);
        ex.job = r;  // keep the result handling below
      }
      const u = (n) => "/recordings/" + encodeURIComponent(n) + "?v=" + Date.now();
      const links = [];
      const extras = (body && body.extras) || [];
      if (finished) {
        links.push(`<a href="${u(r.outName)}" target="_blank">▶ ${esc(r.outName)}</a> <span class="hint">${esc(r.out)}</span>`);
        if (r.music) links.push(`<a href="${u(r.outName.replace(/\.mp4$/i, "") + ".music-credits.txt")}" target="_blank">music-credits.txt</a> (paste in the description)`);
        const sm = (exJobLog(s).match(/Smart mix: music [^\n]+/g) || []).pop();  // music.smart_mix's report line
        if (r.music && sm) links.push(`<span class="ex-smart">${esc(sm.trim())}</span> · <a href="${u(r.outName.replace(/\.mp4$/i, "") + ".smart-mix.json")}" target="_blank">report</a>`);
        if (extras.includes("stills")) links.push('<a href="/project/contact-sheet.png" target="_blank">contact-sheet.png</a> · <a href="/project/slides.pdf" target="_blank">slides.pdf</a>');
        if (extras.includes("build")) links.push('<a href="/project/out/steps.json" target="_blank">steps.json</a> · <a href="/project/out/prompter.html" target="_blank">prompter.html</a>');
      }
      (s.results || []).slice(1).forEach((x) => { if (x.code) links.push("✗ " + esc(x.label) + " failed — see the log"); });
      if (r.publish && s.status === "done") {
        const m = (s.output || "").match(/✓ (https:\/\/youtu\.be\/[\w-]+)/);
        links.push("▶ YouTube: " + (m ? `<a href="${escA(m[1])}" target="_blank">${esc(m[1])}</a>` : "uploaded") +
          (r.publish.publish_at ? " · publishes " + esc(fmtDate(r.publish.publish_at)) : " · private"));
      }
      $("exResult").innerHTML = links.join("<br>");
      setStatus(s.status === "done" ? (r.publish ? "Exported, uploaded and scheduled: " + r.outName : "Exported " + r.out)
        : finished ? "Exported " + r.outName + " — the upload stopped: press Resume to continue (nothing is uploaded twice)"
        : "Export stopped — press Resume in Export… to continue from the failed step", s.status !== "done");
      ex.job = null; exAvailability();
      ex.unseen = !(exFloat && exFloat.expanded());
      if (finished && prefs.exportOpen) fetch("/live/reveal", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => {});
      // it ended well while you watched: "Done ✓ — closing in 3s", then the panel closes (Preferences → Recording →
      // Close job windows when done); the file stays one click away (toast: ▶ Play · Show · Exports…, and its chip)
      if (ex.sawRun === r.job && window.KhAutoClose && KhAutoClose.isSuccess(s) && exFloat && exFloat.expanded()) {
        const yt = (s.output || "").match(/✓ (https:\/\/youtu\.be\/[\w-]+)/);
        const actions = [{ label: "▶ Play", href: u(r.outName) }, { label: "Show", run: () => window.KhJobs && window.KhJobs.open(r.job) }];
        if (yt) actions.push({ label: "▶ YouTube", href: yt[1] });
        actions.push({ label: "Exports…", run: () => exportsDlg() });
        KhAutoClose.arm($("dlgExport"), { host: $("exProgress"), toast: { text: "✓ " + (r.publish ? "Exported + uploaded " : "Exported ") + r.outName, actions } });
      }
    };
    if (window.JobPanel) window.JobPanel.track(r.job);
    tick();
  }
  window.studio.openExport = openExport;
  // the page was reloaded (or reopened) while an export / upload runs in the Studio: the dialog follows it again
  async function exAdopt() {
    if (ex.job) return;
    let r;
    try { r = await (await fetch("/live/jobs")).json(); } catch (_) { return; }
    for (const j of (r && r.running) || []) {
      if (j.kind !== "export" && j.kind !== "upload") continue;
      let s;
      try { s = await (await fetch("/live/run/" + encodeURIComponent(j.id))).json(); } catch (_) { continue; }
      if (s && s.status === "running" && s.export && exMine(s.export)) { exReset(); $("exProgress").hidden = false; exWatch(Object.assign({ job: j.id }, s.export), null); return; }
    }
  }
  // closing the browser tab while an export / upload runs: ask first (the desktop app asks itself, with Hide / Stop —
  // desktop/lib/quitguard.js). The job runs in the Studio server, so it would go on; you just would not see it end.
  window.addEventListener("beforeunload", (ev) => {
    if (desk) return;
    if (!ex.job && !(window.KhFloat && window.KhFloat.running().length)) return;
    ev.preventDefault();
    ev.returnValue = "An export/upload is running.";
    return ev.returnValue;
  });

  // ---- external voice enhance (Adobe Podcast …): export the take's voice, bring the enhanced file back
  ex.vf = { recording: "", enhanced: "" }; ex.vfFor = null;
  const exUseVoiceFile = () => !!(ex.vf.enhanced && ex.vf.recording === exRecording() && $("exVoiceFileUse").checked);
  function exVoiceShow() {
    const v = ex.vf, name = exRecording(), off = (snapshot.voiceFileOff || []).includes(name);
    $("exVoiceExtract").disabled = !name;
    $("exVoiceFileUse").disabled = !v.enhanced; $("exVoiceFileUse").checked = !!v.enhanced && !off;
    $("exVoiceFileName").textContent = v.enhanced ? "— " + v.enhanced : name ? "— none for " + name.replace(/\.session\.json$/, " (session)") + " yet" : "";
    const c = v.check, lines = [];
    if (c && !c.error) {
      lines.push(`File ${c.file.toFixed(1)} s · take ${c.take.toFixed(1)} s` + (c.aligned ? ` · start lined up by ${(c.offset * 1000).toFixed(0)} ms` : " · starts line up"));
      if (c.warning) lines.push("⚠ " + c.warning);
    } else if (c && c.error) lines.push("⚠ could not check the file: " + c.error);
    if (v.exported) lines.push("Exported for enhance: " + v.exported);
    $("exVoiceFileInfo").textContent = lines.length ? lines.join(" · ") : "It replaces the take's sound (picture copied), lined up with the take; the built-in Podcast voice is then skipped. Music and logo are applied as usual.";
    $("exVoiceFileInfo").classList.toggle("why", !!(c && c.warning));
  }
  async function exVoiceRefresh(force) {
    const name = exRecording();
    if (!force && ex.vfFor === name) return;
    ex.vfFor = name; ex.vf = { recording: name, enhanced: "" };
    exVoiceShow();
    if (!name) return;
    try {
      const r = await (await fetch("/live/voice/file?check=1&recording=" + encodeURIComponent(name))).json();
      if (ex.vfFor !== name) return; // the source changed meanwhile
      if (r.ok) ex.vf = r;
    } catch (_) {}
    exVoiceShow(); exShow();
  }
  $("exVoiceFileUse").onchange = () => {
    const name = exRecording(), off = new Set(snapshot.voiceFileOff || []);
    if ($("exVoiceFileUse").checked) off.delete(name); else off.add(name);
    remember({ voiceFileOff: [...off].slice(-50) }); exShow();
  };
  $("exVoiceFileLufs").onchange = () => exSet({ voiceFileLufs: $("exVoiceFileLufs").checked }, true);
  async function exVoiceUpload(f) {
    const name = exRecording();
    if (!f || !name) { setStatus("Choose the recording first", true); return; }
    $("exVoiceFileInfo").textContent = `Saving ${f.name} next to ${name} and checking its length and start…`;
    try {
      const r = await (await fetch(`/live/voice/upload?recording=${encodeURIComponent(name)}&name=${encodeURIComponent(f.name)}`, { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: f })).json();
      if (!r.ok) throw new Error(r.error);
      const off = new Set(snapshot.voiceFileOff || []); off.delete(name); remember({ voiceFileOff: [...off] });
      ex.vf = r; ex.vfFor = name; exVoiceShow(); exShow();
      setStatus(`Enhanced voice saved as ${r.enhanced} — Export uses it for ${name}`);
    } catch (e) { setStatus("Enhanced voice: " + e.message, true); exVoiceShow(); }
  }
  $("exVoiceFile").onchange = () => { exVoiceUpload($("exVoiceFile").files[0]); $("exVoiceFile").value = ""; };
  const drop = $("exVoiceDrop");
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (ev) => { ev.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("over")));
  drop.addEventListener("drop", (ev) => { ev.preventDefault(); const f = ev.dataTransfer && ev.dataTransfer.files[0]; if (f) exVoiceUpload(f); });
  drop.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); $("exVoiceFile").click(); } });
  $("exVoiceExtract").onclick = async () => {
    const name = exRecording();
    if (!name) { setStatus("No recording yet", true); return; }
    $("exVoiceExtract").disabled = true; $("exVoiceExtractInfo").textContent = "Extracting the voice of " + name + "…";
    let r;
    try { r = await (await fetch("/live/voice/extract", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ recording: name, quality: $("exVoiceBits").value, mono: $("exVoiceMono").checked }) })).json(); }
    catch (e) { r = { ok: false, error: e.message }; }
    if (!r.ok) { $("exVoiceExtractInfo").textContent = "✗ " + r.error; $("exVoiceExtract").disabled = false; return; }
    const poll = async () => {
      let s; try { s = await (await fetch("/live/run/" + r.job)).json(); } catch (_) { setTimeout(poll, 1000); return; }
      if (s.status === "running") { setTimeout(poll, 700); return; }
      $("exVoiceExtract").disabled = false;
      if (s.status !== "done") { $("exVoiceExtractInfo").textContent = "✗ Could not extract the voice: " + (s.output || "").trim().split("\n").slice(-2).join(" "); return; }
      const warn = ((s.output || "").match(/⚠ (.*)/) || [])[1];
      $("exVoiceExtractInfo").innerHTML = `✓ <a href="/recordings/${encodeURIComponent(r.outName)}" target="_blank" download>${esc(r.outName)}</a> in ${esc(r.folder)} — upload it to Adobe Podcast Enhance, download the result and drop it below. ${esc(r.hint)}.` + (warn ? ` <span class="why">⚠ ${esc(warn)}</span>` : "");
      fetch("/live/reveal", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => {});
      exVoiceRefresh(true);
    };
    poll();
  };

  // ---------------------------------------------------------------- last state + recent (prefs_store on the server)
  let snapshot = {}, recent = [], stateTimer = 0, statePatch = {};
  function remember(patch) { // what to bring back next time; sent a moment later (one write per burst)
    Object.assign(snapshot, patch); Object.assign(statePatch, patch);
    clearTimeout(stateTimer);
    stateTimer = setTimeout(() => {
      const body = JSON.stringify(statePatch); statePatch = {};
      fetch("/live/state", { method: "POST", headers: { "Content-Type": "application/json" }, body }).catch(() => {});
    }, 300);
  }
  const ago = (t) => { const s = Date.now() / 1000 - (t || 0), d = Math.round(s / 86400); return s < 90 ? "just now" : s < 5400 ? Math.round(s / 60) + " min ago" : s < 129600 ? Math.round(s / 3600) + " h ago" : d + (d === 1 ? " day ago" : " days ago"); };
  // "Dec 18, 2026 · 3 days ago" — the actual date and how long ago (Open project, Open recent)
  const when = (t) => (t ? `${new Date(t * 1000).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })} · ${ago(t)}` : "");
  const newestFirst = (items) => items.slice().sort((a, b) => (+b.at || 0) - (+a.at || 0));
  function recentRows(items) {
    return items.map((r) => {
      const cur = r.kind === "project" ? r.path === meta.project : r.project === meta.project;
      const what = r.kind === "project" ? "🎬 " + esc(r.name) + ` <i class="hint">${esc(r.path)}</i>` : "🎞 " + esc(r.name) + ` <i class="hint">${esc((r.project || "").split(/[\\/]/).pop())}</i>`;
      const btn = r.kind === "project" && cur ? "<i>open</i>" : `<button type="button" class="btn" data-recent="${esc(r.path)}">${r.kind === "project" ? "Open" : "Export…"}</button>`;
      return `<div class="rec-row"><span class="nm">${what} · <span class="hint rec-when">${when(r.at)}</span></span>${btn}</div>`;
    }).join("");
  }
  async function openRecentPath(path) {
    const r = await (await fetch("/live/recent/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path }) })).json();
    if (!r.ok) { setStatus(r.error, true); return; }
    if (r.meta && r.meta.project !== meta.project) { await flushSave(); location.reload(); return; }
    $("dlgList").close();
    try { snapshot = (await (await fetch("/live/state")).json()).snapshot || snapshot; } catch (_) {}
    openExport();
  }
  async function openRecent() {
    try { recent = (await (await fetch("/live/state")).json()).recent || []; } catch (_) { recent = []; }
    const pr = newestFirst(recent.filter((r) => r.kind === "project")), rc = newestFirst(recent.filter((r) => r.kind === "recording"));
    list("Open recent", (pr.length ? "<h3>Projects</h3>" + recentRows(pr) : "") + (rc.length ? "<h3>Recordings</h3>" + recentRows(rc) : "")
      + (recent.length ? '<p><button type="button" class="btn" id="recentClear">Clear recent</button></p>' : '<p class="hint">Nothing opened yet — projects and the recordings you finish or export show up here.</p>'));
    $("listBody").querySelectorAll("[data-recent]").forEach((b) => { b.onclick = () => openRecentPath(b.dataset.recent); });
    const c = $("recentClear");
    if (c) c.onclick = async () => { await fetch("/live/recent/clear", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }); $("dlgList").close(); setStatus("Recent list cleared"); };
  }
  // ---------------------------------------------------------------- File → Open project: the Projects dialog
  // GET /live/projects (title, playlist + episode, status, language, words / runtime, thumbnail, pinned, archived);
  // POST /live/open {name} switches the Studio; POST /live/projects/mark {name, action} pins / archives (a name list in
  // videos/.studio-projects.json — nothing is moved or deleted); POST /live/projects/reveal {name} opens the folder.
  const pj = { all: [], f: "all", q: "", sort: localStorage.getItem("pjSort") || "recent", sel: "", elsewhere: [] };
  const agoLong = (t) => { const s = Date.now() / 1000 - (t || 0), m = Math.round(s / 60), h = Math.round(s / 3600), d = Math.round(s / 86400);
    return !t ? "" : s < 90 ? "just now" : s < 5400 ? m + " minutes ago" : s < 129600 ? h + (h === 1 ? " hour ago" : " hours ago") : d < 60 ? d + (d === 1 ? " day ago" : " days ago") : Math.round(d / 30) + " months ago"; };
  const mins = (sec) => (sec >= 60 ? "~" + Math.round(sec / 60) + " min" : sec ? "<1 min" : "");
  const pjNorm = (t) => String(t || "").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
  const pjHay = (p) => pjNorm([p.title, p.name, p.playlist_title, p.playlist, p.lang].join(" "));
  const pjMark = (text, q) => { const t = String(text || ""); if (!q) return esc(t); const i = pjNorm(t).indexOf(q); return i < 0 || pjNorm(t).length !== t.length ? esc(t) : esc(t.slice(0, i)) + "<mark>" + esc(t.slice(i, i + q.length)) + "</mark>" + esc(t.slice(i + q.length)); };
  const PJ_FILTERS = {
    all: (p) => !p.archived, playlist: (p) => !p.archived && !!p.playlist, notrec: (p) => !p.archived && (p.status === "planned" || p.status === "scripted"),
    recorded: (p) => !p.archived && p.status === "recorded", published: (p) => !p.archived && p.status === "published", archived: (p) => p.archived };
  const pjIc = (d) => `<svg class="pj-ic" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const PJ_IC = { folder: pjIc('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'),
    film: pjIc('<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>'),
    archive: pjIc('<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8M10 12h4"/>'),
    unarchive: pjIc('<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v10a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8M12 17v-5M9.5 14.5 12 12l2.5 2.5"/>'),
    pin: pjIc('<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>'),
    pinned: pjIc('<path fill="currentColor" d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>'),
    list: pjIc('<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>') };
  function pjSorted(items) {
    const by = { recent: (a, b) => (+b.mtime || 0) - (+a.mtime || 0),
      title: (a, b) => a.title.localeCompare(b.title, undefined, { sensitivity: "base" }),
      playlist: (a, b) => (!a.playlist - !b.playlist) || (a.playlist_title || "").localeCompare(b.playlist_title || "") || (a.episode - b.episode) || ((+b.mtime || 0) - (+a.mtime || 0)) }[pj.sort];
    return items.slice().sort((a, b) => (pj.sort !== "playlist" && (!a.pinned - !b.pinned)) || by(a, b) || a.name.localeCompare(b.name));
  }
  function pjRow(p, q) {
    const rtl = /[\u0600-\u06FF]/.test(p.title);
    const th = p.thumb ? `<img loading="lazy" alt="" src="/live/projects/thumb?name=${encodeURIComponent(p.name)}&v=${Math.round(p.mtime || 0)}" onerror="this.remove()">` : "";
    const ep = p.playlist ? `<span class="pj-pl" title="${escA(p.playlist_title)}">${PJ_IC.list} ${pjMark(p.playlist_title.replace(/\s*\|.*$/, ""), q)} · <b>Ep ${p.episode}</b></span>` : "";
    const facts = [p.lang ? `<span class="pj-lang">${esc(p.lang.toUpperCase())}</span>` : "", p.runtime ? `<span title="${(p.words || 0).toLocaleString()} words of narration, ${p.slides} slides">${mins(p.runtime)} · ${(p.words || 0).toLocaleString()} words</span>` : "",
      `<span class="pj-when" title="Last edited ${escA(when(p.mtime))}">edited ${agoLong(p.mtime)}</span>`].filter(Boolean).join("");
    return `<div class="pj-row${p.current ? " cur" : ""}${p.archived ? " arch" : ""}" role="option" tabindex="-1" data-name="${escA(p.name)}" aria-selected="false">
      <div class="pj-th">${th || esc((p.title || p.name).trim().charAt(0).toUpperCase())}</div>
      <div class="pj-main"><div class="pj-t"${rtl ? ' dir="rtl"' : ""} title="${escA(p.title)}">${pjMark(p.title, q)}</div>
        <div class="pj-sub"><code>${pjMark(p.name, q)}</code>${ep}${facts}</div></div>
      <div class="pj-side"><div class="pj-badges">${p.pinned ? '<span class="pj-pin" title="Pinned to the top">★ pinned</span>' : ""}${p.archived ? '<span class="pj-arch">archived</span>' : ""}<span class="pj-st" data-st="${escA(p.status)}" title="${p.status_from === "playlist" ? "Status in the playlist" : "From the folder (a take or an export = recorded)"}">${esc(p.status)}</span>${p.current ? '<span class="pj-here" title="This project is open in the Studio">● open</span>' : ""}</div>
        <div class="pj-acts">${p.current ? "" : `<button type="button" class="pl-go" data-pj="open" title="Open in the Studio (Enter)">▶ Open</button>`}<button type="button" data-pj="folder" title="Open the folder" aria-label="Open the folder">${PJ_IC.folder}</button><button type="button" data-pj="exports" title="Exports of this video" aria-label="Exports">${PJ_IC.film}</button>${p.archived ? "" : `<button type="button" data-pj="pin" aria-pressed="${p.pinned}" title="${p.pinned ? "Unpin" : "Pin to the top"}" aria-label="${p.pinned ? "Unpin" : "Pin"}">${p.pinned ? PJ_IC.pinned : PJ_IC.pin}</button>`}<button type="button" data-pj="archive" title="${p.archived ? "Unarchive — show it again" : "Archive — hide it from this list and Recent (nothing is deleted)"}">${p.archived ? PJ_IC.unarchive + " Unarchive" : PJ_IC.archive}</button></div></div></div>`;
  }
  function pjRender() {
    const q = pjNorm(pj.q.trim());
    const projs = pj.all.filter((p) => !p.template), tpl = pj.all.filter((p) => p.template);
    $("pjChips").querySelectorAll("button").forEach((b) => { b.classList.toggle("on", b.dataset.f === pj.f); b.setAttribute("aria-selected", b.dataset.f === pj.f); b.querySelector("i").textContent = projs.filter(PJ_FILTERS[b.dataset.f]).filter((p) => !q || pjHay(p).includes(q)).length; });
    const shown = pjSorted(projs.filter(PJ_FILTERS[pj.f]).filter((p) => !q || pjHay(p).includes(q)));
    $("pjCount").textContent = `${projs.filter((p) => !p.archived).length} videos` + (projs.some((p) => p.archived) ? ` · ${projs.filter((p) => p.archived).length} archived` : "");
    $("pjList").innerHTML = shown.map((p) => pjRow(p, q)).join("") || `<div class="pj-empty"><b>${q ? "No project matches “" + esc(pj.q.trim()) + "”" : pj.f === "archived" ? "Nothing archived" : "No projects here"}</b>${q && pj.f !== "all" ? "Try the All filter, or a shorter search." : pj.f === "archived" ? "Archive a project with the box button to hide it without deleting anything." : "Clear the search to see every project."}</div>`;
    const tplShown = pj.f !== "all" ? [] : tpl.filter((p) => !q || pjHay(p).includes(q));
    $("pjTpl").innerHTML = !tplShown.length ? "" : `<div class="pj-sec">Templates</div>` + tplShown.map((p) => `<div class="pj-row tpl" role="option" tabindex="-1" data-name="${escA(p.name)}"><div class="pj-main"><div class="pj-sub"><code>${esc(p.name)}</code><span>${esc(p.title)}</span><span class="pj-when" title="${escA(when(p.mtime))}">edited ${agoLong(p.mtime)}</span>${p.current ? '<span class="pj-here">● open</span>' : ""}</div></div><div class="pj-acts">${p.current ? "" : `<button type="button" class="pl-go" data-pj="open">▶ Open</button>`}<button type="button" data-pj="folder" title="Open the folder" aria-label="Open the folder">${PJ_IC.folder}</button></div></div>`).join("");
    const elseR = pj.f === "all" ? pj.elsewhere.filter((r) => !q || pjNorm(r.name + " " + r.path).includes(q)) : [];
    $("pjElse").innerHTML = elseR.length ? `<div class="pj-sec">Recent, in other folders</div>` + elseR.map((r) => `<div class="pj-row else rec-row" role="option" tabindex="-1" data-recent-path="${escA(r.path)}"><div class="pj-main"><div class="pj-sub nm"><span>${esc(r.name)}</span><code>${esc(r.path)}</code><span class="rec-when" title="${escA(when(r.at))}">${when(r.at)}</span></div></div><div class="pj-acts"><button type="button" class="pl-go" data-recent="${escA(r.path)}">▶ Open</button></div></div>`).join("") : "";
    const rows = pjRows();
    const keep = rows.find((r) => r.dataset.name === pj.sel);
    rows.forEach((r) => r.setAttribute("tabindex", r === (keep || rows[0]) ? "0" : "-1"));
    pjWire();
  }
  const pjRows = () => [...$("dlgProjects").querySelectorAll(".pj-row")];
  function pjFocus(row) { if (!row) return; pjRows().forEach((r) => { r.setAttribute("tabindex", r === row ? "0" : "-1"); r.setAttribute("aria-selected", r === row); }); pj.sel = row.dataset.name || ""; row.focus(); row.scrollIntoView({ block: "nearest" }); }
  async function pjOpen(name, btn) {
    const p = pj.all.find((x) => x.name === name);
    if (!p) return;
    if (p.current) { $("dlgProjects").close(); setStatus("Already open: " + p.title); return; }
    if (btn) btn.disabled = true;
    try {
      const r = await (await fetch("/live/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) })).json();
      if (r.ok) { await flushSave(); location.reload(); } else { setStatus(r.error, true); if (btn) btn.disabled = false; }
    } catch (e) { setStatus("Open project: " + e.message, true); if (btn) btn.disabled = false; }
  }
  async function pjAct(name, what, btn) {
    const p = pj.all.find((x) => x.name === name);
    if (!p) return;
    if (what === "open") return pjOpen(name, btn);
    if (what === "folder") { const j = await postJ("/live/projects/reveal", { name }).catch((e) => ({ ok: false, error: e.message })); return setStatus(j.ok ? "Opened " + j.folder : j.error, !j.ok); }
    if (what === "exports") return exportsDlg(null, name);
    const action = what === "pin" ? (p.pinned ? "unpin" : "pin") : (p.archived ? "unarchive" : "archive");
    if (action === "archive" && p.current && !confirm(`“${p.title}” is open in the Studio right now.\n\nArchive it anyway? It stays open; it is only hidden from this list and from Open recent. Nothing is moved or deleted.`)) return;
    try {
      const j = await postJ("/live/projects/mark", { name, action });
      pj.all.forEach((x) => { x.archived = j.archived.includes(x.name); x.pinned = j.pinned.includes(x.name); });
      const verb = { pin: "Pinned", unpin: "Unpinned", archive: "Archived", unarchive: "Unarchived" }[action];
      setStatus(`${verb}: ${p.title}${action === "archive" ? " — find it under the Archived filter" : ""}`);
      const rows = pjRows(), i = rows.findIndex((r) => r.dataset.name === name);
      pjRender();
      const again = pjRows();
      pjFocus(again.find((r) => r.dataset.name === name) || again[Math.min(i, again.length - 1)]);
    } catch (e) { setStatus("Projects: " + e.message, true); }
  }
  function pjWire() {
    $("dlgProjects").querySelectorAll(".pj-row").forEach((row) => {
      row.onclick = (ev) => { if (!ev.target.closest("button")) pjFocus(row); };
      row.ondblclick = (ev) => { if (ev.target.closest("button")) return; if (row.dataset.recentPath) openRecentPath(row.dataset.recentPath); else pjOpen(row.dataset.name); };
      row.querySelectorAll("[data-pj]").forEach((b) => (b.onclick = (ev) => { ev.stopPropagation(); pjAct(row.dataset.name, b.dataset.pj, b); }));
      row.querySelectorAll("[data-recent]").forEach((b) => (b.onclick = () => { $("dlgProjects").close(); openRecentPath(b.dataset.recent); }));
    });
  }
  async function openProject() {
    const d = $("dlgProjects");
    let j;
    try { j = await (await fetch("/live/projects")).json(); } catch (e) { return setStatus("Open project: " + e.message, true); }
    try { recent = (await (await fetch("/live/state")).json()).recent || []; } catch (_) { recent = []; }
    pj.all = (j.projects || []).map((p) => ({ status: "scripted", title: p.name, lang: "", words: 0, runtime: 0, playlist: "", playlist_title: "", episode: 0, ...p }));
    const here = new Set(pj.all.map((p) => p.dir));  // recent projects outside this videos/ folder (the desktop app's Open project…)
    pj.elsewhere = newestFirst(recent.filter((r) => r.kind === "project" && r.path !== meta.project && !here.has(r.path))).slice(0, 5);
    pj.q = ""; pj.f = "all"; $("pjSearch").value = ""; $("pjSort").value = pj.sort;
    pj.sel = (pj.all.find((p) => p.current) || {}).name || "";
    pjRender();
    if (!d.open) d.showModal();
    $("pjSearch").focus();
  }
  $("pjSearch").oninput = () => { pj.q = $("pjSearch").value; pjRender(); };
  $("pjSort").onchange = () => { pj.sort = $("pjSort").value; localStorage.setItem("pjSort", pj.sort); pjRender(); };
  $("pjChips").querySelectorAll("button").forEach((b) => (b.onclick = () => { pj.f = b.dataset.f; pjRender(); }));
  $("pjNew").onclick = () => { $("dlgProjects").close(); $("dlgNew").showModal(); };
  $("dlgProjects").addEventListener("keydown", (ev) => {
    const rows = pjRows(), row = ev.target.closest && ev.target.closest(".pj-row"), inSearch = ev.target === $("pjSearch");
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      if (!rows.length || (ev.target.tagName === "SELECT")) return;
      ev.preventDefault();
      const i = row ? rows.indexOf(row) : -1;
      if (inSearch || !row) return pjFocus(ev.key === "ArrowDown" ? rows[0] : rows[rows.length - 1]);
      if (ev.key === "ArrowUp" && i === 0) return $("pjSearch").focus();
      return pjFocus(rows[Math.max(0, Math.min(rows.length - 1, i + (ev.key === "ArrowDown" ? 1 : -1)))]);
    }
    if (ev.key === "Home" && row) { ev.preventDefault(); return pjFocus(rows[0]); }
    if (ev.key === "End" && row) { ev.preventDefault(); return pjFocus(rows[rows.length - 1]); }
    if (ev.key === "Enter") {
      if (ev.target.tagName === "BUTTON" || ev.target.tagName === "SELECT") return;
      const r = row || (inSearch && rows.length ? rows[0] : null);
      if (!r) return;
      ev.preventDefault();
      if (r.dataset.recentPath) { $("dlgProjects").close(); openRecentPath(r.dataset.recentPath); } else pjOpen(r.dataset.name);
      return;
    }
    if (ev.key === "/" && !inSearch) { ev.preventDefault(); $("pjSearch").focus(); $("pjSearch").select(); return; }
    if (row && ev.key.length === 1 && !ev.ctrlKey && !ev.metaKey && !ev.altKey && ev.key !== " ") { $("pjSearch").focus(); }  // type to search
  });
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

  // ---------------------------------------------------------------- Channel → Playlists
  let plDoc = null, plCur = "";
  // like postJ, but an {ok: false} answer is returned (the restart / update guard answers {ok: false, busy: true, …})
  const postRaw = async (url, body) => { const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }); return r.json(); };
  const postJ = async (url, body) => { const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }); const j = await r.json(); if (!r.ok || j.ok === false) throw new Error(j.error || r.statusText); return j; };
  async function copyText(t, what) {
    try { await navigator.clipboard.writeText(t); setStatus(`${what} copied`); }
    catch (e) { const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select(); try { document.execCommand("copy"); setStatus(`${what} copied`); } catch (_) { setStatus("Copy failed — select the text and press Ctrl+C", true); } ta.remove(); }
  }
  async function playlistsDlg() {
    try { plDoc = await (await fetch("/live/playlists")).json(); } catch (e) { return setStatus("Playlists: " + e.message, true); }
    const pick = $("plPick");
    const pls = plDoc.playlists || [];
    if (!plCur || !pls.some((p) => p.slug === plCur)) plCur = (pls.find((p) => p.episodes.some((e) => e.current)) || pls[0] || {}).slug || "";
    pick.innerHTML = pls.map((p) => `<option value="${esc(p.slug)}"${p.slug === plCur ? " selected" : ""}>${esc(p.title)} (${p.episodes.length})</option>`).join("") || "<option value=''>No playlists yet — python3 -m khordegir playlist new \"…\"</option>";
    renderPlaylist();
    if (!$("dlgPlaylists").open) $("dlgPlaylists").showModal();
  }
  function renderPlaylist() {
    const pl = (plDoc.playlists || []).find((p) => p.slug === plCur);
    $("plDesc").textContent = pl ? pl.description : "";
    const ol = $("plList");
    if (!pl) { ol.innerHTML = ""; return; }
    const opts = (st) => plDoc.statuses.map((s) => `<option${s === st ? " selected" : ""}>${s}</option>`).join("");
    ol.innerHTML = pl.episodes.map((e, i) => `<li draggable="true" data-i="${i + 1}" data-slug="${esc(e.slug)}" class="${e.current ? "cur" : ""}">
      <span class="n">${i + 1}</span>
      <span class="t"><b title="${esc(e.title)}">${esc(e.title)}</b><small>${esc(e.slug)} · ${e.folder ? (e.render ? "folder · rendered" : "folder") : "planned, no folder yet"}${e.publish_at ? " · publishes " + esc(e.publish_at) : ""}${e.url ? ` · <a href="${esc(e.url)}" target="_blank">${esc(e.url)}</a>` : ""}</small></span>
      <select class="pl-st" data-st="${e.status}" aria-label="Status">${opts(e.status)}</select>
      <span class="acts">${e.current ? `<span class="pl-here" title="This episode is open in the Studio">● open</span>` : e.folder ? `<button type="button" class="pl-go" data-go title="Open this episode in the Studio, ready to record">▶ Open</button>` : ""}<button type="button" data-mv="up" title="Move up">▲</button><button type="button" data-mv="down" title="Move down">▼</button><button type="button" data-open title="Open the episode folder">📂</button>${e.folder ? `<button type="button" data-exports title="This episode's exports">🎞</button>` : ""}<button type="button" data-rm title="Remove from the playlist">✕</button></span></li>`).join("");
    const act = async (body, msg) => { try { plDoc = await postJ("/live/playlists", { playlist: plCur, ...body }); renderPlaylist(); if (msg) setStatus(msg); } catch (e) { renderPlaylist(); setStatus("Playlist: " + e.message, true); } };  // a refused move back snaps the select back
    ol.querySelectorAll("li").forEach((li) => {
      const slug = li.dataset.slug;
      li.querySelector(".pl-st").onchange = (ev) => { let url = ""; if (ev.target.value === "published") url = prompt("YouTube URL of this episode (optional)", "") || ""; act({ action: "status", episode: slug, status: ev.target.value, url }, `${slug}: ${ev.target.value}`); };
      li.querySelectorAll("[data-mv]").forEach((b) => (b.onclick = () => act({ action: "move", episode: slug, to: b.dataset.mv })));
      li.querySelector("[data-rm]").onclick = () => { if (confirm(`Remove “${slug}” from this playlist? (its folder stays)`)) act({ action: "remove", episode: slug }, `${slug} removed`); };
      const ex = li.querySelector("[data-exports]"); if (ex) ex.onclick = () => exportsDlg(null, slug);
      const go = li.querySelector("[data-go]");
      if (go) go.onclick = async () => {  // switch the Studio to this episode, ready to record (same as File → Open project)
        go.disabled = true;
        try {
          const r = await (await fetch("/live/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: slug }) })).json();
          if (r.ok) { await flushSave(); location.reload(); } else { setStatus(r.error, true); go.disabled = false; }
        } catch (err) { setStatus("Open: " + err.message, true); go.disabled = false; }
      };
      li.querySelector("[data-open]").onclick = async () => { const j = await (await fetch("/live/playlists/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ episode: slug }) })).json(); setStatus(j.ok ? "Opened " + j.folder : j.error, !j.ok); };
      li.ondragstart = (ev) => { li.classList.add("drag"); ev.dataTransfer.setData("text/plain", slug); };
      li.ondragend = () => li.classList.remove("drag");
      li.ondragover = (ev) => { ev.preventDefault(); li.classList.add("over"); };
      li.ondragleave = () => li.classList.remove("over");
      li.ondrop = (ev) => { ev.preventDefault(); li.classList.remove("over"); const from = ev.dataTransfer.getData("text/plain"); if (from && from !== slug) act({ action: "move", episode: from, to: li.dataset.i }, `${from} → #${li.dataset.i}`); };
    });
  }
  $("plPick").onchange = () => { plCur = $("plPick").value; renderPlaylist(); };
  $("plCopy").onclick = async () => { if (!plCur) return; const t = await (await fetch("/live/playlists/export?slug=" + encodeURIComponent(plCur))).text(); copyText(t, "Playlist text"); };
  $("plAdd").onclick = async () => { const t = $("plNewTitle").value.trim(); if (!t || !plCur) return; try { plDoc = await postJ("/live/playlists", { action: "add", playlist: plCur, title: t }); $("plNewTitle").value = ""; renderPlaylist(); setStatus("Planned episode added"); } catch (e) { setStatus("Playlist: " + e.message, true); } };

  // ---------------------------------------------------------------- Channel → Publish to YouTube
  let pubMeta = null, pubTimer = 0;
  function pubOverrides() {
    if (!pubMeta) return {};
    const o = {};
    const v = { title: $("pubTitleIn").value, description: $("pubDescIn").value, tags: $("pubTagsIn").value.split(",").map((t) => t.trim()).filter(Boolean),
      publish_at: $("pubWhenIn").value.trim(), playlist: $("pubPlIn").value.trim(), contains_synthetic_media: $("pubSynth").checked };
    for (const [k, x] of Object.entries(v)) if (JSON.stringify(x) !== JSON.stringify(pubMeta[k])) o[k] = x;
    return o;
  }
  function pubCounts() {
    const L = (pubMeta && pubMeta.limits) || { title: 100, description: 5000, tags: 500 };
    const t = $("pubTitleIn").value.length, d = new TextEncoder().encode($("pubDescIn").value).length;
    const tags = $("pubTagsIn").value.split(",").map((x) => x.trim()).filter(Boolean);
    const tl = tags.reduce((a, x) => a + x.length + (x.includes(" ") ? 2 : 0), 0) + Math.max(0, tags.length - 1);
    const set = (id, n, max) => { $(id).textContent = `${n}/${max}`; $(id).classList.toggle("bad", n > max); };
    set("pubTitleN", t, L.title); set("pubDescN", d, L.description); set("pubTagsN", tl, L.tags);
  }
  function pubShow(m) {
    pubMeta = m;
    $("pubTitleIn").value = m.title; $("pubDescIn").value = m.description; $("pubTagsIn").value = m.tags.join(", ");
    $("pubWhenIn").value = m.publish_at || ""; $("pubPlIn").value = m.playlist || ""; $("pubSynth").checked = !!m.contains_synthetic_media;
    $("pubWhenSrc").textContent = m.sources && m.sources.publish_at && m.sources.publish_at !== "—" ? `(${m.sources.publish_at})` : "";
    $("pubUseGen").hidden = !(m.edited && m.edited.length);
    $("pubFixed").textContent = `Category ${m.category_id}${m.category_id === "27" ? " (Education)" : ""} · language ${m.default_language} / audio ${m.default_audio_language} · made for kids: ${m.made_for_kids ? "yes" : "no"} · ${m.privacy}${m.publish_at ? " until the publish time" : ""} · notify subscribers: ${m.notify_subscribers ? "yes" : "no"}`;
    const img = $("pubThumb");
    if (m.thumbnail) { img.src = "/live/publish/thumb?t=" + Date.now(); img.hidden = false; $("pubThumbNote").textContent = m.thumbnail.split(/[\\/]/).pop() + " → 1280×720 JPG under 2 MB" + (m.thumbnail_text ? ` · text “${m.thumbnail_text}”` : ""); }
    else { img.hidden = true; $("pubThumbNote").textContent = "No thumbnail found (thumbnail.jpg or youtube.thumbnail.file)"; }
    $("pubVideo").textContent = m.video ? "Video: " + m.video.split(/[\\/]/).slice(-2).join("/") : "Video: none rendered yet";
    const c = m.checks || { errors: [], warnings: [] };
    $("pubChecks").innerHTML = c.errors.map((x) => `<li class="e">✗ ${esc(x)}</li>`).join("") + c.warnings.map((x) => `<li class="w">⚠ ${esc(x)}</li>`).join("")
      + (c.errors.length ? "" : `<li class="ok">✓ every field within YouTube's limits</li>`);
    $("pubUpload").disabled = !m.video;  // only a missing video blocks; every other check is shown, never blocking
    pubCounts();
  }
  async function publishDlg(opts) {
    $("pubResult").textContent = ""; $("pubProg").hidden = true; $("pubSteps").hidden = true;
    if (!$("dlgPublish").open) $("dlgPublish").showModal();
    ytRefresh().then((j) => {
      $("pubWho").innerHTML = j.state === "connected" ? `Connected as <b>${esc(j.title || "")}</b>${j.upgrade ? ` · <a href="#" data-yt>${esc(j.message)}</a>` : ""}`
        : `${esc(j.label)}: ${esc(j.message || "")} <a href="#" data-yt>Connect YouTube…</a> (dry run and the upload kit work without it)`;
      const a = $("pubWho").querySelector("[data-yt]"); if (a) a.onclick = (ev) => { ev.preventDefault(); youtubeDlg(); };
    }).catch(() => {});
    await pubLoadExports((opts && opts.file) || "");
    await pubPreview();
  }
  async function pubLoadExports(want) {
    let j = { exports: [] };
    try { j = await (await fetch("/live/exports")).json(); } catch (_) {}
    const sel = $("pubFile");
    const list = j.exports || [];
    const pick = want || (list.find((e) => e.newest) || list[0] || {}).file || "";
    sel.innerHTML = list.map((e) => `<option value="${escA(e.file)}"${e.file === pick ? " selected" : ""}>${e.newest ? "★ " : ""}${esc(e.file)} — ${esc(fmtDate(e.date))} · ${hms(e.duration)} · ${e.width ? e.width + "×" + e.height : "?"} · ${mb(e.size)}${e.uploaded ? " · uploaded" : ""}${e.kind === "short" ? " · Short" : ""}</option>`).join("")
      || "<option value=''>No exports yet — Export → Export… finishes a take into an MP4</option>";
  }
  async function pubPreview() {
    const v = $("pubFile").value;
    try { const j = await (await fetch("/live/publish/preview" + (v ? "?video=" + encodeURIComponent(v) : ""))).json(); if (j.ok === false) throw new Error(j.error); pubShow(j.meta); }
    catch (e) { $("pubChecks").innerHTML = `<li class="e">✗ ${esc(e.message)}</li>`; }
    pubPreflight();
  }
  async function pubPreflight() {
    const v = $("pubFile").value;
    $("pubPre").innerHTML = `<li class="w">measuring the file (length, picture, sound, loudness)…</li>`;
    try {
      const j = await (await fetch("/live/publish/preflight" + (v ? "?video=" + encodeURIComponent(v) : ""))).json();
      if (j.ok === false) throw new Error(j.error);
      const ic = { pass: "✓", warn: "⚠", fail: "✗" }, cl = { pass: "ok", warn: "w", fail: "e" };
      $("pubPre").innerHTML = j.preflight.checks.map((c) => `<li class="${cl[c.status]}" data-check="${escA(c.id)}">${ic[c.status]} <b>${esc(c.label)}</b> — ${esc(c.detail)}</li>`).join("");
      pubPreOk = true;  // pre-flight is informational only
      $("pubUpload").disabled = !(pubMeta && pubMeta.video);
    } catch (e) { $("pubPre").innerHTML = `<li class="e">✗ ${esc(e.message)}</li>`; }
  }
  let pubPreOk = false;
  $("pubFile").onchange = pubPreview;
  $("pubRetime").onclick = async () => {
    setStatus("Timing chapters + captions from the narration…");
    try { const j = await postJ("/live/publish/retime", { video: $("pubFile").value }); setStatus(`Chapters timed (${j.method}): ${j.chapters.join(" · ")}`); await pubPreview(); }
    catch (e) { setStatus("Re-time: " + e.message, true); }
  };
  ["pubTitleIn", "pubDescIn", "pubTagsIn"].forEach((id) => $(id).addEventListener("input", pubCounts));
  // edits here are SAVED for this episode (upload-edits.json): reopening, another file, Upload after export all keep them
  let pubSaveT = 0;
  async function pubSave() {
    clearTimeout(pubSaveT); pubSaveT = 0;
    const o = pubOverrides(); delete o.publish_at;  // the time is per upload here (blank = next free slot)
    if (!Object.keys(o).length) return;
    $("pubSaved").textContent = "Saving…";
    const j = await postJ("/live/publish/edits", { fields: o, video: $("pubFile").value }).catch((e) => ({ ok: false, error: e.message }));
    if (j.ok === false) { $("pubSaved").textContent = "✗ " + j.error; return; }
    const when = $("pubWhenIn").value, focus = document.activeElement;
    const keep = ["pubTitleIn", "pubDescIn", "pubTagsIn", "pubPlIn"].map((id) => [id, $(id).value]);
    pubShow(j.meta); $("pubWhenIn").value = when;
    keep.forEach(([id, v]) => { if ($(id) === focus) $(id).value = v; });
    $("pubSaved").textContent = "✓ Saved for this episode";
  }
  ["pubTitleIn", "pubDescIn", "pubTagsIn", "pubPlIn"].forEach((id) => $(id).addEventListener("input", () => { $("pubSaved").textContent = "Editing…"; clearTimeout(pubSaveT); pubSaveT = setTimeout(pubSave, 700); }));
  $("pubSynth").addEventListener("change", pubSave);
  $("pubUseGen").onclick = async () => {
    if (!confirm("Forget your edits and use the generated title, description, tags and playlist again?")) return;
    const j = await postJ("/live/publish/edits", { reset: true, video: $("pubFile").value }).catch((e) => ({ ok: false, error: e.message }));
    if (j.ok === false) { $("pubSaved").textContent = "✗ " + j.error; return; }
    pubShow(j.meta); $("pubSaved").textContent = "Generated values back";
  };
  document.querySelectorAll("#dlgPublish [data-copy]").forEach((b) => (b.onclick = () => copyText($(b.dataset.copy).value, b.closest("label").firstChild.textContent.trim())));
  $("pubDry").onclick = async () => { try { const j = await postJ("/live/publish", { mode: "dry", overrides: pubOverrides(), video: $("pubFile").value }); pubShow(j.meta); pubPreflight(); setStatus(j.meta.checks.errors.length ? "Dry run: fix the ✗ lines" : "Dry run OK — ready to publish"); } catch (e) { setStatus("Dry run: " + e.message, true); } };
  $("pubKit").onclick = async () => { try { const j = await postJ("/live/publish", { mode: "kit", overrides: pubOverrides(), video: $("pubFile").value }); $("pubResult").textContent = "Upload kit: " + j.kit; setStatus("Upload kit written: " + j.files.join(", ")); } catch (e) { setStatus("Upload kit: " + e.message, true); } };
  const STAGE_NAMES = { timing: "Time chapters + captions", preflight: "Pre-flight", checks: "Duplicate + slot check", upload: "Upload", captions: "Captions", thumbnail: "Thumbnail", playlist: "Playlist", schedule: "Schedule", processing: "YouTube processing", done: "Done" };
  function drawSteps(ol, stages, cur, failed) {
    const i = stages.indexOf(cur);
    ol.hidden = false;
    ol.innerHTML = stages.map((s, k) => `<li class="${k < i || cur === "done" ? "done" : k === i ? (failed ? "fail" : "cur") : ""}">${esc(STAGE_NAMES[s] || s)}</li>`).join("");
  }
  // "Uploading 42.37% · 303.1 MB of 715.0 MB · 1.24 MB/s · 5:43 left" — or the reconnect state on a dropped line
function _bytesRate(r) {
    r = +r || 0;
    const [v, u] = r >= 1048576 ? [r / 1048576, "MB/s"] : r >= 1024 ? [r / 1024, "KB/s"] : [r, "B/s"];
    return u === "B/s" ? `${Math.round(v)} B/s` : `${v.toFixed(v >= 100 ? 0 : v >= 10 ? 1 : 2)} ${u}`;
  }
  function pubUploadLine(u) {
    const MB = (n) => ((+n || 0) / 1048576).toFixed(1) + " MB";
    let t = `${(+u.pct || 0).toFixed(2)}% · ${MB(u.sent)} of ${MB(u.size)}`;
    if (u.state === "retrying") return "⚠ Upload paused at " + t + " — " + (u.note || "reconnecting…") + " (it resumes by itself)";
    if (u.rate) t += ` · ${_bytesRate(u.rate)}`;
    if (u.eta != null) t += ` · ${hms(u.eta)} left`;
    if (u.resumed_at) t += ` · resumed at ${MB(u.resumed_at)}`;
    return (u.state === "done" ? "✓ Uploaded " : "Uploading ") + t;
  }
  async function pubStart(force) {
    if (pubSaveT) await pubSave();
    const when = $("pubWhenIn").value.trim();
    if (!force && !confirm(`Publish “${$("pubTitleIn").value}” to YouTube${when ? ", scheduled for " + when + " (UTC)" : " as private"}?\n\nFile: ${$("pubFile").value || "(default)"}`)) return;
    let j;
    try { j = await (await fetch("/live/publish", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode: "upload", overrides: pubOverrides(), video: $("pubFile").value, force: !!force }) })).json(); }
    catch (e) { return setStatus("Publish: " + e.message, true); }
    if (j.duplicate) { if (confirm(j.error + "\n\nUpload a second copy anyway?")) return pubStart(true); return; }
    if (j.ok === false) return setStatus("Publish: " + j.error, true);
    $("pubProg").hidden = false; $("pubUpload").disabled = true; clearInterval(pubTimer);
    pubTimer = setInterval(async () => {
      const s = await (await fetch("/live/publish/status")).json();
      $("pubProg").value = s.progress || 0;
      drawSteps($("pubSteps"), s.stages || [], s.stage || "", !!s.error);
      $("pubResult").textContent = s.stage === "upload" && s.upload ? pubUploadLine(s.upload) : (s.log || []).slice(-1)[0] || "Working…";
      if (!s.running) {
        clearInterval(pubTimer); $("pubUpload").disabled = false;
        if (s.error) {
          const at = s.stage === "upload" && s.upload ? ` (kept ${(+s.upload.pct || 0).toFixed(2)}% on YouTube)` : "";
          $("pubResult").innerHTML = "✗ " + esc(s.error) + esc(at) + (s.need === "reconnect" ? ` <a href="#" data-yt>Reconnect…</a>` : "") + "<br><small>Press Resume upload to continue from the last byte — nothing is uploaded twice.</small>";
          if (s.stage === "upload") $("pubUpload").textContent = "Resume upload";
          const a = $("pubResult").querySelector("[data-yt]"); if (a) a.onclick = (ev) => { ev.preventDefault(); youtubeDlg(); };
          setStatus("Publish stopped: " + s.error, true);
        } else if (s.result) {
          $("pubResult").innerHTML = `✓ <a href="${escA(s.result.url)}" target="_blank">${esc(s.result.url)}</a>${s.result.publish_at ? " · publishes " + esc(s.result.publish_at) : ""}${(s.result.warnings || []).map((w) => "<br>⚠ " + esc(w)).join("")}`;
          setStatus("Published: " + s.result.url); $("pubUpload").textContent = "Publish";
        }
      }
    }, 1000);
  }
  $("pubUpload").onclick = () => pubStart(false);

  // ---------------------------------------------------------------- Channel → Connect YouTube (status everywhere + setup wizard)
  const escA = (t) => esc(t).replace(/"/g, "&quot;");
  const hms = (s) => { s = Math.round(+s || 0); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
  const mb = (n) => { const m = (+n || 0) / 1048576; return (m < 10 ? m.toFixed(1) : m.toFixed(0)) + " MB"; };
  const fmtDate = (d) => { try { return new Date(d).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }); } catch (_) { return d || ""; } };
  let ytState = null, ytPoll = 0, ytWatch = 0, ytRecheck = 0, ytWizard = false, ytWatchSince = 0;
  // The errors Google shows on its own page (it does not come back to the Studio): the user names it in one click.
  const YT_GOOGLE_ERRORS = [["client_user_mismatch", "“restricted to personal use only” (client_user_mismatch)"], ["access_denied", "“Access blocked” / not a tester (access_denied)"],
    ["redirect_uri_mismatch", "redirect_uri_mismatch"], ["admin_policy_enforced", "Blocked by an administrator"]];
  async function ytRefresh(verify) {
    const j = await (await fetch("/live/youtube" + (verify ? "?verify=1" : ""))).json();
    ytState = j;
    const chip = $("ytChip"); chip.hidden = false;
    chip.dataset.state = j.state;
    $("ytChipTxt").textContent = j.state === "connected" ? (j.title || "YouTube") + (j.upgrade ? " · reconnect once" : "") : "YouTube: " + j.label.toLowerCase();
    $("ytChipImg").hidden = !(j.state === "connected" && j.avatar); if (j.avatar) $("ytChipImg").src = j.avatar;
    $("ytMenuDot").dataset.state = j.state;
    // the reminder: only when the user really has to act (signed out, or a time-limited sign-in ends within 2 days)
    const b = $("ytBanner"), show = !!j.remind && !sessionStorage.getItem("ytBannerX");
    b.hidden = !show; chip.hidden = show;          // the reminder takes the chip's place in the menu bar
    if (show) {
      const p = j.problem;
      $("ytBannerTxt").textContent = p ? p.title : j.message || "YouTube needs you to reconnect";
      $("ytBannerTxt").title = p ? p.message : j.message || "";
      $("ytBannerBtn").textContent = p && p.fix.action !== "reconnect" ? "Fix it" : "Reconnect";
      $("ytBannerBtn").onclick = () => (p && p.fix.action === "open" ? youtubeDlg() : p ? ytFix(p, ytDlgUI) : ytConnect({}, ytDlgUI));
    }
    return j;
  }
  $("ytBannerX").onclick = () => { sessionStorage.setItem("ytBannerX", "1"); $("ytBanner").hidden = true; $("ytChip").hidden = false; };
  // one-line plain problem + a single Fix it (steps for the Brand Account / Personal mode case)
  function ytShowProblem(el, p, ui) {
    if (!p) { el.hidden = true; el.innerHTML = ""; return; }
    el.hidden = false; el.dataset.code = p.code;
    const steps = (p.fix.steps || []).length ? `<ol>${p.fix.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>` : "";
    const thenLbl = { reconnect: "Reconnect", reconnect_other: "Reconnect and pick your channel", import: "Add the new file" }[p.fix.then] || "";
    el.innerHTML = `<b>${esc(p.title)}.</b> ${esc(p.message)} <button type="button" class="primary" data-fix>${esc(p.fix.label)}</button>${steps}` +
      (thenLbl ? `<p data-then hidden>Done on Google's page? <button type="button" class="primary" data-then-btn>${esc(thenLbl)}</button></p>` : "");
    el.querySelector("[data-fix]").onclick = () => { ytFix(p, ui); const t = el.querySelector("[data-then]"); if (t && p.fix.action === "open") t.hidden = false; };
    const tb = el.querySelector("[data-then-btn]");
    if (tb) tb.onclick = () => ytFix({ ...p, fix: { action: p.fix.then } }, ui);
  }
  function ytFix(p, ui) {
    const a = p.fix.action;
    if (a === "open") {
      window.open(p.fix.url, "_blank", "noopener");                 // the desktop app hands it to the system browser
      if (p.code === "api_disabled" || p.code === "testing_expiry_soon") ytRecheckLoop(ui);
    } else if (a === "reconnect") ytConnect({}, ui);
    else if (a === "reconnect_other") ytConnect({ other_account: true }, ui);
    else if (a === "setup") { ytWizard = true; if ($("dlgWelcome").open) $("dlgWelcome").close(); youtubeDlg(true); }
    else if (a === "import") { if ($("dlgWelcome").open) $("dlgWelcome").close(); youtubeDlg().then(() => { $("ytImport").open = true; $("ytImpId").focus(); }); }
    else ytRefresh(true).then(() => ui.render && ui.render());
  }
  // after "Turn it on": re-check every 4 s (up to 3 min); the problem disappears by itself once Google has it
  function ytRecheckLoop(ui) {
    clearInterval(ytRecheck); let n = 0;
    ytRecheck = setInterval(async () => {
      if (++n > 45) return clearInterval(ytRecheck);
      const j = await ytRefresh(true).catch(() => null);
      if (j && !(j.problem && j.problem.code === "api_disabled")) { clearInterval(ytRecheck); if (ui.render) ui.render(); setStatus("YouTube: all set"); }
    }, 4000);
  }
  function ytErrButtons(box, ui) {
    box.innerHTML = YT_GOOGLE_ERRORS.map(([c, t]) => `<button type="button" class="btn" data-code="${c}">${esc(t)}</button>`).join("");
    box.querySelectorAll("[data-code]").forEach((b) => (b.onclick = async () => {
      const j = await postJ("/live/youtube/login/report", { code: b.dataset.code }).catch(() => null);
      clearInterval(ytPoll); $(ui.wait).hidden = true;
      if (j) ytShowProblem($(ui.problem), j.problem, ui);
    }));
  }
  // the one sign-in flow, shared by the welcome card, the YouTube dialog and the banner
  async function ytConnect(opts, ui) {
    let j;
    ytShowProblem($(ui.problem), null, ui);
    try { j = await postJ("/live/youtube/login", opts || {}); } catch (e) { return ytShowProblem($(ui.problem), { code: "other", title: "Could not start", message: e.message, fix: { label: "Set up", action: "import" } }, ui); }
    if (j.url && !j.opened) window.open(j.url, "_blank", "noopener");  // the server could not open the browser itself
    if (j.url) $(ui.again).dataset.url = j.url;
    $(ui.wait).hidden = false; clearInterval(ytPoll);
    ytPoll = setInterval(async () => {
      const s = await (await fetch("/live/youtube/login/status")).json();
      if (s.running) return;
      clearInterval(ytPoll); $(ui.wait).hidden = true;
      if (s.error) { ytShowProblem($(ui.problem), s.problem, ui); setStatus("YouTube: " + (s.problem ? s.problem.title : s.error), true); }
      else { setStatus("YouTube connected"); await ytRefresh(); if (ui.render) ui.render(); }
    }, 1200);
  }
  const ytDlgUI = { wait: "ytWaiting", again: "ytOpenAgain", problem: "ytProblem", render: () => youtubeDlg() };
  const wcUI = { wait: "wcWait", again: "wcOpenAgain", problem: "wcProblem", render: () => welcomeDlg(true) };
  ytErrButtons($("ytErrHelp").querySelector(".yt-errbtns"), ytDlgUI);
  ytErrButtons($("wcErrHelp").querySelector(".yt-errbtns"), wcUI);
  for (const id of ["ytOpenAgain", "wcOpenAgain"]) $(id).onclick = (ev) => { ev.preventDefault(); if ($(id).dataset.url) window.open($(id).dataset.url, "_blank", "noopener"); };
  function ytPicker(el, st, after) {
    const ch = st.channels || [];
    el.hidden = ch.length < 2;
    el.innerHTML = ch.map((c) => `<button type="button" data-ch="${escA(c.channel_id)}" class="${c.channel_id === st.channel_id && !st.needs_pick ? "sel" : ""}">${c.avatar ? `<img alt="" src="${escA(c.avatar)}">` : ""}<span><b>${esc(c.title)}</b><br><small>${esc(c.custom_url || "")}</small></span></button>`).join("");
    el.querySelectorAll("[data-ch]").forEach((b) => (b.onclick = async () => { await postJ("/live/youtube/channel", { channel_id: b.dataset.ch }); await ytRefresh(); after(); }));
  }

  // ---------------------------------------------------------------- first-run welcome: 1 Connect → 2 your channel
  async function welcomeDlg(again) {
    const st = again && ytState ? ytState : await ytRefresh();
    const d = $("dlgWelcome"); if (!d.open) d.showModal();
    const on = st.state === "connected";
    $("wcS1").className = on ? "done" : "on"; $("wcS2").className = on ? "on" : "";
    $("wcStep1").hidden = on; $("wcStep2").hidden = !on;
    $("wcNoSetup").hidden = st.state !== "not_set_up"; $("wcConnect").hidden = st.state === "not_set_up";
    $("wcConnect").textContent = st.state === "needs_reconnect" || st.state === "needs_channel" ? "Reconnect" : "Connect YouTube";
    if (!on && st.problem) ytShowProblem($("wcProblem"), st.problem, wcUI);
    if (on) {
      $("wcName").textContent = st.title || "Your channel";
      $("wcAvatar").hidden = !st.avatar; if (st.avatar) $("wcAvatar").src = st.avatar;
      $("wcPickHint").hidden = !(st.channels && st.channels.length > 1);
      ytPicker($("wcPick"), st, () => welcomeDlg(true));
      ytShowProblem($("wcProblem"), null, wcUI);
    }
  }
  $("wcConnect").onclick = () => ytConnect({}, wcUI);
  $("wcOther").onclick = () => ytConnect({ other_account: true }, wcUI);
  $("wcSetup").onclick = () => { $("dlgWelcome").close(); youtubeDlg(); };
  $("wcImport").onclick = () => ytFix({ fix: { action: "import" } }, wcUI);
  $("wcLater").onclick = async () => { await postJ("/live/youtube/onboarding", { action: "later" }).catch(() => {}); $("dlgWelcome").close(); };
  $("wcDone").onclick = async () => { await postJ("/live/youtube/onboarding", { action: "done" }).catch(() => {}); $("dlgWelcome").close(); };

  // ---------------------------------------------------------------- Channel → Connect YouTube (status, fixes; the Google Cloud wizard only as fallback)
  async function youtubeDlg(fromStart) {
    if (!$("dlgYouTube").open) $("dlgYouTube").showModal();
    let st, setup;
    try { st = await ytRefresh(); setup = await (await fetch("/live/youtube/setup")).json(); } catch (e) { return setStatus("YouTube: " + e.message, true); }
    $("ytName").textContent = st.state === "connected" ? st.title : st.state === "not_set_up" ? "Set up once" : "Not connected";
    $("ytState").textContent = " · " + st.label; $("ytState").dataset.state = st.state;
    $("ytMsg").textContent = st.message || (st.state === "connected" ? "Publishing, captions, playlists and Analytics are ready. You stay connected." : "");
    $("ytAvatar").hidden = !st.avatar; if (st.avatar) $("ytAvatar").src = st.avatar;
    $("ytConnect").textContent = st.state === "connected" ? (st.upgrade ? "Reconnect (one more permission)" : "Reconnect") : st.state === "needs_reconnect" || st.state === "needs_channel" ? "Reconnect" : "Connect YouTube";
    $("ytConnect").hidden = st.state === "not_set_up";
    $("ytOther").hidden = st.state === "not_set_up" || !!(st.problem && st.problem.fix.action === "reconnect_other");
    $("ytLogout").hidden = st.state !== "connected";
    ytPicker($("ytPick"), st, youtubeDlg);
    ytShowProblem($("ytProblem"), st.problem, ytDlgUI);
    // the wizard is only for a computer with no setup (or right after one was added through it)
    if (st.state === "not_set_up") ytWizard = true;
    const wizard = st.state === "not_set_up" || (ytWizard && !(st.state === "connected" && !st.problem));
    $("ytSetup").hidden = !wizard;
    $("ytNeeds").textContent = setup.publish_needs || "";
    $("ytDocSteps").textContent = "then follow step 2 below (File → Share → Publish to the web).";
    $("ytSteps").innerHTML = setup.steps.map((s) => `<li class="${(s.id === "client" && setup.client_saved) || (s.id === "connect" && st.state === "connected") ? "done" : ""}"><b>${esc(s.title)}</b>${s.url ? ` <a href="${escA(s.url)}" target="_blank" rel="noopener">Open ↗</a>` : ""}<ul>${s.do.map((d) => `<li>${esc(d)}</li>`).join("")}</ul></li>`).join("");
    const alt = $("ytAlt"); alt.querySelector("summary").textContent = setup.alternative.title;
    alt.querySelector("ol").innerHTML = setup.alternative.steps.map((s) => `<li>${esc(s.title)} <a href="${escA(s.url)}" target="_blank" rel="noopener">Open ↗</a></li>`).join("");
    alt.querySelector("p").textContent = setup.alternative.note;
    ytFound(setup.found);
    clearInterval(ytWatch);
    if (wizard) {                               // watch Downloads: the file is taken the moment it lands
      const since = fromStart === true ? (ytWatchSince = setup.now || Date.now() / 1000) : (ytWatchSince || (ytWatchSince = setup.now || Date.now() / 1000));
      $("ytWatchMsg").hidden = false; $("ytWatchMsg").textContent = "Watching your Downloads folder for the file…";
      ytWatch = setInterval(async () => {
        if (!$("dlgYouTube").open) return clearInterval(ytWatch);
        const w = await (await fetch("/live/youtube/watch?since=" + since)).json().catch(() => ({}));
        if (w.imported) { clearInterval(ytWatch); ytWatchSince = Date.now() / 1000; $("ytWatchMsg").textContent = `✓ Found ${w.found.name} — added. Next: turn on YouTube (step 6), then Connect.`; setStatus("YouTube setup file added"); youtubeDlg(); }
        else if (w.error) $("ytWatchMsg").textContent = `✗ ${w.found ? w.found.name + ": " : ""}${w.error}`;
      }, 3000);
    } else $("ytWatchMsg").hidden = true;
  }
  function ytFound(found) {
    $("ytFound").innerHTML = (found || []).map((f) => `<li>${f.ok ? "✓" : "✗"} ${esc(f.name)} <small>${esc(fmtDate(new Date(f.mtime * 1000)))}${f.problem ? " — " + esc(f.problem) : ""}</small>${f.ok ? ` <button type="button" class="btn" data-use="${escA(f.path)}">Use this file</button>` : ""}</li>`).join("");
    $("ytFound").querySelectorAll("[data-use]").forEach((b) => (b.onclick = () => ytSaveClient({ path: b.dataset.use })));
  }
  async function ytSaveClient(body) {
    $("ytCheck").textContent = "Checking the file with Google…";
    try { const j = await postJ("/live/youtube/client", body); ytWizard = true; $("ytCheck").innerHTML = `✓ File OK${j.note ? " — " + esc(j.note) : ""}${(j.warnings || []).map((w) => "<br>⚠ " + esc(w)).join("")}. Next: turn on YouTube, then press <b>Connect YouTube</b>.`; await youtubeDlg(); }
    catch (e) { $("ytCheck").textContent = "✗ " + e.message; }
  }
  async function ytImport(body) {
    $("ytImpMsg").textContent = "Checking with Google…";
    const j = await postJ("/live/youtube/import", body).catch((e) => ({ ok: false, error: e.message }));
    if (!j.ok) { $("ytImpMsg").textContent = "✗ " + (j.problem ? j.problem.message + " (" + j.error + ")" : j.error); return; }
    $("ytImpMsg").textContent = "✓ Imported. Press Connect YouTube."; $("ytImpId").value = ""; $("ytImpSecret").value = ""; ytWizard = ytWizard || false;
    await youtubeDlg();
  }
  $("ytImpGo").onclick = () => ytImport({ client_id: $("ytImpId").value, client_secret: $("ytImpSecret").value });
  $("ytImpFile").onchange = async (ev) => { const f = ev.target.files[0]; if (f) ytImport({ text: await readFile(f) }); ev.target.value = ""; };
  const readFile = (f) => new Promise((ok, bad) => { const r = new FileReader(); r.onload = () => ok(String(r.result)); r.onerror = bad; r.readAsText(f); });
  $("ytFile").onchange = async (ev) => { const f = ev.target.files[0]; if (f) ytSaveClient({ text: await readFile(f) }); ev.target.value = ""; };
  const ytDropZone = $("ytDrop");
  ytDropZone.ondragover = (ev) => { ev.preventDefault(); ytDropZone.classList.add("over"); };
  ytDropZone.ondragleave = () => ytDropZone.classList.remove("over");
  ytDropZone.ondrop = async (ev) => { ev.preventDefault(); ytDropZone.classList.remove("over"); const f = ev.dataTransfer.files[0]; if (f) ytSaveClient({ text: await readFile(f) }); };
  $("ytFind").onclick = async () => { const j = await (await fetch("/live/youtube/setup")).json(); ytFound(j.found); if (!j.found.length) $("ytCheck").textContent = "No client_secret*.json in Downloads yet — download it in step 4."; };
  $("ytPrivacy").onclick = async () => {
    const j = await (await fetch("/live/youtube/privacy-policy?channel=" + encodeURIComponent((ytState && ytState.title) || ""))).json();
    copyText(j.text, "Privacy policy text");
  };
  $("ytConnect").onclick = () => ytConnect({}, ytDlgUI);
  $("ytOther").onclick = () => ytConnect({ other_account: true }, ytDlgUI);
  $("ytCancel").onclick = async (ev) => { ev.preventDefault(); await postJ("/live/youtube/login/cancel", {}); };
  $("ytLogout").onclick = async () => { if (!confirm("Disconnect YouTube? (Publishing needs a new sign-in afterwards.)")) return; await postJ("/live/youtube/logout", {}); youtubeDlg(); };

  // ---------------------------------------------------------------- Channel → Exports of this video
  async function exportsDlg(b, episode) {
    if (!$("dlgExports").open) $("dlgExports").showModal();
    $("exlBody").innerHTML = `<tr><td colspan="8">Loading…</td></tr>`;
    const j = await (await fetch("/live/exports" + (episode ? "?episode=" + encodeURIComponent(episode) : ""))).json();
    $("exlTitle").textContent = "Exports · " + (j.episode || "");
    const mine = !episode || episode === (plDoc && plDoc.project);
    $("exlBody").innerHTML = (j.exports || []).map((e) => `<tr class="${e.newest ? "newest" : ""}"><td>${e.newest ? "★" : ""}</td><td title="${escA(e.path)}">${esc(e.file)}${e.kind === "short" ? " <small>Short</small>" : ""}${e.uploaded ? ` <a href="${escA(e.url || "#")}" target="_blank">uploaded</a>` : ""}</td><td>${esc(fmtDate(e.date))}</td><td>${hms(e.duration)}</td><td>${e.width ? e.width + "×" + e.height : "?"}</td><td>${mb(e.size)}</td><td><small>${esc(e.settings_text)}</small></td><td>${mine && e.kind === "full" ? `<button type="button" class="btn" data-pub="${escA(e.file)}">Publish this…</button>` : ""}</td></tr>`).join("")
      || `<tr><td colspan="8">No exports yet. Export → Export… finishes a take into an MP4; it shows up here by itself.</td></tr>`;
    $("exlBody").querySelectorAll("[data-pub]").forEach((x) => (x.onclick = () => { $("dlgExports").close(); publishDlg({ file: x.dataset.pub }); }));
  }

  // ---------------------------------------------------------------- Channel → Analytics
  const num = (x) => (+x || 0).toLocaleString(undefined, { maximumFractionDigits: 1 });
  const trend = (x) => (x === null || x === undefined ? "" : `<span class="tr ${x >= 0 ? "up" : "down"}">${x >= 0 ? "▲" : "▼"} ${Math.abs(x).toFixed(0)}%</span>`);
  function spark(series, key, w = 360, h = 60) {
    if (!series || series.length < 2) return "";
    const ys = series.map((p) => +p[key] || 0), mx = Math.max(...ys, 1);
    const pts = ys.map((y, i) => `${(i / (ys.length - 1) * w).toFixed(1)},${(h - y / mx * (h - 4) - 2).toFixed(1)}`).join(" ");
    return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}"/></svg>`;
  }
  function retentionSvg(curve, dur, w = 520, h = 140) {
    if (!curve || !curve.length) return "<p class='hint'>No retention data yet (YouTube needs some views first).</p>";
    const mx = Math.max(1, ...curve.map((p) => p.audienceWatchRatio));
    const pts = curve.map((p) => `${(p.elapsedVideoTimeRatio * w).toFixed(1)},${(h - p.audienceWatchRatio / mx * (h - 6) - 3).toFixed(1)}`).join(" ");
    return `<svg class="ret" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="Audience retention"><polyline points="${pts}"/><text x="2" y="12">${Math.round(mx * 100)}%</text><text x="${w - 2}" y="${h - 3}" text-anchor="end">${hms(dur)}</text></svg>`;
  }
  const bars = (rows, label, val) => rows.map((r) => `<div class="bar"><span>${esc(label(r))}</span><i style="width:${Math.max(2, val(r)).toFixed(0)}%"></i><b>${val(r).toFixed(0)}%</b></div>`).join("");
  async function analyticsDlg(refresh) {
    if (!$("dlgAnalytics").open) $("dlgAnalytics").showModal();
    $("anBody").innerHTML = "<p class='hint'>Loading the channel's numbers…</p>";
    let j;
    try { j = await (await fetch(`/live/analytics?days=${$("anDays").value}${refresh === true ? "&refresh=1" : ""}`)).json(); } catch (e) { j = { ok: false, error: e.message }; }
    if (j.ok === false) {
      $("anUpdated").textContent = "";
      $("anBody").innerHTML = `<p class="e">✗ ${esc(j.error)}</p>` + (j.need ? `<p><button type="button" class="primary" id="anConnect">${j.need === "upgrade" ? "Reconnect once (Analytics permission)" : "Connect YouTube…"}</button></p>` : "");
      const b = $("anConnect"); if (b) b.onclick = youtubeDlg;
      return;
    }
    $("anUpdated").textContent = `Last updated ${fmtDate(new Date(j.updated_at * 1000))}${j.cached ? " (saved copy)" : ""} · ${j.start} → ${j.end}${j.error ? " · ⚠ " + j.error : ""}`;
    const c = j.totals.current, t = j.totals.trend;
    const card = (lbl, v, tr) => `<div class="an-card"><small>${lbl}</small><b>${v}</b>${trend(tr)}</div>`;
    const vids = j.videos || [];
    const rl = (j.range && j.range.label) || `${j.start} → ${j.end}`;
    const H = (t, label) => `<h3>${t} <small class="an-range">${esc(label || rl)}</small></h3>`;
    const bs = j.best_slot || {};
    const pl = (p) => `<p>${esc(p.title)} — ${p.empty ? "<span class='muted'>no videos yet</span>" : `${num(p.views)} views · ${num(p.watch_hours)} h · ${p.episodes_published} of ${p.videos} published`}</p>`;
    $("anBody").innerHTML = `
      <div class="an-cards">${card("Subscribers", num(j.subscribers))}${card("Views", num(c.views), t.views)}${card("Watch time (h)", num(c.watch_hours), t.watch_hours)}${card("Avg view", hms(c.avg_view_duration), t.avg_view_duration)}${card("Subscribers ±", `+${num(c.subs_gained)} / −${num(c.subs_lost)}`, t.subs_net)}</div>
      ${H("Totals")}${spark(j.totals.series, "views")}
      ${H("Insights")}<ul class="an-ins">${(j.insights || []).map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Not enough data yet.</li>"}</ul>
      ${H("Videos")}<table class="an-vids"><thead><tr><th>Video</th><th>Views</th><th>Watch h</th><th>Avg view</th><th>Avg %</th><th>Subs</th></tr></thead><tbody>
      ${vids.map((v) => `<tr data-vid="${escA(v.id)}" tabindex="0" title="Click for the retention curve"><td>${esc(v.title)}</td><td>${num(v.views)}</td><td>${num(v.watch_hours)}</td><td>${hms(v.avg_view_duration)}</td><td>${(+v.avg_view_pct).toFixed(0)}%</td><td>+${num(v.subs_gained)}</td></tr><tr class="ret-row" hidden><td colspan="6"></td></tr>`).join("") || "<tr><td colspan='6'>No views in this period yet.</td></tr>"}</tbody></table>
      <div class="an-cols"><div>${H("Traffic sources")}${(j.traffic || []).length ? bars(j.traffic, (r) => r.name, (r) => r.share) : `<p class="muted">${esc(j.traffic_note || "Not enough views yet to show where they come from")}</p>`}</div><div>${H("Top countries")}${(j.countries || []).length ? bars(j.countries, (r) => r.country, (r) => r.share) : `<p class="muted">${esc(j.countries_note || "Not enough views yet to show countries")}</p>`}</div></div>
      <div class="an-cols"><div>${H("Playlists")}${(j.playlists || []).map(pl).join("") || "<p class='muted'>No playlists yet.</p>"}</div>
      <div>${H("Best posting slot")}<p class="hint">${esc(bs.metric || "average views per video")}</p>${bs.enough_data ? (bs.slots || []).slice(0, 6).map((s) => `<p>${esc(s.slot)} — ${num(s.avg_views)} views/video (${s.videos} videos)</p>`).join("") : `<p class="muted">Need more data — ${esc(bs.rule || "a slot needs 2+ videos, and 2+ such slots")}.</p>`}</div></div>
      <p class="hint">Impressions and click-through rate are not available through YouTube's API — YouTube Studio shows them.</p>`;
    $("anBody").querySelectorAll("tr[data-vid]").forEach((tr) => (tr.onclick = async () => {
      const row = tr.nextElementSibling; row.hidden = !row.hidden; if (row.hidden || row.dataset.loaded) return;
      const v = vids.find((x) => x.id === tr.dataset.vid);
      let r = v && v.retention ? { curve: v.retention, duration: v.duration, range: v.retention_range } : null;
      if (!r) { try { r = await (await fetch("/live/analytics/retention?video=" + encodeURIComponent(tr.dataset.vid))).json(); } catch (_) { r = { curve: [] }; } }
      row.firstElementChild.innerHTML = (r.range ? `<p class="hint">Audience retention · ${esc(r.range.label)}</p>` : "") + retentionSvg(r.curve, r.duration || (v && v.duration) || 0) + (r.drop ? `<p class="hint">Biggest drop at ${hms(r.drop.at_sec)} (−${Math.round(r.drop.drop * 100)}%).</p>` : "");
      row.dataset.loaded = "1";
    }));
  }
  $("anDays").onchange = () => analyticsDlg(false);
  $("anRefresh").onclick = () => analyticsDlg(true);

  // ---------------------------------------------------------------- Help → Update (badge when GitHub is ahead)
  // The check asks GitHub only for the newest commit id + the list of changes (quick, 45 s limit); the update is one
  // background run on the server (only one at a time) whose progress is streamed (/live/update/stream, else polled
  // /live/update/progress?since=): Checking GitHub → Downloading (MB of MB, %, speed, ETA) → Verifying → Installing →
  // Restart, each with its time, a live log, then a report (from → to, size, duration, what changed) or the failed
  // step in plain words + Retry. Texts: update_view.js (window.KhordegirUpdate).
  const UV = window.KhordegirUpdate;
  const UPD = { checking: false, job: null, es: null, poll: 0, tick: 0, t0: 0, seq: 0, last: null, logN: 0, ready: false };
  async function updCheck(fetchIt, signal) {
    let s;
    try { s = await (await fetch("/live/update" + (fetchIt ? "?fetch=1" : ""), { signal })).json(); } catch (e) { if (signal && signal.aborted) throw e; return null; }
    if (UPD.ready) return s;  // installed in the background: the badge says “restart when ready” until you do
    $("updBadge").hidden = !s.available; $("updMenuDot").hidden = !s.available;
    $("updBadge").classList.remove("ready");
    if (s.available) $("updBadge").textContent = s.behind > 0 ? `Update available (${s.behind})` : "Update available";
    if (s.just_updated && !updShown) { updShown = true; showWhatChanged(s.just_updated); }
    return s;
  }
  let updShown = false;
  function showWhatChanged(u) {
    list(u.rolled_back ? "Rolled back" : "Updated — what changed", u.rolled_back ? `<p>Back on ${esc((u.to || "").slice(0, 7))}.</p>` : UV.reportHtml(u));
    postJ("/live/update/seen", {}).catch(() => {});
  }
  function updBusyUi(on, label) {
    $("updSpin").hidden = !on;
    $("updCheck").disabled = on;                       // never a second check / run while one is going
    $("updCheck").textContent = on ? (label || "Working…") : "Check again";
    $("updCheck").title = on ? "Wait for the current step to finish" : "Ask GitHub again for the newest version";
    clearInterval(UPD.tick);
    if (on) { UPD.t0 = Date.now(); UPD.tick = setInterval(updTick, 500); updTick(); } else $("updElapsed").textContent = "";
  }
  function updTick() {
    const el = (Date.now() - UPD.t0) / 1000;
    $("updElapsed").textContent = UV.dur(el) + (UPD.checking && el > 8 ? " — GitHub is slow to answer…" : "");
    if (UPD.last && UPD.last.running) $("updSteps").innerHTML = UV.stepsHtml(UPD.last.phases, UPD.last.now + (Date.now() - UPD.lastAt) / 1000);
  }
  function updGoState(can, why) {
    $("updGo").hidden = !can; $("updGo").disabled = !can;
    $("updGoWhy").hidden = can || !why; $("updGoWhy").textContent = why || "";
  }
  function updReset() {
    ["updSteps", "updBarBox", "updReport", "updLogBox", "updRetry", "updRestart", "updChangesBox", "updDirtyBox", "updVersions", "updRollbackNote"].forEach((id) => ($(id).hidden = true));
    $("updResult").textContent = ""; $("updDetail").textContent = ""; $("updChecked").textContent = "";
  }
  async function updateDlg() {
    if (!$("dlgUpdate").open) $("dlgUpdate").showModal();
    if (UPD.checking || (UPD.last && UPD.last.running)) return;                  // already checking / updating: keep showing it
    const p = await fetch("/live/update/progress").then((r) => r.json()).catch(() => null);
    if (p && p.running) return updFollow();                                     // a run started elsewhere (other window, menu)
    if (p && p.job && (p.error || (p.result && p.result.updated))) {            // finished while this window was closed:
      updReset(); $("updLogBox").hidden = false; UPD.logN = 0; return updDraw(p); // its report (+ restart, or Retry)
    }
    return updRunCheck();
  }
  async function updRunCheck() {
    if (UPD.checking) return;
    UPD.checking = true; updReset();
    $("updState").textContent = "Checking GitHub…"; $("updDetail").textContent = "Asking GitHub for the newest version (this does not download it).";
    updGoState(false, ""); updBusyUi(true, "Checking…");
    const ac = new AbortController(), to = setTimeout(() => ac.abort(), 300000);  // a weak line: retried server-side
    let s = null, timedOut = false;
    try { s = await updCheck(true, ac.signal); } catch (_) { timedOut = true; }
    clearTimeout(to); UPD.checking = false; updBusyUi(false);
    if (timedOut) { $("updState").textContent = "✗ GitHub did not answer within 5 minutes (after several automatic retries)"; $("updDetail").textContent = "Check the internet connection (or VPN), then press Check again."; return; }
    if (s && s.running) return updFollow();
    updShowStatus(s);
  }
  function updShowStatus(s) {
    const v = UV.statusView(s, Date.now() / 1000);
    $("updState").textContent = v.title;
    $("updDetail").innerHTML = v.detail || "";
    $("updChecked").textContent = v.checked || "";
    $("updVersions").hidden = !v.versions;
    if (v.versions) { $("updInstalled").innerHTML = v.installed; $("updLatest").innerHTML = v.latest; }
    const cs = (s && s.commits) || [];
    $("updChangesBox").hidden = !cs.length; $("updChangesBox").open = v.kind === "available";
    $("updChangesSum").textContent = `What's new (${cs.length}${s && s.behind > cs.length ? " of " + s.behind : ""})`;
    $("updCommits").innerHTML = cs.map(UV.commitLi).join("");
    $("updCompare").innerHTML = s && s.compare_url ? `<a href="${escA(s.compare_url)}" target="_blank" rel="noopener">See every change on GitHub</a>` : "";
    const dl = (s && s.dirty_detail) || ((s && s.dirty) || []).map((f) => ({ path: f, what: "changed", code: "M" }));
    $("updDirtyBox").hidden = !dl.length; $("updDirty").textContent = UV.dirtySummary(dl); $("updDirtyList").innerHTML = UV.dirtyItems(dl);
    $("updRollback").hidden = !(s && s.previous);
    const rbt = UV.rollbackText(s && s.rollback);
    $("updRollbackNote").hidden = !rbt; $("updRollbackNote").innerHTML = rbt;
    $("updRollback").title = rbt.replace(/<[^>]+>/g, "");
    updGoState(v.canUpdate, v.updateWhy);
    if (v.canUpdate) $("updGo").textContent = v.ready ? "Install now" : s.behind > 0 ? `Update now (${s.behind} change${s.behind === 1 ? "" : "s"})` : "Update now";
    // weak line / busy uplink: download quietly in the background (low priority, 1 connection, pausable), install later
    $("updBg").hidden = !(v.canUpdate && !v.ready);
  }
  $("updCheck").onclick = () => updRunCheck();
  async function updStart(resume, bg) {
    if (!bg && rec) return setStatus("Stop the recording first", true);
    if (UPD.last && UPD.last.running) return;
    updGoState(false, ""); $("updRetry").hidden = true; $("updBg").hidden = true;
    let j;
    const body = bg ? { stash: true, resume: !!resume, download_only: true, gentle: true } : { stash: true, resume: !!resume };
    try { j = await postRaw("/live/update", body); } catch (e) { $("updResult").textContent = "✗ " + e.message; return; }
    if (j && j.ok === false && !j.busy) { $("updResult").textContent = "✗ " + (j.error || "the update did not start"); updGoState(true, ""); return; }
    if (j && j.busy) {  // an export runs: the checkout must not change under it — update when it is finished?
      updGoState(true, "");
      if (!(await askWhenIdle(j, "updating"))) { $("updResult").textContent = "Not updated: " + j.error + "."; return; }
      await postJ("/live/update", { stash: true, resume: !!resume, when_idle: true }).catch(() => {});
      $("updResult").textContent = "⏳ The update starts by itself when the running export is finished (Help → Update… shows it).";
      return;
    }
    updFollow(j && j.already);
  }
  $("updGo").onclick = () => updStart(false);
  $("updBg").onclick = () => updStart(false, true);
  $("updPause").onclick = async () => {
    const paused = UPD.last && UPD.last.paused;
    await postJ(paused ? "/live/update/resume" : "/live/update/pause", {}).catch(() => {});
  };
  $("updRetry").onclick = () => updStart(true);
  // follow the running update: Server-Sent Events, falling back to polling
  function updFollow() {
    updReset();
    $("updSteps").hidden = false; $("updLogBox").hidden = false; $("updLog").textContent = ""; UPD.logN = 0; UPD.seq = 0;
    $("updState").textContent = "Starting the update…"; updGoState(false, "");
    updBusyUi(true, "Updating…");
    const onSnap = (p) => { if (p && p.ok) updDraw(p); };
    if (UPD.es) UPD.es.close();
    clearInterval(UPD.poll);
    if (window.EventSource) {
      const es = new EventSource("/live/update/stream");
      UPD.es = es;
      es.onmessage = (ev) => { try { const p = JSON.parse(ev.data); onSnap(p); if (!p.running) { es.close(); UPD.es = null; } } catch (_) {} };
      es.onerror = () => { es.close(); UPD.es = null; if (!UPD.last || UPD.last.running) updPoll(); };
    } else updPoll();
  }
  function updPoll() {
    clearInterval(UPD.poll);
    UPD.poll = setInterval(async () => {
      const p = await fetch("/live/update/progress?since=" + UPD.seq).then((r) => r.json()).catch(() => null);
      if (!p) { $("updDetail").textContent = "⚠ Lost contact with the Studio server — still trying…"; return; }
      updDraw(p);
      if (!p.running) clearInterval(UPD.poll);
    }, 700);
  }
  function updDraw(p) {
    UPD.last = p; UPD.lastAt = Date.now(); UPD.seq = p.seq || UPD.seq;
    $("updSteps").hidden = false;
    $("updSteps").innerHTML = UV.stepsHtml(p.phases, p.now);
    const d = p.transfer || {};
    const inDl = p.step === "download" && (d.stage || p.running);
    if (inDl || d.bytes) {
      $("updBarBox").hidden = false;
      const f = UV.fraction(d);
      if (f == null) $("updBar").removeAttribute("value"); else $("updBar").value = f;
      $("updXfer").textContent = UV.transferLine(d);
      if (window.khordegirDesktop && window.khordegirDesktop.updateProgress) window.khordegirDesktop.updateProgress(p.running ? (f == null ? 2 : f) : -1);
    }
    // the live log: append only what is new
    const log = p.log || [];
    if (log.length !== UPD.logN) {
      const pre = $("updLog"), stick = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 8;
      pre.textContent = log.join("\n"); UPD.logN = log.length;
      if (stick) pre.scrollTop = pre.scrollHeight;
    }
    $("updPause").hidden = !(p.running && (p.step === "download" || p.step === "check"));
    $("updPause").textContent = p.paused ? "Resume" : "Pause";
    if (p.running) {
      $("updState").textContent = UV.runningTitle(p);
      $("updDetail").textContent = p.resumed_from ? `Retrying (it stopped at ${UV.NAMES[p.resumed_from] || p.resumed_from} last time).` : "You can keep this window open or close it — the update continues; Help → Update shows it again.";
      return;
    }
    // finished
    updBusyUi(false);
    if (window.khordegirDesktop && window.khordegirDesktop.updateProgress) window.khordegirDesktop.updateProgress(-1);
    $("updDetail").textContent = `Total ${UV.dur((p.ended || p.now) - (p.started || p.now))}`;
    $("updReport").hidden = false;
    if (p.error) {
      $("updState").textContent = "✗ The update stopped";
      $("updReport").innerHTML = UV.failureHtml(p);
      $("updRetry").hidden = false; $("updRetry").textContent = UV.retryLabel(p);
      $("updLogBox").open = true;
      return;
    }
    const r = p.result || {};
    $("updReport").innerHTML = UV.reportHtml(r);
    if (r.ready) { $("updState").textContent = "✓ Downloaded — install when you choose"; updGoState(true, ""); $("updGo").textContent = "Install now"; return; }
    if (!r.updated) { $("updState").textContent = "✓ You're up to date"; return; }
    // never restarts by itself: the new version runs once YOU restart (Restart now here, or close + reopen the app)
    $("updState").textContent = "✓ Updated — restart the Studio when you are ready";
    $("updRestart").hidden = false;
    $("updResult").textContent = "The new version is installed. It is used after a restart — press Restart now when nothing is recording or exporting, or just close and reopen the Studio later.";
    updReadyBadge();
  }
  function updReadyBadge() {
    UPD.ready = true;
    $("updBadge").hidden = false; $("updMenuDot").hidden = false; $("updBadge").classList.add("ready");
    $("updBadge").textContent = "✓ Updated — restart when ready";
    $("updBadge").title = "A new version is installed; it is used after you restart the Studio (never automatically)";
  }
  $("updRestart").onclick = () => restartAfterUpdate();
  $("updClose").addEventListener("click", () => { if (UPD.es) { UPD.es.close(); UPD.es = null; } clearInterval(UPD.poll); clearInterval(UPD.tick); UPD.last = UPD.last && UPD.last.running ? null : UPD.last; });
  $("updRollback").onclick = async () => {
    const what = ($("updRollbackNote").textContent || "Go back to the version before the last update?");
    if (!confirm(what + "\n\nRoll back now?")) return;
    const j = await postJ("/live/update/rollback", {}).catch((e) => ({ ok: false, error: e.message }));
    if (j.ok === false) { $("updResult").textContent = "✗ " + j.error; return; }
    $("updResult").textContent = "✓ Rolled back — restart the Studio when you are ready to use the previous version."; $("updRestart").hidden = false; updReadyBadge();
  };
  // an export running (or a take recording) is never cut off by a restart: the server answers {busy, reason, lines};
  // "Restart when finished" queues it (the server restarts by itself once nothing exports). Uploads that run in the
  // background uploader do not hold it back — they go on through the restart.
  async function askWhenIdle(r, verb) {
    const lines = (r.lines || []).map((l) => "• " + l).join("\n");
    return confirm(`${r.reason ? r.reason.charAt(0).toUpperCase() + r.reason.slice(1) : "An export is running"} — ${verb} now would stop it.\n\n${lines}\n\nOK: ${verb} by itself as soon as it is finished.\nCancel: keep working (nothing changes).`);
  }
  async function restartAfterUpdate() {
    if (rec) { $("updResult").textContent = "Stop the recording first, then press Restart now."; return; }
    if (window.khordegirDesktop && window.khordegirDesktop.restartApp) {
      const r = await window.khordegirDesktop.restartApp().catch((e) => ({ ok: false, error: e.message }));
      if (r && r.ok) return;
      if (r && r.deferred) { $("updResult").textContent = "⏳ The app restarts by itself when the running export is finished."; return; }
      if (r && r.error) { $("updResult").textContent = "Not restarted: " + r.error + "."; return; }
    }
    const r0 = await postRaw("/live/update/restart", {}).catch((e) => ({ ok: false, error: e.message }));
    if (r0 && r0.busy) {
      if (!(await askWhenIdle(r0, "restarting"))) { $("updResult").textContent = "Not restarted: " + r0.error + "."; return; }
      await postJ("/live/update/restart", { when_idle: true }).catch(() => {});
      $("updResult").textContent = "⏳ The Studio restarts by itself when the running export is finished (then this page reloads).";
    }
    const t0 = Date.now();
    const wait = async () => { try { const r = await fetch("/live/ping", { cache: "no-store" }); if (r.ok && Date.now() - t0 > 1500) return location.reload(); } catch (_) {} setTimeout(wait, 700); };
    setTimeout(wait, 1200);
  }
  setTimeout(() => { ytRefresh().then((j) => { if (j && j.onboarding && j.onboarding.show && !document.querySelector("dialog[open]:not(.floating)")) welcomeDlg(true); }).catch(() => {}); updCheck(false).then((s) => { if (s && s.updatable && Date.now() / 1000 - (s.fetched_at || 0) > 1800) updCheck(true); }); }, 1500);

  // ---- Help → Install updates automatically (on by default): every 30 min (and 20 s after start) GitHub is asked for a
  // newer version; when there is one, and nothing records, exports or uploads, it is downloaded and installed in the
  // background exactly like Update now (your edits put aside and back, rollback on failure). It NEVER restarts: the
  // badge then reads “✓ Updated — restart when ready” and the new version runs after you restart.
  const AUTO = { busy: false, failedAt: 0 };
  window.studio.autoUpdate = autoUpdate;
  async function autoUpdate() {
    if (prefs.autoUpdate === false || AUTO.busy || UPD.ready || UPD.checking || (UPD.last && UPD.last.running)) return "off";
    if (AUTO.failedAt && Date.now() - AUTO.failedAt < 6 * 3600 * 1000) return "backoff";  // a failed one: not again for 6 h
    if (rec || (window.KhFloat && (KhFloat.blocking || KhFloat.running)().length) || $("dlgUpdate").open) return "busy";
    let s; try { s = await updCheck(true); } catch (_) { return "offline"; }
    if (!s || !s.available || !s.updatable) return "none";
    if (rec || (window.KhFloat && (KhFloat.blocking || KhFloat.running)().length)) return "busy";  // tries again at the next check
    AUTO.busy = true;
    try {
      const j = await postJ("/live/update", { stash: true, auto: true }).catch((e) => ({ ok: false, error: e.message }));
      if (j.deferred) return "busy";
      if (j.ok === false) { AUTO.failedAt = Date.now(); return "failed"; }
      $("updBadge").hidden = false; $("updBadge").textContent = "Updating in the background…";
      let p = null;
      for (let i = 0; i < 2400; i++) {  // up to ~3 h, like the update's own safety net
        await new Promise((ok) => setTimeout(ok, 4000));
        p = await fetch("/live/update/progress").then((r) => r.json()).catch(() => null);
        if (p && !p.running) break;
      }
      if (p && !p.running && !p.error && p.result && p.result.updated) {
        updReadyBadge();
        setStatus("Khordegir Studio was updated in the background — restart it when you are ready (it never restarts by itself)");
        return "updated";
      }
      if (p && p.error) { AUTO.failedAt = Date.now(); setStatus("Automatic update stopped: " + (p.error || "") + " — Help → Update… shows why", "warn"); }
      updCheck(false).catch(() => {});
      return p && p.error ? "failed" : "none";
    } finally { AUTO.busy = false; }
  }
  setTimeout(autoUpdate, 20000);
  setInterval(autoUpdate, 30 * 60 * 1000);
  $("mAutoUpdate").checked = prefs.autoUpdate !== false;
  $("mAutoUpdate").onchange = () => { prefs.autoUpdate = $("mAutoUpdate").checked; save(); if (prefs.autoUpdate) autoUpdate(); setStatus(prefs.autoUpdate ? "Updates install automatically in the background; you restart when you are ready" : "Automatic updates off — Help → Update… when you want one"); };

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
    camclose: () => { if (window.KhCamClose) window.KhCamClose.toggle(); },
    openProject, newFromPackage: () => $("dlgNew").showModal(), prefs: (b) => openPrefs(b && b.dataset.tab), copyPrompt, checkImages,
    myWords: () => (window.KhordegirDict ? window.KhordegirDict.openWords() : setStatus("Dictionary not loaded — reload the Studio", true)),
    readAloud: () => (reader ? readStop("Stopped reading") : readStart(false)), readOnce: () => readStart(true),
    tool: (b) => runTool(b.dataset.tool), beats: beatsDlg, go: (b) => live && live.go(b.dataset.go), record: toggleRecord,
    pause: () => rec && rec.togglePause(), flag: addFlag, newSession, flagPrev: () => pickFlag(-1), flagNext: () => pickFlag(1), deleteLastFlag, retakeBeat, timeline: () => openTimeline(), releaseDevices: () => (rec ? setStatus("Stop the recording first", true) : releaseDevices(false)),
    toggleFlags: () => { prefs.flags = !prefs.flags; save(); setStatus(prefs.flags ? "Flags on — A marks a good point, R continues from it" : "Flags off — every Record is a fresh, separate take"); },
    micSettings: () => micSettings(), finishSession: (b) => (rec ? setStatus("Stop the recording first", true) : session ? runTool(b.dataset.tool, session.name + ".session.json") : setStatus("No session yet — record, press A to flag, R to continue", true)), testMic, recordings, finishLast: (b) => finishLast(b.dataset.tool), voiceLast: (b) => voiceLast(b.dataset.tool), voiceBest: () => { Object.assign(prefs, voiceBest(), { voice: prefs.voice }); save(); setStatus("Podcast voice reset to best: Auto on every stage, Podcast preset, -16 LUFS, -1 dBTP"); }, font: (b) => { prefs.fs = Math.max(20, Math.min(160, prefs.fs + +b.dataset.d)); save(); },
    fullscreen: () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {}),
    open: (b) => window.open(b.dataset.href, "_blank"), download: (b) => { const a = document.createElement("a"); a.href = b.dataset.href; a.download = b.dataset.name || b.dataset.href.split("/").pop(); a.click(); },
    phone, help, workflow, soundCheck: openSoundCheck, podcastReady: () => { podcastReady(); }, exportDlg: () => openExport(), uploadOnly: () => powerEnter(""), jobsQueue: () => window.KhJobs && window.KhJobs.openQueue(), jobsWindow: () => window.khordegirJobsPopout && window.khordegirJobsPopout.open(true), openRecent, playlists: playlistsDlg, publishDlg: () => publishDlg(),
    vibePanel: () => { if ($("dlgPrefs").open) $("dlgPrefs").close(); vibePanel(true); },
    cameraPanel: () => (window.KhPresenterPanel ? window.KhPresenterPanel.toggle() : setStatus("Camera panel not loaded — reload the Studio", true)),
    brandingDlg: () => (window.KhBranding ? window.KhBranding.open() : setStatus("Channel branding not loaded — reload the Studio", true)),
    bestTakes: () => (rec ? setStatus("Stop the recording first", true) : window.KhBestTake ? window.KhBestTake.open(session ? session.name + ".session.json" : "") : setStatus("Best takes not loaded — reload the Studio", true)),
    readyCheck: () => (window.KhReadyCheck ? window.KhReadyCheck.toggle() : setStatus("Ready check not loaded — reload the Studio", true)),
    cameraTest: () => (window.KhPresenterPanel ? window.KhPresenterPanel.openTest() : setStatus("Camera panel not loaded — reload the Studio", true)),
    youtubeDlg, welcomeDlg: () => welcomeDlg(false), analyticsDlg: () => analyticsDlg(false), exportsDlg: () => exportsDlg(), updateDlg,
  };
  window.studio.act = (name, el) => ACT[name](el);
  document.querySelectorAll("[data-act]").forEach((b) => b.addEventListener("click", () => { closeMenus(); ACT[b.dataset.act](b); }));
  document.querySelectorAll("input[name=mlayout]").forEach((i) => i.addEventListener("change", () => { prefs.layout = i.value; save(); }));
  document.querySelectorAll("input[name=msrc]").forEach((i) => i.addEventListener("change", () => { prefs.source = i.value; save(); }));
  $("mMirror").onchange = () => { prefs.mirror = $("mMirror").checked; save(); };
  function setProjView(on) {
    if (on === projOn) return;
    if (on) { globalView = pick(prefs, PROJECT_KEYS); projOn = true; pushProject(true); setStatus("View & prompter settings are now remembered for this project only — other projects keep yours"); }
    else { projOn = false; Object.assign(prefs, globalView); projSent = ""; pushProject(true); setStatus("This project uses your default view & prompter settings again"); }
    save();
  }
  if ($("mProjView")) $("mProjView").onchange = () => setProjView($("mProjView").checked);
  if ($("pProjView")) $("pProjView").onchange = () => setProjView($("pProjView").checked);

  // ---- Vibe music while recording (footer 🎧 + ▾ panel; the player is vibe-music.js)
  // Calm music in YOUR ears while you record, to get the mood — never in the take: the recorder's stream is built from
  // mic.getAudioTracks() alone and the tab capture asks for no audio; the player only plays to the speakers/headphones.
  // Its buttons never change slides; arrow keys pressed on its controls still move the slides (they are not swallowed).
  // var, not let: applyPrefs() → vibeApply() can run before this block has executed
  var vibeTracks = null, vibeByRec = false, vibePausedByRec = false;
  // createRouted: the page's own player, or — for an output the page can't reach — the Studio server's (vibe_server.py)
  vibe = window.KhordegirVibe ? window.KhordegirVibe.createRouted({ onChange: (ev) => { if (ev && ev.error) setStatus(ev.error, true); if (ev && ev.sinkError) vibeOutNote("⚠ " + ev.sinkError + " — playing on System default"); vibeShow(); } }) : null;
  window.studio.vibe = vibe;
  const vibeTitle = (id) => { const t = (vibeTracks || []).find((x) => x.id === id); return t ? t.title + (t.artist ? " — " + t.artist : "") : String(id || "").replace(/^project:/, ""); };
  async function vibeLoad() {
    if (vibeTracks) return vibeTracks;
    try { vibeTracks = ((await (await fetch("/live/music")).json()).tracks || []).filter((t) => t && t.id); } catch (_) { vibeTracks = []; }
    // the default (Atlantis) first, then the bundled library, then your own files
    vibeTracks.sort((a, b) => (b.id === DEFAULTS.vibeTrack) - (a.id === DEFAULTS.vibeTrack) || (a.source === "project") - (b.source === "project"));
    const sel = $("vibeTrack"), cur = prefs.vibeTrack;
    const missing = cur && !vibeTracks.some((t) => t.id === cur) ? `<option value="${esc(cur)}">${esc(cur)} (missing)</option>` : "";
    sel.innerHTML = missing + vibeTracks.map((t) => `<option value="${esc(t.id)}">${t.id === DEFAULTS.vibeTrack ? "★ " : ""}${esc(t.title)}${t.artist ? " — " + esc(t.artist) : ""}${t.source === "project" ? " · your file" : ""}</option>`).join("");
    sel.value = cur;
    return vibeTracks;
  }
  function vibeApply() { // prefs → player + controls (after any change, a section reset, an import …)
    if (!$("vibeBar")) return;
    if (vibe) vibe.set({ track: prefs.vibeTrack || DEFAULTS.vibeTrack, volume: +prefs.vibeVolume, fade: +prefs.vibeFade, duck: !!prefs.vibeDuck, level: prefs.vibeLevel !== false });
    if (vibe && typeof vibeOutApply === "function" && vibeOutSrv && vibeOutLast !== prefs.vibeOut) vibeOutApply(true);
    vibeShow();
  }
  // ---- its Output device: every output (sinks from the server + the browser's devices), "Laptop speakers" even while
  // the jack hides them. Only the vibe music moves (AudioContext.setSinkId, or the server player into that sink); the
  // take stays the microphone alone. The pick is remembered by id + label; a vanished device → quietly System default.
  var vibeOuts = [], vibeOutSrv = null, vibeOutLast, vibeSpkFailed = false;
  const VIBE_KIND = { speakers: "🔈", jack: "🎧", usb: "🔌", bluetooth: "📶", hdmi: "🖥", other: "🔊" };
  const vibeKey = (o) => (o.virtual || o.sink === KhordegirVibe.OUR_SINK ? "speakers" : o.id);
  // the vibe's own pick, or (@studio) the Studio-wide Sound output device
  const vibeResolve = () => (prefs.vibeOut === "@studio" ? KhordegirVibe.resolveOutput(vibeOuts, prefs.soundOut, prefs.soundOutLabel) : KhordegirVibe.resolveOutput(vibeOuts, prefs.vibeOut, prefs.vibeOutLabel));
  function vibeOutNote(t) { if ($("vibeOutNote")) $("vibeOutNote").textContent = t || ""; }
  async function vibeOutList() {
    if (!window.KhordegirVibe || !$("vibeOut")) return [];
    let srv = { outputs: [] }, devs = [];
    try { srv = await (await fetch("/live/audio/outputs")).json(); } catch (_) {}
    try { devs = navigator.mediaDevices && navigator.mediaDevices.enumerateDevices ? await navigator.mediaDevices.enumerateDevices() : []; } catch (_) {}
    vibeOutSrv = srv; vibeOuts = KhordegirVibe.mergeOutputs(srv, devs);
    const r = vibeResolve();
    const sel = $("vibeOut");
    sel.innerHTML = '<option value="">System default</option><option value="@studio">Same as Studio sound</option>' + vibeOuts.map((o) => `<option value="${esc(vibeKey(o))}">${VIBE_KIND[o.kind] || "🔊"} ${esc(o.label)}</option>`).join("")
      + (r.missing ? `<option value="${esc(prefs.vibeOut)}">${esc(prefs.vibeOutLabel || prefs.vibeOut)} (not connected — System default for now)</option>` : "");
    sel.value = prefs.vibeOut === "@studio" ? "@studio" : r.entry ? vibeKey(r.entry) : prefs.vibeOut || "";
    soundConfigure(srv, devs);
    $("vibeSpk").hidden = !(srv.linux && vibeOuts.some((o) => o.kind === "speakers" || o.virtual)) && !(srv.linux && srv.jack_in_use);
    if (devs.some((d) => d.kind === "audiooutput" && !d.label)) vibeOutNote("Allow the microphone so the outputs show their names.");
    return vibeOuts;
  }
  async function vibeOutApply(quiet) {
    if (!vibe || !window.KhordegirVibe) return;
    vibeOutLast = prefs.vibeOut;
    const caps = { setSink: KhordegirVibe.sinkSupported(), server: !!(vibeOutSrv && vibeOutSrv.server_player && vibeOutSrv.server_player.ffmpeg && vibeOutSrv.server_player.player) };
    const r = vibeResolve();
    if (r.relabel && prefs.vibeOut !== "@studio") { prefs.vibeOut = vibeOutLast = r.relabel; saveSoon(); }
    let plan = KhordegirVibe.planOutput(r.entry, caps);
    if (plan.mode === "enable") {
      if (!vibeSpkFailed) return vibeSpeakers("on", true);
      plan = { mode: "browser", browserId: "" };
    }
    const res = await vibe.route(plan);
    const e = r.entry, name = e ? e.label : "System default";
    let note = r.missing ? `${(prefs.vibeOut === "@studio" ? prefs.soundOutLabel : prefs.vibeOutLabel) || "That output"} isn't connected — playing on System default (it comes back by itself).`
      : plan.unreachable ? "This browser can't send sound to another output (Firefox) — use Chrome or the desktop app."
      : res && res.ok === false ? `⚠ ${name}: ${res.error || "not available"} — playing on System default.`
      : plan.mode === "server" ? `Playing on ${name} through the Studio (this page can't reach that output itself).` : e ? `Vibe music → ${name}` : "";
    if (!caps.setSink && !plan.unreachable && e) note += " (This browser can't pick outputs itself; Chrome or the desktop app can.)";
    if (!quiet || r.missing || (res && res.ok === false) || plan.unreachable) vibeOutNote(note);
    $("vibeBleed").hidden = !(e && e.kind !== "jack");
  }
  // "Make laptop speakers available" (audio_out.py through the server): on · next (still silent) · off (undo)
  async function vibeSpeakers(action, auto) {
    vibeOutNote(action === "off" ? "Putting the audio back…" : "Making the laptop speakers available…");
    let rep = {};
    try { rep = await (await fetch("/live/audio/speakers", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) })).json(); }
    catch (e) { rep = { ok: false, message: String(e) }; }
    vibeSpkFailed = action !== "off" && !rep.ok;
    if (action !== "off" && rep.ok && (!prefs.vibeOutPicked || prefs.vibeOut === "speakers" || !auto)) {
      prefs.vibeOut = "speakers"; prefs.vibeOutLabel = rep.sink_description || "Laptop speakers";
      if (!auto) prefs.vibeOutPicked = true;
      vibeOutLast = prefs.vibeOut; save(); // applied below, once the new sink is listed
    }
    $("vibeSpkNext").hidden = !(rep.ok && rep.more) && action !== "next";
    $("vibeSpkOff").hidden = action === "off";
    await new Promise((res) => setTimeout(res, 900)); // the new sink takes a moment to show up in the browser's list
    await vibeOutList();
    if (rep.mic_changed) vibeMicFollow();
    await vibeOutApply(true);
    vibeOutNote((rep.message || "") + (rep.notes && rep.notes.length ? "\n" + rep.notes.join("\n") : ""));
    return rep;
  }
  // Pro Audio renames the mic input: a mic picked by id that is gone → System default (the helper moved it there)
  async function vibeMicFollow() {
    try {
      const ds = await navigator.mediaDevices.enumerateDevices();
      if (prefs.mic && !ds.some((d) => d.kind === "audioinput" && d.deviceId === prefs.mic)) { prefs.mic = ""; save(); setStatus("Microphone → System default (the card's input was renamed)", "warn"); }
    } catch (_) {}
  }
  // the suggestion: the jack is in use (e.g. a BOYA mic) and no output was ever picked → the laptop speakers
  function vibeOutSuggest() {
    if (prefs.vibeOutPicked || prefs.vibeOut || !vibeOutSrv || !vibeOutSrv.jack_in_use) return;
    prefs.vibeOut = "speakers"; prefs.vibeOutLabel = "Laptop speakers"; save();
  }
  function vibeShow() {
    if (!$("vibeBar")) return;
    const st = vibe ? vibe.state() : { playing: false };
    $("vibeBar").classList.toggle("armed", !!prefs.vibe);
    $("vibePlay").textContent = st.playing ? "🎧 ❚❚" : "🎧 ▶";
    $("vibePlay").setAttribute("aria-pressed", st.playing ? "true" : "false");
    $("vibePlay").title = (st.playing ? "Pause" : "Play") + " vibe music: " + vibeTitle(prefs.vibeTrack) + " — only in your headphones, never recorded";
    const a = document.activeElement;
    const put = (id, prop, v) => { const el = $(id); if (el !== a && el[prop] !== v) el[prop] = v; };
    put("vibeOn", "checked", !!prefs.vibe); put("vibeDuck", "checked", !!prefs.vibeDuck); put("vibeLevel", "checked", prefs.vibeLevel !== false); put("vibeGuard", "checked", prefs.vibeGuard !== false); put("vibeFollow", "checked", !!prefs.vibeFollow);
    put("vibeVol", "value", String(prefs.vibeVolume)); put("vibeFade", "value", String(prefs.vibeFade));
    if (vibeTracks && $("vibeTrack") !== a && $("vibeTrack").value !== prefs.vibeTrack) $("vibeTrack").value = prefs.vibeTrack;
    $("vibeVolVal").textContent = Math.round(prefs.vibeVolume) + "%";
    $("vibeInfo").textContent = (st.playing ? "Playing: " : "Track: ") + vibeTitle(prefs.vibeTrack) + (vibe ? "" : " (this browser cannot play it)");
  }
  function vibePanel(open) {
    const p = $("vibePanel"), on = open === undefined ? p.hidden : !!open;
    p.hidden = !on; $("vibeMore").setAttribute("aria-expanded", on ? "true" : "false");
    if (on) { vibeLoad().then(vibeShow); vibeOutList().then(() => vibeOutApply(true)); }
  }
  // Record / pause / stop drive the music when it is switched on (and "Pause it when …" is ticked)
  // ---- the music remembers the take: where it was at every moment (rec.vibeLog, saved with the part in the session
  // and in the sidecar), so a recording continued from a flag / a beat retake resumes the music exactly there.
  // A fresh take starts the track from the top.
  function vibeAt(f) { // the music's track + position at flag f, from the log of the part it is in (null = not logged)
    const sg = f && session && session.segments[f.seg];
    return sg && window.KhordegirVibe ? KhordegirVibe.posAt(sg.vibe, f.t) : null;
  }
  function vibeLogStart() {
    if (!rec || !vibe) return;
    rec.vibeLog = [];
    const sample = () => {
      if (!rec || !rec.vibeLog || rec.mr.state !== "recording") return;
      const p = vibe.position ? vibe.position() : null;
      if (!p || !p.playing) return;
      const t = +rec.clock().toFixed(3), last = rec.vibeLog[rec.vibeLog.length - 1];
      // a sample every 0.5 s (and on every track change) — between two samples the music simply runs on
      // … and at once when it jumped (the loop starting again, a crossfade to another spot)
      const jumped = last && Math.abs(p.pos - (last.pos + (t - last.t))) > 0.3;
      if (last && last.track === p.track && t - last.t < 0.45 && !jumped) return;
      rec.vibeLog.push({ t, track: p.track, pos: +p.pos.toFixed(3), dur: +(+p.dur || 0).toFixed(3) });
    };
    sample();
    clearInterval(rec.vibeTimer); rec.vibeTimer = setInterval(() => { if (!rec) return; sample(); }, 250);
  }
  function vibeOnRecord(what, o) {
    if (!vibe) return;
    o = o || {};
    const st = vibe.state();
    if (what === "start") {
      if (!prefs.vibe) return;
      vibeLoad().catch(() => {});
      if (!st.playing) vibeOutSuggest();
      // where the take begins in the music: the flag's moment of the earlier part, or the top of the track; the music
      // starts that far before it (lead = the pre-roll / countdown you hear first)
      const at = o.from ? vibeAt(o.from) : { track: prefs.vibeTrack || DEFAULTS.vibeTrack, pos: 0, fresh: true };
      // a continued take re-syncs exactly when it starts rolling; a fresh take just plays on from the top of the track
      window.studio.vibeTarget = at && !at.fresh ? at : null;
      if (at) {
        let p = at.fresh ? 0 : at.pos - (+o.lead || 0);
        if (p < 0) p = at.dur > 0 ? (p % at.dur + at.dur) % at.dur : 0;
        vibe.startAt(at.track, p, st.playing ? 0.6 : Math.min(1.5, +prefs.vibeFade || 0));
        if (at.track !== prefs.vibeTrack) { prefs.vibeTrack = at.track; save(); }
      } else if (!st.playing) vibe.play(); // a part recorded before the music was logged: just keep playing
      vibeByRec = true;
      vibePausedByRec = false;
      if (!window.studio.vibeHinted) { window.studio.vibeHinted = true; setStatus("🎧 Vibe music on — use headphones so the mic doesn't pick it up (it is never in the take)"); }
    } else if (what === "rolling") {
      // the take has started: put the music exactly where it belongs (a pre-roll or a slow start can drift it a little)
      const at = window.studio.vibeTarget;
      if (prefs.vibe && at && vibe.position) {
        const p = vibe.position(), want = at.pos;
        if (p.track !== at.track || Math.abs(p.pos - want) > 0.25) vibe.startAt(at.track, want, 0.4);
      }
      vibeLogStart();
    } else if (what === "pause") {
      if (prefs.vibeFollow && st.playing) { vibe.pause(); vibePausedByRec = true; }
    } else if (what === "resume") {
      if (vibePausedByRec) { vibePausedByRec = false; vibe.play(); }
    } else if (what === "stop") {
      if (prefs.vibeFollow && (st.playing || vibePausedByRec)) vibe.pause();
      vibeByRec = false; vibePausedByRec = false;
    }
  }
  async function vibeNext() {
    const list = await vibeLoad();
    if (!list.length) { setStatus("No music tracks found", true); return; }
    const i = list.findIndex((t) => t.id === prefs.vibeTrack);
    prefs.vibeTrack = list[(i + 1) % list.length].id;
    save(); // the player crossfades to it while playing (vibeApply)
    setStatus("🎧 Vibe: " + vibeTitle(prefs.vibeTrack));
  }
  if ($("vibeBar")) {
    // the transport never keeps the keyboard focus, so Space / Enter / arrows keep going to the slides
    const noFocus = (el) => el.addEventListener("mousedown", (ev) => ev.preventDefault());
    ["vibePlay", "vibeNext", "vibeMore"].forEach((id) => noFocus($(id)));
    $("vibePlay").onclick = (ev) => {
      ev.stopPropagation();
      if (!vibe) { setStatus("This browser cannot play the vibe music", true); return; }
      vibeLoad().catch(() => {});
      if (vibe.state().playing) { vibe.pause(); vibePausedByRec = false; } else { vibeOutSuggest(); vibe.play(); }
      vibeShow();
    };
    $("vibeNext").onclick = (ev) => { ev.stopPropagation(); vibeNext(); };
    $("vibeMore").onclick = (ev) => { ev.stopPropagation(); vibePanel(); };
    $("vibeOn").onchange = () => {
      prefs.vibe = $("vibeOn").checked; save();
      if (!prefs.vibe && vibe && vibe.state().playing) vibe.pause();
      else if (prefs.vibe && rec && rec.mr.state === "recording") vibeOnRecord("start");
      setStatus(prefs.vibe ? "🎧 Vibe music will play while you record — use headphones so the mic doesn't pick it up" : "Vibe music off");
    };
    $("vibeTrack").onchange = () => { prefs.vibeTrack = $("vibeTrack").value; save(); };
    $("vibeVol").addEventListener("input", () => { prefs.vibeVolume = +$("vibeVol").value; vibeApply(); saveSoon(); });
    $("vibeFade").onchange = () => { const v = parseFloat($("vibeFade").value); prefs.vibeFade = Number.isFinite(v) ? Math.max(0, Math.min(20, v)) : DEFAULTS.vibeFade; save(); };
    $("vibeDuck").onchange = () => { prefs.vibeDuck = $("vibeDuck").checked; save(); };
    $("vibeLevel").onchange = () => { prefs.vibeLevel = $("vibeLevel").checked; save(); };
    $("vibeGuard").onchange = () => { prefs.vibeGuard = $("vibeGuard").checked; if (!prefs.vibeGuard && vibe && vibe.guard) vibe.guard(-200, 0, 0.5); save(); };
    // what the automatic level is doing right now (Even volume / mic guard), refreshed while the panel is open
    setInterval(() => {
      const el = $("vibeAuto"); if (!el || !vibe || $("vibePanel").hidden) return;
      const st = vibe.state(); if (!st.playing) { el.textContent = ""; return; }
      const bits = [];
      if (prefs.vibeLevel !== false && st.webAudio) bits.push(`Even volume ${st.levelDb > 0 ? "+" : ""}${(+st.levelDb || 0).toFixed(0)} dB`);
      if (prefs.vibeGuard !== false && meter.musicDb != null) bits.push(`mic hears the music at ${meter.musicDb.toFixed(0)} dBFS${st.guardDb < -0.5 ? ` → lowered ${(-st.guardDb).toFixed(0)} dB` : ""}`);
      el.textContent = bits.join(" · ");
    }, 500);
    $("vibeFollow").onchange = () => { prefs.vibeFollow = $("vibeFollow").checked; save(); };
    $("vibeReset").onclick = () => { resetKeys(SECTION_KEYS.vibe); setStatus("Vibe music settings reset to defaults"); vibeOutList().then(() => vibeOutApply(true)); };
    $("vibeOut").onchange = () => {
      const v = $("vibeOut").value, e = v === "@studio" ? null : vibeOuts.find((o) => vibeKey(o) === v);
      prefs.vibeOut = v; prefs.vibeOutLabel = e ? (v === "speakers" ? "Laptop speakers" : e.label) : v && v !== "@studio" ? prefs.vibeOutLabel : ""; prefs.vibeOutPicked = true; // the user's pick wins, remembered
      vibeSpkFailed = false; vibeOutLast = prefs.vibeOut; save(); vibeOutApply();
    };
    $("vibeSpk").onclick = () => { vibeSpkFailed = false; vibeSpeakers("on"); };
    $("vibeSpkNext").onclick = () => vibeSpeakers("next");
    $("vibeSpkOff").onclick = () => { if (prefs.vibeOut === "speakers") { prefs.vibeOut = vibeOutLast = ""; prefs.vibeOutLabel = ""; save(); } vibeSpeakers("off"); };
    $("vibeDiag").onclick = async () => {
      try { const t = await (await fetch("/live/audio/diagnose")).text(); await navigator.clipboard.writeText(t); vibeOutNote("Audio diagnostics copied — paste them into your message."); }
      catch (e) { vibeOutNote("Could not copy: run  python3 -m khordegir audio diagnose  in a terminal"); }
    };
    if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
      let t = 0;
      navigator.mediaDevices.addEventListener("devicechange", () => { clearTimeout(t); t = setTimeout(() => vibeOutList().then(() => vibeOutApply(true)), 600); });
    }
    // the server player keeps going without the page: stop it when the Studio closes (it also fades out after 30 s alone)
    window.addEventListener("pagehide", () => { try { if (vibe.mode() === "server") navigator.sendBeacon("/live/vibe/server", new Blob([JSON.stringify({ action: "stop" })], { type: "application/json" })); } catch (_) {} });
    setTimeout(() => vibeOutList().then(() => vibeOutApply(true)).catch(() => {}), 1500); // the remembered output, before the first play
    // arrow keys / PageUp / PageDown on the slider, the picker or a box: the slides move, the control does not change
    $("vibePanel").addEventListener("keydown", (ev) => {
      if (!/^(Arrow(Left|Right|Up|Down)|PageUp|PageDown)$/.test(ev.key) || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      ev.preventDefault(); ev.stopPropagation();
      const a = window.KhordegirLive && KhordegirLive.actionForKey ? KhordegirLive.actionForKey(ev) : null;
      if (ev.target && ev.target.blur) ev.target.blur();
      if (a && live && !ev.repeat) live.go(a, undefined, ev.timeStamp);
    });
    $("vibePanel").addEventListener("click", (ev) => ev.stopPropagation());
    document.addEventListener("click", (ev) => { if (!$("vibePanel").hidden && !$("vibeBar").contains(ev.target)) vibePanel(false); });
    window.studio.vibePanel = vibePanel;
    vibeApply();
  }

  // ---- Sound output device (Preferences → Recording; sound-output.js): where every Studio playback sound goes —
  // pronunciation (🌐 + offline voice), Word Play, notification / UI sounds, previews. The same list as the vibe picker
  // (the server's sinks + the browser's devices, "Laptop speakers" even while the jack hides them) and the same
  // laptop-speakers helper. Per-feature overrides: Pronunciation output (dictionary prefs), the vibe's own Output device.
  // Saved at once; the take stays the microphone alone (only playback moves).
  var soundSrv = null, soundSpkTried = false;
  function soundNote(t) { if ($("pSoundNote")) $("pSoundNote").textContent = t || ""; }
  function soundCaps(srv) {
    srv = srv || soundSrv || {};
    return { setSink: !!(window.KhordegirVibe && KhordegirVibe.sinkSupported()), server: !!(srv.server_player && srv.server_player.ffmpeg && srv.server_player.player) };
  }
  function soundConfigure(srv, devs) {
    if (!window.KhordegirSound || !window.KhordegirVibe) return;
    soundSrv = srv || soundSrv;
    KhordegirSound.configure({ prefs: () => prefs, outputs: KhordegirVibe.mergeOutputs(soundSrv || { outputs: [] }, devs || []), caps: soundCaps(soundSrv),
      onNote: (t) => { soundNote(t); setStatus(t, "warn"); },
      enable: () => { if (!soundSpkTried) { soundSpkTried = true; soundSpeakers("on", true); } } });
  }
  const outOption = (o) => `<option value="${esc(vibeKey(o))}">${VIBE_KIND[o.kind] || "🔊"} ${esc(o.label)}</option>`;
  async function soundOutList() {
    if (!window.KhordegirVibe || !$("pSoundOut")) return [];
    let srv = { outputs: [] }, devs = [];
    try { srv = await (await fetch("/live/audio/outputs")).json(); } catch (_) {}
    try { devs = navigator.mediaDevices && navigator.mediaDevices.enumerateDevices ? await navigator.mediaDevices.enumerateDevices() : []; } catch (_) {}
    soundConfigure(srv, devs);
    const list = KhordegirSound.outputs;
    const fill = (sel, first, val, label) => {
      const r = val && val !== "@studio" ? KhordegirVibe.resolveOutput(list, val, label) : { entry: null, missing: false };
      sel.innerHTML = first + list.map(outOption).join("")
        + (r.missing ? `<option value="${esc(val)}">${esc(label || val)} (not connected — System default for now)</option>` : "");
      sel.value = val === "@studio" ? "@studio" : r.entry ? vibeKey(r.entry) : val || "";
      return r;
    };
    const r = fill($("pSoundOut"), '<option value="">System default</option>', prefs.soundOut || "", prefs.soundOutLabel);
    if ($("pDictPronOut")) fill($("pDictPronOut"), '<option value="@studio">Same as Studio sound</option><option value="">System default</option>', prefs.dictPronOut == null ? "@studio" : prefs.dictPronOut, prefs.dictPronOutLabel);
    $("pSoundSpk").hidden = !(srv.linux && (list.some((o) => o.kind === "speakers" || o.virtual) || srv.jack_in_use));
    const t = KhordegirSound.target("studio");
    soundNote(r.missing ? `${prefs.soundOutLabel || "That output"} isn't connected — Studio sounds play on System default (it comes back by itself).`
      : t.plan.unreachable ? "This browser can't send sound to another output (Firefox) — pronunciations go through the Studio; for every sound use Chrome or the desktop app."
      : t.plan.mode === "server" ? `${t.entry.label}: this page can't reach it itself — pronunciations are played by the Studio there; other sounds stay on System default.`
      : devs.some((d) => d.kind === "audiooutput" && !d.label) ? "Allow the microphone so the outputs show their names." : "");
    return list;
  }
  function soundPick(sel, key, labelKey) {
    const v = sel.value, e = KhordegirSound.outputs.find((o) => vibeKey(o) === v);
    prefs[key] = v; prefs[labelKey] = e ? (v === "speakers" ? "Laptop speakers" : e.label) : v && v !== "@studio" ? prefs[labelKey] : "";
    save();
    const t = KhordegirSound.target(key === "soundOut" ? "studio" : "pron");
    if (t.plan.mode === "enable") soundSpeakers("on");
    if (prefs.vibeOut === "@studio" && typeof vibeOutList === "function") vibeOutList().then(() => vibeOutApply(true)).catch(() => {});
    return e;
  }
  // 🔈 Make laptop speakers available (audio_out.py through the server — the vibe picker's helper): on · next · off
  async function soundSpeakers(action, auto) {
    soundNote(action === "off" ? "Putting the audio back…" : "Making the laptop speakers available…");
    let rep = {};
    try { rep = await (await fetch("/live/audio/speakers", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action }) })).json(); }
    catch (e) { rep = { ok: false, message: String(e) }; }
    if (action !== "off" && rep.ok && !auto && prefs.soundOut !== "speakers" && prefs.dictPronOut !== "speakers") { prefs.soundOut = "speakers"; prefs.soundOutLabel = rep.sink_description || "Laptop speakers"; save(); }
    if ($("pSoundSpkNext")) $("pSoundSpkNext").hidden = !(rep.ok && rep.more) && action !== "next";
    if ($("pSoundSpkOff")) $("pSoundSpkOff").hidden = action === "off";
    await new Promise((res) => setTimeout(res, 900)); // the new sink takes a moment to show up in the browser's list
    await soundOutList();
    if (rep.mic_changed && typeof vibeMicFollow === "function") vibeMicFollow();
    soundNote((rep.message || "") + (rep.notes && rep.notes.length ? "\n" + rep.notes.join("\n") : ""));
    return rep;
  }
  if ($("pSoundOut")) {
    $("pSoundOut").onchange = () => { const e = soundPick($("pSoundOut"), "soundOut", "soundOutLabel"); setStatus(`Studio sounds → ${e ? e.label : "System default"} — saved (the recording is still your microphone alone)`); soundOutList(); };
    if ($("pDictPronOut")) $("pDictPronOut").onchange = () => { const v = $("pDictPronOut").value, e = soundPick($("pDictPronOut"), "dictPronOut", "dictPronOutLabel"); setStatus(`Pronunciations → ${v === "@studio" ? "Same as Studio sound" : e ? e.label : "System default"} — saved`); };
    $("pSoundSpk").onclick = () => soundSpeakers("on");
    $("pSoundSpkNext").onclick = () => soundSpeakers("next");
    $("pSoundSpkOff").onclick = () => { if (prefs.soundOut === "speakers") { prefs.soundOut = ""; prefs.soundOutLabel = ""; } if (prefs.dictPronOut === "speakers") { prefs.dictPronOut = "@studio"; prefs.dictPronOutLabel = ""; } save(); soundSpeakers("off"); };
    $("pSoundTest").onclick = () => { // a short chime, on the Studio output (the same path as the pronunciations)
      try {
        const sr = 22050, n = Math.round(sr * 0.35), buf = new DataView(new ArrayBuffer(44 + n * 2));
        const w = (o, t) => { for (let i = 0; i < t.length; i += 1) buf.setUint8(o + i, t.charCodeAt(i)); };
        w(0, "RIFF"); buf.setUint32(4, 36 + n * 2, true); w(8, "WAVEfmt "); buf.setUint32(16, 16, true); buf.setUint16(20, 1, true); buf.setUint16(22, 1, true);
        buf.setUint32(24, sr, true); buf.setUint32(28, sr * 2, true); buf.setUint16(32, 2, true); buf.setUint16(34, 16, true); w(36, "data"); buf.setUint32(40, n * 2, true);
        for (let i = 0; i < n; i += 1) buf.setInt16(44 + i * 2, Math.round(Math.sin(2 * Math.PI * (i < n / 2 ? 660 : 880) * i / sr) * 9000 * Math.min(1, (n - i) / 2000)), true);
        const url = URL.createObjectURL(new Blob([buf.buffer], { type: "audio/wav" }));
        const h = KhordegirSound.playUrl(url, "studio");
        Promise.resolve(h.done).catch((e) => soundNote("Could not play: " + ((e && e.message) || e)));
      } catch (e) { soundNote("Could not play: " + e.message); }
    };
    if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) {
      let t2 = 0;
      navigator.mediaDevices.addEventListener("devicechange", () => { clearTimeout(t2); t2 = setTimeout(() => soundOutList().catch(() => {}), 700); });
    }
    setTimeout(() => soundOutList().catch(() => {}), 1700); // the remembered output, before the first sound
  }

  // ---- "Reset to defaults" per section: every Preferences tab, every Export section, the language → profile map
  const SECTION_KEYS = {
    prompter: ["ccAuto", "ccWidth", "ccFs", "ccLines", "ccMode", "ccWpm", "ccFullscreen", "ccAutoNext", "lensCue", "fs", "mirror", "nextLine", "thumb", "layout", "split", "topH", "dictFa", "dictSpeak", "dictFirst", "dictPics", "dictPronSource", "dictPronAccent", "dictPronOut", "dictPronOutLabel", "readVoice", "readRate", "readPitch", "readGap", "readStop"],
    look: ["font", "lh", "fg", "bg", "acc"],
    appearance: ["theme", "prompterAlwaysDark"],
    performance: ["perfMode", "perfAppGpu"],
    keys: ["keys"],
    recording: ["readyBeforeTake", "soundOut", "soundOutLabel", "source", "mic", "clean", "cam", "camDev", "camPos", "camSize", "countdown", "quality", "encoder", "mbps", "direct", "perfWarn", "prefix", "folder", "keepLive", "levelWarn", "sfx", "jobAutoClose"],
    retakes: ["flags", "autoFlag", "retakeCountdown", "preroll"],
    logo: ["logo", "logoOpacity", "logoSize", "logoMargin", "logoPos"],   // your uploaded logo file stays
    branding: ["brandIntro", "brandLower", "brandEnd", "brandIntroSec", "brandEndSec", "brandLowerAt", "brandLowerSec"],
    voice: Object.keys(DEFAULTS).filter((k) => /^voice/.test(k)),
    music: Object.keys(DEFAULTS).filter((k) => /^music/.test(k)),
    vibe: Object.keys(DEFAULTS).filter((k) => /^vibe/.test(k)), // the footer 🎧 panel's own "Reset to defaults"
  };
  const EXPORT_SECTIONS = { exSecSource: ["exportSource"], exSecVideo: ["exportVideo", "exportQuality"], exSecVoice: SECTION_KEYS.voice,
    exSecMusic: SECTION_KEYS.music, exSecLogo: SECTION_KEYS.logo, exSecBrand: SECTION_KEYS.branding, exSecExtras: ["exportExtras", "exportOpen"] };
  function resetKeys(keys) {
    keys.forEach((k) => { if (k in DEFAULTS) prefs[k] = JSON.parse(JSON.stringify(DEFAULTS[k])); });
    save();
  }
  window.studio.resetSection = (sec) => resetKeys(SECTION_KEYS[sec] || []);
  document.querySelectorAll("#dlgPrefs section[data-pane]").forEach((sec) => {
    const name = sec.dataset.pane;
    if (!SECTION_KEYS[name] && name !== "profiles") return;
    const p = document.createElement("p"); p.className = "sec-reset";
    p.innerHTML = `<button type="button" class="btn" data-reset="${name}" title="Only this tab goes back to its defaults; the other tabs are not touched">↺ Reset ${name === "profiles" ? "language → profile" : "this section"} to defaults</button>`;
    sec.appendChild(p);
    p.querySelector("button").onclick = async () => {
      if (name === "profiles") { await profPost({ action: "map_reset" }, true); prefsProfilesFill(); setStatus("Language → profile back to the defaults (Persian, Arabic → Khordegir · English → Asho History)"); return; }
      resetKeys(SECTION_KEYS[name]);
      $("dlgPrefs").close(); openPrefs(name);
      setStatus(`${sec.dataset.title || name[0].toUpperCase() + name.slice(1)} settings reset to defaults`);
    };
  });
  Object.entries(EXPORT_SECTIONS).forEach(([id, keys]) => {
    const fs = $(id); if (!fs) return;
    const b = document.createElement("button"); b.type = "button"; b.className = "btn ex-sec-reset"; b.textContent = "↺ Defaults";
    b.title = "This section back to its defaults (with a profile active: back to the profile's value for this project)";
    (fs.querySelector(":scope > .ex-body > .ex-body-in") || fs).appendChild(b);  // a folded section hides it with its details
    b.onclick = async () => {
      resetKeys(keys);
      const managed = ((ex.prof && ex.prof.keys) || []).filter((k) => keys.includes(k));
      await Promise.all(managed.map((k) => profPost({ action: "override", key: k, value: null }, true)));
      if (managed.length) await exProfiles();
      exFill(); exAvailability(); exShow();
      setStatus(((fs.querySelector("legend label") || fs.querySelector("legend .ex-fold") || fs.querySelector("legend") || fs).textContent.trim()) + ": back to defaults");
    };
  });
  // Preferences → Profiles: which export profile each language gets (the same map as Export → Profile)
  async function prefsProfilesFill() {
    const box = $("pProfMap"); if (!box) return;
    let info;
    try { info = await (await fetch("/live/profiles")).json(); } catch (_) { return; }
    const opts = (sel) => info.profiles.map((x) => `<option value="${esc(x.id)}"${x.id === sel ? " selected" : ""}>${esc(x.name)}</option>`).join("");
    const names = { en: "English", fa: "Persian (Farsi)", ar: "Arabic" };
    box.innerHTML = Object.entries(info.map || {}).sort().map(([lang, id]) => `<label>${esc(names[lang] || lang)} <code>${esc(lang)}</code> → <select data-lang="${esc(lang)}">${opts(id)}</select>` +
      (names[lang] ? "" : ` <button type="button" class="btn" data-unmap="${esc(lang)}" title="Forget this language">×</button>`) + "</label>").join("") +
      `<label>Add a language <input type="text" id="pProfNewLang" placeholder="de" maxlength="5" style="width:5em"> → <select id="pProfNewTo">${opts("")}</select> <button type="button" class="btn" id="pProfAdd">Add</button></label>` +
      `<p class="hint">${esc((info.current || {}).badge || "")}</p>`;
    box.querySelectorAll("select[data-lang]").forEach((sel) => { sel.onchange = async () => { await profPost({ action: "map", lang: sel.dataset.lang, id: sel.value }, true); setStatus(`Videos in ${sel.dataset.lang} now get ${sel.selectedOptions[0].text}`); prefsProfilesFill(); }; });
    box.querySelectorAll("[data-unmap]").forEach((b) => { b.onclick = async () => { await profPost({ action: "unmap", lang: b.dataset.unmap }, true); prefsProfilesFill(); }; });
    $("pProfAdd").onclick = async () => { const l = $("pProfNewLang").value.trim().toLowerCase(); if (!/^[a-z]{2,5}$/.test(l)) { setStatus("A language code is 2-5 letters, e.g. de", true); return; } await profPost({ action: "map", lang: l, id: $("pProfNewTo").value }, true); prefsProfilesFill(); };
  }
  window.studio.prefsProfilesFill = prefsProfilesFill;
  $("mThumb").onchange = () => { prefs.thumb = $("mThumb").checked; save(); };
  $("mNextLine").onchange = () => { prefs.nextLine = $("mNextLine").checked; save(); };
  $("mDictTap").onchange = () => { prefs.dictTap = $("mDictTap").checked; save(); setStatus(prefs.dictTap ? "Dictionary on — tap a word for its definitions, synonyms and antonyms (never while recording)" : "Dictionary off — a tap on the prompter steps back / forward"); };
  $("mDictLine").onchange = () => { prefs.dictLine = $("mDictLine").checked; save(); };
  $("mLensCue").onchange = () => { prefs.lensCue = $("mLensCue").checked; save(); if (window.KhLensCue) window.KhLensCue.refresh(); setStatus(prefs.lensCue ? "👁 Hook lines show “Look at the lens” at the top of the prompter" : "Lens cue off"); };
  $("mDictSpeak").onchange = () => { prefs.dictSpeak = $("mDictSpeak").checked; save(); setStatus(prefs.dictSpeak ? "🔊 A tapped word is read aloud (never while recording)" : "Tapped words are no longer read aloud — 🔊 in the popup still does"); };
  $("mLabels").onchange = () => { prefs.labels = $("mLabels").checked; save(); };
  $("mWebcam").onchange = () => { prefs.cam = $("mWebcam").checked; save(); };
  // the Visuals off notice: a chip in the menu bar; full text for ~3 s, then just "Visuals off"; × hides it for this session
  var voTimer = 0, voShown = false; // var: applyPrefs() may call voChip() before this line has run
  function voChip() {
    const c = $("visualsOffNote"); if (!c) return;
    const on = !!prefs.visualsOff && sessionStorage.getItem("voDismissed") !== "1";
    c.hidden = !on;
    if (!on) { voShown = false; clearTimeout(voTimer); return; }
    if (voShown) return;
    voShown = true; c.classList.remove("short"); $("voTxt").textContent = "Visuals off — voice + slide timings are recorded";
    clearTimeout(voTimer);
    voTimer = setTimeout(() => { c.classList.add("short"); $("voTxt").textContent = "Visuals off"; }, 3000);
  }
  $("voClose").onclick = () => { sessionStorage.setItem("voDismissed", "1"); voChip(); };
  function setVisualsOff(on, why) {
    if (rec || window.studio.countingDown) { $("mVisualsOff").checked = !!prefs.visualsOff; setStatus("Stop the recording first, then switch Visuals off", true); return; }
    prefs.visualsOff = !!on; save(); applyPrefs(); $("batteryOffer").hidden = true;
    setStatus(on ? `Visuals off${why ? " (" + why + ")" : ""}: the stage is paused — R records your voice + slide timings, Export → Finish rebuilds every scene at full quality`
                 : "Visuals on — the stage is back");
  }
  window.studio.setVisualsOff = setVisualsOff;
  $("mVisualsOff").onchange = () => setVisualsOff($("mVisualsOff").checked);
  // the same switch in Preferences → Prompter (where people look for it first); applies at once, like the View menu
  if ($("pVisualsOff")) $("pVisualsOff").onchange = () => { setVisualsOff($("pVisualsOff").checked); $("pVisualsOff").checked = !!prefs.visualsOff; };
  // Camera & cutout panel's one-click fixes (presenter/camera-panel.js): reload the stage page, show the stage again
  window.studio.stageLoads = 0;
  window.studio.restartStage = () => {
    const sf = $("stageFrame"); window.studio.stageLoads += 1;
    sf.setAttribute("src", "about:blank"); applyPrefs();
  };
  window.studio.setLayout = (l) => { prefs.layout = l; save(); };
  window.studio.projView = () => projOn;
  $("bBatteryOn").onclick = () => setVisualsOff(true, "on battery");
  $("bBatteryNo").onclick = () => { $("batteryOffer").hidden = true; batteryDismissed = true; };

  // ---------------------------------------------------------------- upload-only mode (power saving)
  // One click pauses everything but the jobs: the stage page and the next-beat thumbnail are unloaded (no WebGL /
  // canvas / animation loop), microphone / camera / screen and the level meter are released, read-aloud, music
  // preview and the timeline stop, the clock stops ticking, job progress is read every 3 s instead of twice a second,
  // and the desktop app lets the window throttle, parks its off-screen recording stage and only keeps the computer from
  // sleeping while jobs run (uploads already run at a low CPU priority). A small screen says what is uploading; Resume
  // app brings everything back exactly as it was (the same layout, thumbnail, devices on the next take).
  const POWER_POLL = 3000;
  function powerJobsText() {
    const run = window.KhFloat ? window.KhFloat.running() : [];
    const up = run.filter((c) => /upload/i.test(c.kind)).length;
    if (!run.length) return "No upload or export is running — Resume app to keep working.";
    return (up === run.length ? `Uploading… ${run.length} job${run.length > 1 ? "s" : ""}` : `${run.length} job${run.length > 1 ? "s" : ""} running (${up} upload${up === 1 ? "" : "s"})`) +
      "\n" + run.map((c) => "• " + c.text).join("\n");
  }
  function powerRender() { if (power.on) $("pwJobs").textContent = powerJobsText(); }
  document.addEventListener("kh-job", () => powerRender());
  function powerEnter(why) {
    if (power.on) return true;
    if (rec) { setStatus("Recording — stop the take before Upload-only mode", true); return false; }
    power.on = true; power.since = Date.now();
    $("powerOffer").hidden = true;
    if (reader) readStop("");
    try { exStopPreview(); } catch (_) {}
    if (vibe && vibe.state().playing) vibe.pause(); // vibe music while recording: nothing plays in Upload-only mode
    if ($("dlgTimeline").open) $("dlgTimeline").close();
    if (testStream) { testStream.getTracks().forEach((t) => t.stop()); testStream = null; meterOff(); }  // Test microphone
    releaseDevices(true);
    document.body.classList.add("power-save");
    applyPrefs();  // stage + thumbnail unloaded
    $("powerScreen").hidden = false; powerRender();
    if (desk && desk.powerMode) desk.powerMode(true);
    setStatus("Upload-only mode — the Studio is paused; your uploads keep running" + (why ? " (" + why + ")" : ""));
    return true;
  }
  function powerExit() {
    if (!power.on) return;
    power.on = false;
    document.body.classList.remove("power-save");
    $("powerScreen").hidden = true;
    applyPrefs();  // the stage, the thumbnail and the preview exactly as they were
    if (desk && desk.powerMode) desk.powerMode(false);
    setStatus("Welcome back — the Studio is running again");
  }
  window.KhPower = { get on() { return power.on; }, pollMs: (fast) => (power.on ? POWER_POLL : fast), enter: powerEnter, exit: powerExit };
  $("pwResume").onclick = () => powerExit();
  $("pwQueue").onclick = () => window.KhJobs && window.KhJobs.openQueue();
  $("bPowerOn").onclick = () => powerEnter("suggested");
  $("bPowerNo").onclick = () => { $("powerOffer").hidden = true; power.snooze = Date.now() + 30 * 60000; };
  // the suggestion: only uploads run, and you have been away a while (or the computer is on battery)
  let lastInput = Date.now();
  ["pointerdown", "keydown", "wheel"].forEach((t) => window.addEventListener(t, () => { lastInput = Date.now(); }, { capture: true, passive: true }));
  window.studio.powerIdleMs = 3 * 60000;
  const uploadsOnly = (jobs) => { const run = (jobs || []).filter((j) => j.status === "running"); return run.length > 0 && run.every((j) => j.lane === "upload" || j.kind === "upload"); };
  async function powerSuggest() {
    if (power.on || rec || Date.now() < (power.snooze || 0)) return false;
    if (window.KhFloat && !window.KhFloat.running().length) { $("powerOffer").hidden = true; return false; }
    let q;
    try { q = await (await fetch("/live/queue")).json(); } catch (_) { return false; }
    const only = uploadsOnly(q.jobs), idle = Date.now() - lastInput >= window.studio.powerIdleMs;
    $("powerOffer").hidden = !(only && (idle || onBattery));
    return !$("powerOffer").hidden;
  }
  window.studio.powerSuggest = powerSuggest;
  setInterval(powerSuggest, 30000);
  // on battery: offer Visuals off (once per unplug; Preferences store batteryOffer:false to never ask)
  let batteryDismissed = false, lastPower = "";
  async function checkPower() {
    if (!prefs.batteryOffer && prefs.lowPowerAuto === false) return;
    let p = "";
    try { p = (await (await fetch("/live/system", { cache: "no-store" })).json()).power || ""; } catch (_) { return; }
    const wasLow = lowPowerOn();
    onBattery = p === "battery";
    if (lowPowerOn() !== wasLow) {
      previewConfig();
      if (!prefs.lowPower) setStatus(onBattery ? "On battery — Low-power preview on (the stage preview draws less; recording and export unchanged)" : "Plugged in — full stage preview again");
    }
    if (!prefs.batteryOffer) return;
    if (p !== "battery") batteryDismissed = false;
    if (p === "battery" && lastPower !== "battery" && !prefs.visualsOff && !batteryDismissed && !rec) $("batteryOffer").hidden = false;
    if (p !== "battery") $("batteryOffer").hidden = true;
    lastPower = p;
  }
  window.studio.checkPower = checkPower;
  $("mFlags").onchange = () => ACT.toggleFlags();
  $("mLowPower").onchange = () => {
    prefs.lowPower = $("mLowPower").checked; save(); previewConfig();
    setStatus(prefs.lowPower ? "Low-power preview on — the stage preview draws at 24 fps (12 fps while only ambient motion moves); recordings and exports are unchanged" : "Low-power preview off" + (lowPowerOn() ? " (still on: Automatically on battery)" : ""));
  };
  $("mLowPowerAuto").onchange = () => { prefs.lowPowerAuto = $("mLowPowerAuto").checked; save(); checkPower(); previewConfig(); };
  $("mVoice").onchange = () => { prefs.voice = $("mVoice").checked; save(); setStatus(prefs.voice ? "Podcast voice on — Finish → MP4 enhances the voice first" : "Podcast voice off — finished videos keep the voice as recorded"); };
  $("mMusic").onchange = () => { prefs.music = $("mMusic").checked; save(); setStatus(prefs.music ? "Background music on — Finish → MP4 lays " + String(prefs.musicTracks).split(",").join(" → ") + " under your voice" : "Background music off"); };
  if ($("mReadyBeforeTake")) $("mReadyBeforeTake").onchange = () => {
    prefs.readyBeforeTake = $("mReadyBeforeTake").checked; save();
    setStatus(prefs.readyBeforeTake ? "Ready check opens before every take — ● Record now starts it" : "Takes start at once (no Ready check first)");
  };
  $("mMonitor").onchange = () => {
    prefs.monitor = $("mMonitor").checked; save();
    if (prefs.monitor && meterStream) monitorOn(meterStream); else { monitorOff(); setStatus(prefs.monitor ? "Headphone monitoring on — you hear the mic while testing or recording (headphones only)" : "Headphone monitoring off"); }
  };
  $("mLogo").onchange = () => { prefs.logo = $("mLogo").checked; save(); setStatus(prefs.logo ? "Logo watermark on — Finish → MP4 burns it in" : "Logo watermark off"); };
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
  $("bReadAloud").onclick = () => (reader ? readStop("Stopped reading") : readStart(false));
  if ($("bReadSlower")) { $("bReadSlower").onclick = () => readSpeed(ttsRate(prefs.readRate) - 0.05); $("bReadFaster").onclick = () => readSpeed(ttsRate(prefs.readRate) + 0.05); $("readSpeedVal").onclick = () => readSpeed(1); paintSpeed(); ttsStatus(); }
  // ⚙ beside Read: a small panel to set the reader's speed, tone and the pause between slides — live, saved at once
  (function readTune() {
    const btn = $("bReadTune"), pan = $("readTune"); if (!btn || !pan) return;
    const val = () => { $("rtRateVal").textContent = `${(+prefs.readRate || 0.9).toFixed(2)}×`; $("rtPitchVal").textContent = readPitch() === 1 ? "normal" : `${readPitch() > 1 ? "higher" : "deeper"} ${readPitch().toFixed(2)}`; $("rtGapVal").textContent = `${(+prefs.readGap || 0).toFixed(1)} s`; };
    const fill = () => { $("rtRate").value = prefs.readRate; $("rtPitch").value = readPitch(); $("rtGap").value = prefs.readGap; val(); };
    let t = 0;
    const apply = (key, v, lo, hi) => {
      prefs[key] = Math.max(lo, Math.min(hi, +v)); val();
      if (key === "readRate") { readSpeed(prefs.readRate); return; }
      clearTimeout(t); t = setTimeout(() => { save(); if (reader && key !== "readGap") { const k = reader; readBeat(); if (reader === k) setStatus("Reader updated"); } }, 350);
    };
    window.studio.readTuneFill = () => { if (!pan.hidden) fill(); };
    $("rtRate").addEventListener("input", (e) => apply("readRate", e.target.value, RATE_MIN, RATE_MAX));
    $("rtPitch").addEventListener("input", (e) => apply("readPitch", e.target.value, 0.7, 1.4));
    $("rtGap").addEventListener("input", (e) => apply("readGap", e.target.value, 0, 5));
    $("rtReset").onclick = () => { prefs.readPitch = 1; prefs.readGap = 0.6; readSpeed(0.9); fill(); save(); };
    btn.onclick = (e) => { e.stopPropagation(); pan.hidden = !pan.hidden; if (!pan.hidden) fill(); };
    document.addEventListener("click", (e) => { if (!pan.hidden && !pan.contains(e.target) && e.target !== btn) pan.hidden = true; });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !pan.hidden) { pan.hidden = true; e.stopPropagation(); } }, true);
  })();
  // while Read is on, tapping a word reads on from that word (instead of opening the dictionary)
  document.addEventListener("click", (e) => {
    const w = reader && e.target && e.target.closest && e.target.closest("#now .rw");
    if (!w) return;
    e.preventDefault(); e.stopImmediatePropagation();
    readFromWord(w.dataset.c, w.dataset.i);
  }, true);
  $("pReadRate").addEventListener("input", () => { $("pReadRateVal").textContent = `${(+$("pReadRate").value).toFixed(2)}×`; });
  $("bReadTest").onclick = () => {
    const b = beats[(state ? state.beat : 1) - 1], sel = $("pReadVoice").value, rate = +$("pReadRate").value || 0.9;
    const text = readChunks(b && b.say).map((c) => c.text).join(" ").replace(/\s+/g, " ").trim().slice(0, 220) || "This is how your slides will sound.";
    if (window.speechSynthesis) window.speechSynthesis.cancel();
    ttsHalt();
    if (wantOffline(sel) || !window.speechSynthesis) {
      setStatus("Offline Studio voice — preparing…");
      ttsFetch(text, rate).then((src) => { const a = tts.audio || (tts.audio = new Audio()); a.onended = a.onerror = null; a.src = src; setStatus("Offline Studio voice"); return a.play(); })
        .catch((e) => setStatus(`Offline voice: ${e.message}${e.hint ? " — " + e.hint : ""}`, true));
      return;
    }
    const v = pickVoice(sel), u = new SpeechSynthesisUtterance(text);
    if (v) { u.voice = v; u.lang = v.lang; } u.rate = rate;
    u.onerror = (ev) => { if (ev.error === "interrupted" || ev.error === "canceled") return; if (v) failedVoices.add(v.name); setStatus(`${v ? v.name : "The voice"} failed (${ev.error}) — try "Offline — Studio voice (English)"`, true); };
    window.speechSynthesis.speak(u);
  };
  if (window.speechSynthesis) window.speechSynthesis.addEventListener("voiceschanged", () => { if ($("dlgPrefs") && $("dlgPrefs").open) fillReadVoices(); });
  $("bNext").onclick = (ev) => live && live.go("next", undefined, ev.timeStamp);
  $("bPrev").onclick = (ev) => live && live.go("prev", undefined, ev.timeStamp);
  $("timer").onclick = () => live && live.go("reset_timer");
  // Clicking the prompter no longer changes slides (it looks words up); the arrow keys / Space / clicker move them.
  document.addEventListener("khordegir-live-digits", (ev) => { $("jumpBuf").hidden = !ev.detail; $("jumpBuf").textContent = "→ beat " + ev.detail; });

  let lastLayout = null;
  window.addEventListener("keydown", (ev) => {
    if (power.on) return;  // Upload-only mode: the Studio is paused — Resume app first (no take, no slide change)
    if (ev.key === "Escape") { closeMenus(); if (window.studio.vibePanel) window.studio.vibePanel(false); if (reader) readStop("Stopped reading"); return; }
    const tag = (ev.target && ev.target.tagName) || "";
    // a floating panel (Export…) keeps a key only for its text fields and keyboard-focused controls; a button or box you
    // just clicked in it must not swallow Space / R / K: it loses focus and the shortcut runs (float-window.js)
    const owner = window.KhFloat ? window.KhFloat.keyOwner(ev) : null;
    if (owner === "dialog") return;
    if (owner === "app") window.KhFloat.handOver(ev);
    const typing = owner !== "app" && ((tag === "INPUT" && !/^(checkbox|radio|button)$/i.test(ev.target.type || "")) || tag === "TEXTAREA" || tag === "SELECT");
    if (typing || document.querySelector("dialog[open]:not(.floating)")) return; // a ticked menu checkbox must not swallow R / A / X
    if (tag === "INPUT") ev.target.blur();
    if ((ev.ctrlKey || ev.metaKey) && ev.key === ",") { ev.preventDefault(); openPrefs(); return; }
    if ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && (ev.key === "O" || ev.key === "o")) { ev.preventDefault(); openProject(); return; }
    if ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && (ev.key === "E" || ev.key === "e")) { ev.preventDefault(); openExport(); return; }
    if (ev.altKey && !ev.ctrlKey && !ev.metaKey && (ev.code === "KeyM" || /^m$/i.test(ev.key))) { ev.preventDefault(); micSettings(); return; }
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
    else if (ev.key === "," || ev.key === "<") readSpeed(ttsRate(prefs.readRate) - 0.05);
    else if (ev.key === "." || ev.key === ">") readSpeed(ttsRate(prefs.readRate) + 0.05);
    else if (ev.key === "s" || ev.key === "S") { if (!ev.repeat) { if (ev.shiftKey) readStart(true); else if (reader) readStop("Stopped reading"); else readStart(false); } }
    else if (ev.key === "j" || ev.key === "J") { if (window.KhJobs) window.KhJobs.toggleQueue(); }  // the Jobs panel: open / close
    else if (ev.key === "?") help();
    else hit = false;
    if (hit) ev.preventDefault(); // stops live-sync from also acting on a re-bound key
  }, true);

  // ---------------------------------------------------------------- boot
  async function boot() {
    // the server store is the truth; the localStorage cache wins only when it is newer (a write that never reached the
    // server), or when the server has never been saved to (first start after an update) — then it is pushed up
    try {
      const sp = await (await fetch("/live/prefs")).json();
      let local = null;
      try { local = JSON.parse(localStorage.getItem(LS) || "null"); } catch (_) { local = null; }
      const st = +(sp && sp.savedAt) || 0, lt = +(local && local.savedAt) || 0;
      if (local && (lt > st || !st)) { prefs = load(local); push(); }
      else if (sp) { prefs = load(sp); try { localStorage.setItem(LS, JSON.stringify(prefs)); } catch (_) {} }
    } catch (_) {}
    globalView = pick(prefs, PROJECT_KEYS);
    try { // this project's own View + prompter settings win over the global ones
      const pv = await (await fetch("/live/prefs/project")).json();
      if (pv && pv.view && Object.keys(pv.view).length) { projOn = true; Object.assign(prefs, pv.view); projSent = JSON.stringify({ view: pick(prefs, PROJECT_KEYS) }); }
    } catch (_) {}
    try { const s = await (await fetch("/live/state")).json(); snapshot = s.snapshot || {}; recent = s.recent || []; } catch (_) { snapshot = {}; }
    applyPrefs();
    const data = await (await fetch("/live/beats")).json();
    beats = data.beats; meta = data.meta;
    live = KhordegirLive.create(render);
    window.studio.live = live;
    window.addEventListener("pagehide", () => releaseDevices(true));
    try {
      const sj = await (await fetch("/live/session")).json(), js = sj.session;
      // only a session of THIS project (the server filters too; this guards an older server)
      const mine = !js || !js.project || !sj.project || js.project === sj.project;
      if (js && mine && !js.closed && Array.isArray(js.segments) && js.segments.length) {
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
          if (deskCaps.codeStale) setStatus("Khordegir Studio was updated while the app was running — quit the app completely and open it again so the recorder uses the new code", true);
          else if (!(deskCaps.api >= 2)) setStatus("This Khordegir Studio app is older than its Studio page (it was left running across an update): its recording stage cannot confirm the project and may record another project's slides — quit the app completely and open it again before recording", true);
          else if (!(session && session.flags.length)) setStatus(`Desktop app · ${deskCaps.gpuName || "GPU"} · stage recorder ${deskCaps.encoder}${deskCaps.gpu ? " (GPU)" : " (CPU)"} · mic recorded raw — R to record`);
          if (deskCaps.gpuSoftware) setStatus("⚠ The app draws without the GPU (software rendering), which costs a lot of CPU — Help → Diagnostics shows why; try KHORDEGIR_GPU=auto or KHORDEGIR_OZONE=wayland/x11", "warn");
        } else setStatus("Desktop app: native recorder unavailable (" + deskCaps.error + ") — using the browser recorder", "warn");
      } catch (e) { deskCaps = null; }
    }
    if (desk && desk.projectOpened) desk.projectOpened({ dir: meta.project, title: meta.title }).catch(() => {}); // desktop: reopen it next launch
    if (window.KhPresenterPanel) { try { window.KhPresenterPanel.boot(); } catch (e) { console.error("presenter panel", e); } }
    // the dialog that was open when the studio closed: read it before the page counts as ready — once it is, opening a
    // dialog rewrites snapshot.dialog, and a restore after that would reopen it (resetting what was just changed there)
    const reopen = { dialog: snapshot.dialog, prefsTab: snapshot.prefsTab };
    window.studio.ready = true;
    checkInterruptedTakes();
    checkPower(); setInterval(checkPower, 60000);
    window.studio.snapshot = () => snapshot;
    // bring back the dialog that was open when the studio closed (never a recording: that always starts fresh) —
    // unless a dialog was opened meanwhile (the user, or a shortcut, got there first)
    await exAdopt();
    if (document.querySelector("dialog[open]")) { /* keep what is on screen */ }
    else if (reopen.dialog === "export") {
      const wasMin = !!(prefs.floatWin && prefs.floatWin.export && prefs.floatWin.export.min);
      openExport().then(() => { if (wasMin && exFloat) exFloat.minimize(); });
    }
    else if (reopen.dialog === "prefs") openPrefs(reopen.prefsTab);
  }
  boot().catch((e) => setStatus("Studio failed to start: " + e.message, true));
})();
