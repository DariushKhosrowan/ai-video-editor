/* Smart camera — a virtual camera operator for the natural camera (Background removal off). It reads the script and
   the voice and moves the crop like an editor would cut a talking head:

     · punch in on hooks, key lines and dates (the beat's text: a question, "imagine…", "the real reason", 1453, AD 79…)
     · cut wide ↔ close on sentence breaks (a pause after a spoken sentence) — Dynamic and Viral
     · pull back when the hands move (they stay in the picture), hold wide for a moment
     · Alt+Z punches in by hand, live

   Intensity: Calm (rare, gentle eased moves) · Dynamic (a cut every second sentence) · Viral (tight, a cut on every
   sentence, punches as hard cuts). Its output is a list of moves {t, zoom, ease, reason}: the Camera panel decides once
   and posts each move to every stage page (/live/presenter/set {smart}), the take's sidecar keeps them, and the export
   replays exactly the same moves (presenter_studio.smart_zoom_at — the same maths as zoomAt here).

   Browser: window.KhSmartCamera · Node: module.exports. */
(function (root) {
  "use strict";
  const INTENSITY = {
    calm: { punch: 1.12, close: 1.18, hold: 5.0, minGap: 7.0, ease: 1.2, breakEvery: 0, motionPull: 0.55 },
    dynamic: { punch: 1.22, close: 1.30, hold: 3.5, minGap: 3.2, ease: 0.45, breakEvery: 2, motionPull: 0.5 },
    viral: { punch: 1.38, close: 1.45, hold: 2.2, minGap: 1.6, ease: 0, breakEvery: 1, motionPull: 0.45 },
  };
  const MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december";
  const DATE_RE = new RegExp(String.raw`\b\d{1,4}\s*(?:BC|BCE|AD|CE)\b|\b(?:AD|CE)\s*\d{1,4}\b|\b1[0-9]{3}s?\b|\b20[0-9]{2}s?\b|\b\d{1,2}(?:st|nd|rd|th)[- ]century\b|\b(?:${MONTHS})\s+\d{1,2}(?:st|nd|rd|th)?\b|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:${MONTHS})\b|[۰-۹]{3,4}`, "i");
  const HOOK_RE = /\?|^\s*(imagine|what if|picture this|here'?s (the|what)|nobody|no one|everyone thinks|but|until|this is the story)\b|\b(secret|mystery|forgotten|banned|shocking|real reason|nobody knew|the truth|never been)\b|!\s*$/i;
  const KEY_RE = /\*\*[^*]+\*\*|\b(the (real|key|most important|whole|only) (point|reason|thing|truth|question)|in other words|remember this|that'?s why|this changed|here'?s the thing|the answer)\b|(^|\s)[A-Z]{4,}(\s|[.,!?]|$)/;
  const clean = (s) => String(s == null ? "" : s).replace(/\[[^\]]*\]|\{[^}]*\}/g, " ").trim();
  // one beat's text → what kind of line it is (first beat = the hook)
  function analyzeLine(text, index) {
    const t = clean(text);
    const hook = index === 0 || HOOK_RE.test(t), key = KEY_RE.test(t), date = DATE_RE.test(t);
    const kind = hook ? "hook" : date ? "date" : key ? "key" : "";
    return { hook, key, date, kind, score: (hook ? 2 : 0) + (date ? 1.5 : 0) + (key ? 1 : 0) };
  }
  const ease01 = (k) => (k <= 0 ? 0 : k >= 1 ? 1 : k * k * (3 - 2 * k));
  // the zoom at time t from a list of moves (sorted by t): each move eases from the value it found to its zoom over
  // `ease` seconds (0 = a cut). Same maths as presenter_studio.smart_zoom_at.
  function zoomAt(moves, t) {
    let z = 1, from = 1, cur = null;
    for (const m of moves || []) {
      if (!(m && isFinite(+m.t)) || +m.t > t) break;
      if (cur) { const k = +cur.ease > 0 ? ease01((+m.t - +cur.t) / +cur.ease) : 1; z = from + (+cur.zoom - from) * k; }
      from = z; cur = m;
    }
    if (!cur) return 1;
    const k = +cur.ease > 0 ? ease01((t - +cur.t) / +cur.ease) : 1;
    return from + (+cur.zoom - from) * k;
  }
  class SmartCamera {
    constructor(opts) {
      opts = opts || {};
      this.setIntensity(opts.intensity || "dynamic");
      this.beats = []; this.moves = []; this.zoom = 1; this.since = -1e9; this.holdUntil = -1e9; this.motionUntil = -1e9;
      this.speech = 0; this.silence = 0; this.lastT = null; this.floor = -60; this.breaks = 0; this.manual = false; this.close = false;
    }
    setIntensity(v) { this.intensity = INTENSITY[v] ? v : "dynamic"; this.p = INTENSITY[this.intensity]; }
    setBeats(beats) { this.beats = (beats || []).map((b, i) => analyzeLine(b && (b.say != null ? b.say : b.text != null ? b.text : b), i)); }
    _move(t, zoom, ease, reason) {
      zoom = Math.round(zoom * 1000) / 1000;
      if (Math.abs(zoom - this.zoom) < 0.005) return null;
      const m = { t: +t.toFixed(3), zoom, ease: +(+ease).toFixed(2), reason };
      this.zoom = zoom; this.since = t; this.moves.push(m);
      return m;
    }
    // a beat starts (n = 1-based, as the Studio counts them)
    onBeat(n, t) {
      const cue = this.beats[n - 1];
      if (t < this.motionUntil) return null;
      if (cue && cue.score > 0 && t - this.since >= this.p.minGap * 0.5) {
        this.holdUntil = t + this.p.hold; this.close = true;
        return this._move(t, cue.kind === "hook" ? this.p.close : this.p.punch, this.p.ease, cue.kind);
      }
      if (this.zoom > 1 && t >= this.holdUntil && !this.manual) { this.close = false; return this._move(t, 1, Math.max(this.p.ease, 0.6), "wide"); }
      return null;
    }
    // Alt+Z: punch in now (again: back out)
    punch(t) {
      this.manual = !this.manual || this.zoom <= 1.001;
      if (this.manual) { this.holdUntil = t + this.p.hold; this.close = true; return this._move(t, this.p.close, Math.min(this.p.ease, 0.25), "manual"); }
      this.close = false; return this._move(t, 1, Math.min(this.p.ease, 0.25), "manual-out");
    }
    // every frame or so: voiceDb (dBFS of the voice, -120 = silence) and motion (0…1, the hands moving)
    update(t, voiceDb, motion) {
      const dt = this.lastT == null ? 0 : Math.max(0, Math.min(0.5, t - this.lastT)); this.lastT = t;
      let out = null;
      if (isFinite(+motion) && +motion > this.p.motionPull) {
        if (t >= this.motionUntil && this.zoom > 1) out = this._move(t, 1, Math.max(0.35, this.p.ease * 0.6), "hands");
        this.motionUntil = t + 2; this.manual = false; this.close = false;
        return out;
      }
      if (isFinite(+voiceDb)) {
        const db = +voiceDb;
        this.floor = db < this.floor ? db : this.floor + dt * 0.5;          // the room's noise floor (slow up, fast down)
        const speaking = db > Math.max(-50, this.floor + 12);
        if (speaking) { if (this.silence > 0.45 && this.speech > 1.2) out = this._break(t); this.speech += dt; this.silence = 0; }
        else { this.silence += dt; if (this.silence > 1.6) this.speech = 0; }
      }
      if (!out && this.zoom > 1 && !this.manual && t >= this.holdUntil + (this.p.breakEvery ? 6 : 0) && t >= this.motionUntil && this.intensity === "calm")
        out = this._move(t, 1, this.p.ease, "wide");
      return out;
    }
    // a sentence break (speech again after a pause): Dynamic / Viral cut wide ↔ close
    _break(t) {
      this.breaks += 1;
      if (!this.p.breakEvery || this.breaks % this.p.breakEvery || t < this.motionUntil || t < this.holdUntil || t - this.since < this.p.minGap || this.manual) return null;
      this.close = !this.close;
      return this._move(t, this.close ? this.p.close : 1, 0, "sentence");
    }
    zoomAt(t) { return zoomAt(this.moves, t); }
  }
  // hand motion from two small luma frames (w×h, 0…255): the share of the lower part of the picture (where the hands
  // gesture, below the face) that changed by more than the noise, after the global change (auto exposure, a light
  // switched on) is taken out — 0 still … 1 the hands moving a lot (≈ 12 % of that area changing)
  function motionScore(prev, cur, w, h) {
    if (!prev || !cur || prev.length !== cur.length || !w || !h) return 0;
    const y0 = Math.floor(h * 0.4);
    let sum = 0, n = 0;
    for (let y = y0; y < h; y++) for (let x = 0; x < w; x++) { const k = y * w + x; sum += cur[k] - prev[k]; n++; }
    const g = n ? sum / n : 0;
    let moved = 0;
    for (let y = y0; y < h; y++) for (let x = 0; x < w; x++) { const k = y * w + x; if (Math.abs(cur[k] - prev[k] - g) > 18) moved++; }
    return n ? Math.min(1, moved / n / 0.12) : 0;
  }
  // live: the motion of a <video>, read small (64×36) at most every 100 ms
  class MotionMeter {
    constructor() { this.prev = null; this.c = null; this.value = 0; this.last = 0; }
    update(video, now) {
      if (now - this.last < 90) return this.value;
      this.last = now;
      if (typeof document === "undefined" || !video || !(video.videoWidth > 0)) return this.value;
      if (!this.c) { this.c = document.createElement("canvas"); this.c.width = 64; this.c.height = 36; this.g = this.c.getContext("2d", { willReadFrequently: true }); }
      try { this.g.drawImage(video, 0, 0, 64, 36); } catch (_) { return this.value; }
      const d = this.g.getImageData(0, 0, 64, 36).data, y = new Float32Array(64 * 36);
      for (let i = 0, k = 0; i < y.length; i++, k += 4) y[i] = 0.299 * d[k] + 0.587 * d[k + 1] + 0.114 * d[k + 2];
      this.value = motionScore(this.prev, y, 64, 36); this.prev = y;
      return this.value;
    }
  }
  SmartCamera.motionScore = motionScore; SmartCamera.MotionMeter = MotionMeter;
  SmartCamera.INTENSITY = INTENSITY; SmartCamera.analyzeLine = analyzeLine; SmartCamera.zoomAt = zoomAt; SmartCamera.DATE_RE = DATE_RE;
  if (typeof module !== "undefined" && module.exports) module.exports = SmartCamera;
  else root.KhSmartCamera = SmartCamera;
})(typeof window !== "undefined" ? window : globalThis);
