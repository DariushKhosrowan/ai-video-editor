/* Khordegir Studio — viral-kit.js (style kit viral-v2)

   Shared, deterministic building blocks for the "viral editor" template family (chapter_overview, true_false,
   stat_counter, timeline_track, versus_split, top_countdown, question_hook, map_pin, …).

   Contract (same as every frozen template):
     * pure function of the seek time t — templates register ONE Stage.onSeek hook and compute every style from t;
       no Math.random, no Date, no requestAnimationFrame;
     * narration clock: every `*_at` field names a word of the beat's `say`; VK.clock() returns when it is spoken
       (≈150 wpm, "(pause)" = 1.4 s), Persian and English alike (Persian punctuation, ZWNJ, ی/ي and ک/ك folded);
     * RTL first: VK.dirOf() picks rtl for Persian text (or slide.dir), every layout is written with logical
       start/end so it mirrors by itself; numbers are isolated LTR with Persian digits unless the theme is Latin;
     * 1920×1080 stage, readable on a phone: body ≥ 30 px, headlines ≥ 64 px; VK.fit() shrinks before overflowing.

   Loaded after template-lib.js by every host (stage/stage.html, live_ui/stage.html, obs_stage/index.html).
   Adding this file did not change a single frame of a viral-v1 deck (nothing in v1 calls it).                */
