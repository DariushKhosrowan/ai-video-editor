/* Vibe music self-detection ("echo guard"): tells YOUR voice apart from the vibe music leaking back into the microphone.

   The problem: with loudspeakers (or loud open headphones) the vibe music reaches the mic. The old ducking looked only at
   the mic level, so the music heard by the mic counted as "speaking": the music ducked itself, and the footer meter
   showed the music as if it were your voice.

   The fix: we KNOW what the music is — the player taps its own output (vibe-music.js refBands(), after the duck and
   volume gains, so the reference already follows every dip). Each 50 ms tick compares the mic spectrum with that
   reference, band by band (16 log-spaced bands, 150 Hz … 7 kHz):

     leak[b]  = coupling[b] × max(reference[b] over the last 400 ms)   ← the music as the mic would hear it
     voice[b] = max(0, mic[b] − OVER × leak[b])                         ← what is left is you

   * coupling[b] (speaker → room → mic, per band) is learned on the fly with a minimum tracker: it drops quickly to the
     lowest mic/reference ratio it sees (music alone, the gaps between your words) and creeps up only 1.5 dB/s (a louder
     speaker, a mic moved closer), so a sentence of speech barely moves it. No calibration step, nothing to set.
   * the 400 ms max covers the acoustic + buffer delay between the two audio contexts.
   * the reference is taken AFTER the duck gain, so when the music dips the predicted leak dips with it: no pumping
     (duck → leak quieter → "silence" → unduck → leak louder → "voice" → duck …).
   * "speaking" needs the voice part above VOICE_DB for 2 ticks in a row (100 ms), so a drum hit never ducks the music.
   * fraction = voice / mic power: the meter shows level + 10·log10(fraction), so only your voice moves the bar.
     Clip warnings stay on the raw signal — a clip is a clip.

   Pure maths, no DOM: window.KhordegirVibeEcho, also require()-able for tests/test_vibe_echo.py (node). */
