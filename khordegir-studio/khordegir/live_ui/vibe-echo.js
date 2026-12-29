/* Vibe music self-detection ("echo guard"): tells YOUR voice apart from the vibe music leaking back into the microphone.

   The problem: with loudspeakers (or loud open headphones) the vibe music reaches the mic. The old ducking looked only at
   the mic level, so the music heard by the mic counted as "speaking": the music ducked itself, and the footer meter
   showed the music as if it were your voice.

   The fix: we KNOW what the music is — the player taps its own output (vibe-music.js refBands(), after the duck and
   volume gains, so the reference already follows every dip). Each 50 ms tick compares the mic spectrum with that
   reference, band by band (16 log-spaced bands, 150 Hz … 7 kHz):

     leak[b]  = coupling[b] × tail[b]          tail = the reference around the measured delay (± 50 ms), held with a
                                                 100 dB/s decay for the room's echo
     voice[b] = mic[b] − margin × leak[b] − 2 × noise[b]

   * delay: envelope correlation of 4 band groups, lags 0–400 ms, re-estimated only on music-only frames, a new value
     must win 0.5 s in a row (v2: a beat repeating every 450–600 ms used to steal the delay — the main cause of the
     music ducking itself in a real room).
   * coupling (speaker → room → mic, per band): learned fast in the first 2.5 s (the Record countdown), then rises
     slowly and ONLY on music-only frames, falls any time; a band the music barely uses borrows the median.
   * margin: adapts to the room — 2 dB over the running 90th percentile of the prediction error on music-only frames
     (3–15 dB), so distortion / a noisy room widen it by themselves.
   * noise (fan, hiss): a minimum tracker on the mic band itself.
   * music-only frame: no voiced band and an error near the usual one. Your voice teaches the guard nothing.
   * speaking: loud enough AND ≥ 2 voice bands (250 Hz–4 kHz) 3 dB above music + noise (bands where the music just had an
     onset are not trusted), or the whole frame 6 dB off the music, for 100 ms. The first 2.5 s of music only learn.
   * fraction = (mic − music) / mic power: the meter shows level + 10·log10(fraction) — the music is gone from the bar,
     your voice and the room stay. Clip warnings stay on the raw signal.
   tests/test_vibe_echo.py (synthetic + a real-audio closed-loop room: tools/vibe_echo_sim.cjs).

   Pure maths, no DOM: window.KhordegirVibeEcho, also require()-able for tests/test_vibe_echo.py (node). */
