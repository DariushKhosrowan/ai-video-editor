/* Vibe music while recording (Studio footer 🎧 Vibe): calm music in YOUR ears while you record, never in the take.

   Why it can never reach the recording:
   * The take's sound is the microphone track and nothing else: studio.js builds the recorder's stream from
     mic.getAudioTracks() only, and the tab capture asks for no audio (getDisplayMedia audio:false).
   * This player has its OWN AudioContext (not the mic meter's) and its graph ends at ctx.destination — the speakers /
     headphones. It never makes a MediaStream (no createMediaStreamDestination, no captureStream), so there is nothing
     a recorder could pick up. tests/test_vibe_music.py checks the graph with a fake AudioContext.
   * The only way in is acoustic: music from loudspeakers reaching the mic. Hence the hint: use headphones.

   Graph (per deck A / B, two decks for the loop crossfade):
     <audio> → MediaElementSource → deck gain ─┐
     <audio> → MediaElementSource → deck gain ─┴→ level meter → auto-level gain → limiter → fade gain → duck gain
                                                 → mic guard gain → volume gain → ctx.destination

   Even volume (cfg.level, on by default): a track's loud passages no longer jump out. The level meter reads the music
   itself (before fades, ducking and your volume) every 50 ms; an auto-level gain rides it toward one steady loudness
   (comes down within ~0.2 s when the music swells, goes back up slowly, never boosts quiet passages by more than
   +6 dB), and a limiter catches the drum hits and peaks the rider is too slow for.
   Mic guard (guard(), fed by the Studio's echo guard): when the microphone hears the music above a ceiling — the music
   is too loud for the room — the mic guard gain takes it down until the mic hears it below the ceiling again, then
   gives it back slowly.
   Without Web Audio (very old browsers) the same levels are set on <audio>.volume; still speakers-only.

   Output device (▾ → Output device): the player's own AudioContext is moved with AudioContext.setSinkId (the
   <audio> elements' setSinkId without Web Audio) — only this player's sound moves; the mic, the take and every other
   sound stay where they were. When the page can't reach the chosen output (no setSinkId, e.g. Firefox, or a sink the
   browser does not list) createRouted() hands playback to the Studio server (vibe_server.py: ffmpeg → pacat/pw-cat into
   that sink) with the same controls. Either way it is a playback sink, never something the recorder takes.

   Files come from the local Studio server (/live/music/file?id=…, HTTP Range), so it works offline and seeking /
   looping work. Exposed as window.KhordegirVibe.create(opts); also require()-able for the node unit test. */