(function (root) {
  "use strict";
  const BANDS = 16, F_LO = 150, F_HI = 7000;
  const EDGES = Array.from({ length: BANDS + 1 }, (_, i) => F_LO * Math.pow(F_HI / F_LO, i / BANDS));
  const HIST_MS = 600;       // longest speaker → mic delay looked for: acoustics + the two contexts' buffers
  const RISE_DB_S = 1.5;     // coupling may grow this fast (minimum tracker)
  const FALL_DB_S = 12;      // … and falls this fast toward a lower ratio
  const LEARN_S = 2.5;       // the first 2.5 s of music (the Record countdown) …
  const FAST_RISE_DB_S = 20; // … learn the coupling this fast
  const QUIET_S = 1.5;       // nothing counts as speaking in the first 1.5 s of music (the Record countdown)
  const ENV_S = 4;           // envelope window for the delay estimate
  const SMOOTH_S = 0.3;      // envelope smoothing for learning the coupling
  const OVER = 2;            // over-subtraction (+3 dB) so a slightly wrong coupling never leaks music into "voice"
  const REF_MIN = 1e-9;      // reference power below this = no music in that band
  const ON_TICKS = 2;        // 2 × 50 ms above the threshold before it counts as speaking

  // analyser.getFloatFrequencyData (dB per bin) → linear power per band
  function bandPowers(freqDb, sampleRate, fftSize, out) {
    out = out || new Float64Array(BANDS);
    out.fill(0);
    const hz = sampleRate / fftSize;
    let b = 0;
    for (let i = 1; i < freqDb.length; i += 1) {
      const f = i * hz;
      if (f < EDGES[0]) continue;
      while (b < BANDS && f >= EDGES[b + 1]) b += 1;
      if (b >= BANDS) break;
      const v = freqDb[i];
      if (v > -200 && Number.isFinite(v)) out[b] += Math.pow(10, v / 10);
    }
    return out;
  }

  function createGuard(opts) {
    opts = opts || {};
    const voiceDb = opts.voiceDb != null ? opts.voiceDb : -42;
    const hist = [];                         // reference band powers, newest last (HIST_MS + 1 tick)
    const envR = [], envM = [];              // broadband log envelopes for the delay estimate (ENV_S)
    const coup = new Float64Array(BANDS).fill(NaN);
    const smMic = new Float64Array(BANDS), smRef = new Float64Array(BANDS);
    let above = 0, last = null, warm = 0, lag = -1, lagCorr = 0;

    function reset() {
      hist.length = 0; envR.length = 0; envM.length = 0; coup.fill(NaN); smMic.fill(0); smRef.fill(0);
      above = 0; last = null; warm = 0; lag = -1; lagCorr = 0;
    }
    const sum = (x) => { let t = 0; for (let i = 0; i < x.length; i += 1) t += x[i]; return t; };
    // the delay speaker → mic (in ticks): the lag where the mic envelope follows the reference envelope best
    function estimateLag(maxLag) {
      const n = envM.length;
      if (n < 20) return;
      let best = -1, bestC = 0;
      for (let L = 0; L <= maxLag; L += 1) {
        const k = n - L; if (k < 16) break;
        let mx = 0, my = 0;
        for (let i = 0; i < k; i += 1) { mx += envM[L + i]; my += envR[i]; }
        mx /= k; my /= k;
        let sxy = 0, sxx = 0, syy = 0;
        for (let i = 0; i < k; i += 1) { const dx = envM[L + i] - mx, dy = envR[i] - my; sxy += dx * dy; sxx += dx * dx; syy += dy * dy; }
        const c = sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : 0;
        if (c > bestC) { bestC = c; best = L; }
      }
      // a clear match only (your voice over the music blurs it): keep the last good lag otherwise
      if (best >= 0 && bestC > 0.5 && (lag < 0 || best === lag || bestC > lagCorr + 0.05)) { lag = best; lagCorr = bestC; }
      else if (best === lag) lagCorr = bestC;
    }

    // mic, ref: band powers (Float64Array(BANDS)) from bandPowers(); ref null/undefined = no music playing
    // level: the meter's RMS in dBFS for this tick; dt: seconds since the last call
    function update(mic, ref, level, dt) {
      dt = Math.max(0.001, Math.min(0.5, +dt || 0.05));
      const maxLag = Math.max(1, Math.round(HIST_MS / 1000 / dt));
      if (!ref) { hist.length = 0; envR.length = 0; envM.length = 0; smMic.fill(0); smRef.fill(0); warm = 0; }
      else {
        hist.push(Float64Array.from(ref)); while (hist.length > maxLag + 1) hist.shift();
        envR.push(Math.log10(sum(ref) + 1e-12)); envM.push(Math.log10(sum(mic) + 1e-12));
        const envN = Math.round(ENV_S / dt); while (envM.length > envN) { envM.shift(); envR.shift(); }
        estimateLag(maxLag);
        warm += dt;
      }
      const a = 1 - Math.exp(-dt / SMOOTH_S);
      const n = hist.length;
      // which reference frames the mic can be hearing now: around the measured delay, or the whole window before it is known
      const known = lag >= 0 && lag < n;
      const lo = known ? Math.max(0, n - 1 - lag - 1) : 0, hi = known ? Math.min(n - 1, n - 1 - lag + 1) : n - 1;
      let micTot = 0, leakTot = 0, voiceTot = 0, refOn = false;
      for (let b = 0; b < BANDS; b += 1) {
        const m = mic[b] || 0;
        micTot += m;
        let r = 0;
        for (let h = lo; h <= hi; h += 1) if (hist[h][b] > r) r = hist[h][b];
        let leak = 0;
        if (r > REF_MIN) {
          refOn = true;
          // learn the coupling on smoothed powers, the reference taken at the measured delay so the two line up
          const aligned = known ? hist[n - 1 - lag][b] : r;
          if (smRef[b] <= 0) { smMic[b] = m; smRef[b] = aligned; }
          else { smMic[b] += a * (m - smMic[b]); smRef[b] += a * (aligned - smRef[b]); }
          const learn = smMic[b] / Math.max(smRef[b], REF_MIN);
          if (warm >= SMOOTH_S) {
            // the first seconds of music (the Record countdown) learn fast; after that the tracker creeps up only slowly
            // … and so does a mic that is clearly following the music (envelope match > 0.8: the music, not you)
            const rise = warm < LEARN_S || lagCorr > 0.8 ? FAST_RISE_DB_S : RISE_DB_S;
            if (!(coup[b] >= 0)) coup[b] = learn;
            else if (learn < coup[b]) coup[b] = Math.max(learn, coup[b] * Math.pow(10, -FALL_DB_S * dt / 10));
            else coup[b] = Math.min(learn, coup[b] * Math.pow(10, rise * dt / 10));
            leak = coup[b] * r;   // the loudest the music around that delay can be in the mic
          } else leak = m;        // the first 300 ms of music: still learning, nothing counts as you
        }
        leakTot += leak;
        voiceTot += Math.max(0, m - OVER * leak);
      }
      const fraction = !refOn ? 1 : micTot > 0 ? Math.min(1, voiceTot / micTot) : 0;
      const clean = (+level || -120) + 10 * Math.log10(Math.max(fraction, 1e-12));
      above = clean > voiceDb && (!refOn || warm >= QUIET_S) ? above + 1 : 0; // the first 1.5 s of music only learns
      last = { fraction, cleanDb: clean, leakDb: 10 * Math.log10(leakTot + 1e-12), voiceDb: 10 * Math.log10(voiceTot + 1e-12),
        micDb: 10 * Math.log10(micTot + 1e-12), music: refOn, speaking: above >= ON_TICKS, lagMs: lag >= 0 ? Math.round(lag * dt * 1000) : null };
      return last;
    }
    return { update, reset, get last() { return last; }, coupling: () => Array.from(coup) };
  }

  const api = { createGuard, bandPowers, BANDS, EDGES, OVER, HIST_MS };
  root.KhordegirVibeEcho = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
