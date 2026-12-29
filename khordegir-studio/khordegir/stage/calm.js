/* Khordegir Studio — "calm cinema" layer (edit_style: calm). The Mazda Podcast calm-history look (PRINCIPLES.md → Calm cinema).

   Calm, but alive: nothing flashes, whooshes or cuts fast, yet the picture is never still.
     * camera: every photo/clip on a beat makes ONE slow, eased move end-to-end over its own time on screen
       (push-in onto a focal detail, pull-out, pan, tilt, drift, or a full side-to-side / bottom-to-top traverse
       across a wide or tall painting), ~8–15 % zoom or the equivalent travel. Moves never leave the picture
       (the view is clamped inside the image: no clipped edges) and each picture is capped by its own resolution
       (no upscaling past ~1.1x of the source pixels, so a 1920 px crop is never zoomed into mush).
     * shots: a beat may carry 2–3 shots (`shots:` — other pictures, a detail of the same painting, or a muted
       public-domain / CC video clip) that cross-dissolve mid-beat, so the picture changes about every 8–14 s.
     * transitions between beats are real cross-transitions through a frozen copy of the outgoing frame
       (Stage.cine.cloneFrame): slow cross-dissolve, warm light dissolve, soft push dissolve, blur dissolve, and a
       dip to warm black at chapter changes. Rotated automatically when `transition: auto`.
     * ambient life per scene (`ambient:`): drifting snow, dust motes, rising embers, mist, hearth / candle glow
       flicker; always a breathing vignette and fine film grain. All low-opacity and slow.
     * chapter cards (`chapter_card:`): a gentle animated title card (fade, rule drawing out, letter-spacing settle).

   Everything is a pure function of the seek time t (frame-by-frame renders == live stage). Video clips: in capture
   mode the clip is seeked to the exact frame and Stage.mediaReady() resolves when it is decoded; on the live stage the
   clip plays natively and is only re-synced when it drifts. Legacy / fast formats never load any of this.      */
