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
let rz = null, rzTried = false, rzUse = null, rzN = 0;
const rzT = { gl: [], bm: [] };   // P13: prep + model ms with each way of making the model's copy (first 24 frames)
let seg = null, seg2 = null, canvas = null, ctx = null, lowMode = "auto", lastLift = null, multi = false, delegate = "CPU", renderer = "";
const FILES = { landscape: "selfie_segmenter_landscape.tflite", square: "selfie_segmenter.tflite", multiclass: "selfie_multiclass_256x256.tflite" };
try { importScripts("lowlight.js"); } catch (_) { /* no lift: the model still runs on the plain frame */ }
try { importScripts("hand-roi.js"); } catch (_) { /* no detail pass */ }
// P13 — the model's copies (256×256 / 256×144 frame, 256×256 hand crop, 128×128 face crop) are made on this worker's own
// WebGL2 context: the camera frame is uploaded once (a GPU copy for a GPU-backed frame) and each copy is a box-filtered
// draw + one small RGBA8 read-back. createImageBitmap(…, {resizeWidth, resizeQuality}) resized on the CPU instead: a
// read-back of the whole 1280×720 frame plus a high-quality CPU scale, paid lazily inside "prep" (the low-light
// read-back) or inside "model" (MediaPipe's own upload) — ≈ 15 ms of the 27 ms Balanced run in the sandbox.
// No WebGL2 here: the old createImageBitmap path.
function makeResizer() {
  try {
    if (!self.OffscreenCanvas) return null;
    const c = new OffscreenCanvas(256, 256), gl = c.getContext("webgl2", { antialias: false, depth: false, stencil: false, premultipliedAlpha: false, preserveDrawingBuffer: false });
    if (!gl) return null;
    const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, "#version 300 es\nvoid main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.0-1.0,0.0,1.0);}"));
    // dst pixel (x, y) — y counted from the framebuffer's first row = the read-back's first row = the picture's top
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, `#version 300 es
precision highp float; uniform sampler2D u_t; uniform vec4 u_r; uniform vec2 u_dst, u_src; uniform int u_k; out vec4 o;
void main(){ vec2 d = gl_FragCoord.xy / u_dst; vec2 fp = u_r.zw / u_dst;             /* footprint in uv */
  vec4 s = vec4(0.0); float n = 0.0;
  for (int j = 0; j < 4; j++) { if (j >= u_k) break; for (int i = 0; i < 4; i++) { if (i >= u_k) break;
    vec2 q = u_r.xy + (gl_FragCoord.xy - 0.5 + (vec2(float(i), float(j)) + 0.5) / float(u_k)) * fp;
    s += texture(u_t, q); n += 1.0; } }
  o = vec4((s / n).rgb, 1.0); }`));
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
    const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const U = { t: gl.getUniformLocation(pr, "u_t"), r: gl.getUniformLocation(pr, "u_r"), dst: gl.getUniformLocation(pr, "u_dst"), k: gl.getUniformLocation(pr, "u_k") };
    const fbs = {}, vao = gl.createVertexArray();
    let fw = 0, fh = 0;
    const R = {
      // the camera frame → this context's texture (once a frame)
      upload(bm) { gl.bindTexture(gl.TEXTURE_2D, tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, bm); fw = bm.width; fh = bm.height; },
      // the box (x, y, w, h in camera px) → an ImageData w2×h2, top row first
      read(x, y, w, h, w2, h2) {
        const key = w2 + "x" + h2; let f = fbs[key];
        if (!f) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w2, h2);
          const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
          f = fbs[key] = { fb, buf: new Uint8Array(w2 * h2 * 4) }; }
        gl.bindFramebuffer(gl.FRAMEBUFFER, f.fb); gl.viewport(0, 0, w2, h2); gl.useProgram(pr); gl.bindVertexArray(vao);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(U.t, 0);
        gl.uniform4f(U.r, x / fw, y / fh, w / fw, h / fh); gl.uniform2f(U.dst, w2, h2);
        // taps per axis: each bilinear tap averages ~2 camera px, so ⌈footprint / 2⌉ (≤ 4) covers the box
        gl.uniform1i(U.k, Math.max(1, Math.min(4, Math.ceil(Math.max(w / w2, h / h2) / 2))));
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const out = new Uint8ClampedArray(w2 * h2 * 4);
        gl.readPixels(0, 0, w2, h2, gl.RGBA, gl.UNSIGNED_BYTE, out);
        return new ImageData(out, w2, h2);
      },
    };
    return R;
  } catch (_) { return null; }
}
// P13 — Best on the GPU delegate: its class masks live in MediaPipe's WebGL textures and every getAsFloat32Array() was a
// separate synchronous float read-back (person, body skin, face skin, and hair when the pockets pass ran: 4 GPU stalls a
// frame, 1 MB). One draw in MediaPipe's own context packs them into one RGBA8 picture (R = person = 1 − background,
// G = body skin, B = face skin, A = hair) and ONE read-back of 256 kB gives all four. MediaPipe's GL state is saved and
// put back around the draw. Any failure → the old float path (the caller checks for null).
const packers = new WeakMap();
function packRead(cm, idx) {
  const m0 = cm[idx[0]];
  if (!m0 || !m0.hasWebGLTexture || !m0.hasWebGLTexture() || !m0.canvas) return null;
  const gl = m0.canvas.getContext("webgl2"); if (!gl) return null;
  const w = m0.width, h = m0.height;
  let P = packers.get(gl);
  if (!P) {
    const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, "#version 300 es\nvoid main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.0-1.0,0.0,1.0);}"));
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, `#version 300 es
precision highp float; uniform highp sampler2D u0, u1, u2, u3; uniform int u_n; out vec4 o;
void main(){ ivec2 p = ivec2(gl_FragCoord.xy);
  o = vec4(1.0 - texelFetch(u0, p, 0).r, u_n > 1 ? texelFetch(u1, p, 0).r : 0.0, u_n > 2 ? texelFetch(u2, p, 0).r : 0.0, u_n > 3 ? texelFetch(u3, p, 0).r : 0.0); }`));
    gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error("pack link");
    P = { pr, vao: gl.createVertexArray(), u: ["u0", "u1", "u2", "u3"].map((k) => gl.getUniformLocation(pr, k)), un: gl.getUniformLocation(pr, "u_n"), fbs: {} };
    packers.set(gl, P);
  }
  const key = w + "x" + h; let f = P.fbs[key];
  // save what MediaPipe may rely on
  const sv = { dfb: gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING), rfb: gl.getParameter(gl.READ_FRAMEBUFFER_BINDING), prog: gl.getParameter(gl.CURRENT_PROGRAM),
    vao: gl.getParameter(gl.VERTEX_ARRAY_BINDING), at: gl.getParameter(gl.ACTIVE_TEXTURE), vp: gl.getParameter(gl.VIEWPORT), tex: [],
    sc: gl.isEnabled(gl.SCISSOR_TEST), bl: gl.isEnabled(gl.BLEND), dt: gl.isEnabled(gl.DEPTH_TEST), cf: gl.isEnabled(gl.CULL_FACE),
    pk: gl.getParameter(gl.PACK_ALIGNMENT), pbo: gl.getParameter(gl.PIXEL_PACK_BUFFER_BINDING) };
  for (let u = 0; u < 4; u++) { gl.activeTexture(gl.TEXTURE0 + u); sv.tex[u] = gl.getParameter(gl.TEXTURE_BINDING_2D); }
  const buf = new Uint8Array(w * h * 4);
  try {
    if (!f) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
      const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      f = P.fbs[key] = { fb, t }; }
    const tx = idx.map((i) => cm[i].getAsWebGLTexture());
    gl.bindFramebuffer(gl.FRAMEBUFFER, f.fb); gl.viewport(0, 0, w, h);
    gl.disable(gl.SCISSOR_TEST); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
    gl.useProgram(P.pr); gl.bindVertexArray(P.vao);
    for (let u = 0; u < 4; u++) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, tx[Math.min(u, tx.length - 1)]); gl.uniform1i(P.u[u], u); }
    gl.uniform1i(P.un, tx.length);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); gl.pixelStorei(gl.PACK_ALIGNMENT, 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  } finally {
    for (let u = 0; u < 4; u++) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, sv.tex[u]); }
    gl.activeTexture(sv.at); gl.useProgram(sv.prog); gl.bindVertexArray(sv.vao);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, sv.dfb); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, sv.rfb);
    gl.viewport(sv.vp[0], sv.vp[1], sv.vp[2], sv.vp[3]); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, sv.pbo); gl.pixelStorei(gl.PACK_ALIGNMENT, sv.pk);
    if (sv.sc) gl.enable(gl.SCISSOR_TEST); if (sv.bl) gl.enable(gl.BLEND); if (sv.dt) gl.enable(gl.DEPTH_TEST); if (sv.cf) gl.enable(gl.CULL_FACE);
  }
  return { buf, w, h };
}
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
      // "force": the GPU delegate even on a software renderer (the harness checks the GPU code path on SwiftShader)
      if (gpuMode === "force") r.ok = true;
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
    const t0 = performance.now(), st = { prep: 0, model: 0, post: 0, face: 0, detail: 0, wait: 0 };
    // P13: how long this frame sat in the worker's queue (behind the face detector or a slow run) before it started
    if (d.t0abs) st.wait = Math.max(0, (performance.timeOrigin || 0) + t0 - d.t0abs);
    const full = d.frame, mw = d.mw || 256, mh = d.mh || 144;
    let out = null, w = mw, h = mh, mask2 = null, roi = null, skin = null, face = null, hair = null;
    let input = null, im = null;
    if (!rzTried && d.glResize !== false) { rzTried = true; rz = makeResizer(); }
    // which way is faster on THIS computer is measured, not guessed: the first 24 frames alternate, then the faster
    // median (prep + model: a lazy CPU resize shows up inside the model step) is kept
    const useGl = !!rz && d.glResize !== false && (rzUse != null ? rzUse : (rzN & 1) === 0);
    if (useGl) { try { rz.upload(full); im = rz.read(0, 0, full.width, full.height, mw, mh); input = im; } catch (_) { im = null; input = null; } }
    if (!input) try { input = await createImageBitmap(full, { resizeWidth: mw, resizeHeight: mh, resizeQuality: "high" }); } catch (_) { input = null; }
    let lifted = false, px = im ? im.data : null;
    // dark frame (phone lamp off): lift the model's copy to a normal exposure first (lowlight.js) — P13: on the GL copy
    // in place (no canvas, no second read-back)
    if (im && self.KhLowLight && lowMode !== "off") {
      try { lastLift = self.KhLowLight.enhance(im, d.lowlight || lowMode, multi ? 0.6 : 0.35); lifted = !!lastLift.lifted; } catch (_) { /* the plain copy */ }
    } else if (input && !im && self.KhLowLight && self.OffscreenCanvas && lowMode !== "off") {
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
      if (input) seg.segmentForVideo(lifted && !im ? canvas : input, d.ts, (r) => {
        const cm = r && r.confidenceMasks, m = cm && (multi ? cm[0] : cm[cm.length - 1]);
        if (!m) return;
        let pk = null;
        if (multi && cm.length > 3 && d.pack !== false) { try { pk = packRead(cm, [0, 2, 3, 1]); } catch (_) { pk = null; } }
        if (pk) {   // P13: one RGBA8 read-back for person, skin, face, hair
          const b = pk.buf, n = pk.w * pk.h; w = pk.w; h = pk.h;
          out = new Uint8Array(n); skin = new Float32Array(n); face = new Float32Array(n); hair = new Float32Array(n);
          for (let i = 0, k = 0; i < n; i++, k += 4) { out[i] = b[k]; skin[i] = b[k + 1] / 255; face[i] = b[k + 2] / 255; hair[i] = b[k + 3] / 255; }
          st.pack = 1;
        } else {
        const f = m.getAsFloat32Array(); w = m.width || w; h = m.height || h;
        out = new Uint8Array(f.length);
        if (multi) for (let i = 0; i < f.length; i++) out[i] = (1 - f[i]) * 255;   // person = not background
        else for (let i = 0; i < f.length; i++) out[i] = f[i] * 255;
        if (multi && cm.length > 2 && cm[2]) skin = cm[2].getAsFloat32Array().slice();   // class 2 = body skin (hands, arms)
        if (multi && cm.length > 3 && cm[3]) face = cm[3].getAsFloat32Array().slice();   // class 3 = face skin
        }
        const t2 = performance.now(); st.model = t2 - t1;
        if (multi && self.KhHandRoi) self.KhHandRoi.islands(out, skin, face, w, h);
        const pre = fOval ? out.slice() : null;
        // P12: with the body-skin class, the pockets pass runs only when a hand / arm is in the picture (a pocket is
        // closed in by his hand)
        let handIn = !multi || !skin;
        if (!handIn) { let c = 0; for (let i = 0; i < skin.length; i++) if (skin[i] > 0.5 && (!face || face[i] < 0.5)) { if (++c >= 24) { handIn = true; break; } } }
        // class 1 = hair: read back from the GPU only when the pockets pass needs it
        if (handIn && !hair && multi && cm.length > 1 && cm[1]) hair = cm[1].getAsFloat32Array().slice();
        const hairP = handIn ? hair : null;
        if (handIn && getPx() && self.KhHandRoi && w === mw && h === mh) self.KhHandRoi.pockets(out, px, w, h, skin, face, lifted, hairP, fdet ? fOval : undefined);
        if (self.KhHandRoi && fOval) self.KhHandRoi.faceGuard(out, w, h, fOval, pre);
        st.post = performance.now() - t2;
      });
    } catch (e) { out = null; }
    if (out) lastOut = out.slice();
    if (rz && rzUse == null && out) {
      rzT[im ? "gl" : "bm"].push(st.prep + st.model);
      if (++rzN >= 24) { const md = (v) => v.slice().sort((a, b) => a - b)[v.length >> 1]; rzUse = rzT.gl.length > 4 && rzT.bm.length > 4 ? md(rzT.gl) < md(rzT.bm) : !!im; }
    }
    st.gl = im ? 1 : 0;
    const t3 = performance.now();
    // the detail pass on the raised hand (not on a lifted dark frame: a dim crop with no face in it fools the model)
    // P12: a detail pass that costs more than 8 ms a frame (median of 15) is switched off — Best without it beats
    // Balanced, and a 79 ms Best was dropped to Balanced on the owner's PC
    // P13: on a lifted (dim) frame too when detailDim is on — the crop gets the FULL frame's levels (lowlight.js apply), not
    // its own (P10's own-levels crop drew a fat halo round the fingers)
    const dimOk = lifted && d.detailDim === true && lastLift && lastLift.lut && self.KhLowLight;
    if (out && skin && seg2 && d.roi !== false && (!lifted || dimOk) && !detailOff && self.KhHandRoi) {
      const box = self.KhHandRoi.find(skin, out, w, h, full.width, full.height, face);
      if (box) {
        try {
          let cr = im ? rz.read(box.x, box.y, box.s, box.s, 256, 256) : await createImageBitmap(full, box.x, box.y, box.s, box.s, { resizeWidth: 256, resizeHeight: 256, resizeQuality: "medium" });
          if (dimOk) {
            if (!cr.data) { const oc = new OffscreenCanvas(256, 256), og = oc.getContext("2d", { willReadFrequently: true }); og.drawImage(cr, 0, 0); cr.close(); cr = og.getImageData(0, 0, 256, 256); }
            self.KhLowLight.apply(cr, lastLift.lut);
          }
          const r2 = seg2.segment(cr);
          const cm = r2 && r2.confidenceMasks;
          let pk2 = null;
          if (cm && cm[0] && d.pack !== false) { try { pk2 = packRead(cm, [0]); } catch (_) { pk2 = null; } }
          if (pk2) { const b = pk2.buf, n = pk2.w * pk2.h; mask2 = new Uint8Array(n); for (let i = 0; i < n; i++) mask2[i] = b[i * 4];
            roi = [box.x / full.width, box.y / full.height, box.s / full.width, box.s / full.height]; }
          else if (cm && cm[0]) {
            const f = cm[0].getAsFloat32Array(); mask2 = new Uint8Array(f.length);
            for (let i = 0; i < f.length; i++) mask2[i] = (1 - f[i]) * 255;
            roi = [box.x / full.width, box.y / full.height, box.s / full.width, box.s / full.height];
          }
          try { if (r2 && r2.close) r2.close(); } catch (_) {}
          if (cr.close) cr.close();
        } catch (_) { mask2 = null; roi = null; }
      }
    }
    if (mask2) { st.detail = performance.now() - t3; detailMs.push(st.detail); if (detailMs.length > 15) detailMs.shift();
      if (detailMs.length >= 15) { const m = detailMs.slice().sort((a, b) => a - b)[7]; if (m > 8) detailOff = true; } }
    try { if (input && input.close) input.close(); } catch (_) {}
    const tr = [full]; if (out) tr.push(out.buffer); if (mask2) tr.push(mask2.buffer);
    // P12: every 4th frame a 128×128 crop round the top of this mask goes to the face detector — after the post below
    let fb = null, fcr = null;
    if (fdet && self.KhHandRoi && fN++ % 4 === 0) {
      try { fcr = self.KhHandRoi.faceCrop(lastOut, mw, mh, full.width, full.height);
        fb = im ? rz.read(fcr[0], fcr[1], fcr[2], fcr[2], 128, 128) : await createImageBitmap(full, fcr[0], fcr[1], fcr[2], fcr[2], { resizeWidth: 128, resizeHeight: 128, resizeQuality: "medium" }); } catch (_) { fb = null; }
    }
    const fw = full.width, fh = full.height;
    st.face = lastFaceMs;
    for (const k in st) st[k] = +st[k].toFixed(1);
    self.postMessage({ mask: out, w, h, mask2, roi, frame: full, ms: performance.now() - t0, lift: lastLift, delegate, steps: st, face: fOval ? [fOval.cx, fOval.cy, fOval.rx, fOval.ry] : null, detailOff }, tr);
    if (fb) {
      const tf = performance.now();
      try { const ov = self.KhHandRoi.faceOval(self.KhHandRoi.bestFace(fdet.detect(fb), 128), fcr, fw, fh); if (ov) { fOval = ov; fAge = 0; } } catch (_) { /* no face this time */ }
      try { if (fb.close) fb.close(); } catch (_) {}
      lastFaceMs = performance.now() - tf;
    }
  }
};
