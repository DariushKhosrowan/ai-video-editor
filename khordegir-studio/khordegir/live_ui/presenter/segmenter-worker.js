/* Presenter Studio — the person model off the page's main thread (classic worker + dynamic import), so the stage's own animation
   never waits for it. Messages:
     {init, base, model, gpu: "auto"|"require"|"off"} → {ready, delegate: "GPU"|"CPU", renderer} | {error}
     {frame: ImageBitmap (the FULL camera frame, transferred), ts, mw, mh, lowlight?, roi?}
       → {mask: Uint8Array mw×mh, w, h, mask2?: Uint8Array 256×256, roi?: [x, y, w, h] (0..1 of the frame), frame (handed back), ms, lift}
   The worker makes the model's copy itself (one full-resolution copy per frame on the page, none here), and hands the full
   frame back with its mask: the stage composites THAT frame (P8 sync). A dim frame is lifted (lowlight.js) for the model.
   P9 — hand detail pass: with the multiclass model the body-skin class says where his hands are; the raised hand gets a
   second run of the model on a square crop round it (≈1.3 camera px a model texel instead of 5), so fingers, the gaps
   between them and the knuckle line come out of the model itself instead of a 256×256 blob the filters cannot open. */
let fdet = null, fOval = null, fAge = 99, fN = 0, lastFaceMs = 0, lastOut = null, detailMs = [], detailOff = false;
let seg = null, seg2 = null, canvas = null, ctx = null, lowMode = "auto", lastLift = null, multi = false, delegate = "CPU", renderer = "";
const FILES = { landscape: "selfie_segmenter_landscape.tflite", square: "selfie_segmenter.tflite", multiclass: "selfie_multiclass_256x256.tflite" };
try { importScripts("lowlight.js"); } catch (_) { /* no lift: the model still runs on the plain frame */ }
try { importScripts("hand-roi.js"); } catch (_) { /* no detail pass */ }
// a real GPU behind WebGL? SwiftShader / llvmpipe (Linux hybrid graphics on the wrong GPU, no driver) is slower than wasm SIMD
function glRenderer() {
  try {
    const c = new OffscreenCanvas(4, 4), gl = c.getContext("webgl2");
    if (!gl) return { ok: false, name: "no WebGL2" };
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    const name = String(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER) || "");
    return { ok: !/swiftshader|llvmpipe|software|softpipe|basic render/i.test(name), name };
  } catch (e) { return { ok: false, name: String(e && e.message || e) }; }
}
self.onmessage = async (ev) => {
  const d = ev.data || {};
  if (d.lowlight) lowMode = d.lowlight;
  if (d.init) {
    try {
      const base = String(d.base || "/vendor/mediapipe").replace(/\/+$/, "");
      const mod = await import(base + "/vision_bundle.mjs");
      multi = d.model === "multiclass";
      const r = self.OffscreenCanvas ? glRenderer() : { ok: false, name: "no OffscreenCanvas" };
      renderer = r.name;
      const gpuMode = d.gpu || (multi ? "auto" : "off");
      if (gpuMode === "require" && !r.ok) { self.postMessage({ error: "no-gpu", renderer }); return; }
      delegate = gpuMode !== "off" && r.ok ? "GPU" : "CPU";
      const files = { wasmLoaderPath: base + "/wasm/vision_wasm_internal.js", wasmBinaryPath: base + "/wasm/vision_wasm_internal.wasm" };
      const opts = (mode) => ({ baseOptions: { modelAssetPath: base + "/" + (FILES[d.model] || FILES.landscape), delegate },
        runningMode: mode, outputCategoryMask: false, outputConfidenceMasks: true });
      seg = await mod.ImageSegmenter.createFromOptions(files, opts("VIDEO"));
      // the detail pass: a second instance in IMAGE mode (crops jump around: no video smoothing between them)
      if (multi && self.KhHandRoi) { try { seg2 = await mod.ImageSegmenter.createFromOptions(files, opts("IMAGE")); } catch (_) { seg2 = null; } }
      // P12: his face (BlazeFace short range, CPU: 128×128, ≈ 1 ms; every 4th frame) — no step may cut into it
      if (self.KhHandRoi && mod.FaceDetector) { try { fdet = await mod.FaceDetector.createFromOptions(files, { baseOptions: { modelAssetPath: base + "/blaze_face_short_range.tflite", delegate: "CPU" }, runningMode: "IMAGE", minDetectionConfidence: 0.5 }); } catch (_) { fdet = null; } }
      self.postMessage({ ready: true, delegate, renderer, detail: !!seg2, face: !!fdet });
    } catch (e) { self.postMessage({ error: String((e && e.message) || e) }); }
    return;
  }
  if (d.frame && seg) {
    const t0 = performance.now(), st = { prep: 0, model: 0, post: 0, face: 0, detail: 0 };
    const full = d.frame, mw = d.mw || 256, mh = d.mh || 144;
    let out = null, w = mw, h = mh, mask2 = null, roi = null, skin = null, face = null, hair = null;
    let input = null;
    try { input = await createImageBitmap(full, { resizeWidth: mw, resizeHeight: mh, resizeQuality: "high" }); } catch (_) { input = null; }
    let lifted = false, px = null;
    // dark frame (phone lamp off): lift the model's copy to a normal exposure first (lowlight.js)
    if (input && self.KhLowLight && self.OffscreenCanvas && lowMode !== "off") {
      try {
        if (!canvas || canvas.width !== mw || canvas.height !== mh) { canvas = new OffscreenCanvas(mw, mh); ctx = canvas.getContext("2d", { willReadFrequently: true }); }
        ctx.drawImage(input, 0, 0);
        const im = ctx.getImageData(0, 0, mw, mh);
        lastLift = self.KhLowLight.enhance(im, d.lowlight || lowMode, multi ? 0.6 : 0.35);
        if (lastLift.lifted) { ctx.putImageData(im, 0, 0); lifted = true; }
        px = im.data;
      } catch (_) { /* the plain copy */ }
    }
    // P11: the model's copy's colours for the enclosed-pocket test (hand-roi.js pockets) — P12: read back only when the
    // pass runs (Best: only with a hand in the picture), not on every frame
    const getPx = () => {
      if (px || !input || !self.KhHandRoi || !self.OffscreenCanvas || d.pockets === false) return px;
      try {
        if (!canvas || canvas.width !== mw || canvas.height !== mh) { canvas = new OffscreenCanvas(mw, mh); ctx = canvas.getContext("2d", { willReadFrequently: true }); }
        ctx.drawImage(input, 0, 0); px = ctx.getImageData(0, 0, mw, mh).data;
      } catch (_) { px = null; }
      return px;
    };
    // P12: the face oval found on an earlier frame (the detector runs AFTER the result is posted: off the
    // camera→picture path); ≈ 0.4 s without his face: no guard
    let t1 = performance.now(); st.prep = t1 - t0;
    if (fdet) { fAge += 1; if (fAge > 12) fOval = null; }
    try {
      if (input) seg.segmentForVideo(lifted ? canvas : input, d.ts, (r) => {
        const cm = r && r.confidenceMasks, m = cm && (multi ? cm[0] : cm[cm.length - 1]);
        if (!m) return;
        const f = m.getAsFloat32Array(); w = m.width || w; h = m.height || h;
        out = new Uint8Array(f.length);
        if (multi) for (let i = 0; i < f.length; i++) out[i] = (1 - f[i]) * 255;   // person = not background
        else for (let i = 0; i < f.length; i++) out[i] = f[i] * 255;
        if (multi && cm.length > 2 && cm[2]) skin = cm[2].getAsFloat32Array().slice();   // class 2 = body skin (hands, arms)
        if (multi && cm.length > 3 && cm[3]) face = cm[3].getAsFloat32Array().slice();   // class 3 = face skin
        const t2 = performance.now(); st.model = t2 - t1;
        if (multi && self.KhHandRoi) self.KhHandRoi.islands(out, skin, face, w, h);
        const pre = fOval ? out.slice() : null;
        // P12: with the body-skin class, the pockets pass runs only when a hand / arm is in the picture (a pocket is
        // closed in by his hand)
        let handIn = !multi || !skin;
        if (!handIn) { let c = 0; for (let i = 0; i < skin.length; i++) if (skin[i] > 0.5 && (!face || face[i] < 0.5)) { if (++c >= 24) { handIn = true; break; } } }
        // class 1 = hair: read back from the GPU only when the pockets pass needs it
        if (handIn && multi && cm.length > 1 && cm[1]) hair = cm[1].getAsFloat32Array().slice();
        if (handIn && getPx() && self.KhHandRoi && w === mw && h === mh) self.KhHandRoi.pockets(out, px, w, h, skin, face, lifted, hair, fdet ? fOval : undefined);
        if (self.KhHandRoi && fOval) self.KhHandRoi.faceGuard(out, w, h, fOval, pre);
        st.post = performance.now() - t2;
      });
    } catch (e) { out = null; }
    if (out) lastOut = out.slice();
    const t3 = performance.now();
    // the detail pass on the raised hand (not on a lifted dark frame: a dim crop with no face in it fools the model)
    // P12: a detail pass that costs more than 8 ms a frame (median of 15) is switched off — Best without it beats
    // Balanced, and a 79 ms Best was dropped to Balanced on the owner's PC
    if (out && skin && seg2 && d.roi !== false && !lifted && !detailOff && self.KhHandRoi) {
      const box = self.KhHandRoi.find(skin, out, w, h, full.width, full.height, face);
      if (box) {
        try {
          const cr = await createImageBitmap(full, box.x, box.y, box.s, box.s, { resizeWidth: 256, resizeHeight: 256, resizeQuality: "medium" });
          const r2 = seg2.segment(cr);
          const cm = r2 && r2.confidenceMasks;
          if (cm && cm[0]) {
            const f = cm[0].getAsFloat32Array(); mask2 = new Uint8Array(f.length);
            for (let i = 0; i < f.length; i++) mask2[i] = (1 - f[i]) * 255;
            roi = [box.x / full.width, box.y / full.height, box.s / full.width, box.s / full.height];
          }
          try { if (r2 && r2.close) r2.close(); } catch (_) {}
          cr.close();
        } catch (_) { mask2 = null; roi = null; }
      }
    }
    if (mask2) { st.detail = performance.now() - t3; detailMs.push(st.detail); if (detailMs.length > 15) detailMs.shift();
      if (detailMs.length >= 15) { const m = detailMs.slice().sort((a, b) => a - b)[7]; if (m > 8) detailOff = true; } }
    try { if (input) input.close(); } catch (_) {}
    const tr = [full]; if (out) tr.push(out.buffer); if (mask2) tr.push(mask2.buffer);
    // P12: every 4th frame a 128×128 crop round the top of this mask goes to the face detector — after the post below
    let fb = null, fcr = null;
    if (fdet && self.KhHandRoi && fN++ % 4 === 0) {
      try { fcr = self.KhHandRoi.faceCrop(lastOut, mw, mh, full.width, full.height);
        fb = await createImageBitmap(full, fcr[0], fcr[1], fcr[2], fcr[2], { resizeWidth: 128, resizeHeight: 128, resizeQuality: "medium" }); } catch (_) { fb = null; }
    }
    const fw = full.width, fh = full.height;
    st.face = lastFaceMs;
    for (const k in st) st[k] = +st[k].toFixed(1);
    self.postMessage({ mask: out, w, h, mask2, roi, frame: full, ms: performance.now() - t0, lift: lastLift, delegate, steps: st, face: fOval ? [fOval.cx, fOval.cy, fOval.rx, fOval.ry] : null, detailOff }, tr);
    if (fb) {
      const tf = performance.now();
      try { const ov = self.KhHandRoi.faceOval(self.KhHandRoi.bestFace(fdet.detect(fb), 128), fcr, fw, fh); if (ov) { fOval = ov; fAge = 0; } } catch (_) { /* no face this time */ }
      try { fb.close(); } catch (_) {}
      lastFaceMs = performance.now() - tf;
    }
  }
};
