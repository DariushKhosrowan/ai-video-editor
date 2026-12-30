/* Presenter Studio — person mask for the live cutout: MediaPipe Image Segmenter ("selfie segmenter landscape",
   256×144, Apache-2.0), vendored in khordegir/vendor/mediapipe so it works offline. Runs on the CPU (wasm SIMD) on a
   256×144 copy of the camera frame: ~2–5 ms a frame. The mask only *helps* the white-wall key (white shirt, hair,
   shadows); when it cannot load, the cutout keeps working with the key alone.

   const seg = await KhSegmenter.create({ base: "/vendor/mediapipe" });  → null when unavailable
   seg.run(video|canvas, timestampMs) → { data: Uint8Array(256*144), w: 256, h: 144 } | null */
(function (root) {
  "use strict";
  const MW = 256, MH = 144;
  // the person models (vendored in khordegir/vendor/mediapipe, Apache-2.0, sha256 in vendor/mediapipe/MODELS.md):
  //   landscape  — selfie segmenter 256×144 (default: ~2–5 ms, the model Google Meet's background blur was built on)
  //   square     — selfie segmenter 256×256 (more pixels on a centred person)
  //   multiclass — selfie multiclass 256×256 (hair / face / body / clothes: the best hair, ~4× the cost; GPU delegate
  //                when WebGL is there, else CPU) — Camera panel → Advanced → Person model "Best"
  const MODELS = { landscape: { file: "selfie_segmenter_landscape.tflite", w: 256, h: 144 }, square: { file: "selfie_segmenter.tflite", w: 256, h: 256 },
    multiclass: { file: "selfie_multiclass_256x256.tflite", w: 256, h: 256, multi: true } };
  const pick = (m) => MODELS[m] || MODELS.landscape;
  // preferred: a module worker (no main-thread work at all); the frame goes over as a 256×144 ImageBitmap
  class KhSegmenterWorker {
    static create(base, url, model) {
      return new Promise((resolve) => {
        let w;
        // a classic worker: MediaPipe's wasm loader needs importScripts (missing in module workers); import() still works
        try { w = new Worker(url); } catch (_) { resolve(null); return; }
        const to = setTimeout(() => { try { w.terminate(); } catch (_) {} resolve(null); }, 15000);
        w.onmessage = (ev) => {
          const d = ev.data || {};
          if (d.ready) { clearTimeout(to); resolve(new KhSegmenterWorker(w)); }
          else if (d.error) { clearTimeout(to); try { w.terminate(); } catch (_) {} KhSegmenter.lastError = d.error; resolve(null); }
        };
        w.onerror = () => { clearTimeout(to); resolve(null); };
        w.postMessage({ init: true, base, model: model || "landscape" });
      });
    }
    constructor(w) {
      this.w = w; this.busy = false; this.ms = 0; this.last = -1; this.latest = null; this.worker = true; this.mw = MW; this.mh = MH;
      this.lowlight = "auto"; this.lift = null;
      w.onmessage = (ev) => {
        const d = ev.data || {}; this.busy = false;
        const fr = this.inflight; this.inflight = null;
        if (d.mask) { if (this.latest && this.latest.frame) this.latest.frame.close(); this.latest = { data: d.mask, w: d.w, h: d.h, frame: fr }; }
        else if (fr) fr.close();
        if (d.ms) this.ms = this.ms * 0.8 + d.ms * 0.2; if (d.lift) this.lift = d.lift;
      };
    }
    // non-blocking: sends a frame when the worker is free and returns the newest mask it has, TOGETHER with the
    // full-resolution camera frame it was made from ({data, w, h, frame: ImageBitmap}). The caller composites that
    // frame, never the newer video frame: a mask a frame or two old on a newer picture was the wall halo round a
    // moving head and hand (docs/camera-cutout.md, P8). The picture is one model run behind the camera (~10–15 ms).
    run(src, ts) {
      if (!this.busy && root.createImageBitmap) {
        this.busy = true;
        const t = Math.max(this.last + 1, Math.round(ts == null ? performance.now() : ts)); this.last = t;
        createImageBitmap(src)
          .then((full) => createImageBitmap(full, { resizeWidth: this.mw, resizeHeight: this.mh, resizeQuality: "medium" })
            .then((bm) => { this.inflight = full; this.w.postMessage({ frame: bm, ts: t, lowlight: this.lowlight }, [bm]); }, (e) => { full.close(); throw e; }))
          .catch(() => { this.busy = false; });
      }
      const m = this.latest; this.latest = null; return m;
    }
    close() { try { this.w.terminate(); } catch (_) {} if (this.inflight) { this.inflight.close(); this.inflight = null; } if (this.latest && this.latest.frame) this.latest.frame.close(); this.latest = null; }
  }
  class KhSegmenter {
    static async create(opts) {
      opts = opts || {};
      const base = (opts.base || "/vendor/mediapipe").replace(/\/+$/, "");
      if (!root.KhLowLight && root.document) {   // the low-light lift for the main-thread path (the worker imports its own)
        await new Promise((r) => { const sc = document.createElement("script"); sc.src = (opts.lowlightUrl || "/live_ui/presenter/lowlight.js"); sc.onload = r; sc.onerror = r; document.head.appendChild(sc); });
      }
      const md = pick(opts.model);
      if (opts.worker !== false && root.Worker) {
        const wk = await KhSegmenterWorker.create(base, opts.workerUrl || "/live_ui/presenter/segmenter-worker.js", opts.model);
        if (wk) { wk.mw = md.w; wk.mh = md.h; wk.model = opts.model || "landscape"; return wk; }
      }
      try {
        const mod = await import(base + "/vision_bundle.mjs");
        const fileset = { wasmLoaderPath: base + "/wasm/vision_wasm_internal.js", wasmBinaryPath: base + "/wasm/vision_wasm_internal.wasm" };
        const seg = await mod.ImageSegmenter.createFromOptions(fileset, {
          baseOptions: { modelAssetPath: base + "/" + md.file, delegate: md.multi && opts.gpu !== false ? "GPU" : "CPU" },
          runningMode: "VIDEO", outputCategoryMask: false, outputConfidenceMasks: true,
        });
        const k = new KhSegmenter(seg, md); k.model = opts.model || "landscape"; return k;
      } catch (e) {
        root.console && console.warn("presenter: person model unavailable — white-wall key only", e);
        KhSegmenter.lastError = String(e && e.message || e);
        return null;
      }
    }
    constructor(seg, md) {
      md = md || MODELS.landscape;
      this.seg = seg; this.last = -1; this.ms = 0; this.md = md; this.mw = md.w; this.mh = md.h;
      this.small = document.createElement("canvas"); this.small.width = md.w; this.small.height = md.h;
      this.g = this.small.getContext("2d", { willReadFrequently: true });
      this.lowlight = "auto"; this.lift = null;
      this.out = new Uint8Array(md.w * md.h);
    }
    run(src, ts) {
      const t0 = performance.now();
      try {
        this.g.imageSmoothingQuality = "medium"; this.g.drawImage(src, 0, 0, this.mw, this.mh);
        if (root.KhLowLight && this.lowlight !== "off") {   // dark frame: lift the model's copy (lowlight.js)
          const im = this.g.getImageData(0, 0, this.mw, this.mh);
          this.lift = root.KhLowLight.enhance(im, this.lowlight);
          if (this.lift.lifted) this.g.putImageData(im, 0, 0);
        }
        const t = Math.max(this.last + 1, Math.round(ts == null ? performance.now() : ts));
        this.last = t;
        let res = null;
        this.seg.segmentForVideo(this.small, t, (r) => {
          const cm = r && r.confidenceMasks, m = cm && (this.md.multi ? cm[0] : cm[cm.length - 1]);
          if (!m) return;
          const f = m.getAsFloat32Array();
          const o = this.out;
          // multiclass: the person = everything but class 0 (background)
          if (this.md.multi) for (let i = 0; i < o.length && i < f.length; i++) o[i] = (1 - f[i]) * 255;
          else for (let i = 0; i < o.length && i < f.length; i++) o[i] = f[i] * 255;
          res = { data: o, w: m.width || this.mw, h: m.height || this.mh };
        });
        this.ms = this.ms * 0.9 + (performance.now() - t0) * 0.1;
        return res;
      } catch (e) { return null; }
    }
    close() { try { this.seg.close(); } catch (_) {} }
  }
  KhSegmenter.W = MW; KhSegmenter.H = MH;
  root.KhSegmenter = KhSegmenter;
})(window);