(function () {
  "use strict";
  const S = window.Stage;
  if (!S) return;
  const VK = S.VK = { version: "2.0.0" };
  /* Start loading every bundled face/weight now, so Stage.load's `await document.fonts.ready` covers them and
     build-time measurements (VK.fit, annotate_text) never run on a fallback font → identical frames every run. */
  try {
    if (document.fonts && document.fonts.load) {
      ["Vazirmatn", "Inter", "Montserrat"].forEach((f) => ["400", "700", "800", "900"].forEach((w) => { document.fonts.load(`${w} 40px "${f}"`, "ابc1").catch(() => {}); }));
    }
  } catch (_) { /* non-browser host */ }

  /* ------------------------------------------------------------------ math + easing presets */
  const clamp = VK.clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = VK.lerp = (a, b, u) => a + (b - a) * u;
  const C01 = (u) => clamp(u, 0, 1);
  const E = VK.EASE = {
    linear: (u) => C01(u),
    smooth: (u) => { u = C01(u); return u * u * (3 - 2 * u); },
    smoother: (u) => { u = C01(u); return u * u * u * (u * (u * 6 - 15) + 10); },
    outCubic: (u) => 1 - Math.pow(1 - C01(u), 3),
    outQuart: (u) => 1 - Math.pow(1 - C01(u), 4),
    outQuint: (u) => 1 - Math.pow(1 - C01(u), 5),
    outExpo: (u) => (C01(u) >= 1 ? 1 : 1 - Math.pow(2, -10 * C01(u))),
    inCubic: (u) => Math.pow(C01(u), 3),
    inExpo: (u) => (C01(u) <= 0 ? 0 : Math.pow(2, 10 * C01(u) - 10)),
    inOutCubic: (u) => { u = C01(u); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; },
    inOutExpo: (u) => { u = C01(u); if (u === 0 || u === 1) return u; return u < 0.5 ? Math.pow(2, 20 * u - 10) / 2 : (2 - Math.pow(2, -20 * u + 10)) / 2; },
    outBack: (u, k = 1.70158) => { u = C01(u); const c3 = k + 1; return 1 + c3 * Math.pow(u - 1, 3) + k * Math.pow(u - 1, 2); },
    /* analytic under-damped spring (no state): overshoots once, settles by u = 1 */
    spring: (u, zeta = 0.42, w = 13) => { u = C01(u); if (u >= 1) return 1; const wd = w * Math.sqrt(1 - zeta * zeta); return 1 - Math.exp(-zeta * w * u) * (Math.cos(wd * u) + (zeta * w / wd) * Math.sin(wd * u)); },
    anticipate: (u) => { u = C01(u); const k = 1.6; return u * u * ((k + 1) * u - k); },
  };
  /* Named motion presets the master prompt exposes (`ease` fields): editor vocabulary → curve + default duration */
  VK.PRESETS = {
    snap:   { ease: "outExpo",    dur: 0.42, use: "UI chips, labels, cuts that must feel instant" },
    glide:  { ease: "outQuint",   dur: 0.70, use: "cards, panels, camera moves that settle softly" },
    pop:    { ease: "outBack",    dur: 0.45, use: "badges, stamps, emojis, numbers landing" },
    spring: { ease: "spring",     dur: 0.80, use: "playful overshoot (one bounce), list items" },
    slam:   { ease: "inExpo",     dur: 0.22, use: "a word or stamp hitting the screen (pair with shake + boom)" },
    drift:  { ease: "inOutCubic", dur: 1.20, use: "slow camera / parallax travel, map flights" },
    silk:   { ease: "smoother",   dur: 0.90, use: "fades, highlight sweeps, documentary calm" },
  };
  VK.ease = (name) => {
    const p = VK.PRESETS[name];
    const f = E[(p && p.ease) || name];
    return typeof f === "function" ? f : E.outExpo;
  };
  /* eased progress of a tween that starts at t0 and lasts dur */
  VK.tw = (t, t0, dur, ease = "outExpo") => {
    const f = typeof ease === "function" ? ease : (E[ease] || VK.ease(ease));
    return f(dur > 0 ? (t - t0) / dur : (t >= t0 ? 1 : 0));
  };
  /* 1 → 0 → 1 pulse around t0 (for flashes / glows) */
  VK.pulse = (t, t0, rise = 0.08, fall = 0.5) => (t < t0 ? E.smooth((t - t0 + rise) / rise) : 1 - E.smooth((t - t0) / fall));

  /* seeded rng (mulberry32 on a FNV hash) */
  VK.hash = (str) => { let h = 2166136261 >>> 0; const s = String(str || ""); for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h >>> 0; };
  VK.rng = (key) => { let a = VK.hash(key) || 1; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  /* deterministic camera shake that decays over dur */
  VK.shake = (t, t0, dur = 0.35, amp = 14, key = "shake") => {
    if (t < t0 || t > t0 + dur) return { x: 0, y: 0, r: 0 };
    const k = 1 - (t - t0) / dur, f = Math.floor((t - t0) * 60);
    const r = VK.rng(`${key}:${f}`);
    return { x: (r() - 0.5) * 2 * amp * k, y: (r() - 0.5) * 2 * amp * k, r: (r() - 0.5) * 1.2 * k };
  };

  /* ------------------------------------------------------------------ language + narration clock */
  const FA_RE = /[\u0600-\u06FF]/;
  VK.hasFa = (s) => FA_RE.test(String(s || ""));
  VK.dirOf = (s, ...texts) => {
    if (s && (s.dir === "ltr" || s.dir === "rtl")) return s.dir;
    const txt = texts.filter(Boolean).map(String).join(" ") || String((s && s.say) || "");
    if (VK.hasFa(txt)) return "rtl";
    const th = S.theme || {};
    if (/[A-Za-z]/.test(txt)) return "ltr";
    return th.dir === "ltr" ? "ltr" : "rtl";
  };
  VK.norm = (w) => String(w || "").toLowerCase()
    .replace(/[\u200c\u200d\u064B-\u065F\u0670]/g, "")
    .replace(/ي/g, "ی").replace(/ك/g, "ک").replace(/[أإآ]/g, "ا").replace(/ة/g, "ه")
    .replace(/[۰-۹]/g, (d) => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d))
    .replace(/[“”"'‘’()…\[\]*.,!?:;—–%«»،؛؟\-]+/g, "");
  VK.clock = function (slide, lead = 0.35, wps = 2.5) {
    const raw = String((slide && slide.say) || "").replace(/\(pause\)/gi, " __pause__ ").split(/\s+/).filter(Boolean);
    const words = [], at = [];
    let c = 0;
    raw.forEach((w) => { if (w === "__pause__") { c += 1.4; return; } words.push(VK.norm(w)); at.push(lead + c); c += 1 / wps; });
    const find = (needle, from = 0) => {
      const parts = String(needle || "").split(/\s+/).map(VK.norm).filter(Boolean);
      if (!parts.length) return -1;
      const hit = (w, n) => w === n || w.startsWith(n) || (n.length > 3 && w.includes(n)) || (n.length > 2 && VK.hasFa(n) && (w.endsWith(n) || w.startsWith(n)));
      for (let i = 0; i < words.length; i += 1) {
        if (at[i] < from) continue;
        let ok = true;
        for (let j = 0; j < parts.length && ok; j += 1) ok = i + j < words.length && hit(words[i + j], parts[j]);
        if (ok) return i;
      }
      return -1;
    };
    return {
      words, at, end: lead + c,
      /* time `needle` (a word or phrase of say) is spoken, else fallback; numbers are taken as seconds */
      t(needle, fallback = null, from = 0) {
        if (needle == null || needle === "") return fallback;
        if (typeof needle === "number" && isFinite(needle)) needle = String(needle);
        /* a number is a WORD of say first ("213" in "213 to 208"), seconds only with an explicit "s" ("1.5s") or
           when it is small enough to be a time (<= 20). Before 2026-12-17 every bare number was seconds, so
           count_at: "213" started the count 213 s (3½ min) into the beat in the Studio / live stage. */
        const str = String(needle).trim();
        if (/^\d+(\.\d+)?\s*s$/.test(str)) return parseFloat(str);
        const i = find(str, from);
        if (i >= 0) return at[i];
        if (/^\d+(\.\d+)?$/.test(str)) { const v = parseFloat(str); return v <= 20 ? v : fallback; }
        return fallback;
      },
      has(needle) { return find(needle) >= 0; },
    };
  };

  /* ------------------------------------------------------------------ numbers */
  /* English video (S.latinDigits: slide digits / project `_digits` / LTR theme) => 0-9 even on an RTL-text beat */
  const latinDigits = (dir) => Boolean(dir === "ltr" || (S.latinDigits ? S.latinDigits() : ((S.slide && S.slide.digits === "latin") || (S.theme && S.theme.digits === "latin"))));
  VK.digits = (str, dir) => (latinDigits(dir) ? String(str) : S.fa ? S.fa(String(str)).replace(/%/g, "٪") : String(str));
  VK.num = (v, dec = 0, dir = "rtl", thousands = true) => {
    const neg = v < 0; const s = Math.abs(v).toFixed(dec);
    let [i, f] = s.split(".");
    const fa = !latinDigits(dir);
    if (thousands && i.length > 3) i = i.replace(/\B(?=(\d{3})+(?!\d))/g, fa ? "٬" : ",");
    const out = (neg ? "−" : "") + i + (f ? (fa ? "٫" : ".") + f : "");
    return fa ? S.fa(out) : out;
  };
  VK.toNum = (v) => (S.toNum ? S.toNum(v) : parseFloat(v) || 0);
  VK.decimalsOf = (v) => { const m = String(v ?? "").replace(/[۰-۹]/g, (d) => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).match(/[.٫](\d+)/); return m ? m[1].length : 0; };
  VK.ordinalFa = (n) => (["", "اول", "دوم", "سوم", "چهارم", "پنجم", "ششم", "هفتم", "هشتم", "نهم", "دهم"][n] || S.fa(String(n)) + "م");
  VK.pad2 = (n, dir) => VK.digits(String(n).padStart(2, "0"), dir);

  /* ------------------------------------------------------------------ DOM helpers */
  VK.div = (parent, style, cls = "", tag = "div") => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (style) Object.assign(e.style, style);
    if (parent) parent.appendChild(e);
    return e;
  };
  VK.rich = (el, str) => { el.innerHTML = S.rich ? S.rich(String(str ?? "")) : String(str ?? ""); return el; };
  VK.plain = (s) => String(s ?? "").replace(/\*|~~|~|==|__/g, "");
  const NS = "http://www.w3.org/2000/svg";
  VK.svg = (parent, w = 1920, h = 1080, style) => {
    const e = document.createElementNS(NS, "svg");
    e.setAttribute("width", w); e.setAttribute("height", h); e.setAttribute("viewBox", `0 0 ${w} ${h}`);
    Object.assign(e.style, { position: "absolute", left: "0", top: "0", overflow: "visible", pointerEvents: "none" }, style || {});
    parent.appendChild(e); return e;
  };
  VK.svgEl = (svg, tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs || {}) e.setAttribute(k, attrs[k]); svg.appendChild(e); return e; };
  /* a stroked path whose drawn fraction is set with .draw(u) (0..1) */
  VK.path = (svg, d, attrs = {}) => {
    const p = VK.svgEl(svg, "path", Object.assign({ d, fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" }, attrs));
    let len = 0;
    try { len = p.getTotalLength(); } catch (_) { len = 0; }
    if (!len) len = 3000;
    p.setAttribute("stroke-dasharray", `${len} ${len}`);
    p.draw = (u) => { p.setAttribute("stroke-dashoffset", (len * (1 - C01(u))).toFixed(1)); };
    p.draw(0); p.len = len;
    return p;
  };
  /* hand-drawn (wobbly, seeded) shapes around a box {x,y,w,h} in stage px */
  VK.handPath = (kind, b, key = "hand") => {
    const r = VK.rng(key);
    const j = (a) => (r() - 0.5) * 2 * a;
    const { x, y, w, h } = b;
    if (kind === "circle" || kind === "ellipse") {
      const cx = x + w / 2, cy = y + h / 2, rx = w / 2 + 34, ry = h / 2 + 26, n = 28;
      const a0 = -2.4 + j(0.3); let d = "";
      for (let i = 0; i <= n + 3; i += 1) {
        const a = a0 + (i / n) * Math.PI * 2 * 1.06;
        const k = 1 + j(0.035) + (i > n ? 0.06 : 0);
        d += `${i ? "L" : "M"} ${(cx + Math.cos(a) * rx * k).toFixed(1)} ${(cy + Math.sin(a) * ry * k).toFixed(1)} `;
      }
      return d;
    }
    if (kind === "box") {
      const p = 18;
      return `M ${x - p + j(6)} ${y - p + j(4)} L ${x + w + p + j(6)} ${y - p + j(6)} L ${x + w + p + j(5)} ${y + h + p + j(5)} L ${x - p + j(5)} ${y + h + p + j(6)} L ${x - p + j(4)} ${y - p + 10 + j(4)}`;
    }
    if (kind === "strike") return `M ${x - 10} ${y + h * 0.55 + j(4)} C ${x + w * 0.3} ${y + h * 0.45 + j(8)}, ${x + w * 0.7} ${y + h * 0.62 + j(8)}, ${x + w + 10} ${y + h * 0.5 + j(4)}`;
    /* underline (default): slightly curved double pass */
    const yy = y + h + 6;
    return `M ${x - 6} ${yy + j(3)} C ${x + w * 0.35} ${yy + 8 + j(5)}, ${x + w * 0.65} ${yy - 4 + j(5)}, ${x + w + 8} ${yy + 4 + j(3)} M ${x + w * 0.08} ${yy + 16 + j(3)} C ${x + w * 0.4} ${yy + 20 + j(4)}, ${x + w * 0.7} ${yy + 12 + j(4)}, ${x + w * 0.94} ${yy + 18 + j(3)}`;
  };
  /* rect of an element in stage coordinates (stage may be CSS-scaled by a host) */
  VK.rect = (el) => {
    const st = document.getElementById("stage") || document.body;
    const sr = st.getBoundingClientRect(), r = el.getBoundingClientRect();
    const k = 1920 / (sr.width || 1920);
    return { x: (r.left - sr.left) * k, y: (r.top - sr.top) * k, w: r.width * k, h: r.height * k };
  };
  /* shrink font-size until the element fits its box (build time; deterministic for a given font) */
  /* natural (content) width: a block's scrollWidth is its box width, so measure it as inline-block */
  const natW = (el) => {
    const k = 1920 / (((document.getElementById("stage") || document.body).getBoundingClientRect().width) || 1920);
    const r = document.createRange(); r.selectNodeContents(el);
    return r.getBoundingClientRect().width * k;
  };
  VK.fit = (el, { maxW, maxH, min = 28 } = {}) => {
    let fs = parseFloat(getComputedStyle(el).fontSize) || 60;
    for (let i = 0; i < 40; i += 1) {
      const over = (maxW && natW(el) > maxW + 1) || (maxH && el.scrollHeight > maxH + 1) || el.scrollWidth > el.clientWidth + 1;
      if (!over || fs <= min) break;
      fs = Math.max(min, fs * 0.94); el.style.fontSize = fs.toFixed(1) + "px";
    }
    return fs;
  };
  VK.img = (parent, src, style) => {
    const im = document.createElement("img");
    im.src = src; im.alt = ""; im.decoding = "sync";
    Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover" }, style || {});
    im.onerror = () => { im.style.visibility = "hidden"; };
    parent.appendChild(im);
    if (S._imgs) S._imgs.push(im);
    return im;
  };
  /* bundled fallback images (khordegir/assets) */
  VK.asset = (name) => `../assets/${name}`;

  /* ------------------------------------------------------------------ the per-template context */
  VK.ctx = function (s, A, { texts = [], name = "vk" } = {}) {
    const dir = VK.dirOf(s, ...texts);
    const fa = dir === "rtl";
    const th = (S.theme && (S.theme.colors || S.theme.tokens)) || {};
    const col = (k, d) => (A && A.color ? A.color(k) : th[k]) || d;
    const clock = VK.clock(s);
    const res = (p) => (p && A && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const font = fa ? "Vazirmatn, Inter, sans-serif" : "Inter, Montserrat, Vazirmatn, sans-serif";
    const display = fa ? "Vazirmatn, sans-serif" : "Montserrat, Inter, Vazirmatn, sans-serif";
    let hooks = 0;
    const X = {
      s, A, dir, fa, clock, res, font, display, name,
      accent: col("accent", "#FFD600"), danger: col("danger", "#E53935"), good: th.good || "#22C55E",
      text: th.text || "#F8FAFC", muted: th.muted || "#94A3B8", bg: th.bg || "#090D16", cool: "#38BDF8",
      /* `start` / `end` sides in physical CSS terms (for absolute positioning) */
      start: fa ? "right" : "left", end: fa ? "left" : "right", sign: fa ? -1 : 1,
      at: (w, fb) => clock.t(w, fb),
      /* when a count-up / reveal STARTS: never later than `max` s after the beat appears (default 0.3), whatever word
         `needle` names — the numbers must never sit at 0 in the Studio, the live stage, the editor or a render */
      countAt: (w, fb = 0.3, max = 0.3) => { const v = clock.t(w, fb); return VK.clamp(isFinite(v) && v != null ? v : fb, 0.1, max); },
      /* the template's reveal is complete at `sec`: a stalled / paused playback clock jumps there (Stage.settleAt) */
      settle: (sec) => { if (S.settleAt) S.settleAt(sec); },
      cue: (t, type, label) => { if (S.fx && S.fx.cue && isFinite(t)) S.fx.cue(Math.max(0, t), type, label || name); },
      /* minimum clip length (entrances end) — the engine adds the hold */
      hold: (sec) => { if (S.tl) S.tl.to({}, { duration: Math.max(2.5, sec) }, 0); },
      seek: (fn) => {
        hooks += 1;
        S.onSeek((t) => { try { fn(t); } catch (e) { if (window.console) console.error(`[${name}] seek`, e && e.message); } });
      },
      label: (en, faTxt) => (fa ? faTxt : en),
    };
    X.root = VK.div(A.root, {
      position: "absolute", inset: "0", overflow: "hidden", direction: dir, fontFamily: font, color: X.text,
      background: `radial-gradient(ellipse at 50% 38%, #172033 0%, ${X.bg} 72%)`,
    }, `vk-root vk-${name} fullbleed`);
    X.root.setAttribute("data-cine-keep", "1");
    X.root.setAttribute("dir", dir);
    return X;
  };

  /* ------------------------------------------------------------------ reusable layers */
  /* full-frame photo plate: dim + blur + slow push (Ken Burns), or an accent-lit gradient when no photo */
  VK.DIM_MAX = 0.55;
  VK.backdrop = function (X, src, { dim = 0.62, blur = 0, zoom = [1.0, 1.07], pan = [0, -18], dur = 14, glow = true } = {}) {
    const wrap = VK.div(X.root, { position: "absolute", inset: "0", overflow: "hidden" }, "vk-plate");
    let im = null;
    // Visible pictures (PRINCIPLES #20 addendum, 2026-12-17): a slide's own `dim` (0–1) wins; otherwise the plate is
    // dimmed at most VK.DIM_MAX so the photo actually reads. Themes flagged legacyLook (english-convey, the published
    // videos) keep the old darker plates.
    const legacy = Boolean(S.theme && S.theme.legacyLook);
    const sd = X.s && X.s.dim != null && X.s.dim !== "" && isFinite(+X.s.dim) ? clamp(+X.s.dim, 0, 0.95) : null;
    if (sd != null) dim = sd; else if (!legacy) dim = Math.min(dim, VK.DIM_MAX);
    wrap.dim = dim;
    if (src) {
      im = VK.img(wrap, X.res(src), { transformOrigin: "50% 45%", filter: blur ? `blur(${blur}px)` : "" });
      VK.div(wrap, { position: "absolute", inset: "0", background: `linear-gradient(180deg, rgba(5,8,14,${(dim * 0.75).toFixed(2)}) 0%, rgba(5,8,14,${dim.toFixed(2)}) 55%, rgba(5,8,14,${Math.min(legacy ? 0.96 : 0.86, dim + (legacy ? 0.22 : 0.2)).toFixed(2)}) 100%)` });
    } else if (glow) {
      VK.div(wrap, { position: "absolute", width: "1400px", height: "1400px", left: X.fa ? "-420px" : "940px", top: "-620px", borderRadius: "50%", background: `radial-gradient(circle, ${X.accent}22 0%, transparent 62%)` });
      VK.div(wrap, { position: "absolute", inset: "0", backgroundImage: "linear-gradient(rgba(248,250,252,.035) 2px,transparent 2px),linear-gradient(90deg,rgba(248,250,252,.035) 2px,transparent 2px)", backgroundSize: "96px 96px", maskImage: "radial-gradient(ellipse at 50% 50%, #000 30%, transparent 80%)", WebkitMaskImage: "radial-gradient(ellipse at 50% 50%, #000 30%, transparent 80%)" });
    }
    VK.div(wrap, { position: "absolute", inset: "0", background: "radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,.55) 100%)" });
    wrap.update = (t) => {
      if (!im) return;
      const u = E.inOutCubic(t / dur);
      im.style.transform = `translate3d(${(pan[0] * u * X.sign).toFixed(2)}px,${(pan[1] * u).toFixed(2)}px,0) scale(${lerp(zoom[0], zoom[1], u).toFixed(4)})`;
    };
    wrap.img = im;
    return wrap;
  };
  /* a photo in a rounded frame with its own Ken Burns */
  VK.frame = function (X, parent, src, { x, y, w, h, radius = 28, zoom = [1.04, 1.12], pan = [-16, -8], dur = 12, shadow = true, border = true } = {}) {
    const f = VK.div(parent, { position: "absolute", left: x + "px", top: y + "px", width: w + "px", height: h + "px", borderRadius: radius + "px", overflow: "hidden", background: "#111827",
      boxShadow: shadow ? "0 40px 90px rgba(0,0,0,.55)" : "none", outline: border ? "2px solid rgba(255,255,255,.10)" : "none", outlineOffset: "-2px" }, "vk-frame");
    const im = src ? VK.img(f, X.res(src)) : null;
    f.update = (t) => { if (!im) return; const u = E.inOutCubic(t / dur); im.style.transform = `translate3d(${(pan[0] * u * X.sign).toFixed(1)}px,${(pan[1] * u).toFixed(1)}px,0) scale(${lerp(zoom[0], zoom[1], u).toFixed(4)})`; };
    f.img = im;
    return f;
  };
  /* small caps eyebrow with an accent rule that draws in */
  VK.eyebrow = function (X, parent, text, style) {
    const e = VK.div(parent, Object.assign({ display: "flex", alignItems: "center", gap: "18px", font: `800 ${X.fa ? 30 : 26}px/1.2 ${X.font}`, letterSpacing: X.fa ? "0" : ".2em", color: X.accent, textTransform: X.fa ? "none" : "uppercase" }, style || {}), "t-eyebrow vk-eyebrow");
    const rule = VK.div(e, { width: "64px", height: "5px", borderRadius: "3px", background: X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    VK.rich(VK.div(e, {}, "", "span"), text);
    e.update = (t, t0 = 0) => { const u = VK.tw(t, t0, 0.5, "outExpo"); rule.style.transform = `scaleX(${u.toFixed(3)})`; e.style.opacity = E.smooth((t - t0) / 0.3).toFixed(3); e.style.transform = `translate3d(${((1 - u) * 24 * X.sign).toFixed(1)}px,0,0)`; };
    return e;
  };
  /* per-word spans (keeps *accent* markup per word); returns [{el, word, emph}] */
  VK.words = function (X, parent, text, { emphColor, gap = "0.28em" } = {}) {
    const out = [];
    const raw = String(text || "");
    /* tokenise on spaces but keep *…* groups together */
    const toks = raw.match(/\*[^*]+\*|~[^~]+~|\S+/g) || [];
    toks.forEach((tk) => {
      const emph = /^\*.*\*$/.test(tk), neg = /^~.*~$/.test(tk);
      const inner = emph || neg ? tk.slice(1, -1) : tk;
      inner.split(/\s+/).filter(Boolean).forEach((w) => {
        const sp = VK.div(parent, { display: "inline-block", marginInlineEnd: gap, willChange: "transform,opacity" }, "vk-word", "span");
        VK.rich(sp, w);
        if (emph) sp.style.color = emphColor || X.accent;
        if (neg) sp.style.color = X.danger;
        out.push({ el: sp, word: VK.plain(w), emph: emph || neg });
      });
    });
    return out;
  };
  /* times for a list of words: each word lands when spoken (if it is in say), else evenly after `t0` */
  VK.wordTimes = function (X, words, t0 = 0.3, step = 0.16) {
    let from = 0, last = t0 - step;
    return words.map((w) => {
      const i = X.clock.t(w.word, null, from);
      let t = i != null ? i : last + step;
      t = Math.max(t, last + 0.06);
      if (i != null) from = i;
      last = t; return t;
    });
  };
  /* a big stamp (✓ TRUE / ✗ FALSE …) */
  VK.stamp = function (X, parent, text, color, style) {
    const st = VK.div(parent, Object.assign({ position: "absolute", padding: "18px 42px", border: `10px solid ${color}`, borderRadius: "22px", color, font: `900 ${X.fa ? 96 : 92}px/1 ${X.display}`,
      letterSpacing: X.fa ? "0" : ".06em", textTransform: "uppercase", background: "rgba(8,10,16,.25)", boxShadow: `0 0 0 4px rgba(0,0,0,.15), inset 0 0 40px ${color}33`, whiteSpace: "nowrap", opacity: "0", mixBlendMode: "normal" }, style || {}), "vk-stamp");
    VK.rich(st, text);
    st.update = (t, t0, rot = -8) => {
      const u = C01((t - t0) / 0.22);
      st.style.opacity = (t < t0 ? 0 : 1).toFixed(2);
      st.style.transform = `rotate(${rot}deg) scale(${lerp(2.4, 1, E.inExpo(u)).toFixed(3)})`;
    };
    return st;
  };
  /* circular progress ring (countdown / percentage) */
  VK.ring = function (X, parent, { size = 180, stroke = 14, color, track = "rgba(255,255,255,.12)" } = {}) {
    const box = VK.div(parent, { position: "absolute", width: size + "px", height: size + "px" }, "vk-ring");
    const svg = VK.svg(box, size, size);
    const r = (size - stroke) / 2, c = 2 * Math.PI * r;
    VK.svgEl(svg, "circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: track, "stroke-width": stroke });
    const arc = VK.svgEl(svg, "circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: color || X.accent, "stroke-width": stroke, "stroke-linecap": "round", transform: `rotate(-90 ${size / 2} ${size / 2})`, "stroke-dasharray": `${c} ${c}` });
    const label = VK.div(box, { position: "absolute", inset: "0", display: "flex", alignItems: "center", justifyContent: "center", font: `900 ${Math.round(size * 0.42)}px/1 ${X.display}`, color: X.text });
    box.set = (u, txt) => { arc.setAttribute("stroke-dashoffset", (c * (1 - C01(u))).toFixed(2)); if (txt != null) label.textContent = txt; };
    box.set(0, "");
    return box;
  };
  /* a pill (chip) */
  VK.pill = function (X, parent, text, { color, bg, size = 28, style } = {}) {
    const p = VK.div(parent, Object.assign({ display: "inline-flex", alignItems: "center", gap: "12px", padding: `${Math.round(size * 0.42)}px ${Math.round(size * 0.9)}px`, borderRadius: "999px",
      font: `800 ${size}px/1 ${X.font}`, color: color || "#0B0F17", background: bg || X.accent, letterSpacing: X.fa ? "0" : ".08em", whiteSpace: "nowrap" }, style || {}), "vk-pill");
    VK.rich(p, text);
    return p;
  };
  /* film grain-free "light sweep" across an element (gloss) */
  VK.sheen = function (parent) {
    const sh = VK.div(parent, { position: "absolute", inset: "0", pointerEvents: "none", background: "linear-gradient(105deg, transparent 35%, rgba(255,255,255,.22) 50%, transparent 65%)", backgroundSize: "300% 100%", opacity: "0", mixBlendMode: "screen" }, "vk-sheen");
    sh.update = (t, t0, dur = 0.9) => { const u = C01((t - t0) / dur); sh.style.opacity = (u > 0 && u < 1 ? 1 : 0).toFixed(2); sh.style.backgroundPosition = `${(100 - u * 100).toFixed(1)}% 0`; };
    return sh;
  };
  /* apply a {o, x, y, s, r, blur} state to an element */
  VK.set = (el, { o, x = 0, y = 0, s = 1, r = 0, blur = 0, clip } = {}) => {
    if (o != null) el.style.opacity = C01(o).toFixed(3);
    el.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) scale(${s.toFixed(4)})${r ? ` rotate(${r.toFixed(2)}deg)` : ""}`;
    el.style.filter = blur > 0.05 ? `blur(${blur.toFixed(2)}px)` : "";
    if (clip != null) el.style.clipPath = clip;
  };
  /* the standard "rise" entrance (y + fade + blur), returns the eased u */
  VK.rise = (el, t, t0, { dist = 40, dur = 0.6, ease = "outExpo", blur = 8, scale = 0 } = {}) => {
    const u = VK.tw(t, t0, dur, ease);
    VK.set(el, { o: E.smooth((t - t0) / (dur * 0.5)), y: (1 - u) * dist, blur: (1 - u) * blur, s: 1 + (1 - u) * scale });
    return u;
  };
  /* a reading-direction mask wipe (text that must keep its letters joined: Persian) */
  VK.wipe = (el, t, t0, dur = 0.6, dir = "rtl", ease = "outQuint") => {
    const u = VK.tw(t, t0, dur, ease) * 100;
    el.style.clipPath = dir === "rtl" ? `inset(-20% 0 -20% ${(100 - u).toFixed(2)}%)` : `inset(-20% ${(100 - u).toFixed(2)}% -20% 0)`;
    el.style.opacity = t >= t0 ? "1" : "0";
    return u / 100;
  };
  /* deck chapter list, like chapter_map: slide.chapters → _chapters → Stage._deckChapters → synthesized */
  VK.chapters = function (s, want = 0) {
    const pick = (a) => (Array.isArray(a) ? a.filter((c) => c != null && c !== "") : []);
    let ch = pick(s.chapters);
    if (!ch.length) ch = pick(s._chapters);
    if (!ch.length) ch = pick(S._deckChapters);
    ch = ch.map((c) => (typeof c === "object" ? Object.assign({}, c) : { title: String(c) }));
    while (ch.length < want) ch.push({ title: `${ch.length + 1}` });
    return ch;
  };
  /* list items: strings or {text,…} objects; "a | b" strings split into text + sub */
  VK.items = (v) => (Array.isArray(v) ? v : String(v || "").split(/\n/)).filter((x) => x != null && x !== "").map((x) => {
    if (typeof x === "object") return Object.assign({}, x, { text: x.text ?? x.title ?? x.label ?? "" });
    const [a, b] = String(x).split("|").map((p) => p.trim());
    return { text: a, sub: b || "" };
  });
})();

// viral-more ─────────────────────────────────────────────────────────────────────────────────────────────────
/* viral-more: shared helpers for the second viral-v2 template wave (headline_stack, social_post, search_bar,
   globe_spin, flight_route, calendar_flip, decode_fact, …). Appended block — nothing above this line changed.
   Same contract: pure functions of t, seeded randomness only, RTL-first.                                        */
(function () {
  "use strict";
  const S = window.Stage;
  if (!S || !S.VK) return;
  const VK = S.VK, E = VK.EASE, clamp = VK.clamp;
  VK.more = "1.0.0";

  /* ---- land mask: 1.5° grid (120 rows from lat +90, 240 cols from lon −180), 1 bit per cell (Natural-Earth-
     derived global-land-mask, public domain). Used by the dotted globe and the dotted flight map.            */
  const LAND_B64 = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAX/gAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB//+f//3sYAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAP9/n/////gAAAaEAZYAAAeAAAAAAAAAAAAAAAAAGn98f////8AAAPwAAAAAAAAcAAAAAAAAAAAAAADgAAOgP/////AAADAAAAAAAAAMAAAAAAAAAAAAAAA9xhhAAH///+AAAAAAAAHgAAP/8AA/AAAAAAAAAAdAAAAAAB///8AAAAAAAAYAAD//oAAAAAAAAAAAAAe8x63IAB///IAAAAAAABgDA/////wAAAAAwAEAAAA/wMf/gAf//oAAAAAAAAgHT/////z/+AABAB//wPI/+sEn4Bv//wAAAA/8AAAHf////////+D8wH/////1Q3mF4AP/4AAAAB//xif7v////////////A////////+B/gf/gAAAAH/94///f///////////GH////////wP5Af4AH4AAPx+H///////////////AAf//////9Nh+AP4ADAAA/3////////////////+AD///////8COMAHwAAAAD/P////////////////4AB/7/////4APwAAgAAAAD/P//////////////wfAAA+AH////4APzAAAAAAAH/D////////////+RhgAAAFAB////8AH/gAAAAAIAOj////////////4AHgAAAQAAv////gX/gAAAAAMBmP////////////wAPgAACAAAX////+f/4AAAAAyAwf////////////AAPAAAAAAAD////+f/uAAAAB3D//////////////8AOAAAAAAAB/////f/8AAAABHn//////////////9AIAAAAAAAB//////8wAAAAAMf//////////////9AQAAAAAAAAf/////2HAAAAAB///////////////4AAAAAAAAAAf/////+AgAAAAD///////////////4AAAAAAAAAAf//////QAAAAAB///yf//////////wAAAAAAAAAAf/////yAAAAAAB/z/gP//////////jAAAAAAAAAAf/////gAAAAAA/wY/gD/////////8HAAAAAAAAAAf////+AAAAAAA/gGfnn/////////wAAAAAAAAAAAf////+AAAAAAA/AAZ//////////1gGAAAAAAAAAAP////8AAAAAAA/ACM//////////hwEAAAAAAAAAAH////4AAAAAAAMLgAX/////////4wcAAAAAAAAAAH////4AAAAAAAN/gDC/////////wz8AAAAAAAAAAB////gAAAAAAAf/gAA/////////wLgAAAAAAAAAAA////AAAAAAAA//8YB/////////4EAAAAAAAAAAAAX///AAAAAAAB///f//////////4AAAAAAAAAAAAAf/5hAAAAAAAB//////z///////4AAAAAAAAAAAAAb/gBAAAAAAAH////8/5///////wAAAAAAAAAAAAAF/gBgAAAAAAP////+/4P//////wAAAAAAAAAAAAAE/gAAAAAAAAP////+f8wH/////gAAAAAAAAAAAAAAfgAAAAAAAAf/////P/4D/////IAAAAAAAAAAAAAAPgAQAAAAAAf/////v/8D//f/wAAAAAAAAAAAAAAAPgwOAAAAAAf/////n/4A/8P+AAAAAAAAAAAAAAAAHxwAwAAAAAf/////n/wAfwP8wAAAAAAAAAAAAAAAB/gAAAAAAAf/////z/gAfgH+AMAAAAAAAAAAAAAAAT8AAAAAAAf/////z+AAfAB/AIAAAAAAAAAAAAAAAB+AAAAAAAf/////94AAOAB/gIAAAAAAAAAAAAAAAAMAAAAAAAf//////AAAOAA/gAAAAAAAAAAAAAAAAAEBQAAAAAf/////+MAAGABHgHAAAAAAAAAAAAAAAACDfgAAAAH//////8AAHAACAAAAAAAAAAAAAAAAAABP/wAAAAH//////4AAFAAgADAAAAAAAAAAAAAAAAAP/4AAAAD//////4AABgAQABAAAAAAAAAAAAAAAAAP//gAAAA+D////wAAAAGYBwAAAAAAAAAAAAAAAAAH//wAAAAAA////wAAAADYDgAAAAAAAAAAAAAAAAAP//wAAAAAAf///AAAAABoPgQAAAAAAAAAAAAAAAAf//4AAAAAA///+AAAAAA0/OAAAAAAAAAAAAAAAAA///+AAAAAA///8AAAAAAYfASgAAAAAAAAAAAAAAA////AAAAAA///4AAAAAA8fYCYAAAAAAAAAAAAAAA////8AAAAAf//4AAAAAAODEj/AAAAAAAAAAAAAAA/////AAAAAP//wAAAAAAGAAAPgAAAAAAAAAAAAAAf////gAAAAP//wAAAAAADAABPwAAAAAAAAAAAAAAf////gAAAAH//wAAAAAAAOiAPYAAAAAAAAAAAAAAP////AAAAAH//wAAAAAAAASAAOCAAAAAAAAAAAAAP///+AAAAAH//4AAAAAAAAAEAAAAAAAAAAAAAAAAH///+AAAAAH//4AAAAAAAAAHhAAAAAAAAAAAAAAAH///8AAAAAP//4IAAAAAAAAvjAAAAAAAAAAAAAAAD///8AAAAAP//4cAAAAAAAB/jgAAAAAAAAAAAAAAA///8AAAAAP//h4AAAAAAAH/7gAAAAAAAAAAAAAAAf//4AAAAAP//B4AAAAAAAH//wAAAAAAAAAAAAAAAf//4AAAAAH/+AwIAAAAAAf//4AAAAAAAAAAAAAAAf//4AAAAAH//BwAAAAAAB///8AIAAAAAAAAAAAAAf//AAAAAAD//BwAAAAAAD///+AAAAAAAAAAAAAAAf/8AAAAAAD/+BgAAAAAAD////AAAAAAAAAAAAAAAf/4AAAAAAD/8AAAAAAAAH////AAAAAAAAAAAAAAAf/8AAAAAAD/8AAAAAAAAD////AAAAAAAAAAAAAAA//4AAAAAAB/4AAAAAAAAB////AAAAAAAAAAAAAAA//wAAAAAAA/wAAAAAAAAB////AAAAAAAAAAAAAAA//gAAAAAAA/gAAAAAAAAB/h//AAAAAAAAAAAAAAA//AAAAAAAA/AAAAAAAAAB8Av+AAAAAAAAAAAAAAA/8AAAAAAAAAAAAAAAAAAAAAP8AAQAAAAAAAAAAAB/8AAAAAAAAAAAAAAAAAAAAAH8AAIAAAAAAAAAAAB/4AAAAAAAAAAAAAAAAAAAAADQAAOAAAAAAAAAAAB/gAAAAAAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAAAB+AAAAAAAAAAAAAAAAAAAAAAA4AAIAAAAAAAAAAAB/AAAAAAAAAAAAAAAAAAAAAAAYAAwIAAAAAAAAAAB8AAAAAAAAAAAAAAAAAAAAAAAAADAAAAAAAAAAAAD4AAAAAAAAAAAAAAAAAAAAAAAAAHAAAAAAAAAAAAD8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAOAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKAAAAAAAAAAAAPwAAA//eDn8AAAAAAAAAAAAAAAACAAAAAAAAAAAD//+B///////wAAAAAAAAAAAAAAA/AAAAAAAACADv//8f////////+AAAAAAAAAAAAAB/gAAAABQ///////8//////////8AAAAAAAAABAAAHwAAAAH///////////////////+AAAAAAAcUD////gAAAAP///////////////////wAAAAA////////+AAAAP////////////////////AAAAHB///////4AAAAP/////////////////////gAAAD///////8wIAHA//////////////////////gAAAAP///////4AA/gD////////////////////8AAAAA/////////+AAP//////////////////////AAAAP//////////H////////////////////////8A/wD/////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////";
  let LB = null;
  VK.LAND_STEP = 1.5;
  VK.isLand = (lat, lon) => {
    if (!LB) { const bin = atob(LAND_B64); LB = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i += 1) LB[i] = bin.charCodeAt(i); }
    const r = clamp(Math.floor((90 - lat) / 1.5), 0, 119);
    const c = ((Math.floor((lon + 180) / 1.5) % 240) + 240) % 240;
    const k = r * 240 + c;
    return ((LB[k >> 3] >> (7 - (k & 7))) & 1) === 1;
  };
  /* every land cell centre once (cached): [{lat, lon}] */
  let LAND_PTS = null;
  VK.landPoints = () => {
    if (LAND_PTS) return LAND_PTS;
    LAND_PTS = [];
    for (let r = 0; r < 120; r += 1) for (let c = 0; c < 240; c += 1) {
      const lat = 90 - (r + 0.5) * 1.5, lon = -180 + (c + 0.5) * 1.5;
      if (VK.isLand(lat, lon)) LAND_PTS.push({ lat, lon });
    }
    return LAND_PTS;
  };
  /* orthographic projection around (lat0, lon0): {x, y} in unit-sphere coords, z > 0 = facing the viewer */
  const RAD = Math.PI / 180;
  VK.ortho = (lat, lon, lat0, lon0) => {
    const p = lat * RAD, l = (lon - lon0) * RAD, p0 = lat0 * RAD;
    const cp = Math.cos(p);
    return { x: cp * Math.sin(l), y: -(Math.cos(p0) * Math.sin(p) - Math.sin(p0) * cp * Math.cos(l)), z: Math.sin(p0) * Math.sin(p) + Math.cos(p0) * cp * Math.cos(l) };
  };
  /* great-circle interpolation between two {lat, lon} points (u 0..1) */
  VK.slerpGeo = (a, b, u) => {
    const v = (q) => [Math.cos(q.lat * RAD) * Math.cos(q.lon * RAD), Math.cos(q.lat * RAD) * Math.sin(q.lon * RAD), Math.sin(q.lat * RAD)];
    const A = v(a), B = v(b);
    const d = Math.acos(clamp(A[0] * B[0] + A[1] * B[1] + A[2] * B[2], -1, 1));
    if (d < 1e-6) return { lat: a.lat, lon: a.lon };
    const sa = Math.sin((1 - u) * d) / Math.sin(d), sb = Math.sin(u * d) / Math.sin(d);
    const x = sa * A[0] + sb * B[0], y = sa * A[1] + sb * B[1], z = sa * A[2] + sb * B[2];
    return { lat: Math.atan2(z, Math.hypot(x, y)) / RAD, lon: Math.atan2(y, x) / RAD };
  };
  VK.geoDist = (a, b) => { // km, haversine
    const dp = (b.lat - a.lat) * RAD, dl = (b.lon - a.lon) * RAD;
    const h = Math.sin(dp / 2) ** 2 + Math.cos(a.lat * RAD) * Math.cos(b.lat * RAD) * Math.sin(dl / 2) ** 2;
    return 2 * 6371 * Math.asin(Math.sqrt(h));
  };
  /* a few well-known places (lat, lon) so a deck can say place: Tehran instead of coordinates */
  VK.PLACES = {
    tehran: [35.69, 51.39], "تهران": [35.69, 51.39], iran: [32.4, 53.7], "ایران": [32.4, 53.7], isfahan: [32.65, 51.67], "اصفهان": [32.65, 51.67],
    shiraz: [29.59, 52.58], "شیراز": [29.59, 52.58], mashhad: [36.3, 59.6], "مشهد": [36.3, 59.6], tabriz: [38.08, 46.29], "تبریز": [38.08, 46.29],
    istanbul: [41.01, 28.98], "استانبول": [41.01, 28.98], dubai: [25.2, 55.27], "دبی": [25.2, 55.27], london: [51.51, -0.13], "لندن": [51.51, -0.13],
    paris: [48.86, 2.35], "پاریس": [48.86, 2.35], berlin: [52.52, 13.4], "برلین": [52.52, 13.4], rome: [41.9, 12.5], "رم": [41.9, 12.5],
    "new york": [40.71, -74.0], "نیویورک": [40.71, -74.0], "los angeles": [34.05, -118.24], "لس‌آنجلس": [34.05, -118.24], toronto: [43.65, -79.38], "تورنتو": [43.65, -79.38],
    tokyo: [35.68, 139.69], "توکیو": [35.68, 139.69], beijing: [39.9, 116.4], "پکن": [39.9, 116.4], delhi: [28.61, 77.21], "دهلی": [28.61, 77.21],
    moscow: [55.76, 37.62], "مسکو": [55.76, 37.62], cairo: [30.04, 31.24], "قاهره": [30.04, 31.24], sydney: [-33.87, 151.21], "سیدنی": [-33.87, 151.21],
    "sao paulo": [-23.55, -46.63], "سائوپائولو": [-23.55, -46.63], "cape town": [-33.92, 18.42], "کیپ‌تاون": [-33.92, 18.42],
  };
  VK.geo = (o) => {
    if (!o) return null;
    if (o.lat != null && o.lon != null) return { lat: VK.toNum(o.lat), lon: VK.toNum(o.lon) };
    const k = String(o.place || o.name || "").trim().toLowerCase().replace(/\u200c/g, "‌");
    const p = VK.PLACES[k] || VK.PLACES[String(o.place || o.name || "").trim()];
    return p ? { lat: p[0], lon: p[1] } : null;
  };

  /* ---- a 1:1 canvas layer (stage px), redrawn from t on every seek */
  VK.canvas = (parent, w = 1920, h = 1080, style) => {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    Object.assign(c.style, { position: "absolute", left: "0", top: "0", width: w + "px", height: h + "px" }, style || {});
    parent.appendChild(c);
    c.g = c.getContext("2d");
    return c;
  };

  /* ---- text effects (single text node: Persian letters keep joining) */
  /* typed prefix of str at progress u (by code point; ZWNJ kept with its letter) */
  VK.typed = (str, u) => {
    const cps = Array.from(String(str || ""));
    const n = Math.round(clamp(u, 0, 1) * cps.length);
    return cps.slice(0, n).join("");
  };
  const GLYPHS_FA = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی";
  const GLYPHS_EN = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#%&@";
  /* decode effect: characters before the front are final, the next `band` ones are seeded noise that changes at
     24 fps, the rest are hidden (or noise when keepLength) */
  VK.scramble = (str, u, t, key = "scr", band = 6, keepLength = true) => {
    const cps = Array.from(String(str || ""));
    const front = Math.floor(clamp(u, 0, 1) * (cps.length + band));
    const r = VK.rng(key + ":" + Math.floor(t * 24));
    const fa = VK.hasFa(str);
    let out = "";
    cps.forEach((ch, i) => {
      if (i < front - band || /\s/.test(ch)) { out += i < front - band || keepLength ? ch : ""; return; }
      if (i < front || keepLength) { const set = fa ? GLYPHS_FA : GLYPHS_EN; out += set[Math.floor(r() * set.length)]; }
    });
    return out;
  };
  /* time of the k-th word of `say` (index into the narration clock), clamped */
  VK.wordAt = (X, k, fb = 0) => (X.clock.at.length ? X.clock.at[clamp(k, 0, X.clock.at.length - 1)] : fb);

  /* ---- paper look (cream newsprint with fibres and a soft edge burn), as CSS background */
  VK.PAPER = "radial-gradient(ellipse at 30% 20%, rgba(255,255,255,.35), transparent 60%), radial-gradient(ellipse at 80% 90%, rgba(120,90,40,.18), transparent 55%), repeating-linear-gradient(97deg, rgba(90,70,40,.035) 0 2px, transparent 2px 7px), #EFE6D2";
  VK.INK = "#1A1612";
  /* a marker highlight bar behind an inline element (sweeps in reading direction) */
  VK.marker = (X, el, color) => {
    el.style.backgroundImage = `linear-gradient(${color || "rgba(255,214,0,.85)"}, ${color || "rgba(255,214,0,.85)"})`;
    el.style.backgroundRepeat = "no-repeat";
    el.style.backgroundPosition = X.fa ? "100% 88%" : "0 88%";
    el.style.backgroundSize = "0% 62%";
    el.style.boxDecorationBreak = "clone"; el.style.webkitBoxDecorationBreak = "clone";
    el.sweep = (u) => { el.style.backgroundSize = `${(clamp(u, 0, 1) * 100).toFixed(1)}% 62%`; };
    return el;
  };

  /* ---- calendars (no Date object: civil-day arithmetic, deterministic) */
  VK.days = (y, m, d) => { // days since 1970-01-01 (proleptic Gregorian)
    y -= m <= 2 ? 1 : 0;
    const era = Math.floor(y / 400), yoe = y - era * 400;
    const doy = Math.floor((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5) + d - 1;
    const doe = yoe * 365 + Math.floor(yoe / 4) - Math.floor(yoe / 100) + doy;
    return era * 146097 + doe - 719468;
  };
  VK.civil = (z) => {
    z += 719468;
    const era = Math.floor(z / 146097), doe = z - era * 146097;
    const yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
    const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100));
    const mp = Math.floor((5 * doy + 2) / 153), d = doy - Math.floor((153 * mp + 2) / 5) + 1, m = mp + (mp < 10 ? 3 : -9);
    return [yoe + era * 400 + (m <= 2 ? 1 : 0), m, d];
  };
  VK.weekday = (z) => ((z % 7) + 7 + 4) % 7; // 0 = Sunday
  VK.g2j = (gy, gm, gd) => {
    const gdm = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    let jy;
    if (gy > 1600) { jy = 979; gy -= 1600; } else { jy = 0; gy -= 621; }
    const gy2 = gm > 2 ? gy + 1 : gy;
    let days = 365 * gy + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100) + Math.floor((gy2 + 399) / 400) - 80 + gd + gdm[gm - 1];
    jy += 33 * Math.floor(days / 12053); days %= 12053;
    jy += 4 * Math.floor(days / 1461); days %= 1461;
    if (days > 365) { jy += Math.floor((days - 1) / 365); days = (days - 1) % 365; }
    const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30);
    const jd = 1 + (days < 186 ? days % 31 : (days - 186) % 30);
    return [jy, jm, jd];
  };
  VK.MONTHS = {
    jalali: ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"],
    gregorian_fa: ["ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن", "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر"],
    gregorian: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
  };
  VK.WEEKDAYS = { fa: ["یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه"], en: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"] };
  /* "2024-03-21" / "2024/3/21" (Gregorian) or "1403/01/01" (Jalali when year < 1700) → epoch day */
  VK.parseDate = (str) => {
    const m = String(str || "").replace(/[۰-۹]/g, (d) => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).match(/(\d{3,4})\D+(\d{1,2})\D+(\d{1,2})/);
    if (!m) return null;
    let [y, mo, d] = [+m[1], +m[2], +m[3]];
    if (y < 1700) { // Jalali → Gregorian by search around the estimate (exact, small loop)
      const est = VK.days(y + 621, 3, 21) + (mo <= 6 ? (mo - 1) * 31 : 186 + (mo - 7) * 30) + d - 1;
      for (let z = est - 3; z <= est + 3; z += 1) { const g = VK.civil(z), j = VK.g2j(g[0], g[1], g[2]); if (j[0] === y && j[1] === mo && j[2] === d) return z; }
      return est;
    }
    return VK.days(y, mo, d);
  };

  /* ---- seeded particle field: n particles {x, y, vx, vy, r, s, e, k} for bursts/confetti */
  VK.particles = (key, n, opts = {}) => {
    const r = VK.rng(key), out = [];
    for (let i = 0; i < n; i += 1) {
      const a = (opts.angle != null ? opts.angle : -Math.PI / 2) + (r() - 0.5) * (opts.spread != null ? opts.spread : Math.PI * 2);
      const sp = (opts.speed || 900) * (0.45 + r() * 0.8);
      out.push({ vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, rot: (r() - 0.5) * 720, s: 0.6 + r() * 0.8, k: i, d: r() * (opts.jitter || 0), r1: r(), r2: r() });
    }
    return out;
  };

  /* ---- hand-drawn arrow (shaft + head) from (x1,y1) to (x2,y2): returns {shaft, head} path strings */
  VK.arrowPath = (x1, y1, x2, y2, key = "arw", bend = 0.18, head = 46) => {
    const r = VK.rng(key);
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1;
    const nx = -dy / L, ny = dx / L, b = L * bend * (r() < 0.5 ? 1 : -1);
    const cx = mx + nx * b, cy = my + ny * b;
    const ang = Math.atan2(y2 - cy, x2 - cx);
    const h1 = ang + Math.PI - 0.5, h2 = ang + Math.PI + 0.5;
    return {
      shaft: `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
      head: `M ${(x2 + Math.cos(h1) * head).toFixed(1)} ${(y2 + Math.sin(h1) * head).toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)} L ${(x2 + Math.cos(h2) * head).toFixed(1)} ${(y2 + Math.sin(h2) * head).toFixed(1)}`,
    };
  };
  /* keep trailing punctuation with a *starred* word ("*نه*." → "*نه.*") so VK.words never strands a dot */
  VK.glue = (str) => String(str || "").replace(/\*([^*]+)\*([.,!?؟،:;»”"…]+)/g, "*$1$2*");
  /* initials avatar (coloured disc) for social/comment templates */
  VK.avatar = (X, parent, name, size = 72, src) => {
    const hue = VK.hash(name || "x") % 360;
    const a = VK.div(parent, { width: size + "px", height: size + "px", borderRadius: "50%", flex: "0 0 auto", position: "relative", overflow: "hidden",
      background: `linear-gradient(135deg, hsl(${hue},70%,55%), hsl(${(hue + 40) % 360},70%,40%))`, display: "flex", alignItems: "center", justifyContent: "center",
      font: `800 ${Math.round(size * 0.42)}px/1 ${X.font}`, color: "#fff" }, "vk-avatar");
    if (src) VK.img(a, X.res(src)); else a.textContent = Array.from(VK.plain(name || "?").replace(/^@/, "").trim())[0] || "?";
    return a;
  };
})();
