/* Presenter Studio — low-light lift for the person model. MediaPipe's selfie segmenter was trained on normally lit
   faces: on a dark-room frame (the phone lamp off) it misses shoulders and dark hair. Before the 256×144 copy goes to
   the model, a dim frame gets auto levels (1st → 99.5th percentile) and a gamma that brings its median to a normal
   exposure. Only the model's copy is lifted — the cutout itself keys the real picture.

   KhLowLight.enhance(ImageData, mode = "auto"|"on"|"off", minGamma = 0.35) → {lifted, gain, gamma, median}  (in place)
   (the multiclass model gets a gentler lift, minGamma 0.6: a 0.35 gamma lifted the dark room's sensor noise into grey
   "person" fog it took for a second body — P9)
   Loaded by the segmenter worker (importScripts) and by segmenter.js on the main thread. */
(function (root) {
  "use strict";
  const lut = new Uint8ClampedArray(256);
  function enhance(img, mode, minGamma) {
    const d = img.data, n = d.length >> 2;
    if (mode === "off" || !n) return { lifted: false };
    const hist = new Uint32Array(256);
    for (let k = 0; k < d.length; k += 4) hist[(d[k] * 77 + d[k + 1] * 150 + d[k + 2] * 29) >> 8] += 1;
    const pct = (p) => { let acc = 0; const want = p * n; for (let i = 0; i < 256; i++) { acc += hist[i]; if (acc >= want) return i; } return 255; };
    const lo = pct(0.01), hi = Math.max(lo + 8, pct(0.995)), med = pct(0.5);
    if (mode !== "on" && med > 0.30 * 255) return { lifted: false, median: med / 255 };   // a normally lit frame stays as it is
    const mn = Math.max(0.02, Math.min(0.98, (med - lo) / (hi - lo)));
    const gamma = Math.max(minGamma || 0.35, Math.min(1, Math.log(0.42) / Math.log(mn)));      // the median lands near 0.42
    const top = 0.96;
    for (let i = 0; i < 256; i++) { const t = Math.max(0, Math.min(1, (i - lo) / (hi - lo))); lut[i] = Math.round(Math.pow(t, gamma) * top * 255); }
    for (let k = 0; k < d.length; k += 4) { d[k] = lut[d[k]]; d[k + 1] = lut[d[k + 1]]; d[k + 2] = lut[d[k + 2]]; }
    return { lifted: true, lut: Uint8ClampedArray.from(lut), gain: +(top * 255 / (hi - lo)).toFixed(2), gamma: +gamma.toFixed(2), median: med / 255 };
  }
  // the same lift on another copy of the same frame (the hand crop of the detail pass): the full frame's levels
  function apply(img, lt) { const d = img.data; for (let k = 0; k < d.length; k += 4) { d[k] = lt[d[k]]; d[k + 1] = lt[d[k + 1]]; d[k + 2] = lt[d[k + 2]]; } }
  const API = { enhance, apply };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  root.KhLowLight = API;
})(typeof self !== "undefined" ? self : typeof window !== "undefined" ? window : globalThis);
