/* Presenter Studio — the person model off the page's main thread (classic worker + dynamic import), so the stage's own animation
   never waits for it. Messages: {init, base} → {ready}|{error} · {frame: ImageBitmap 256×144, ts, lowlight?} → {mask: Uint8Array, w, h, ms, lift}
   A dim frame is lifted (lowlight.js: auto levels + gamma) before the model sees it. */
let seg = null, canvas = null, ctx = null, lowMode = "auto", lastLift = null;
try { importScripts("lowlight.js"); } catch (_) { /* no lift: the model still runs on the plain frame */ }
self.onmessage = async (ev) => {
  const d = ev.data || {};
  if (d.lowlight) lowMode = d.lowlight;
  if (d.init) {
    try {
      const base = String(d.base || "/vendor/mediapipe").replace(/\/+$/, "");
      const mod = await import(base + "/vision_bundle.mjs");
      seg = await mod.ImageSegmenter.createFromOptions({ wasmLoaderPath: base + "/wasm/vision_wasm_internal.js", wasmBinaryPath: base + "/wasm/vision_wasm_internal.wasm" }, {
        baseOptions: { modelAssetPath: base + "/selfie_segmenter_landscape.tflite", delegate: "CPU" },
        runningMode: "VIDEO", outputCategoryMask: false, outputConfidenceMasks: true });
      self.postMessage({ ready: true });
    } catch (e) { self.postMessage({ error: String((e && e.message) || e) }); }
    return;
  }
  if (d.frame && seg) {
    const t0 = performance.now();
    let out = null, w = 256, h = 144;
    let input = d.frame;
    // dark frame (phone lamp off): lift the model's copy to a normal exposure first (lowlight.js)
    if (self.KhLowLight && self.OffscreenCanvas && lowMode !== "off") {
      try {
        if (!canvas || canvas.width !== d.frame.width || canvas.height !== d.frame.height) { canvas = new OffscreenCanvas(d.frame.width, d.frame.height); ctx = canvas.getContext("2d", { willReadFrequently: true }); }
        ctx.drawImage(d.frame, 0, 0);
        const im = ctx.getImageData(0, 0, canvas.width, canvas.height);
        lastLift = self.KhLowLight.enhance(im, d.lowlight || lowMode);
        if (lastLift.lifted) { ctx.putImageData(im, 0, 0); input = canvas; }
      } catch (_) { input = d.frame; }
    }
    try {
      seg.segmentForVideo(input, d.ts, (r) => {
        const m = r && r.confidenceMasks && r.confidenceMasks[0];
        if (!m) return;
        const f = m.getAsFloat32Array(); w = m.width || w; h = m.height || h;
        out = new Uint8Array(f.length);
        for (let i = 0; i < f.length; i++) out[i] = f[i] * 255;
      });
    } catch (e) { out = null; }
    try { d.frame.close(); } catch (_) {}
    self.postMessage({ mask: out, w, h, ms: performance.now() - t0, lift: lastLift }, out ? [out.buffer] : []);
  }
};
