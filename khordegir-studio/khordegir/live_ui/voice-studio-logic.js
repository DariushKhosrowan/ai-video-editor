/* Voice studio (live_ui/voice-studio.html): the pure helpers, shared by the page and its tests (node). No DOM here. */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.VoiceStudioLogic = api;
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  /** Peak and RMS of one block of float samples, in dBFS (-90 floor). */
  function blockLevel(samples) {
    let peak = 0, sum = 0;
    const n = samples ? samples.length : 0;
    for (let i = 0; i < n; i++) {
      const v = Math.abs(samples[i]);
      if (v > peak) peak = v;
      sum += samples[i] * samples[i];
    }
    const rms = n ? Math.sqrt(sum / n) : 0;
    return { peakDb: toDb(peak), rmsDb: toDb(rms), clipped: peak >= 0.999 };
  }

  function toDb(x) {
    return x > 0 ? Math.max(-90, 20 * Math.log10(x)) : -90;
  }

  /** 0..1 position of a dBFS value on a meter that spans -60..0 dBFS. */
  function meterFraction(db, floor = -60) {
    if (!(db > floor)) return 0;
    return Math.min(1, (db - floor) / -floor);
  }

  /** The meter's colour zone: quiet (< -30), good (-30..-12), hot (-12..-3), clip (>= -3 dBFS). */
  function zone(db) {
    if (db >= -3) return "clip";
    if (db >= -12) return "hot";
    if (db >= -30) return "good";
    return "quiet";
  }

  /** A peak-hold meter: holds the highest peak for holdMs, then falls at fallDbPerSec. */
  function peakHold(state, db, nowMs, holdMs = 1200, fallDbPerSec = 20) {
    const s = state || { db: -90, at: 0 };
    if (db >= s.db) return { db, at: nowMs };
    const idle = nowMs - s.at;
    if (idle <= holdMs) return s;
    const fallen = s.db - ((idle - holdMs) / 1000) * fallDbPerSec;
    return fallen > db ? { db: fallen, at: s.at } : { db, at: nowMs };
  }

  /** mm:ss.d (or h:mm:ss.d over an hour). */
  function fmtTime(sec) {
    const t = Math.max(0, Number(sec) || 0);
    const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = t % 60;
    const ss = s.toFixed(1).padStart(4, "0");
    return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${String(m).padStart(2, "0")}:${ss}`;
  }

  /** The first recorder type the browser supports, with the file extension the server stores it under. */
  function pickMime(isSupported) {
    const list = [["audio/webm;codecs=opus", "webm"], ["audio/ogg;codecs=opus", "ogg"], ["audio/webm", "webm"], ["audio/mp4", "m4a"]];
    for (const [mime, ext] of list) if (isSupported(mime)) return { mime, ext };
    return { mime: "", ext: "webm" };
  }

  /** A marker added at t seconds (rounded to ms); labels default to "Marker N". */
  function addMarker(markers, t, label) {
    const list = (markers || []).slice();
    const n = list.length + 1;
    list.push({ t: Math.round(Math.max(0, Number(t) || 0) * 1000) / 1000, label: (label || "").trim() || `Marker ${n}` });
    return list.sort((a, b) => a.t - b.t);
  }

  function removeMarker(markers, index) {
    return (markers || []).filter((_, i) => i !== index);
  }

  /** The microphones from enumerateDevices(), labelled even before permission is granted. */
  function micList(devices) {
    let n = 0;
    return (devices || []).filter((d) => d.kind === "audioinput").map((d) => {
      n += 1;
      return { id: d.deviceId, label: d.label || (d.deviceId === "default" ? "Default microphone" : `Microphone ${n}`) };
    });
  }

  /** Human words for a take's measured level (from the server's analysis). */
  function levelAdvice(level) {
    if (!level) return "";
    if (level.clipped) return "clipped — record a little quieter";
    if (level.peak_db < -24) return "very quiet — move closer or raise the mic gain";
    if (level.noise_floor_db > -45) return "noisy room — try Clean up";
    return "level OK";
  }

  return { blockLevel, toDb, meterFraction, zone, peakHold, fmtTime, pickMime, addMarker, removeMarker, micList, levelAdvice };
});