(function () {
  "use strict";
  const S = window.Stage;
  if (!S) return;
  const MT = window.StageMotionTokens || {};
  const K = S.calm = { prevSlide: null, ghost: null, version: "2026-12-21" };

  K.MOVES = ["push-in", "pull-out", "pan-left", "pan-right", "tilt-up", "tilt-down", "drift-left", "drift-right",
    "traverse-left", "traverse-right", "traverse-up", "traverse-down", "hold"];
  K.TRANSITIONS = ["dissolve", "warm-dissolve", "push-dissolve", "blur-dissolve", "dip-warm"];
  K.AMBIENT = ["snow", "dust", "embers", "mist", "hearth", "candle", "frost", "none"];
  K.ROTATION = ["dissolve", "warm-dissolve", "blur-dissolve", "push-dissolve"];
  K.AUTO_MOVES = ["push-in", "pan-right", "pull-out", "drift-left", "tilt-up", "pan-left", "push-in", "drift-right"];
  // legacy photo_beat / viral_podcast `motion` names → calm moves
  const LEGACY = { "zoom-in": "push-in", "zoom-out": "pull-out", "drift-up": "tilt-up", "push-drift": "drift-right", static: "hold" };
  K.DUR = { dissolve: 1.6, "warm-dissolve": 2.2, "push-dissolve": 1.8, "blur-dissolve": 1.8, "dip-warm": 2.8 };
  K.ZOOM_CAP = Number(MT.CALM_ZOOM_CAP) || 1.8;
  K.XFADE = 2.2; // seconds of cross-dissolve between two shots inside a beat

  K.isOn = (s) => Boolean(s && (s.edit_style === "calm" || s.editStyle === "calm" || s.calm === true));
  const capture = () => Boolean(window.__KHORDEGIR_CAPTURE__) || (!S._liveLoop && window.parent === window);

  /* ---------------------------------------------------------------- helpers */
  function hash(str) {
    let h = 2166136261 >>> 0;
    const s = String(str || "");
    for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    return h >>> 0;
  }
  function rngFor(key) {
    let a = hash(key) || 1;
    return () => {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
  const sine = (u) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(u, 0, 1));
  const pct = (v, d) => { const n = Number(v); if (!Number.isFinite(n)) return d; return n > 1 ? n / 100 : n; };
  const focusOf = (f, d) => (Array.isArray(f) && f.length >= 2 ? [clamp(pct(f[0], d[0]), 0, 1), clamp(pct(f[1], d[1]), 0, 1)] : d);

  /* ---------------------------------------------------------------- shots of a beat */
  // A beat's pictures, in order: `shots:` (strings or {photo|video, move, focus, zoom, rate, start, weight}),
  // else photo (+ photos:) (+ video:). The first shot takes the beat's own move / focus.
  K.shots = function (s) {
    const n = Number(s._num) || (hash(s._seed || s.say || "") % 8);
    const raw = [];
    const res = (u) => u;
    const baseMove = String(s.move || s.camera_move || LEGACY[String(s.motion || "")] || s.motion || "").trim().toLowerCase();
    const first = { photo: s.photo || s.image || s.photo1, move: baseMove, focus: s.focus, zoom: s.zoom };
    if (Array.isArray(s.shots) && s.shots.length) {
      s.shots.forEach((x, i) => {
        if (typeof x === "string") raw.push(/\.(webm|mp4|ogv|mov)$/i.test(x) ? { video: x } : { photo: x });
        else if (x && typeof x === "object") raw.push(Object.assign({}, x));
        if (i === 0 && raw[0] && !raw[0].move && baseMove) raw[0].move = baseMove;
        if (i === 0 && raw[0] && !raw[0].focus && s.focus) raw[0].focus = s.focus;
      });
    } else {
      if (first.photo) raw.push(first);
      (Array.isArray(s.photos) ? s.photos : []).forEach((p) => raw.push(typeof p === "string" ? { photo: p } : Object.assign({}, p)));
      if (s.video) raw.push(typeof s.video === "string" ? { video: s.video } : Object.assign({}, s.video));
    }
    let last = "";
    return raw.filter((x) => x && (x.photo || x.image || x.video || x.src)).map((x, i) => {
      const isVid = Boolean(x.video) || /\.(webm|mp4|ogv|mov)$/i.test(String(x.src || ""));
      let mv = String(x.move || LEGACY[String(x.motion || "")] || x.motion || "").trim().toLowerCase();
      if (!K.MOVES.includes(mv)) {
        mv = K.AUTO_MOVES[(n * 3 + i) % K.AUTO_MOVES.length];
        if (mv === last) mv = K.AUTO_MOVES[(n * 3 + i + 1) % K.AUTO_MOVES.length];
      }
      last = mv;
      return {
        kind: isVid ? "video" : "photo",
        src: res(String(x.video || x.photo || x.image || x.src)),
        move: mv,
        focus: focusOf(x.focus, [0.5, 0.5]),
        zoom: Number(x.zoom) || 0,
        rate: clamp(Number(x.rate) || 0.8, 0.25, 1.5),
        start: Math.max(0, Number(x.start) || 0),
        weight: Math.max(0.2, Number(x.weight) || 1),
        grade: x.grade !== false,
      };
    });
  };

  /* ---------------------------------------------------------------- camera views */
  // A view = (z, cx, cy): zoom over the cover fit, centre in image fractions; clamped so the frame stays in the picture.
  function geom(nw, nh, W, H) {
    const cover = Math.max(W / nw, H / nh);
    return { bw: nw * cover, bh: nh * cover, cover };
  }
  function qualityCap(g) {
    // never show the source at more than ~1.1x its own pixels (cover already enlarges small pictures)
    return clamp(1.1 / g.cover, 1, K.ZOOM_CAP);
  }
  function clampView(v, g, W, H) {
    const fw = W / (g.bw * v.z), fh = H / (g.bh * v.z);
    return { z: v.z, cx: clamp(v.cx, fw / 2, 1 - fw / 2), cy: clamp(v.cy, fh / 2, 1 - fh / 2) };
  }
  // start and end view of a move; amount = the extra zoom (or travel) the move may use
  K.plan = function (sh, g, W, H) {
    // clips: moving footage hides softness, so a gentle move is always allowed (up to 1.08)
    const qc = sh.kind === "video" ? Math.max(1.08, qualityCap(g)) : qualityCap(g);
    const want = sh.zoom > 1 ? Math.min(sh.zoom, K.ZOOM_CAP) : 0;
    const Z = (d) => clamp(want || d, 1, qc);
    const [fx, fy] = sh.focus;
    const fw = (z) => W / (g.bw * z), fh = (z) => H / (g.bh * z);
    let a, b;
    switch (sh.move) {
      case "pull-out": { const z = Z(1.14); a = { z, cx: fx, cy: fy }; b = { z: 1, cx: 0.5, cy: 0.5 }; break; }
      case "pan-left": case "pan-right": {
        const z = Z(1.12); const room = Math.max(0, 1 - fw(z)) * 0.42;
        const s0 = sh.move === "pan-right" ? -1 : 1;
        a = { z, cx: fx + s0 * room, cy: fy }; b = { z, cx: fx - s0 * room, cy: fy }; break;
      }
      case "tilt-up": case "tilt-down": {
        const z = Z(1.12); const room = Math.max(0, 1 - fh(z)) * 0.42;
        const s0 = sh.move === "tilt-up" ? 1 : -1;
        a = { z, cx: fx, cy: fy + s0 * room }; b = { z, cx: fx, cy: fy - s0 * room }; break;
      }
      case "drift-left": case "drift-right": {
        const z0 = Z(1.05), z1 = Z(1.13); const s0 = sh.move === "drift-right" ? -1 : 1;
        a = { z: Math.min(z0, z1), cx: fx + s0 * 0.06, cy: fy + 0.025 }; b = { z: z1, cx: fx - s0 * 0.06, cy: fy - 0.025 }; break;
      }
      case "traverse-left": case "traverse-right": {
        // the whole width of the scene, edge to edge: zoom only as much as a non-panoramic picture needs for room
        const aspect = g.bw / g.bh, frame = W / H;
        const z = aspect > frame * 1.15 ? Z(1.0) : Z(Math.max(1.3, frame / aspect * 1.3));
        const half = fw(z) / 2; const s0 = sh.move === "traverse-right" ? 1 : -1;
        a = { z, cx: s0 > 0 ? half : 1 - half, cy: fy }; b = { z, cx: s0 > 0 ? 1 - half : half, cy: fy }; break;
      }
      case "traverse-up": case "traverse-down": {
        const aspect = g.bw / g.bh, frame = W / H;
        const z = aspect < frame / 1.15 ? Z(1.0) : Z(1.3);
        const half = fh(z) / 2; const s0 = sh.move === "traverse-up" ? 1 : -1;
        a = { z, cx: fx, cy: s0 > 0 ? 1 - half : half }; b = { z, cx: fx, cy: s0 > 0 ? half : 1 - half }; break;
      }
      case "hold": { a = { z: 1.0, cx: fx, cy: fy }; b = { z: Z(1.035), cx: fx, cy: fy }; break; }
      default: { const z = Z(1.14); a = { z: 1, cx: 0.5 + (fx - 0.5) * 0.25, cy: 0.5 + (fy - 0.5) * 0.25 }; b = { z, cx: fx, cy: fy }; }
    }
    return { a: clampView(a, g, W, H), b: clampView(b, g, W, H), qc };
  };
  function applyView(el, v, g, W, H) {
    const tx = W / 2 - v.cx * g.bw * v.z, ty = H / 2 - v.cy * g.bh * v.z;
    el.style.transform = `translate3d(${tx.toFixed(2)}px,${ty.toFixed(2)}px,0) scale(${v.z.toFixed(5)})`;
  }

  /* ---------------------------------------------------------------- media sync (videos) */
  S._mediaPending = S._mediaPending || [];
  S.mediaReady = function () {
    const p = (S._mediaPending || []).splice(0);
    return p.length ? Promise.all(p).then(() => true) : Promise.resolve(true);
  };
  function seekVideo(v, want) {
    if (!Number.isFinite(want)) return;
    if (capture()) {
      if (!v.paused) v.pause();
      if (Math.abs((v.currentTime || 0) - want) < 0.004 && v.readyState >= 2) return;
      const p = new Promise((res) => {
        let done = false;
        const fin = () => { if (!done) { done = true; v.removeEventListener("seeked", fin); res(); } };
        v.addEventListener("seeked", fin);
        setTimeout(fin, 1500);
      });
      S._mediaPending.push(p);
      try { v.currentTime = want; } catch (_) {}
    } else if (S._playing) {
      // live stage: the clip plays natively and is only re-synced when it drifts
      if (Math.abs((v.currentTime || 0) - want) > 0.35) { try { v.currentTime = want; } catch (_) {} }
      if (v.paused) { const pr = v.play(); if (pr && pr.catch) pr.catch(() => {}); }
    } else {
      // scrubbing in the editor / a prompter thumbnail: show the exact frame, do not play
      if (!v.paused) v.pause();
      if (Math.abs((v.currentTime || 0) - want) > 0.04) { try { v.currentTime = want; } catch (_) {} }
    }
  }

  /* ---------------------------------------------------------------- the photo rig (used by photo_beat / viral_podcast) */
  // Builds the beat's shots inside `canvas` and drives them from the seek clock. Returns the rig or null.
  K.rig = function (canvas, s, A, dur) {
    const shots = K.shots(s);
    if (!shots.length) return null;
    const W = S.W || 1920, H = S.H || 1080;
    const D = Math.max(4, Number(dur) || Number(s.duration) || 20);
    const total = shots.reduce((a, x) => a + x.weight, 0);
    let acc = 0;
    const xf = Math.min(K.XFADE, (D / shots.length) * 0.3);
    canvas.classList.add("calm-canvas");
    const layers = shots.map((sh, i) => {
      const t0 = (acc / total) * D; acc += sh.weight;
      const t1 = (acc / total) * D;
      const wrap = document.createElement("div");
      wrap.className = "calm-shot";
      Object.assign(wrap.style, { position: "absolute", inset: "0", overflow: "hidden", opacity: i === 0 ? "1" : "0" });
      let el;
      const url = A && typeof A.resolveUrl === "function" ? A.resolveUrl(sh.src) : sh.src;
      if (sh.kind === "video") {
        el = document.createElement("video");
        el.className = "calm-media calm-video";
        el.muted = true; el.defaultMuted = true; el.playsInline = true; el.preload = "auto"; el.loop = false;
        el.setAttribute("muted", ""); el.setAttribute("playsinline", "");
        el.playbackRate = sh.rate;
        el.src = url;
        const meta = new Promise((res) => {
          if (el.readyState >= 2) return res();
          const ok = () => res();
          el.addEventListener("loadeddata", ok, { once: true });
          el.addEventListener("error", ok, { once: true });
          setTimeout(ok, 6000);
        });
        (S._mediaWait = S._mediaWait || []).push(meta);
      } else {
        el = document.createElement("img");
        el.className = "calm-media calm-photo";
        el.alt = ""; el.src = url;
        S._imgs.push(el);
      }
      Object.assign(el.style, { position: "absolute", left: "0", top: "0", transformOrigin: "0 0", maxWidth: "none", willChange: "transform" });
      wrap.appendChild(el);
      canvas.appendChild(wrap);
      // window this shot is on screen (the camera moves across all of it, cross-dissolve overlaps included)
      const a = i === 0 ? 0 : t0 - xf / 2;
      const b = i === shots.length - 1 ? Math.max(D, t1) : t1 + xf / 2;
      return { sh, wrap, el, a, b, fadeAt: t0 - xf / 2, g: null, plan: null };
    });
    A.field("photo", canvas);
    const ensure = (L) => {
      if (L.g) return true;
      const nw = L.sh.kind === "video" ? L.el.videoWidth : L.el.naturalWidth;
      const nh = L.sh.kind === "video" ? L.el.videoHeight : L.el.naturalHeight;
      if (!nw || !nh) return false;
      L.g = geom(nw, nh, W, H);
      L.el.style.width = L.g.bw.toFixed(1) + "px";
      L.el.style.height = L.g.bh.toFixed(1) + "px";
      L.plan = K.plan(L.sh, L.g, W, H);
      return true;
    };
    const at = (t) => {
      t = Math.max(0, Number(t) || 0);
      layers.forEach((L, i) => {
        // cross-dissolve in over xf; once the next shot is fully in, this one is hidden (saves compositing)
        const inK = i === 0 ? 1 : smooth((t - L.fadeAt) / xf);
        const next = layers[i + 1];
        const covered = next && t >= next.fadeAt + xf;
        L.wrap.style.opacity = inK.toFixed(4);
        L.wrap.style.visibility = covered || inK <= 0 ? "hidden" : "visible";
        if (!ensure(L)) return;
        const u = sine((t - L.a) / Math.max(0.5, L.b - L.a));
        const p = L.plan;
        const v = { z: p.a.z + (p.b.z - p.a.z) * u, cx: p.a.cx + (p.b.cx - p.a.cx) * u, cy: p.a.cy + (p.b.cy - p.a.cy) * u };
        applyView(L.el, clampView(v, L.g, W, H), L.g, W, H);
        if (L.sh.kind === "video") {
          const vd = L.el.duration || 0;
          let want = L.sh.start + Math.max(0, t - L.a) * L.sh.rate;
          if (vd > 0 && want > vd - 0.05) want = L.sh.start + ((want - L.sh.start) % Math.max(0.5, vd - 0.05 - L.sh.start));
          if (covered || inK <= 0) { if (!L.el.paused) L.el.pause(); }
          else seekVideo(L.el, want);
        }
      });
    };
    S.onSeek(at);
    const rig = { shots, layers, at, duration: D };
    K._rig = rig;
    return rig;
  };

  /* ---------------------------------------------------------------- ambient life */
  K.ambient = function (s) {
    let a = s.ambient;
    if (a == null || a === "") return [];
    if (typeof a === "string") a = a.split(/[,+\s]+/).filter(Boolean);
    if (!Array.isArray(a) && typeof a === "object") a = Object.entries(a).map(([k, v]) => (typeof v === "object" && v ? Object.assign({ type: k }, v) : { type: k, amount: v }));
    return (Array.isArray(a) ? a : []).map((x) => (typeof x === "string" ? { type: x } : Object.assign({}, x)))
      .map((x) => Object.assign(x, { type: String(x.type || "").toLowerCase() }))
      .filter((x) => K.AMBIENT.includes(x.type) && x.type !== "none");
  };
  let grainURL = null;
  function grainTile() {
    if (grainURL != null) return grainURL;
    try {
      const c = document.createElement("canvas"); c.width = c.height = 256;
      const g = c.getContext("2d"); const img = g.createImageData(256, 256); const r = rngFor("calm-grain");
      for (let i = 0; i < img.data.length; i += 4) { const v = 70 + r() * 150; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; }
      g.putImageData(img, 0, 0); grainURL = c.toDataURL("image/png");
    } catch (_) { grainURL = ""; }
    return grainURL;
  }
  function particles(type, amount, r, W, H) {
    const n = Math.round((type === "snow" ? 110 : type === "dust" ? 46 : 28) * clamp(Number(amount) || 1, 0.2, 2));
    const out = [];
    for (let i = 0; i < n; i += 1) {
      const depth = r();
      out.push({
        x: r() * W, y: r() * H, depth,
        size: type === "snow" ? 1.4 + depth * depth * 4.6 : type === "dust" ? 1.1 + depth * 2.6 : 1.2 + depth * 2.2,
        speed: type === "snow" ? 22 + depth * 58 : type === "dust" ? 3 + depth * 7 : 18 + depth * 26,
        sway: type === "snow" ? 8 + r() * 22 : 14 + r() * 26,
        w: 0.12 + r() * 0.25, ph: r() * 6.283,
        op: type === "snow" ? 0.28 + depth * 0.5 : type === "dust" ? 0.1 + r() * 0.26 : 0.25 + r() * 0.4,
        life: 4 + r() * 5,
      });
    }
    return out;
  }
  function drawParticles(ctx, sets, t, W, H) {
    ctx.clearRect(0, 0, W, H);
    sets.forEach(({ type, ps, at }) => {
      ps.forEach((p) => {
        let x, y, a = p.op;
        if (type === "snow") {
          y = ((p.y + p.speed * t) % (H + 40)) - 20;
          x = ((p.x + p.sway * Math.sin(p.ph + t * p.w * 2) + t * 6 * (p.depth + 0.3)) % (W + 40) + W + 40) % (W + 40) - 20;
        } else if (type === "dust") {
          y = ((p.y - p.speed * t) % (H + 40) + H + 40) % (H + 40) - 20;
          x = p.x + p.sway * Math.sin(p.ph + t * p.w);
          a = p.op * (0.6 + 0.4 * Math.sin(p.ph * 3 + t * p.w * 2.4));
        } else { // embers rise from the hearth point and fade out
          const k = ((t / p.life) + p.ph) % 1;
          const ox = (at ? at[0] : 0.5) * W, oy = (at ? at[1] : 0.75) * H;
          y = oy - k * p.speed * p.life;
          x = ox + (p.x / W - 0.5) * 260 + p.sway * Math.sin(p.ph + t * p.w * 3);
          a = p.op * Math.sin(Math.PI * k);
        }
        const rad = p.size * (type === "snow" ? 1.6 : 2.2);
        const grd = ctx.createRadialGradient(x, y, 0, x, y, rad);
        const col = type === "snow" ? "238,242,250" : type === "dust" ? "255,226,170" : "255,170,80";
        grd.addColorStop(0, `rgba(${col},${a.toFixed(3)})`);
        grd.addColorStop(1, `rgba(${col},0)`);
        ctx.fillStyle = grd;
        ctx.beginPath(); ctx.arc(x, y, rad, 0, 6.283); ctx.fill();
      });
    });
  }
  // the warm flicker of a fire or a candle: slow sums of sines (never a flash)
  const flicker = (t, ph, fast) => {
    const f = fast ? 1.6 : 1;
    return 0.55 * Math.sin(t * 1.3 * f + ph) + 0.3 * Math.sin(t * 2.9 * f + ph * 2.1) + 0.15 * Math.sin(t * 5.3 * f + ph * 0.7);
  };

  function buildAmbient(stage, s, r) {
    const W = S.W || 1920, H = S.H || 1080;
    const list = K.ambient(s);
    const amb = document.createElement("div");
    amb.className = "calm-amb";
    Object.assign(amb.style, { position: "absolute", inset: "0", zIndex: "40", pointerEvents: "none" });
    stage.appendChild(amb);
    const glows = [];
    const sets = [];
    let mist = null;
    list.forEach((x, i) => {
      const at = focusOf(x.at, x.type === "candle" ? [0.5, 0.45] : [0.5, 0.78]);
      if (x.type === "hearth" || x.type === "candle") {
        const g = document.createElement("div");
        const big = x.type === "hearth";
        const sz = (big ? 1.25 : 0.55) * W * clamp(Number(x.size) || 1, 0.3, 2);
        Object.assign(g.style, {
          position: "absolute", left: (at[0] * W - sz / 2) + "px", top: (at[1] * H - sz * 0.42) + "px", width: sz + "px", height: (sz * 0.84) + "px",
          background: big
            ? "radial-gradient(ellipse at 50% 50%, rgba(255,150,60,.55) 0%, rgba(255,120,40,.26) 30%, rgba(255,100,30,.08) 55%, transparent 72%)"
            : "radial-gradient(ellipse at 50% 50%, rgba(255,205,120,.55) 0%, rgba(255,180,90,.22) 26%, rgba(255,160,70,.06) 50%, transparent 66%)",
          mixBlendMode: "screen", opacity: "0",
        });
        amb.appendChild(g);
        glows.push({ el: g, base: (big ? 0.34 : 0.3) * clamp(Number(x.amount) || 1, 0.2, 2), ph: r() * 6, fast: !big });
        if (big && x.embers !== false) sets.push({ type: "embers", ps: particles("embers", 0.6, r, W, H), at });
      } else if (x.type === "snow" || x.type === "dust" || x.type === "embers") {
        sets.push({ type: x.type, ps: particles(x.type, x.amount, r, W, H), at });
      } else if (x.type === "mist") {
        mist = document.createElement("div");
        Object.assign(mist.style, {
          position: "absolute", left: "-30%", width: "160%", top: "38%", height: "62%",
          background: "radial-gradient(ellipse 50% 40% at 35% 60%, rgba(220,228,240,.18), transparent 70%), radial-gradient(ellipse 45% 35% at 75% 70%, rgba(220,228,240,.14), transparent 70%)",
          mixBlendMode: "screen", opacity: String(clamp(Number(x.amount) || 1, 0.2, 2) * 0.9),
        });
        amb.appendChild(mist);
      } else if (x.type === "frost") {
        const fr = document.createElement("div");
        Object.assign(fr.style, { position: "absolute", inset: "0", background: "radial-gradient(ellipse 80% 75% at 50% 50%, transparent 58%, rgba(170,195,230,.16) 100%)", mixBlendMode: "screen" });
        amb.appendChild(fr);
      }
    });
    let cv = null, ctx = null;
    if (sets.length) {
      cv = document.createElement("canvas");
      cv.width = W; cv.height = H; cv.className = "calm-particles";
      Object.assign(cv.style, { position: "absolute", inset: "0", width: W + "px", height: H + "px" });
      amb.appendChild(cv);
      ctx = cv.getContext("2d");
    }
    // finishing: breathing vignette + fine grain, on every calm beat
    const post = document.createElement("div");
    post.className = "calm-post";
    Object.assign(post.style, { position: "absolute", inset: "0", zIndex: "60", pointerEvents: "none" });
    const vig = document.createElement("div");
    Object.assign(vig.style, { position: "absolute", inset: "0", background: "radial-gradient(ellipse 80% 76% at 50% 48%, transparent 50%, rgba(8,5,3,.72) 100%)" });
    post.appendChild(vig);
    let grain = null;
    if (s.film_grain !== false && grainTile()) {
      grain = document.createElement("div");
      Object.assign(grain.style, { position: "absolute", inset: "-64px", opacity: "0.055", mixBlendMode: "overlay", backgroundImage: `url(${grainTile()})`, backgroundSize: "256px 256px" });
      post.appendChild(grain);
    }
    stage.appendChild(post);
    S.onSeek((t) => {
      vig.style.opacity = (0.86 + 0.1 * Math.sin((t / 9) * 6.283)).toFixed(3);
      if (grain) { const gi = Math.floor(t * 12); grain.style.transform = `translate(${((gi * 37) % 64) - 32}px,${((gi * 53) % 64) - 32}px)`; }
      glows.forEach((g) => { g.el.style.opacity = clamp(g.base * (1 + 0.22 * flicker(t, g.ph, g.fast)) * smooth(t / 1.2 + 0.4), 0, 1).toFixed(3); });
      if (mist) mist.style.transform = `translate3d(${(Math.sin(t / 23) * 140).toFixed(1)}px,${(Math.sin(t / 31) * 14).toFixed(1)}px,0)`;
      if (ctx) drawParticles(ctx, sets, t, W, H);
    });
    return { list, amb, post };
  }

  /* ---------------------------------------------------------------- chapter card */
  function buildCard(stage, s) {
    let c = s.chapter_card;
    if (!c) return null;
    if (typeof c === "string") c = { title: c };
    const title = String(c.title || "").trim();
    if (!title) return null;
    const at = Math.max(0.4, Number(c.at ?? 1.2)), hold = Math.max(2.5, Number(c.hold ?? 6.5));
    const wrap = document.createElement("div");
    wrap.className = "calm-card";
    Object.assign(wrap.style, { position: "absolute", inset: "0", zIndex: "70", pointerEvents: "none", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", direction: "ltr" });
    const scrim = document.createElement("div");
    Object.assign(scrim.style, { position: "absolute", inset: "0", background: "radial-gradient(ellipse 52% 34% at 50% 50%, rgba(10,6,3,.7), rgba(10,6,3,.25) 70%, transparent 100%)", opacity: "0" });
    wrap.appendChild(scrim);
    const serif = '"Cormorant Garamond","EB Garamond","Georgia","Liberation Serif","DejaVu Serif",serif';
    const num = document.createElement("div");
    num.textContent = c.number ? `Chapter ${c.number}` : (c.label || "");
    Object.assign(num.style, { position: "relative", font: `500 30px/1 ${serif}`, letterSpacing: "0.42em", textTransform: "uppercase", color: "rgba(232,200,128,.92)", textShadow: "0 2px 14px rgba(0,0,0,.7)", marginBottom: "26px" });
    const rule = document.createElement("div");
    Object.assign(rule.style, { position: "relative", width: "360px", height: "2px", background: "linear-gradient(90deg, transparent, rgba(232,200,128,.85), transparent)", marginBottom: "30px", transform: "scaleX(0)" });
    const ttl = document.createElement("div");
    ttl.textContent = title;
    Object.assign(ttl.style, { position: "relative", font: `italic 400 104px/1.1 ${serif}`, color: "rgba(250,242,226,.97)", textShadow: "0 4px 30px rgba(0,0,0,.8)", textAlign: "center", maxWidth: "1400px" });
    if (num.textContent) wrap.appendChild(num);
    wrap.appendChild(rule);
    wrap.appendChild(ttl);
    stage.appendChild(wrap);
    S.onSeek((t) => {
      const i = smooth((t - at) / 2.0), o = 1 - smooth((t - at - hold) / 2.0);
      const k = Math.min(i, o);
      wrap.style.visibility = k <= 0.001 ? "hidden" : "visible";
      scrim.style.opacity = k.toFixed(3);
      num.style.opacity = smooth((t - at - 0.2) / 1.8) * o;
      num.style.letterSpacing = `${(0.42 + 0.14 * (1 - i)).toFixed(3)}em`;
      rule.style.transform = `scaleX(${smooth((t - at - 0.5) / 2.2).toFixed(3)})`;
      rule.style.opacity = o.toFixed(3);
      ttl.style.opacity = (smooth((t - at - 0.7) / 2.0) * o).toFixed(3);
      ttl.style.transform = `translateY(${((1 - smooth((t - at - 0.7) / 2.4)) * 12).toFixed(2)}px)`;
    });
    return { wrap, at, hold };
  }

  /* ---------------------------------------------------------------- beat-to-beat transitions */
  K.pickTransition = function (s) {
    let tr = String(s.transition || "").trim().toLowerCase();
    if (K.TRANSITIONS.includes(tr)) return tr;
    if (s.chapter_card) return "dip-warm";
    const n = Number(s._num) || 1;
    return K.ROTATION[n % K.ROTATION.length];
  };
  // freeze the outgoing frame (called by Stage.load before the stage is cleared)
  K.capture = function (stage, nextSlide) {
    K.ghost = null;
    if (!K.isOn(nextSlide) || !stage || !K.prevSlide || !stage.children.length || !S.cine || !S.cine.cloneFrame) return null;
    const g = S.cine.cloneFrame(stage, "calm-ghost", ["calm-ghost", "calm-tr"]);
    Object.assign(g.style, { position: "absolute", inset: "0", zIndex: "500", pointerEvents: "none", overflow: "hidden", transformOrigin: "50% 50%" });
    K.ghost = g;
    return g;
  };
  K.hold = function (stage) { if (K.ghost && stage) stage.appendChild(K.ghost); };

  K.apply = function (stage, content, slide, th) {
    K._rig = K._rig && K._rig.layers && K._rig.layers[0] && stage.contains(K._rig.layers[0].wrap) ? K._rig : null;
    if (!K.isOn(slide)) { K.prevSlide = null; K.ghost = null; return null; }
    const r = rngFor(`${slide._seed || slide.say || ""}:calm`);
    stage.classList.add("calm");
    // the generic fades / overlays are replaced by the calm transition
    stage.querySelectorAll(":scope > .fadein, :scope > .transition-overlay, :scope > .stage-film-grain, :scope > .grain, :scope > .leak, :scope > .light-sweep").forEach((e) => e.remove());
    const amb = buildAmbient(stage, slide, r);
    const card = buildCard(stage, slide);
    const tr = K.pickTransition(slide);
    const ghost = K.ghost && (K.ghost.parentNode === stage || !K.ghost.parentNode) ? K.ghost : null;
    if (ghost) stage.appendChild(ghost); // on top of the new beat
    const T = K.DUR[tr] || 1.6;
    const veil = document.createElement("div");
    veil.className = "calm-tr";
    Object.assign(veil.style, { position: "absolute", inset: "0", zIndex: "520", pointerEvents: "none", opacity: "0" });
    stage.appendChild(veil);
    const firstBeat = !ghost && (Number(slide._num) || 0) <= 1;
    S.onSeek((t) => {
      const tt = clamp(t / T, 0, 1);
      content.style.transform = ""; content.style.filter = "";
      veil.style.opacity = "0"; veil.style.background = ""; veil.style.mixBlendMode = "";
      if (!ghost) {
        if (firstBeat) { veil.style.background = "#0b0705"; veil.style.opacity = (1 - smooth(t / 2.6)).toFixed(3); }
        return;
      }
      ghost.style.display = tt >= 1 ? "none" : "";
      if (tt >= 1) return;
      ghost.style.transform = ""; ghost.style.filter = ""; ghost.style.opacity = "1";
      if (tr === "dissolve") {
        ghost.style.opacity = (1 - sine(tt)).toFixed(4);
      } else if (tr === "warm-dissolve") {
        const k = Math.sin(Math.PI * tt);
        ghost.style.opacity = (1 - sine(tt)).toFixed(4);
        ghost.style.filter = `brightness(${(1 + 0.18 * k).toFixed(3)}) sepia(${(0.25 * k).toFixed(3)})`;
        veil.style.background = `radial-gradient(ellipse 70% 80% at ${(30 + 40 * tt).toFixed(1)}% 45%, rgba(255,196,120,.55), rgba(255,150,70,.18) 45%, transparent 75%)`;
        veil.style.mixBlendMode = "screen";
        veil.style.opacity = (0.75 * k).toFixed(3);
      } else if (tr === "push-dissolve") {
        const e = sine(tt);
        ghost.style.opacity = (1 - e).toFixed(4);
        ghost.style.transform = `scale(${(1 + 0.07 * e).toFixed(4)})`;
        content.style.transform = `scale(${(1.035 - 0.035 * e).toFixed(4)})`;
      } else if (tr === "blur-dissolve") {
        const e = sine(tt);
        ghost.style.opacity = (1 - smooth((tt - 0.15) / 0.75)).toFixed(4);
        ghost.style.filter = `blur(${(e * 12).toFixed(1)}px)`;
        content.style.filter = tt < 0.85 ? `blur(${((1 - smooth(tt / 0.85)) * 10).toFixed(1)}px)` : "";
      } else if (tr === "dip-warm") {
        // the scene's light sinks into a warm darkness and the next one rises out of it
        veil.style.background = "#0b0705";
        veil.style.opacity = (tt < 0.5 ? smooth(tt / 0.45) : 1 - smooth((tt - 0.5) / 0.5)).toFixed(3);
        ghost.style.display = tt < 0.5 ? "" : "none";
      }
    });
    K.prevSlide = slide;
    K.ghost = null;
    return { transition: ghost ? tr : (firstBeat ? "fade-from-black" : "none"), transitionDur: ghost ? T : 0,
      ambient: amb.list.map((x) => x.type), card: Boolean(card), shots: K._rig ? K._rig.shots.map((x) => `${x.kind}:${x.move}`) : [] };
  };

  K.reset = function () { K.prevSlide = null; K.ghost = null; };
})();
