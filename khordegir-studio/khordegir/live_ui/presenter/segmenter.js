/* Presenter Studio — person mask for the live cutout: MediaPipe Image Segmenter, vendored in khordegir/vendor/mediapipe
   (Apache-2.0) so it works offline. When it cannot load, the cutout keeps working with the room key alone.

   const seg = await KhSegmenter.create({ base: "/vendor/mediapipe", model: "auto"|"multiclass"|"square"|"landscape" })  → null when unavailable
   seg.run(video|canvas, timestampMs) → { data: Uint8Array(mw*mh), w, h, frame?, data2?, roi? } | null (the newest result, once)
   seg.onresult = (m) => …   (worker: called the moment a result lands — the stage composites it at once, P9)

   P9 — lag: the worker gets the FULL frame (one copy on the page, transferred, handed back with the mask), makes the
   model's copy itself, and the next camera frame goes out the moment a result lands (no waiting for the next animation
   tick). "auto" = the multiclass model (Best) on a real GPU, else the square one (P11; P10 had made it square). The multiclass model adds the hand detail pass (hand-roi.js): data2 = a 256×256 mask of the crop roi. */
(function (root) {
  "use strict";
  const MW = 256, MH = 144;
  // the person models (vendored in khordegir/vendor/mediapipe, Apache-2.0, sha256 in vendor/mediapipe/MODELS.md):
  //   landscape  — selfie segmenter 256×144 (Fast: ~2–5 ms on the CPU; Low power)
  //   square     — selfie segmenter 256×256 (Balanced: 1.8× the rows on 16:9; the default without a GPU)
  //   multiclass — selfie multiclass 256×256 (Best: hair / skin / clothes classes, the hand–head gap and fingers apart;
  //                the default on a real GPU, + the hand detail pass)
  const MODELS = { landscape: { file: "selfie_segmenter_landscape.tflite", w: 256, h: 144 }, square: { file: "selfie_segmenter.tflite", w: 256, h: 256 },
    multiclass: { file: "selfie_multiclass_256x256.tflite", w: 256, h: 256, multi: true } };
  const pick = (m) => MODELS[m] || MODELS.landscape;
  const now = () => (root.performance ? performance.now() : Date.now());
  class KhSegmenterWorker {
    static create(base, url, model, gpu) {
      return new Promise((resolve) => {
        let w;
        // a classic worker: MediaPipe's wasm loader needs importScripts (missing in module workers); import() still works
        try { w = new Worker(url); } catch (_) { resolve(null); return; }
        const to = setTimeout(() => { try { w.terminate(); } catch (_) {} resolve(null); }, 15000);
        w.onmessage = (ev) => {
          const d = ev.data || {};
          if (d.ready) { clearTimeout(to); const k = new KhSegmenterWorker(w); k.delegate = d.delegate || "CPU"; k.renderer = d.renderer || ""; k.detail = !!d.detail; k.faceOn = !!d.face; resolve(k); }
          else if (d.error) { clearTimeout(to); try { w.terminate(); } catch (_) {} KhSegmenter.lastError = d.error; KhSegmenter.lastRenderer = d.renderer || ""; resolve(null); }
        };
        w.onerror = () => { clearTimeout(to); resolve(null); };
        w.postMessage({ init: true, base, model: model || "landscape", gpu: gpu || "auto" });
      });
    }
    constructor(w) {
      this.w = w; this.busy = false; this.ms = 0; this.last = -1; this.latest = null; this.worker = true; this.mw = MW; this.mh = MH;
      this.lowlight = "auto"; this.lift = null; this.want = null; this.onresult = null; this.lat = 0; this.n = 0; this.roiOn = true;
      this.hist = []; this.steps = null;   // P12: the last 45 frames' ms (a sustained median, not one spike, decides) · ms by step
      w.onmessage = (ev) => {
        const d = ev.data || {}; this.busy = false;
        const t0 = this.sentAt;
        if (d.mask) {
          if (this.latest && this.latest.frame && this.latest.frame !== d.frame) this.latest.frame.close();
          this.latest = { data: d.mask, w: d.w, h: d.h, frame: d.frame || null, data2: d.mask2 || null, roi: d.roi || null, cap: this.capAt, sent: t0, model: this.model === "multiclass" ? "multiclass" : "", face: d.face || null };
        } else if (d.frame) d.frame.close();
        if (d.ms) { this.ms = this.n ? this.ms * 0.8 + d.ms * 0.2 : d.ms; this.n += 1; this.hist.push(d.ms); if (this.hist.length > 45) this.hist.shift(); }
        if (d.steps) { this.steps = d.steps; if (this.copyMs != null) this.steps.copy = +this.copyMs.toFixed(1); }
        if (d.detailOff && this.detail) { this.detail = false; this.detailOff = true; }
        if (t0 != null) this.lat = this.lat ? this.lat * 0.8 + (now() - t0) * 0.2 : now() - t0;   // send → result
        if (d.lift) this.lift = d.lift;
        // a camera frame came while the model was busy: the newest one goes out now, not at the next tick
        const nx = this.want; this.want = null;
        if (nx) this._send(nx.src, nx.ts, nx.cap);
        if (this.latest && this.onresult) { const m = this.latest; this.latest = null; try { this.onresult(m); } catch (_) {} }
      };
    }
    _send(src, ts, cap) {
      if (!root.createImageBitmap) return;
      this.busy = true;
      const t = Math.max(this.last + 1, Math.round(ts == null ? now() : ts)); this.last = t;
      this.sentAt = now(); this.capAt = cap == null ? this.sentAt : cap;
      // one full-resolution copy of the camera frame (the composite's picture); the worker resizes it for the model and
      // hands it back with the mask — no second copy, no pixel read-back on this thread
      const tb = now();
      // P13: copyMs = the page's copy of the camera frame; t0abs lets the worker say how long the frame waited in its queue
      createImageBitmap(src).then((full) => { this.copyMs = now() - tb; this.w.postMessage({ frame: full, ts: t, mw: this.mw, mh: this.mh, lowlight: this.lowlight, roi: this.roiOn, pack: this.packOn !== false, glResize: this.glResize, detailDim: this.detailDim !== false, t0abs: (root.performance && performance.timeOrigin || 0) + now() }, [full]); })
        .catch(() => { this.busy = false; });
    }
    // non-blocking: sends this frame when the worker is free (else the newest frame goes out when it frees up) and returns
    // the newest result not yet handed to onresult, TOGETHER with the full-resolution frame it was made from. The caller
    // composites that frame, never the newer video frame (docs/camera-cutout.md P8).
    run(src, ts, cap) {
      if (!this.busy) this._send(src, ts, cap);
      else this.want = { src, ts, cap };
      const m = this.latest; this.latest = null; return m;
    }
    // the median of the last 45 frames (ms), or 0 before there are 45
    medianMs() { const h = this.hist; if (h.length < 45) return 0; return h.slice().sort((a, b) => a - b)[22]; }
    close() { try { this.w.terminate(); } catch (_) {} if (this.latest && this.latest.frame) this.latest.frame.close(); this.latest = null; this.want = null; }
  }
  class KhSegmenter {
    static async create(opts) {
      opts = opts || {};
      const base = (opts.base || "/vendor/mediapipe").replace(/\/+$/, "");
      if (!root.KhLowLight && root.document) {   // the low-light lift for the main-thread path (the worker imports its own)
        await new Promise((r) => { const sc = document.createElement("script"); sc.src = (opts.lowlightUrl || "/live_ui/presenter/lowlight.js"); sc.onload = r; sc.onerror = r; document.head.appendChild(sc); });
      }
      if (!root.KhHandRoi && root.document && opts.roi !== false) {
        await new Promise((r) => { const sc = document.createElement("script"); sc.src = (opts.handRoiUrl || "/live_ui/presenter/hand-roi.js"); sc.onload = r; sc.onerror = r; document.head.appendChild(sc); });
      }
      const auto = !opts.model || opts.model === "auto";
      if (opts.worker !== false && root.Worker) {
        const url = opts.workerUrl || "/live_ui/presenter/segmenter-worker.js";
        // auto (P11): the multiclass model (Best) on a real GPU, else the square one (Balanced) on the CPU. P10 had made
        // Auto = Balanced because Best missed the grey-room gate (0.9833); P11's 0.4 cut for Best passes it (0.9852).
        // presenter-layer.js still drops an Auto Best that takes > 30 ms a frame back to Balanced.
        if (auto) {
          const wk = await KhSegmenterWorker.create(base, url, "multiclass", "require");
          if (wk) { wk.mw = 256; wk.mh = 256; wk.model = "multiclass"; wk.auto = true; return wk; }
          const ws = await KhSegmenterWorker.create(base, url, "square", "off");
          if (ws) { ws.mw = 256; ws.mh = 256; ws.model = "square"; ws.auto = true; ws.noGpu = KhSegmenter.lastRenderer || "no GPU"; return ws; }
        } else {
          const md = pick(opts.model);
          const wk = await KhSegmenterWorker.create(base, url, opts.model, opts.gpu === false ? "off" : opts.gpu === "force" ? "force" : "auto");
          if (wk) { wk.mw = md.w; wk.mh = md.h; wk.model = opts.model || "landscape"; return wk; }
        }
      }
      const model = auto ? (opts.gpu === false ? "square" : "multiclass") : opts.model;
      const md = pick(model);
      try {
        const mod = await import(base + "/vision_bundle.mjs");
        const fileset = { wasmLoaderPath: base + "/wasm/vision_wasm_internal.js", wasmBinaryPath: base + "/wasm/vision_wasm_internal.wasm" };
        const o = (mode) => ({ baseOptions: { modelAssetPath: base + "/" + md.file, delegate: md.multi && opts.gpu !== false ? "GPU" : "CPU" },
          runningMode: mode, outputCategoryMask: false, outputConfidenceMasks: true });
        const seg = await mod.ImageSegmenter.createFromOptions(fileset, o("VIDEO"));
        let seg2 = null;
        if (md.multi && root.KhHandRoi && opts.roi !== false) { try { seg2 = await mod.ImageSegmenter.createFromOptions(fileset, o("IMAGE")); } catch (_) { seg2 = null; } }
        let fd = null;   // P12: his face (BlazeFace short range, CPU)
        if (root.KhHandRoi && mod.FaceDetector) { try { fd = await mod.FaceDetector.createFromOptions(fileset, { baseOptions: { modelAssetPath: base + "/blaze_face_short_range.tflite", delegate: "CPU" }, runningMode: "IMAGE", minDetectionConfidence: 0.5 }); } catch (_) { fd = null; } }
        const k = new KhSegmenter(seg, md, seg2); k.model = model || "landscape"; k.fd = fd; k.faceOn = !!fd; return k;
      } catch (e) {
        root.console && console.warn("presenter: person model unavailable — white-wall key only", e);
        KhSegmenter.lastError = String(e && e.message || e);
        return null;
      }
    }
    constructor(seg, md, seg2) {
      md = md || MODELS.landscape;
      this.seg = seg; this.seg2 = seg2 || null; this.detail = !!seg2; this.last = -1; this.ms = 0; this.md = md; this.mw = md.w; this.mh = md.h;
      this.small = document.createElement("canvas"); this.small.width = md.w; this.small.height = md.h;
      this.g = this.small.getContext("2d", { willReadFrequently: true });
      this.crop = document.createElement("canvas"); this.crop.width = 256; this.crop.height = 256; this.cg = this.crop.getContext("2d", { willReadFrequently: true });
      this.lowlight = "auto"; this.lift = null; this.roiOn = true;
      this.out = new Uint8Array(md.w * md.h);
      this.fd = null; this.fOval = null; this.fAge = 99; this.fN = 0; this.lastOut = null; this.hist = []; this.steps = null;
      this.fc = document.createElement("canvas"); this.fc.width = 128; this.fc.height = 128; this.fcg = this.fc.getContext("2d");
    }
    medianMs() { const h = this.hist; if (h.length < 45) return 0; return h.slice().sort((a, b) => a - b)[22]; }
    run(src, ts) {
      const t0 = now();
      try {
        this.g.imageSmoothingQuality = "high"; this.g.drawImage(src, 0, 0, this.mw, this.mh);
        let lifted = false, px = null;
        if (root.KhLowLight && this.lowlight !== "off") {   // dark frame: lift the model's copy (lowlight.js)
          const im = this.g.getImageData(0, 0, this.mw, this.mh);
          this.lift = root.KhLowLight.enhance(im, this.lowlight, this.md.multi ? this.minGamma || 0.6 : 0.35);
          if (this.lift.lifted) { this.g.putImageData(im, 0, 0); lifted = true; }
          px = im.data;
        }
        // P11: the model's copy's colours for the enclosed-pocket test (hand-roi.js pockets)
        if (!px && root.KhHandRoi && this.pocketsOn !== false) { try { px = this.g.getImageData(0, 0, this.mw, this.mh).data; } catch (_) { px = null; } }
        const t = Math.max(this.last + 1, Math.round(ts == null ? now() : ts));
        this.last = t;
        let res = null, skin = null, face = null, hair = null;
        const st = { prep: 0, model: 0, post: 0, face: 0, detail: 0 }; let t1 = now(); st.prep = t1 - t0;
        // P12: his face (every 4th frame; a square crop round the top of the last mask)
        if (this.fd && root.KhHandRoi && this.faceOn !== false) {
          this.fAge += 1;
          if (this.fN++ % 4 === 0) {
            try {
              const W = src.videoWidth || src.naturalWidth || src.width, H = src.videoHeight || src.naturalHeight || src.height;
              const cr = root.KhHandRoi.faceCrop(this.lastOut, this.mw, this.mh, W, H);
              this.fcg.drawImage(src, cr[0], cr[1], cr[2], cr[2], 0, 0, 128, 128);
              const ov = root.KhHandRoi.faceOval(root.KhHandRoi.bestFace(this.fd.detect(this.fc), 128), cr, W, H);
              if (ov) { this.fOval = ov; this.fAge = 0; }
            } catch (_) { /* no face this time */ }
          }
          if (this.fAge > 12) this.fOval = null;
          const t2 = now(); st.face = t2 - t1; t1 = t2;
        }
        const fOval = this.fd && this.faceOn !== false ? this.fOval : undefined;
        this.seg.segmentForVideo(this.small, t, (r) => {
          const cm = r && r.confidenceMasks, m = cm && (this.md.multi ? cm[0] : cm[cm.length - 1]);
          if (!m) return;
          const f = m.getAsFloat32Array();
          const o = this.out;
          // multiclass: the person = everything but class 0 (background)
          if (this.md.multi) for (let i = 0; i < o.length && i < f.length; i++) o[i] = (1 - f[i]) * 255;
          else for (let i = 0; i < o.length && i < f.length; i++) o[i] = f[i] * 255;
          if (this.md.multi && cm.length > 2 && cm[2]) skin = cm[2].getAsFloat32Array().slice();
          if (this.md.multi && cm.length > 3 && cm[3]) face = cm[3].getAsFloat32Array().slice();
          if (this.md.multi && cm.length > 1 && cm[1]) hair = cm[1].getAsFloat32Array().slice();
          const t2 = now(); st.model = t2 - t1;
          if (this.md.multi && root.KhHandRoi) root.KhHandRoi.islands(o, skin, face, m.width || this.mw, m.height || this.mh);
          const pre = fOval ? o.slice() : null;
          let handIn = !this.md.multi || !skin;   // P12: Best — the pockets pass only with a hand / arm in the picture
          if (!handIn) { let c = 0; for (let i = 0; i < skin.length; i++) if (skin[i] > 0.5 && (!face || face[i] < 0.5)) { if (++c >= 24) { handIn = true; break; } } }
          if (px && handIn && root.KhHandRoi && this.pocketsOn !== false && (m.width || this.mw) === this.mw && (m.height || this.mh) === this.mh)
            this.pockets = root.KhHandRoi.pockets(o, px, this.mw, this.mh, skin, face, lifted, hair, fOval);
          if (root.KhHandRoi && fOval) root.KhHandRoi.faceGuard(o, m.width || this.mw, m.height || this.mh, fOval, pre);
          st.post = now() - t2;
          res = { data: o, w: m.width || this.mw, h: m.height || this.mh, model: this.md.multi ? "multiclass" : "", face: fOval ? [fOval.cx, fOval.cy, fOval.rx, fOval.ry] : null };
        });
        // the hand detail pass (see segmenter-worker.js)
        // (not on a lifted dark frame: a dim crop with no face in it fools the model into grey fog — tried in P9)
        if (res && skin && this.seg2 && this.roiOn && !lifted && root.KhHandRoi) {
          const W = src.videoWidth || src.naturalWidth || src.width, H = src.videoHeight || src.naturalHeight || src.height;
          const box = root.KhHandRoi.find(skin, res.data, res.w, res.h, W, H, face);
          if (box) {
            this.cg.imageSmoothingQuality = "high"; this.cg.drawImage(src, box.x, box.y, box.s, box.s, 0, 0, 256, 256);
            const r2 = this.seg2.segment(this.crop), cm = r2 && r2.confidenceMasks;
            if (cm && cm[0]) {
              const f = cm[0].getAsFloat32Array(), o2 = new Uint8Array(f.length);
              for (let i = 0; i < f.length; i++) o2[i] = (1 - f[i]) * 255;
              res.data2 = o2; res.roi = [box.x / W, box.y / H, box.s / W, box.s / H];
            }
            try { if (r2 && r2.close) r2.close(); } catch (_) {}
          }
        }
        if (res) this.lastOut = res.data.slice();
        if (res && res.data2) st.detail = now() - t0 - st.prep - st.face - st.model - st.post;
        for (const k in st) st[k] = +st[k].toFixed(1);
        this.steps = st;
        const dt = now() - t0; this.ms = this.ms * 0.9 + dt * 0.1; this.hist.push(dt); if (this.hist.length > 45) this.hist.shift();
        return res;
      } catch (e) { return null; }
    }
    close() { try { this.seg.close(); } catch (_) {} try { if (this.seg2) this.seg2.close(); } catch (_) {} try { if (this.fd) this.fd.close(); } catch (_) {} }
  }
  KhSegmenter.W = MW; KhSegmenter.H = MH;
  root.KhSegmenter = KhSegmenter;
})(window);
