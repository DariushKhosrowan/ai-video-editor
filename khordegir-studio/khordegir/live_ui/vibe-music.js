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
     <audio> → MediaElementSource → deck gain ─┴→ fade gain → duck gain → volume gain → ctx.destination
   Without Web Audio (very old browsers) the same levels are set on <audio>.volume; still speakers-only.

   Files come from the local Studio server (/live/music/file?id=…, HTTP Range), so it works offline and seeking /
   looping work. Exposed as window.KhordegirVibe.create(opts); also require()-able for the node unit test. */
(function (root) {
  "use strict";
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const DUCK_DB = -10;          // how far the music dips while you speak
  const VOICE_DB = -42;         // mic level (dBFS) that counts as "speaking"
  const RELEASE_MS = 450;       // the music comes back this long after you stop speaking

  function create(opts) {
    opts = opts || {};
    const AC = opts.AudioContext !== undefined ? opts.AudioContext : (root.AudioContext || root.webkitAudioContext || null);
    const makeAudio = opts.makeAudio || (() => new root.Audio());
    const urlFor = opts.urlFor || ((id) => "/live/music/file?id=" + encodeURIComponent(id));
    const onChange = opts.onChange || (() => {});
    const timers = opts.timers || root;
    let cfg = { track: "audionautix-atlantis", volume: 35, fade: 3, duck: true };
    let ctx = null, fadeG = null, duckG = null, volG = null, decks = [], active = 0;
    let playing = false, wanted = false, ducked = false, lastVoice = 0, tick = 0, stopTimer = 0, xfading = false;
    let fadeLevel = 0; // element-volume fallback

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
        fadeG.connect(duckG); duckG.connect(volG); volG.connect(ctx.destination); // speakers / headphones only
      }
      for (let i = 0; i < 2; i += 1) {
        const el = makeAudio();
        el.preload = "auto"; el.loop = false; el.crossOrigin = "anonymous";
        const d = { el, id: "", gain: null, src: null };
        if (ctx) {
          d.src = ctx.createMediaElementSource(el); d.gain = ctx.createGain(); d.gain.gain.value = i === 0 ? 1 : 0;
          d.src.connect(d.gain); d.gain.connect(fadeG);
        }
        el.addEventListener && el.addEventListener("error", () => { if (decks[active] === d && playing) { playing = false; wanted = false; onChange({ error: "Vibe music: this track could not be played" }); } });
        decks.push(d);
      }
      tick = timers.setInterval(loopTick, 200);
    }
    function fallbackVolumes() { // no Web Audio: the same levels on the elements themselves
      if (ctx) return;
      const lvl = linVol() * fadeLevel * (ducked ? Math.pow(10, DUCK_DB / 20) : 1);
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
    function crossTo(id, secs) {
      const from = decks[active], to = decks[1 - active];
      load(to, id);
      try { to.el.currentTime = 0; } catch (_) {}
      xfading = true;
      if (ctx) { ramp(to.gain.gain, 1, secs); ramp(from.gain.gain, 0, secs); }
      else { to.mix = 0; from.mix = 1; const steps = Math.max(1, Math.round(secs * 10)); let n = 0;
        const iv = timers.setInterval(() => { n += 1; to.mix = n / steps; from.mix = 1 - n / steps; fallbackVolumes(); if (n >= steps) timers.clearInterval(iv); }, 100); }
      const p = to.el.play(); if (p && p.catch) p.catch(() => {});
      active = 1 - active;
      timers.setTimeout(() => { from.el.pause(); from.mix = null; to.mix = null; xfading = false; fallbackVolumes(); }, secs * 1000 + 60);
    }
    function play() {
      ensure();
      wanted = true;
      timers.clearTimeout(stopTimer); stopTimer = 0;
      if (ctx && ctx.state === "suspended" && ctx.resume) ctx.resume().catch(() => {});
      const d = decks[active];
      load(d, cfg.track);
      if (ctx) { ramp(d.gain.gain, 1, 0.05); ramp(fadeG.gain, 1, clamp(+cfg.fade || 0, 0.05, 20)); }
      else { const steps = Math.max(1, Math.round(clamp(+cfg.fade || 0, 0.1, 20) * 10)); fadeLevel = 0; let n = 0;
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
    }
    // the mic level (dBFS, ~20 Hz from the Studio's meter): duck while a voice is there
    function voice(db) {
      if (!cfg.duck || !playing) return;
      if (db > VOICE_DB) {
        lastVoice = Date.now();
        if (!ducked) { ducked = true; if (duckG) ramp(duckG.gain, Math.pow(10, DUCK_DB / 20), 0.12); else fallbackVolumes(); }
      }
    }
    function unduck() { ducked = false; if (duckG) ramp(duckG.gain, 1, 0.8); else fallbackVolumes(); }
    function state() {
      const d = decks[active];
      return { playing: playing && wanted, fading: playing && !wanted, track: cfg.track, volume: cfg.volume, ducked, webAudio: !!ctx,
        time: d ? +d.el.currentTime || 0 : 0, duration: d ? +d.el.duration || 0 : 0 };
    }
    // for tests / diagnostics: what the player's sound is connected to (it must end at the speakers only)
    function graph() { return { ctx, nodes: { fade: fadeG, duck: duckG, volume: volG, decks: decks.map((d) => d.gain) }, elements: decks.map((d) => d.el) }; }
    function destroy() { timers.clearInterval(tick); decks.forEach((d) => { d.el.pause(); d.el.removeAttribute && d.el.removeAttribute("src"); }); if (ctx && ctx.close) ctx.close().catch(() => {}); decks = []; ctx = null; playing = wanted = false; }
    return { play, pause, toggle, setTrack, set, voice, state, graph, destroy, get config() { return Object.assign({}, cfg); } };
  }

  const api = { create, DUCK_DB, VOICE_DB };
  root.KhordegirVibe = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