(function (root) {
  "use strict";
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const DUCK_DB = -10;          // how far the music dips while you speak
  const VOICE_DB = -42;         // mic level (dBFS) that counts as "speaking"
  const RELEASE_MS = 450;       // the music comes back this long after you stop speaking
  const LEVEL_TARGET_DB = -20;  // Even volume: the steady loudness (RMS dBFS of the track itself) the rider aims for
  const LEVEL_MAX_CUT_DB = -18, LEVEL_MAX_BOOST_DB = 6;
  const LEVEL_SILENT_DB = -55;  // quieter than this = a gap / fade: hold the gain (never pump the noise up)
  const LEVEL_ATTACK_S = 0.08, LEVEL_RELEASE_S = 2.5; // the loudness estimate: rises fast, falls slowly
  const GUARD_MIN_DB = -30;     // the mic guard never takes the music down more than this

  function create(opts) {
    opts = opts || {};
    const AC = opts.AudioContext !== undefined ? opts.AudioContext : (root.AudioContext || root.webkitAudioContext || null);
    const makeAudio = opts.makeAudio || (() => new root.Audio());
    const urlFor = opts.urlFor || ((id) => "/live/music/file?id=" + encodeURIComponent(id));
    const onChange = opts.onChange || (() => {});
    const timers = opts.timers || root;
    let cfg = { track: "audionautix-atlantis", volume: 35, fade: 3, duck: true, level: true };
    let ctx = null, fadeG = null, duckG = null, volG = null, refAn = null, refBuf = null, refOut = null, decks = [], active = 0;
    let lvlAn = null, lvlG = null, lim = null, guardG = null, lvlBuf = null, lvlTick = 0, loudDb = -120, levelDb = 0, guardDb = 0;
    let playing = false, wanted = false, ducked = false, lastVoice = 0, tick = 0, stopTimer = 0, xfading = false;
    let fadeLevel = 0; // element-volume fallback
    let sinkId = "";   // the chosen output device ("" = system default); only this player's sound goes there

    const linVol = () => Math.pow(clamp(+cfg.volume || 0, 0, 100) / 100, 2); // a slider that feels even
    const now = () => (ctx ? ctx.currentTime : 0);
    function ramp(param, to, secs) {
      if (!param) return;
      const t = now();
      try { param.cancelScheduledValues(t); param.setValueAtTime(param.value, t); param.linearRampToValueAtTime(to, t + Math.max(0.02, secs)); }
      catch (_) { param.value = to; }
    }
    function ensure() {
      if (decks.length) return;
      if (AC) {
        try { ctx = new AC({ latencyHint: "playback" }); } catch (_) { try { ctx = new AC(); } catch (_e) { ctx = null; } }
      }
      if (ctx) {
        fadeG = ctx.createGain(); duckG = ctx.createGain(); volG = ctx.createGain();
        fadeG.gain.value = 0; duckG.gain.value = 1; volG.gain.value = linVol();
        // Even volume: meter (pass-through) → rider gain → limiter, ahead of the fades; the mic guard after the duck
        lvlAn = ctx.createAnalyser(); lvlAn.fftSize = 2048; lvlAn.smoothingTimeConstant = 0;
        lvlG = ctx.createGain(); lvlG.gain.value = 1; guardG = ctx.createGain(); guardG.gain.value = 1;
        lim = typeof ctx.createDynamicsCompressor === "function" ? ctx.createDynamicsCompressor() : null;
        setLimiter();
        lvlAn.connect(lvlG);
        if (lim) { lvlG.connect(lim); lim.connect(fadeG); } else lvlG.connect(fadeG);
        fadeG.connect(duckG); duckG.connect(guardG); guardG.connect(volG);
        // the reference tap (vibe-echo.js): an analyser passes the sound through unchanged, so the graph still ends at
        // the speakers only; it sees the music exactly as it leaves (after duck + volume) to tell it apart from your voice
        refAn = ctx.createAnalyser(); refAn.fftSize = ctx.sampleRate > 50000 ? 8192 : 4096; refAn.smoothingTimeConstant = 0;
        volG.connect(refAn); refAn.connect(ctx.destination); // speakers / headphones only
      }
      for (let i = 0; i < 2; i += 1) {
        const el = makeAudio();
        el.preload = "auto"; el.loop = false; el.crossOrigin = "anonymous";
        el.__ksSkip = true; // its own Output device (below) — the Studio sound output (sound-output.js) leaves it alone
        const d = { el, id: "", gain: null, src: null };
        if (ctx) {
          d.src = ctx.createMediaElementSource(el); d.gain = ctx.createGain(); d.gain.gain.value = i === 0 ? 1 : 0;
          d.src.connect(d.gain); d.gain.connect(lvlAn || fadeG);
        }
        el.addEventListener && el.addEventListener("error", () => { if (decks[active] === d && playing) { playing = false; wanted = false; onChange({ error: "Vibe music: this track could not be played" }); } });
        decks.push(d);
      }
      tick = timers.setInterval(loopTick, 200);
      if (ctx) lvlTick = timers.setInterval(levelTick, 50);
      if (sinkId) applySink().then((r) => { if (!r.ok) onChange({ sinkError: r.error || "output device not available" }); });
    }
    // Output device: the AudioContext (or, without Web Audio, the <audio> elements) plays to sinkId
    function applySink() {
      const fail = (e) => ({ ok: false, error: (e && (e.message || e.name)) || String(e) });
      if (ctx) {
        if (typeof ctx.setSinkId !== "function") return Promise.resolve(sinkId ? { ok: false, unsupported: true, error: "this browser cannot choose an output device" } : { ok: true });
        try { return Promise.resolve(ctx.setSinkId(sinkId)).then(() => ({ ok: true }), fail); } catch (e) { return Promise.resolve(fail(e)); }
      }
      const els = decks.map((d) => d.el);
      if (els.some((el) => typeof el.setSinkId !== "function")) return Promise.resolve(sinkId ? { ok: false, unsupported: true, error: "this browser cannot choose an output device" } : { ok: true });
      return Promise.all(els.map((el) => el.setSinkId(sinkId))).then(() => ({ ok: true }), fail);
    }
    function setSink(id) {
      sinkId = id || "";
      if (!decks.length) return Promise.resolve({ ok: true, pending: true }); // applied when the player is built
      return applySink().then((r) => { if (!r.ok && sinkId) { sinkId = ""; return applySink().then(() => r); } return r; }); // gone → quietly back to the default
    }
    // ---- Even volume: ride the track's own loudness toward LEVEL_TARGET_DB, a limiter on top
    function setLimiter() {
      if (!lim) return;
      const on = cfg.level !== false, set = (p, v) => { if (p && "value" in p) p.value = v; };
      set(lim.threshold, on ? -14 : 0); set(lim.knee, on ? 4 : 0); set(lim.ratio, on ? 20 : 1);
      set(lim.attack, 0.003); set(lim.release, 0.25);
    }
    function levelTick() {
      if (!lvlAn || !playing) return;
      if (!lvlBuf || lvlBuf.length !== lvlAn.fftSize) lvlBuf = new Float32Array(lvlAn.fftSize);
      if (typeof lvlAn.getFloatTimeDomainData !== "function") return;
      lvlAn.getFloatTimeDomainData(lvlBuf);
      let sum = 0; for (let i = 0; i < lvlBuf.length; i += 1) sum += lvlBuf[i] * lvlBuf[i];
      level(10 * Math.log10(sum / lvlBuf.length + 1e-12), 0.05);
    }
    // one reading of the music's own level (dBFS) → the rider's gain; exposed for tests
    function level(db, dt) {
      if (db > LEVEL_SILENT_DB) {
        const tau = db > loudDb ? LEVEL_ATTACK_S : LEVEL_RELEASE_S;
        loudDb = loudDb < -100 ? db : loudDb + (db - loudDb) * (1 - Math.exp(-dt / tau));
      }
      const want = cfg.level === false || loudDb < -100 ? 0 : clamp(LEVEL_TARGET_DB - loudDb, LEVEL_MAX_CUT_DB, LEVEL_MAX_BOOST_DB);
      if (Math.abs(want - levelDb) < 0.25) return levelDb;
      levelDb = want;
      if (lvlG) { const t = now(); try { lvlG.gain.cancelScheduledValues(t); lvlG.gain.setTargetAtTime(Math.pow(10, want / 20), t, want < 20 * Math.log10(lvlG.gain.value || 1) ? 0.04 : 0.6); } catch (_) { lvlG.gain.value = Math.pow(10, want / 20); } }
      return levelDb;
    }
    // ---- mic guard: the Studio tells how loud the music is IN THE MICROPHONE (dBFS, from the echo guard); above
    // `ceiling` the music comes down (12 dB/s) until the mic hears it below the ceiling, 4 dB under it it comes back (1 dB/s)
    function guard(micMusicDb, ceiling, dt) {
      dt = clamp(+dt || 0.05, 0.01, 0.5);
      if (!playing || !Number.isFinite(micMusicDb)) return guardDb;
      const over = micMusicDb - ceiling;
      if (over > 0) guardDb = Math.max(GUARD_MIN_DB, guardDb - Math.min(over, 12 * dt));
      else if (over < -4) guardDb = Math.min(0, guardDb + 1 * dt);
      if (guardG) ramp(guardG.gain, Math.pow(10, guardDb / 20), 0.06); else fallbackVolumes();
      return guardDb;
    }
    function fallbackVolumes() { // no Web Audio: the same levels on the elements themselves
      if (ctx) return;
      const lvl = linVol() * fadeLevel * (ducked ? Math.pow(10, DUCK_DB / 20) : 1) * Math.pow(10, guardDb / 20);
      decks.forEach((d, i) => { d.el.volume = clamp(lvl * (d.mix != null ? d.mix : i === active ? 1 : 0), 0, 1); });
    }
    function load(d, id) {
      if (d.id !== id) { d.el.src = urlFor(id); d.id = id; }
    }
    // the loop: near the end of the track, the other deck starts it again from 0 and the two crossfade
    function loopTick() {
      if (!playing) return;
      const d = decks[active], dur = d.el.duration;
      if (ducked && Date.now() - lastVoice > RELEASE_MS) unduck();
      if (!(dur > 0) || xfading) return;
      const xf = clamp(+cfg.fade || 0, 1.5, 6);
      if (d.el.currentTime >= dur - Math.min(xf, dur / 3)) crossTo(cfg.track, Math.min(xf, dur / 3));
    }
    function crossTo(id, secs, at) {
      const from = decks[active], to = decks[1 - active];
      load(to, id);
      seekEl(to.el, at || 0);
      xfading = true;
      if (ctx) { ramp(to.gain.gain, 1, secs); ramp(from.gain.gain, 0, secs); }
      else { to.mix = 0; from.mix = 1; const steps = Math.max(1, Math.round(secs * 10)); let n = 0;
        const iv = timers.setInterval(() => { n += 1; to.mix = n / steps; from.mix = 1 - n / steps; fallbackVolumes(); if (n >= steps) timers.clearInterval(iv); }, 100); }
      const p = to.el.play(); if (p && p.catch) p.catch(() => {});
      active = 1 - active;
      timers.setTimeout(() => { from.el.pause(); from.mix = null; to.mix = null; xfading = false; fallbackVolumes(); }, secs * 1000 + 60);
    }
    // set an element's position, also before its metadata has loaded (then as soon as it has)
    function seekEl(el, at) {
      at = Math.max(0, +at || 0);
      const go = () => { try { el.currentTime = at; } catch (_) {} };
      if (el.readyState >= 1 || !el.addEventListener) go();
      else { go(); el.addEventListener("loadedmetadata", function once() { el.removeEventListener && el.removeEventListener("loadedmetadata", once); go(); }); }
    }
    // where the music is: the track and the second in it (a recording logs this to resume exactly there later)
    function position() {
      const d = decks[active];
      return { track: (d && d.id) || cfg.track, pos: d ? +d.el.currentTime || 0 : 0, dur: d ? +d.el.duration || 0 : 0, playing: playing && wanted };
    }
    // play `track` from `at` seconds: a short crossfade when it is already playing, else a fade in of `fade` s
    function startAt(track, at, fade) {
      ensure();
      if (track) cfg.track = track;
      if (playing && wanted) { crossTo(cfg.track, clamp(+fade || 0.6, 0.2, 4), at); onChange({}); return; }
      const d = decks[active];
      load(d, cfg.track);
      seekEl(d.el, at);
      play(fade);
    }
    function play(fadeOverride) {
      ensure();
      wanted = true;
      timers.clearTimeout(stopTimer); stopTimer = 0;
      if (ctx && ctx.state === "suspended" && ctx.resume) ctx.resume().catch(() => {});
      const d = decks[active];
      load(d, cfg.track);
      const fadeIn = fadeOverride != null && Number.isFinite(+fadeOverride) ? +fadeOverride : +cfg.fade || 0;
      if (ctx) { ramp(d.gain.gain, 1, 0.05); ramp(fadeG.gain, 1, clamp(fadeIn, 0.05, 20)); }
      else { const steps = Math.max(1, Math.round(clamp(fadeIn, 0.1, 20) * 10)); fadeLevel = 0; let n = 0;
        const iv = timers.setInterval(() => { n += 1; fadeLevel = n / steps; fallbackVolumes(); if (n >= steps || !wanted) timers.clearInterval(iv); }, 100); }
      const p = d.el.play();
      playing = true; onChange({});
      if (p && p.catch) p.catch((e) => { playing = false; wanted = false; onChange({ error: "Vibe music: " + ((e && e.message) || "could not play") }); });
    }
    // gentle fade out, then pause where it was (play() continues from there)
    function pause() {
      if (!playing && !wanted) return;
      wanted = false;
      const secs = clamp(+cfg.fade || 0, 0.05, 20);
      if (ctx) ramp(fadeG.gain, 0, secs);
      else { const steps = Math.max(1, Math.round(secs * 10)); let n = 0, from = fadeLevel;
        const iv = timers.setInterval(() => { n += 1; fadeLevel = from * (1 - n / steps); fallbackVolumes(); if (n >= steps || wanted) timers.clearInterval(iv); }, 100); }
      timers.clearTimeout(stopTimer);
      stopTimer = timers.setTimeout(() => { if (!wanted) { decks.forEach((d) => d.el.pause()); playing = false; onChange({}); } }, secs * 1000 + 60);
      onChange({});
    }
    const toggle = () => (wanted ? pause() : play());
    // another track: crossfades straight to it while playing, else it is simply the one play() starts
    function setTrack(id) {
      if (!id || id === cfg.track) return;
      cfg.track = id;
      if (playing && wanted) crossTo(id, clamp(+cfg.fade || 0, 0.5, 4));
      onChange({});
    }
    function set(c) {
      const before = cfg.track;
      cfg = Object.assign({}, cfg, c || {});
      if (cfg.track !== before) { const t = cfg.track; cfg.track = before; setTrack(t); }
      if (volG) ramp(volG.gain, linVol(), 0.15); else fallbackVolumes();
      if (!cfg.duck && ducked) unduck();
      setLimiter(); if (cfg.level === false) level(-120, 0.05);
    }
    // the mic level (dBFS, ~20 Hz from the Studio's meter): duck while a voice is there
    // speaking (optional): the echo guard's verdict (vibe-echo.js), which already ignores the music the mic hears
    function voice(db, speaking) {
      if (!cfg.duck || !playing) return;
      if (typeof speaking === "boolean" ? speaking : db > VOICE_DB) {
        lastVoice = Date.now();
        if (!ducked) { ducked = true; if (duckG) ramp(duckG.gain, Math.pow(10, DUCK_DB / 20), 0.12); else fallbackVolumes(); }
      }
    }
    // the music as it leaves the player, as band powers (vibe-echo.js bandPowers); null when nothing is playing
    function refBands() {
      if (!refAn || !playing || !root.KhordegirVibeEcho) return null;
      if (!refBuf || refBuf.length !== refAn.frequencyBinCount) refBuf = new Float32Array(refAn.frequencyBinCount);
      refAn.getFloatFrequencyData(refBuf);
      refOut = root.KhordegirVibeEcho.bandPowers(refBuf, ctx.sampleRate, refAn.fftSize, refOut);
      return refOut;
    }
    function unduck() { ducked = false; if (duckG) ramp(duckG.gain, 1, 0.8); else fallbackVolumes(); }
    function state() {
      const d = decks[active];
      return { playing: playing && wanted, fading: playing && !wanted, track: cfg.track, volume: cfg.volume, ducked, webAudio: !!ctx,
        levelDb: +levelDb.toFixed(1), musicDb: loudDb < -100 ? null : +loudDb.toFixed(1), guardDb: +guardDb.toFixed(1),
        time: d ? +d.el.currentTime || 0 : 0, duration: d ? +d.el.duration || 0 : 0 };
    }
    // for tests / diagnostics: what the player's sound is connected to (it must end at the speakers only)
    function graph() { return { ctx, nodes: { fade: fadeG, duck: duckG, volume: volG, ref: refAn, level: lvlG, meter: lvlAn, limiter: lim, guard: guardG, decks: decks.map((d) => d.gain) }, elements: decks.map((d) => d.el) }; }
    function destroy() { timers.clearInterval(tick); timers.clearInterval(lvlTick); decks.forEach((d) => { d.el.pause(); d.el.removeAttribute && d.el.removeAttribute("src"); }); if (ctx && ctx.close) ctx.close().catch(() => {}); decks = []; ctx = null; playing = wanted = false; }
    return { play: () => play(), pause, toggle, setTrack, set, voice, level, guard, refBands, position, startAt, state, graph, destroy, setSink, get sink() { return sinkId; },
      get config() { return Object.assign({}, cfg); } };
  }

  // can this page move the player's sound to another output?
  function sinkSupported(r, AC) {
    r = r || root;
    AC = AC !== undefined ? AC : (r.AudioContext || r.webkitAudioContext || null);
    if (AC) return typeof (AC.prototype || {}).setSinkId === "function";
    return !!(r.HTMLMediaElement && typeof r.HTMLMediaElement.prototype.setSinkId === "function");
  }

  // ---- the server-side player (vibe_server.py) behind the same controls: for outputs the page can't reach
  function createServer(opts) {
    opts = opts || {};
    const post = opts.post || ((body) => root.fetch("/live/vibe/server", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => r.json()));
    const onChange = opts.onChange || (() => {});
    const timers = opts.timers || root;
    let cfg = { track: "audionautix-atlantis", volume: 35, fade: 3, duck: true };
    let sink = "", wanted = false, ducked = false, lastVoice = 0, srv = {}, iv = 0, guardDb = 0, guardSent = 0, guardAt = 0;
    // the slider is squared into a gain, so a gain change of G dB is the slider × 10^(G/40)
    const sentVol = () => Math.round(clamp(+cfg.volume || 0, 0, 100) * Math.pow(10, guardDb / 40));
    const send = (body) => post(Object.assign({ volume: sentVol(), fade: cfg.fade, duck: cfg.duck }, body)).then((st) => {
      srv = st || {}; srvAt = Date.now();
      if (st && (st.ok === false || st.error)) { if (body.action === "play") wanted = false; onChange({ error: "Vibe music (server): " + (st.error || "failed") }); }
      onChange({});
      return st;
    }, (e) => { if (body.action === "play") wanted = false; onChange({ error: "Vibe music (server): " + ((e && e.message) || e) }); });
    function tickFn() { // keep-alive (the server fades out by itself without it) + the duck release
      if (!wanted) return;
      if (ducked && Date.now() - lastVoice > RELEASE_MS) { ducked = false; send({ action: "voice", speaking: false }); }
      tickFn.n = (tickFn.n || 0) + 1;
      if (tickFn.n % 25 === 0) send({ action: "ping" });
    }
    function play() { wanted = true; if (!iv) iv = timers.setInterval(tickFn, 200); onChange({}); return send({ action: "play", track: cfg.track, sink }); }
    // resume exactly there (the server decodes from `at` with ffmpeg -ss)
    function startAt(track, at) { if (track) cfg.track = track; wanted = true; if (!iv) iv = timers.setInterval(tickFn, 200); onChange({}); return send({ action: "play", track: cfg.track, sink, at: Math.max(0, +at || 0) }); }
    // the server's position as of its last answer, moved on by the time since (it answers every few seconds)
    let srvAt = 0;
    function position() { const age = wanted && srvAt ? (Date.now() - srvAt) / 1000 : 0; let p = (+srv.pos || 0) + age; if (+srv.dur > 0) p %= +srv.dur; return { track: cfg.track, pos: p, dur: +srv.dur || 0, playing: wanted }; }
    function pause() { if (!wanted) return; wanted = false; ducked = false; onChange({}); return send({ action: "pause" }); }
    function setTrack(id) { if (!id || id === cfg.track) return; cfg.track = id; if (wanted) send({ action: "next", track: id }); onChange({}); }
    function set(c) {
      const before = Object.assign({}, cfg);
      cfg = Object.assign({}, cfg, c || {});
      if (cfg.track !== before.track) { const t = cfg.track; cfg.track = before.track; setTrack(t); }
      if (wanted && (cfg.volume !== before.volume || cfg.fade !== before.fade || cfg.duck !== before.duck)) send({ action: "set" });
    }
    function voice(db, speaking) {
      if (!cfg.duck || !wanted || !(typeof speaking === "boolean" ? speaking : db > VOICE_DB)) return;
      lastVoice = Date.now();
      if (!ducked) { ducked = true; send({ action: "voice", speaking: true }); }
    }
    function guard(micMusicDb, ceiling, dt) {
      dt = clamp(+dt || 0.05, 0.01, 0.5);
      if (!wanted || !Number.isFinite(micMusicDb)) return guardDb;
      const over = micMusicDb - ceiling;
      if (over > 0) guardDb = Math.max(GUARD_MIN_DB, guardDb - Math.min(over, 12 * dt));
      else if (over < -4) guardDb = Math.min(0, guardDb + 1 * dt);
      // the server player is told at most 4× a second, and only for a 1 dB change
      if (Math.abs(guardDb - guardSent) >= 1 && Date.now() - guardAt > 250) { guardSent = guardDb; guardAt = Date.now(); send({ action: "set" }); }
      return guardDb;
    }
    function setSink(s) { sink = s || ""; if (wanted) return send({ action: "play", track: cfg.track, sink }).then(() => ({ ok: true })); return Promise.resolve({ ok: true }); }
    function state() { return { playing: wanted, fading: false, track: cfg.track, volume: cfg.volume, ducked, webAudio: false, server: true, sink, time: +srv.time || 0, duration: 0, levelDb: 0, musicDb: null, guardDb: +guardDb.toFixed(1) }; }
    function destroy() { wanted = false; timers.clearInterval(iv); iv = 0; return send({ action: "stop" }); }
    return { play, pause, toggle: () => (wanted ? pause() : play()), setTrack, set, voice, level: () => 0, guard, refBands: () => null, position, startAt, state, setSink, destroy, graph: () => ({ ctx: null, nodes: {}, elements: [] }),
      get sink() { return sink; }, get config() { return Object.assign({}, cfg); } };
  }

  // ---- outputs: the server's sinks (with "Laptop speakers" while the jack hides them) + the browser's devices, merged
  const OUR_SINK = "khordegir_speakers";
  const SKIP_IDS = { default: 1, communications: 1 };
  function mergeOutputs(server, devices) {
    const outs = ((server && server.outputs) || []).map((o) => Object.assign({}, o));
    const norm = (t) => String(t || "").toLowerCase().replace(/^(default|communications) - /, "").trim();
    (devices || []).filter((d) => d && d.kind === "audiooutput" && !SKIP_IDS[d.deviceId]).forEach((d, i) => {
      const l = norm(d.label);
      const hit = l && outs.find((o) => !o.virtual && !o.browserId && (norm(o.description) === l || norm(o.label) === l || l.indexOf(norm(o.description)) === 0));
      if (hit) hit.browserId = d.deviceId;
      else outs.push({ id: "browser:" + d.deviceId, browserId: d.deviceId, label: d.label || "Output " + (i + 1), description: d.label || "", kind: /hdmi|displayport/i.test(d.label) ? "hdmi" : /bluetooth|bluez/i.test(d.label) ? "bluetooth" : /usb/i.test(d.label) ? "usb" : "other" });
    });
    return outs;
  }
  // the remembered pick → an entry of the current list (null = System default); missing → quietly the default
  function resolveOutput(list, pref, label) {
    if (!pref) return { entry: null, missing: false };
    if (pref === "speakers") {
      const real = list.find((o) => o.sink === OUR_SINK && !o.virtual) || list.find((o) => o.kind === "speakers" && !o.virtual && /speaker/i.test(o.label || ""));
      const virt = list.find((o) => o.virtual && o.id === "speakers");
      return real ? { entry: real, missing: false } : virt ? { entry: virt, missing: false } : { entry: null, missing: true };
    }
    const byId = list.find((o) => o.id === pref || (o.browserId && "browser:" + o.browserId === pref));
    if (byId) return { entry: byId, missing: false };
    const byLabel = label && list.find((o) => o.label === label || o.description === label);
    return byLabel ? { entry: byLabel, missing: false, relabel: byLabel.id } : { entry: null, missing: true };
  }
  // where to play an entry: the page (setSinkId) when it can, else the server player into that sink
  function planOutput(entry, caps) {
    caps = caps || {};
    if (!entry) return { mode: "browser", browserId: "" };
    if (entry.virtual) return { mode: "enable", sink: entry.sink };
    if (entry.browserId && caps.setSink) return { mode: "browser", browserId: entry.browserId };
    if (entry.sink && caps.server) return { mode: "server", sink: entry.sink };
    return { mode: "browser", browserId: "", unreachable: true };
  }

  // both players behind one set of controls; route() moves the music between them (continuing if it was playing)
  function createRouted(opts) {
    opts = opts || {};
    const web = opts.web || create(opts);
    const srv = opts.server || createServer(opts);
    let cur = web;
    const pick = () => cur;
    function route(plan) {
      const next = plan && plan.mode === "server" ? srv : web;
      const wasPlaying = cur.state().playing;
      const go = () => (next === srv ? srv.setSink(plan.sink || "") : web.setSink((plan && plan.browserId) || ""));
      if (next !== cur) {
        next.set(cur.config);
        if (wasPlaying) { if (cur === srv) srv.destroy(); else cur.pause(); }
        cur = next;
        return Promise.resolve(go()).then((r) => { if (wasPlaying) cur.play(); return r; });
      }
      return Promise.resolve(go());
    }
    const api = {
      play: () => pick().play(), pause: () => pick().pause(), toggle: () => pick().toggle(), setTrack: (id) => { web.setTrack(id); srv.setTrack(id); },
      set: (c) => { web.set(c); srv.set(c); }, voice: (db, sp) => pick().voice(db, sp), refBands: () => (cur === web ? web.refBands() : null),
      position: () => pick().position(), startAt: (track, at, fade) => pick().startAt(track, at, fade), state: () => Object.assign(pick().state(), { mode: cur === srv ? "server" : "browser" }),
      graph: () => web.graph(), destroy: () => { web.destroy(); if (srv.state().playing) srv.destroy(); }, route, mode: () => (cur === srv ? "server" : "browser"),
      stopServer: () => srv.destroy(), web, server: srv,
    };
    Object.defineProperty(api, "config", { get: () => pick().config });
    return api;
  }

  // a take's music log [{t, track, pos, dur}] (t = recording clock, a sample every ~0.5 s) → where the music was at t:
  // the last sample before t, run on to t, wrapped when the track looped. null when nothing was logged.
  function posAt(log, t) {
    if (!Array.isArray(log) || !log.length) return null;
    t = Math.max(0, +t || 0);
    let s = log[0];
    for (const v of log) { if (v && v.t <= t + 1e-6) s = v; else break; }
    let pos = (+s.pos || 0) + Math.max(0, t - (+s.t || 0));
    const dur = +s.dur || 0;
    if (dur > 0 && pos >= dur) pos %= dur;
    return { track: s.track, pos: +pos.toFixed(3), dur };
  }

  const api = { create, createServer, createRouted, sinkSupported, posAt, mergeOutputs, resolveOutput, planOutput, OUR_SINK, DUCK_DB, VOICE_DB };
  root.KhordegirVibe = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