(function (root) {
  "use strict";
  const BANDS = 16, F_LO = 150, F_HI = 7000;
  const EDGES = Array.from({ length: BANDS + 1 }, (_, i) => F_LO * Math.pow(F_HI / F_LO, i / BANDS));
  const centre = (b) => Math.sqrt(EDGES[b] * EDGES[b + 1]);
  let SPEECH_LO = 0, SPEECH_HI = BANDS - 1;  // the bands whose centre is in 250 Hz … 4 kHz
  while (centre(SPEECH_LO) < 250) SPEECH_LO += 1;
  while (centre(SPEECH_HI) > 4000) SPEECH_HI -= 1;
  const HIST_MS = 600;       // longest speaker → mic delay looked for: acoustics + the two contexts' buffers
  const RISE_DB_S = 1.5;     // coupling may grow this fast (minimum tracker)
  const FALL_DB_S = 12;      // … and falls this fast toward a lower ratio
  const LEARN_S = 2.5;       // the first 2.5 s of music (the Record countdown) …
  const FAST_RISE_DB_S = 20; // … learn the coupling this fast
  const QUIET_S = 2.5;       // nothing counts as speaking in the first 2.5 s of music (the Record countdown)
  const STUCK_S = 4;         // continuous "not music" this long = a coupling that is too low, not a person
  const LAG_MAX_MS = 400;    // speaker → mic delays looked for (output + input latency + the room)
  const LAG_CONFIRM = 10;    // a new delay must win 10 estimates (0.5 s) in a row
  const ENV_S = 4;           // envelope window for the delay estimate
  const SMOOTH_S = 0.3;      // envelope smoothing for learning the coupling
  const OVER = 2;            // (kept for the API) the smallest over-subtraction, +3 dB
  const OVER_MIN_DB = 3, OVER_MAX_DB = 15; // the margin adapts between these: p95 of the music-only error + 2 dB
  const Q_STEP = 0.5;        // dB per tick of the running-percentile tracker
  const TAIL_DB_S = 100;     // room echo decay assumed (60 dB in 0.6 s)
  const NOISE_RISE_DB_S = 3, NOISE_FALL_DB_S = 20, NOISE_OVER = 2;
  const VOICE_SNR = 2;       // after the margin is taken off, a voice band must still be ≥ 3 dB above the music + noise …
  const ONSET_X = 2;         // the music rising 3 dB above its 300 ms average = an onset
  const MIN_VOICED_BANDS = 2;// … in at least this many voice bands
  const REF_MIN = 1e-9;      // reference power below this = no music in that band
  const ON_TICKS = 2;        // 2 × 50 ms of voice before it counts as speaking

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
    const envR = [], envM = [];              // log envelopes of 4 band groups, for the delay estimate (ENV_S)
    const coup = new Float64Array(BANDS).fill(NaN);
    const smMic = new Float64Array(BANDS), smRef = new Float64Array(BANDS), tail = new Float64Array(BANDS), noise = new Float64Array(BANDS);
    let above = 0, last = null, warm = 0, lag = -1, lagCorr = 0, errQ = 0, overDb = OVER_MIN_DB, cand = -1, candN = 0, busy = 0;

    function reset() {
      hist.length = 0; envR.length = 0; envM.length = 0; coup.fill(NaN); smMic.fill(0); smRef.fill(0); tail.fill(0); noise.fill(0);
      above = 0; last = null; warm = 0; lag = -1; lagCorr = 0; errQ = 0; overDb = OVER_MIN_DB; cand = -1; candN = 0; busy = 0;
    }
    const sum = (x) => { let t = 0; for (let i = 0; i < x.length; i += 1) t += x[i]; return t; };
    // the delay speaker → mic (in ticks): the lag where the mic envelopes follow the reference envelopes best, summed over
    // 4 band groups (a beat repeats in time, but rarely in every register at once). A new lag must win LAG_CONFIRM
    // estimates in a row before it replaces the current one, and only music-only frames are looked at — your voice
    // over the music must never drag the delay somewhere else.
    const GROUPS = 4;
    const groupEnv = (x) => { const g = []; for (let k = 0; k < GROUPS; k += 1) { let t = 0; for (let b = k * BANDS / GROUPS; b < (k + 1) * BANDS / GROUPS; b += 1) t += x[b]; g.push(Math.log10(t + 1e-12)); } return g; };
    function estimateLag(maxLag) {
      const n = envM.length;
      if (n < 20) return;
      let best = -1, bestC = 0;
      for (let L = 0; L <= maxLag; L += 1) {
        const k = n - L; if (k < 16) break;
        let cs = 0, cn = 0;
        for (let gi = 0; gi < GROUPS; gi += 1) {
          let mx = 0, my = 0;
          for (let i = 0; i < k; i += 1) { mx += envM[L + i][gi]; my += envR[i][gi]; }
          mx /= k; my /= k;
          let sxy = 0, sxx = 0, syy = 0;
          for (let i = 0; i < k; i += 1) { const dx = envM[L + i][gi] - mx, dy = envR[i][gi] - my; sxy += dx * dy; sxx += dx * dx; syy += dy * dy; }
          if (sxx > 1e-9 && syy > 1e-9) { cs += sxy / Math.sqrt(sxx * syy); cn += 1; }
        }
        const c = cn ? cs / cn : 0;
        // a tie goes to the shorter delay (a later echo of the same beat is the usual false match)
        if (c > bestC + 0.02) { bestC = c; best = L; }
      }
      if (best < 0 || bestC < 0.5) return;
      if (best === lag) { lagCorr = bestC; cand = -1; candN = 0; return; }
      if (lag < 0) { lag = best; lagCorr = bestC; return; }
      if (best === cand) candN += 1; else { cand = best; candN = 1; }
      if (candN >= LAG_CONFIRM && bestC > lagCorr - 0.02) { lag = best; lagCorr = bestC; cand = -1; candN = 0; }
    }

    // mic, ref: band powers (Float64Array(BANDS)) from bandPowers(); ref null/undefined = no music playing
    // level: the meter's RMS in dBFS for this tick; dt: seconds since the last call
    function update(mic, ref, level, dt) {
      dt = Math.max(0.001, Math.min(0.5, +dt || 0.05));
      const maxLag = Math.max(1, Math.round(HIST_MS / 1000 / dt));
      if (!ref) { hist.length = 0; envR.length = 0; envM.length = 0; smMic.fill(0); smRef.fill(0); tail.fill(0); warm = 0; }
      else {
        hist.push(Float64Array.from(ref)); while (hist.length > maxLag + 1) hist.shift();
        // the envelopes keep running (so the two stay in step); the delay is re-estimated only after music-only frames
        envR.push(groupEnv(ref)); envM.push(groupEnv(mic));
        const envN = Math.round(ENV_S / dt); while (envM.length > envN) { envM.shift(); envR.shift(); }
        if (!last || last.musicOnly || warm < LEARN_S) estimateLag(Math.min(maxLag, Math.round(LAG_MAX_MS / 1000 / dt)));
        warm += dt;
      }
      const a = 1 - Math.exp(-dt / SMOOTH_S);
      const tailK = Math.pow(10, -TAIL_DB_S * dt / 10);
      const nzUp = Math.pow(10, NOISE_RISE_DB_S * dt / 10), nzDown = Math.pow(10, -NOISE_FALL_DB_S * dt / 10);
      const over = Math.pow(10, overDb / 10);
      const n = hist.length;
      // which reference frames the mic can be hearing now: around the measured delay, or the whole window before it is known
      // a delay we are sure of (envelope match ≥ 0.6) narrows the window to it ± 1 tick; otherwise every delay counts
      const known = lag >= 0 && lag < n && lagCorr >= 0.6;
      const lo = known ? Math.max(0, n - 1 - lag - 1) : 0, hi = known ? Math.min(n - 1, n - 1 - lag + 1) : n - 1;
      const wasSpeaking = !!(last && last.speaking);
      const learning = warm < LEARN_S;
      // pass 1: the music each band can be carrying now (direct + the room's ringing tail), the smoothed powers
      const rEff = new Float64Array(BANDS), learnR = new Float64Array(BANDS);
      let refOn = false, refPeak = 0;
      for (let b = 0; b < BANDS; b += 1) {
        let r = 0;
        for (let h = lo; h <= hi; h += 1) if (hist[h][b] > r) r = hist[h][b];
        tail[b] = Math.max(r, tail[b] * tailK);   // 100 dB/s ≈ a 0.6 s reverb
        rEff[b] = tail[b];
        if (rEff[b] > REF_MIN) {
          refOn = true;
          const m = mic[b] || 0, aligned = known ? hist[n - 1 - lag][b] : r;
          if (smRef[b] <= 0) { smMic[b] = m; smRef[b] = aligned; }
          else { smMic[b] += a * (m - smMic[b]); smRef[b] += a * (aligned - smRef[b]); }
          learnR[b] = smMic[b] / Math.max(smRef[b], REF_MIN);
        }
        if (smRef[b] > refPeak) refPeak = smRef[b];
      }
      const learned = Array.from(coup).filter((c) => c > 0).sort((x, y) => x - y);
      const cMed = learned.length ? learned[learned.length >> 1] : NaN;
      // a band the music barely uses (30 dB under its loudest band) says nothing about the room: it borrows the median
      const informative = (b) => smRef[b] > refPeak * 1e-3;
      const cOf = (b) => (informative(b) ? coup[b] : cMed);
      // pass 2: with the coupling as it stands, how much of the mic is the music, and is there a voice on top?
      let micTot = 0, leakTot = 0, voiceTot = 0, meterTot = 0, voicedBands = 0;
      const errs = [], errsSteady = [], leakB = new Float64Array(BANDS);
      for (let b = 0; b < BANDS; b += 1) {
        const m = mic[b] || 0;
        micTot += m;
        let leak = 0;
        if (rEff[b] > REF_MIN) {
          const c = cOf(b);
          leak = warm < SMOOTH_S || !(c >= 0) ? m : c * rEff[b];  // the first 300 ms: still learning, nothing is you
          if (warm >= SMOOTH_S && leak > noise[b] && leak > 1e-10) {
            const e = 10 * Math.log10((m + 1e-14) / (leak + noise[b] + 1e-14));
            errs.push(e);
            if (!(smRef[b] > 0 && rEff[b] > ONSET_X * smRef[b])) errsSteady.push(e); // bands with no music onset now
          }
        }
        leakB[b] = leak;
        leakTot += leak;
        const v = Math.max(0, m - over * leak);            // music removed (the meter: your voice + the room as it is)
        meterTot += v;
        const vv = Math.max(0, v - NOISE_OVER * noise[b]); // … and the room noise (the speaking decision)
        voiceTot += vv;
        // a band where the music itself just got louder (> 3 dB over its 300 ms average: a new note, a crescendo) is not
        // trusted as voice for that moment — the room's response to a new sound is the least predictable part
        const onset = smRef[b] > 0 && rEff[b] > ONSET_X * smRef[b];
        if (b >= SPEECH_LO && b <= SPEECH_HI && !onset && vv > VOICE_SNR * (leak + noise[b] + 1e-14)) voicedBands += 1;
      }
      // the frame's error = its 80th percentile over the bands. A frame near the usual error, with no voiced band, is
      // "music only": only such frames may raise the coupling, the noise floor or the safety margin. Your voice starting
      // (a frame far above the usual error) teaches nothing, so it can never train the guard to ignore you.
      let fe = 0;
      if (errs.length) { errs.sort((x, y) => x - y); fe = errs[Math.floor(errs.length * 0.8)]; }
      const musicOnly = refOn && (learning || (!wasSpeaking && voicedBands === 0 && fe <= errQ + 4));
      if (refOn && warm >= SMOOTH_S && errs.length >= 4 && musicOnly) errQ += fe > errQ ? Q_STEP * 0.9 : -Q_STEP * 0.1; // running p90
      overDb = Math.max(OVER_MIN_DB, Math.min(OVER_MAX_DB, errQ + 2));
      busy = musicOnly || !refOn ? 0 : busy + dt;
      // pass 3: learn — the coupling (fast in the first 2.5 s, the Record countdown, then slowly; up only on music-only
      // frames, down any time) and the room noise (a slow minimum tracker on the mic band itself)
      for (let b = 0; b < BANDS; b += 1) {
        const m = mic[b] || 0;
        if (rEff[b] > REF_MIN && warm >= SMOOTH_S && informative(b)) {
          const learn = learnR[b];
          // (nobody talks for 4 s without a breath: "voice" that never stops means the coupling is too low — let it rise)
          const rise = learning ? FAST_RISE_DB_S : musicOnly || busy > STUCK_S ? RISE_DB_S : 0;
          if (!(coup[b] >= 0)) coup[b] = learn;
          else if (learn < coup[b]) coup[b] = Math.max(learn, coup[b] * Math.pow(10, -FALL_DB_S * dt / 10));
          else coup[b] = Math.min(learn, coup[b] * Math.pow(10, rise * dt / 10));
        } else if (rEff[b] > REF_MIN && warm >= SMOOTH_S && cMed > 0 && (!(coup[b] >= 0) || coup[b] < cMed / 10 || coup[b] > cMed * 10)) coup[b] = cMed;
        if (!(noise[b] > 0)) noise[b] = m;
        else if (m < noise[b]) noise[b] = Math.max(m, noise[b] * nzDown);
        else if (!refOn ? !wasSpeaking : musicOnly) noise[b] = Math.min(m, noise[b] * nzUp);
      }
      const fraction = !refOn ? 1 : micTot > 0 ? Math.min(1, meterTot / micTot) : 0;
      const lvl = +level || -120;
      const clean = lvl + 10 * Math.log10(Math.max(fraction, 1e-12));
      const voiceLevel = !refOn ? lvl : lvl + 10 * Math.log10(Math.max(micTot > 0 ? voiceTot / micTot : 0, 1e-12));
      // speaking = loud enough, AND above the music + noise in at least 2 of the voice bands (250 Hz–4 kHz), 100 ms running
      // … or the whole frame clearly does not look like the music: its error 6 dB over what music-only frames ever show
      let feSteady = -99;
      if (errsSteady.length >= 4) { errsSteady.sort((x, y) => x - y); feSteady = errsSteady[Math.floor(errsSteady.length * 0.8)]; }
      const offMusic = feSteady > errQ + 6;
      const ok = (voiceLevel > voiceDb || (offMusic && lvl > voiceDb)) && (!refOn || (warm >= QUIET_S && (voicedBands >= MIN_VOICED_BANDS || offMusic)));
      above = ok ? above + 1 : 0;
      last = { fraction, cleanDb: clean, voiceLevelDb: voiceLevel, leakDb: 10 * Math.log10(leakTot + 1e-12), voiceDb: 10 * Math.log10(voiceTot + 1e-12),
        micDb: 10 * Math.log10(micTot + 1e-12), music: refOn, speaking: above >= ON_TICKS, voicedBands, musicOnly,
        marginDb: overDb, lagMs: lag >= 0 ? Math.round(lag * dt * 1000) : null };
      return last;
    }

    return { update, reset, get last() { return last; }, coupling: () => Array.from(coup) };
  }

  const api = { createGuard, bandPowers, BANDS, EDGES, OVER, HIST_MS };
  root.KhordegirVibeEcho = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
