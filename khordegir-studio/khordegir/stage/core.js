/* Khordegir Studio — stage runtime.
   One shared stage for: the offline editor preview (iframe) and the MP4 renderer (Playwright).
   Everything is driven by two paused GSAP 3 timelines that are *seeked*, never played by the clock:
     Stage.tl  : entrances, kinetic typography, transitions, animated logo
     Stage.amb : ambient motion (Ken Burns inside image frames, background glow/drift, dust, light sweep)
   so frame i of the video is strictly deterministic: Stage.seek(i / fps).                        */
(function () {
  "use strict";
  const MT = window.StageMotionTokens || { STAGE_ZOOM_CAP: 1.06, resolveFormat: () => ({ width: 1920, height: 1080 }), clampZoom: (z) => Math.min(1.06, Math.max(0.5, Number(z) || 1)) };
  let W = 1920, H = 1080;
  const S = window.Stage = {
    W, H, fps: 30, format: "16:9", ZOOM_CAP: MT.STAGE_ZOOM_CAP || 1.06,
    themes: {}, templates: {}, theme: null, tl: null, amb: null, slide: null,
    ready: false, _dur: 6, _base: "", _clipSeq: 0, _seekHooks: [], _mascots: [], _liveVoiceActive: false,
    capZoom: (z) => MT.clampZoom ? MT.clampZoom(z) : Math.min(1.06, Math.max(0.5, Number(z) || 1)),
    onSeek(fn) { if (typeof fn === "function") S._seekHooks.push(fn); },
    registerMascot(inst) { if (inst) S._mascots.push(inst); },
    getMascotState() { return S._mascots.length && S._mascots[0].getState ? S._mascots[0].getState() : null; },
    setMascotTone(toneCfg) {
      S._mascots.forEach((m) => { if (m && m.setTone) m.setTone(toneCfg); });
      return S.getMascotState();
    },
    setPuppetConfig(puppetCfg) {
      S._mascots.forEach((m) => { if (m && m.setPuppetConfig) m.setPuppetConfig(puppetCfg); });
      return S.getMascotState();
    },
    setLiveEmotion(name, intensity) {
      S._mascots.forEach((m) => { if (m && m.setLiveEmotion) m.setLiveEmotion(name, intensity); });
      return S.getMascotState();
    },
    triggerLiveGesture(name, opts) {
      S._mascots.forEach((m) => { if (m && m.triggerLiveGesture) m.triggerLiveGesture(name, opts); });
      return S.getMascotState();
    },
    setLiveVoice(sample, dt = 1 / 60) {
      const nextActive = Boolean(sample && sample.active !== false);
      const wasActive = S._liveVoiceActive;
      S._liveVoiceActive = nextActive;
      if (!nextActive) {
        if (S.setMicLevel) S.setMicLevel(0);
        if (wasActive) {
          S._mascots.forEach((m) => { if (m && m.seek) m.seek(S._t || 0); });
        }
        return S.getMascotState();
      }
      if (sample && sample.loudness != null && S.setMicLevel) S.setMicLevel(sample.loudness);
      let st = null;
      for (let i = 0; i < S._mascots.length; i += 1) {
        if (S._mascots[i] && S._mascots[i].applyLiveVoice) {
          st = S._mascots[i].applyLiveVoice(sample, dt);
        }
      }
      return st;
    },
    setFps(nextFps) {
      const clamped = Math.max(12, Math.min(120, Math.round(Number(nextFps) || 30)));
      S.fps = clamped;
      S._mascots.forEach((m) => { if (m && m.setFps) m.setFps(clamped); });
      return S.fps;
    },
    setPuppetDebug(opts) {
      S._puppetDebug = (typeof opts === "boolean")
        ? { enabled: opts, showPivots: true, showGraphs: true }
        : Object.assign({ enabled: false, showPivots: true, showGraphs: true }, opts || {});
      S._mascots.forEach((m) => { if (m && m.setDebugOverlay) m.setDebugOverlay(S._puppetDebug); });
      return S._puppetDebug;
    },
    setFormat(fmt) {
      const spec = MT.resolveFormat ? MT.resolveFormat(fmt) : { width: 1920, height: 1080 };
      W = S.W = spec.width;
      H = S.H = spec.height;
      S.format = fmt || "16:9";
      const st = document.getElementById("stage");
      if (st) {
        st.style.width = W + "px";
        st.style.height = H + "px";
        st.setAttribute("data-format", S.format);
      }
      if (document.body && !document.body.classList.contains("obs-body")) {
        document.body.style.width = W + "px";
        document.body.style.height = H + "px";
      }
      return { width: W, height: H, format: S.format };
    },
  };

  /* ---------------------------------------------------------------- utils */
  const FA = "۰۱۲۳۴۵۶۷۸۹";
  /* Digits follow the VIDEO's language, decided per slide (never a global default / the previous project):
     slide `digits:` ("latin" | "persian") > slide `dir: ltr` / `lang: en` > the project's decision stamped by
     load_project as `_digits` (langdigits.py: yaml lang/digits, LTR theme, or English narration) > theme
     (`digits: "latin"` / `dir: "ltr"`). English => 0-9 % , .   Persian => ۰-۹ ٪ ٬ ٫ */
  const LATIN_OF = { "٪": "%", "٫": ".", "٬": "," };
  const toLatin = S.toLatinDigits = (s) => String(s ?? "")
    .replace(/[۰-۹]/g, (d) => String(FA.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)))
    .replace(/[٪٫٬]/g, (c) => LATIN_OF[c]);
  const isLatinDigits = S.latinDigits = () => {
    const sl = S.slide || {}, th = S.theme || {};
    const dg = String(sl.digits || "").toLowerCase();
    if (dg === "latin" || dg === "en") return true;
    if (dg === "persian" || dg === "fa") return false;
    if (sl.dir === "ltr" || /^en/i.test(String(sl.lang || ""))) return true;
    if (sl._digits === "latin") return true;
    if (sl._digits === "persian") return false;
    return th.digits === "latin" || th.dir === "ltr";
  };
  /* Persian digits for Persian videos only; in an English video S.fa() hands back plain 0-9 (and turns any
     Persian digit / ٪ / ٫ / ٬ a template hard-codes into its Latin twin). */
  const faRaw = S.faDigits = (s) => String(s).replace(/[0-9]/g, (d) => FA[+d]);
  const fa = S.fa = (s) => (isLatinDigits() ? toLatin(s) : faRaw(s));
  const toNum = S.toNum = (v) => {
    if (typeof v === "number") return v;
    let s = String(v ?? "").replace(/[۰-۹]/g, (d) => FA.indexOf(d)).replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
    s = s.replace(/٫/g, ".").replace(/[٬,]/g, "").replace(/[^0-9.\-]/g, "");
    const n = parseFloat(s);
    return isNaN(n) ? 0 : n;
  };
  const decOf = S.decOf = (v) => {
    const s = String(v ?? "").replace(/[۰-۹]/g, "0").replace("٫", ".");
    const m = s.match(/\.(\d+)/);
    return m ? m[1].length : 0;
  };
  S.fmt = function (v, dec = 0, thousands = true) {
    const neg = v < 0; v = Math.abs(v);
    const s = v.toFixed(dec);
    let [i, f] = s.split(".");
    if (isLatinDigits()) {
      if (thousands && i.length > 3) i = i.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      return (neg ? "-" : "") + i + (f ? "." + f : "");
    }
    if (thousands && i.length > 3) i = i.replace(/\B(?=(\d{3})+(?!\d))/g, "٬");
    return (neg ? "-" : "") + faRaw(i + (f ? "٫" + f : ""));
  };
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const hasFa = S.hasFa = (s) => /[\u0620-\u064A\u0671-\u06D3\u06FA-\u06FF]/.test(String(s ?? ""));

  function applyRichMarkup(h) {
    return h
      .replace(/==([^=]+)==/g, '<span class="hl">$1</span>')
      .replace(/__([^_]+)__/g, '<span class="ul">$1</span>')
      .replace(/~~([^~]+)~~/g, '<span class="strike">$1</span>')
      .replace(/\*([^*]+)\*/g, '<span class="acc">$1</span>')
      .replace(/~([^~\n]+?)~(?![0-9])/g, '<span class="dng">$1</span>')
      .replace(/(^|[\s(«])_([^_]+)_/g, '$1<span class="mut">$2</span>')
      .replace(/\n/g, "<br>");
  }

  /* Rich text: *accent*  ~danger~  _muted_  ==highlight==  __underline__  ~~strike~~  newline -> <br>;
     Latin runs isolated LTR (keep latin digits); Persian digits applied only in RTL Persian runs. */
  S.rich = function (s) {
    s = String(s ?? "");
    if (!hasFa(s) && /[A-Za-z]/.test(s)) {
      return `<bdi dir="ltr" class="lat">${applyRichMarkup(esc(isLatinDigits() ? toLatin(s) : s))}</bdi>`;
    }
    let h = esc(s);
    const lat = [];
    h = h.replace(/\(?[A-Za-z][A-Za-z0-9.,&;:'’\-\/() ]*[A-Za-z0-9.)]|[A-Za-z]/g, (m) => {
      lat.push(m);
      return String.fromCharCode(0xE000 + lat.length - 1);
    });
    h = isLatinDigits() ? toLatin(h) : faRaw(h);
    h = applyRichMarkup(h)
      .replace(/([≈+−±])\s?([۰-۹][۰-۹٫٬]*\s?[٪%]?)/g, '<bdi dir="ltr">$1$2</bdi>');
    h = h.replace(/[\uE000-\uE0FF]/g, (m) => `<bdi dir="ltr" class="lat">${lat[m.charCodeAt(0) - 0xE000]}</bdi>`);
    return h;
  };
  S.plain = (s) => String(s ?? "").replace(/[*~=]/g, "");

  /* Safety net for English videos: whatever a template, a count-up tween or a hard-coded label writes into the
     stage (text nodes incl. SVG <text>, title/aria attributes), Persian/Arabic digits and ٪ ٫ ٬ become 0-9 % . ,
     The MutationObserver runs as a microtask, i.e. before the frame is painted or captured. Persian videos are
     never touched. */
  const NON_LATIN_DIGIT_RE = /[۰-۹٠-٩٪٫٬]/;
  S.latinizeDigits = function (root) {
    if (!root || typeof document === "undefined" || !isLatinDigits()) return 0;
    let n = 0;
    const fix = (node) => {
      if (node.nodeType === 3) {
        if (NON_LATIN_DIGIT_RE.test(node.nodeValue)) { node.nodeValue = toLatin(node.nodeValue); n += 1; }
        return;
      }
      if (node.nodeType !== 1) return;
      for (const a of ["title", "aria-label", "data-text"]) {
        const v = node.getAttribute && node.getAttribute(a);
        if (v && NON_LATIN_DIGIT_RE.test(v)) { node.setAttribute(a, toLatin(v)); n += 1; }
      }
      const w = document.createTreeWalker(node, 1 | 4);
      let c = w.nextNode();
      while (c) {
        if (c.nodeType === 3) { if (NON_LATIN_DIGIT_RE.test(c.nodeValue)) { c.nodeValue = toLatin(c.nodeValue); n += 1; } }
        else for (const a of ["title", "aria-label", "data-text"]) {
          const v = c.getAttribute(a);
          if (v && NON_LATIN_DIGIT_RE.test(v)) { c.setAttribute(a, toLatin(v)); n += 1; }
        }
        c = w.nextNode();
      }
    };
    fix(root);
    return n;
  };
  S.watchDigits = function (stageEl) {
    if (!stageEl || stageEl._kDigitObs || typeof MutationObserver === "undefined") return;
    const obs = new MutationObserver((muts) => {
      if (!isLatinDigits()) return;
      for (const m of muts) {
        if (m.type === "characterData") S.latinizeDigits(m.target);
        else if (m.type === "attributes") S.latinizeDigits(m.target);
        else for (const a of m.addedNodes) S.latinizeDigits(a);
      }
    });
    obs.observe(stageEl, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["title", "aria-label", "data-text"] });
    stageEl._kDigitObs = obs;
  };

  /* Internal production labels ("hook", "cold open", "re-hook", "CTA", "00:00", "beat 3", "4 camera shots",
     Persian «قلاب») are words for the writer, never for the viewer. visibleLabel() drops every "·"/"|"/"—"
     segment that is one of them and returns what is left (often ""). A slide can opt out with
     show_internal_labels: true. */
  const INTERNAL_LABEL_RE = new RegExp([
    "^(the\\s+)?(re[-\\s]?)?hooks?(\\s+(title|question|line|moment|beat|consequence|scene|section))?$",
    "^(\\d{1,2}:\\d{2}\\s*)+",
    "^(cold\\s+open|open[-\\s]?loop|payoff([-\\s]promise)?|cliff[-\\s]?hanger|tease|teaser|retention(\\s+\\w+)?|cta|call\\s+to\\s+action|b[-\\s]?roll|callback|setup|re[-\\s]?engage(ment)?)$",
    "^beat\\s*\\d+$",
    "^\\d+\\s+camera\\s+shots?$",
    "^(viral(\\s+\\w+){0,3}|podcast\\s+visual\\s+reel)$",
    "^قلاب",
    "^(۱۵|15)\\s*ثانیه(ٔ|ی)?\\s*(اول|نخست)$",
    "^[۰-۹0-9]+\\s*شات",
    "^(سکانس ویدیویی|ریل تصویری)",
  ].join("|"), "i");
  S.isInternalLabel = (seg) => {
    const t = String(seg ?? "").replace(/[*~=_]/g, "").replace(/\s+/g, " ").trim();
    if (!t) return false;
    if (INTERNAL_LABEL_RE.test(t)) {
      // "00:00 HOOK" style: a timestamp prefix is internal only when what follows is internal too (or nothing)
      const rest = t.replace(/^(\d{1,2}:\d{2}\s*)+/, "").trim();
      return rest === t || !rest || INTERNAL_LABEL_RE.test(rest);
    }
    return false;
  };
  S.visibleLabel = (text, slide) => {
    const raw = String(text ?? "");
    if (!raw.trim()) return "";
    if (slide && (slide.show_internal_labels === true || slide.showInternalLabels === true)) return raw;
    const parts = raw.split(/\s*(?:·|\||—|•|\/\/)\s*/);
    const keep = parts.filter((p) => p.trim() && !S.isInternalLabel(p));
    if (keep.length === parts.filter((p) => p.trim()).length) return raw.trim();
    return keep.join(" · ").trim();
  };
  /* Clean screen (default ON): the video must never look like a presentation. Eyebrows / kickers / badges,
     the chapter rail with slide counters, the "n/N · chapter" chip, the "CHAPTER n / N" scrubber and the reading
     bar are all presentation chrome, so they are dropped and every .t-eyebrow / .t-badge is hidden. Turn it off
     with `presentation_labels: true` (video.yaml or a slide) or Studio → View → Presentation labels. */
  S._presentationLabels = false;
  S.cleanScreenOn = (slide, opts) => !((slide && (slide.presentation_labels === true || slide.presentationLabels === true))
    || (opts && opts.presentationLabels === true) || S._presentationLabels === true);
  S.applyCleanScreen = (slide, opts) => {
    if (!slide || typeof slide !== "object" || !S.cleanScreenOn(slide, opts)) { if (slide) slide._clean_screen = false; return slide; }
    const notes = Array.isArray(slide._internal_labels) ? slide._internal_labels : [];
    for (const k of ["eyebrow", "kicker", "badge", "tag", "overline", "section_label", "sectionLabel"]) {
      if (typeof slide[k] === "string" && slide[k].trim()) notes.push(slide[k]);
      delete slide[k];
    }
    for (const k of ["chapter_bar", "chapterBar", "progress_chip", "chapter_total", "reading_bar", "readingBar"]) delete slide[k];
    if (notes.length) slide._internal_labels = notes;
    slide._clean_screen = true;
    return slide;
  };
  if (typeof document !== "undefined" && !document.getElementById("khordegir-clean-screen")) {
    const st = document.createElement("style"); st.id = "khordegir-clean-screen";
    st.textContent = ".clean-screen .t-eyebrow,.clean-screen .t-badge,.clean-screen .stage-chapter-rail,.clean-screen .stage-reading-bar,.clean-screen .k-chrome-label{display:none!important}";
    (document.head || document.documentElement).appendChild(st);
  }
  S.scrubInternalLabels = (slide) => {
    if (!slide || typeof slide !== "object") return slide;
    // writer notes are for the author / teleprompter only: no template may ever draw them
    const notes = [];
    for (const k of ["writer_note", "writerNote", "internal_note"]) {
      if (slide[k] != null) { notes.push(String(slide[k])); delete slide[k]; }
    }
    for (const k of ["eyebrow", "kicker", "badge", "tag", "overline", "section_label", "sectionLabel"]) {
      if (typeof slide[k] === "string") {
        const v = S.visibleLabel(slide[k], slide);
        if (v !== slide[k].trim()) notes.push(slide[k]);
        if (v) slide[k] = v; else delete slide[k];
      }
    }
    if (typeof slide.chapter_title === "string") slide._chapter_title_visible = S.visibleLabel(slide.chapter_title, slide);
    if (Array.isArray(slide._chapters)) {
      slide._chapters = slide._chapters.map((c) => (c && typeof c === "object")
        ? Object.assign({}, c, { title: S.visibleLabel(c.title, slide), short: S.visibleLabel(c.short, slide) })
        : S.visibleLabel(String(c), slide));
    }
    if (notes.length) slide._internal_labels = notes; // kept as a note, never rendered
    return slide;
  };

  /* Deterministic say-duration estimation (Persian speech ~2.25 words/sec + pause weight) */
  const estimateSayDuration = S.estimateSayDuration = function (slide) {
    if (!slide || slide.sync_say === false) return null;
    const parts = [];
    if (typeof slide.say === "string" && slide.say.trim()) parts.push(slide.say.trim());
    if (Array.isArray(slide.steps)) {
      slide.steps.forEach((st) => {
        if (typeof st === "string" && st.trim()) parts.push(st.trim());
        else if (st && typeof st.say === "string" && st.say.trim()) parts.push(st.say.trim());
      });
    }
    const txt = parts.join(" ").trim();
    if (!txt) return null;
    const words = txt.split(/\s+/).filter(Boolean).length;
    const pauses = (txt.match(/[.!؟؛\n]/g) || []).length * 0.25;
    return +(Math.max(4.5, Math.min(26, words / 2.25 + 1.15 + pauses))).toFixed(2);
  };

  /* cubic-bezier ease function compatible with real GSAP 3 ease callbacks */
  function bezier(x1, y1, x2, y2) {
    const bx = (t) => 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3;
    const by = (t) => 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3;
    return (x) => {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let lo = 0, hi = 1, t = x;
      for (let i = 0; i < 30; i++) {
        const v = bx(t);
        if (Math.abs(v - x) < 1e-5) break;
        if (v < x) lo = t; else hi = t;
        t = (lo + hi) / 2;
      }
      return by(t);
    };
  }
  S.bezier = bezier;
  const DEFAULT_EASES = Object.assign({
    power4: [0.16, 1, 0.3, 1],
    power3: [0.22, 1, 0.36, 1],
    editorial: [0.22, 1, 0.36, 1],
    vox: [0.19, 1, 0.22, 1],
    fluid: [0.25, 1, 0.35, 1],
    silk: [0.33, 1, 0.68, 1],
    snappy: [0.16, 1, 0.3, 1],
    expo: [0.19, 1, 0.22, 1],
    sharp: [0.4, 0, 0.2, 1],
    snap: [0.08, 0.92, 0.18, 1],
    cinematic: [0.45, 0, 0.15, 1],
    dramatic: [0.12, 0.96, 0.24, 1],
    back: "back.out(1.18)",
    spring: "back.out(1.36)",
    pop: "back.out(1.65)",
    overshoot: "back.out(1.45)",
    elasticSoft: "elastic.out(1, 0.68)",
  }, MT.EASING_FAMILIES || {});
  S.ease = function (name) {
    if (name === "none") return "none";
    const mc = S.slide && S.slide.motionCurve;
    if (mc && Array.isArray(mc.points) && mc.points.length === 4 && mc.type !== "none") {
      return bezier(
        Number(mc.points[0]) || 0,
        Number(mc.points[1]) || 0,
        Number(mc.points[2]) || 1,
        Number(mc.points[3]) || 1
      );
    }
    const e = ((S.theme && S.theme.ease) || {})[name] ?? DEFAULT_EASES[name] ?? name;
    if (Array.isArray(e)) return bezier(...e);
    return e || "power3.out";
  };

  /* ---------------------------------------------------------------- themes */
  S.defineTheme = function (t) {
    S.themes[t.name] = t;
    if (!S.theme || t.name === "khordegir-dark") S.useTheme(t.name);
  };
  /* The channel brand (2026-12-17: Asho History is the default everywhere). A theme may carry its own `brand`
     ({channel, handle, logo, mark}); a theme without one (khordegir-dark, …) gets the default brand. A slide's own
     channel / handle / avatar always wins. Logo paths are relative to stage/ (../assets/logos/…). */
  S.DEFAULT_BRAND = { channel: "Asho History", handle: "@MazdaPodcast", logo: "../assets/logos/mazda-media-512.png", mark: "../assets/logos/mazda-media-256.png" };
  S.brand = function () {
    const b = Object.assign({}, S.DEFAULT_BRAND, (S.theme && S.theme.brand) || {});
    const abs = (u) => { if (!u || /^(https?:|file:|data:|blob:|\/)/.test(u)) return u || ""; try { return new URL(u, document.baseURI).href; } catch (_) { return u; } };
    b.logo = abs(b.logo); b.mark = abs(b.mark);
    return b;
  };
  /* Theme aliases (2027-01-01: the channel is Asho History; the theme ids stay mazda-media / mazda-media-fa so every
     existing project, test and file path keeps working). Mirrored in khordegir/history/themes.py THEME_ALIASES. */
  S.THEME_ALIASES = { "asho-history": "mazda-media", "asho-history-fa": "mazda-media-fa" };
  S.useTheme = function (name) {
    if (S.THEME_ALIASES[name] && !S.themes[name]) name = S.THEME_ALIASES[name];
    const t = S.themes[name] || S.themes["khordegir-dark"] || Object.values(S.themes)[0];
    if (!t) return;
    S.theme = t;
    const c = t.colors || t.tokens || {}, ty = t.type || {}, lay = t.layout || { radius: 16, badgeRadius: 8 };
    let css = `:root{`;
    for (const k in c) if (typeof c[k] === "string") css += `--c-${k}:${c[k]};`;
    css += `--radius:${lay.radius}px;--badge-radius:${lay.badgeRadius}px;}`;
    for (const k in ty) css += `.t-${k}{font-size:${ty[k].size}px;font-weight:${ty[k].weight};line-height:${ty[k].lh};}`;
    let st = document.getElementById("theme-vars");
    if (!st) { st = document.createElement("style"); st.id = "theme-vars"; document.head.appendChild(st); }
    st.textContent = css;
    const stageEl = document.getElementById("stage");
    if (stageEl) {
      stageEl.setAttribute("data-theme-mode", c.isDark === false ? "light" : "dark");
      const dirVal = t.dir === "ltr" ? "ltr" : "rtl";
      stageEl.setAttribute("data-dir", dirVal);
      stageEl.style.direction = dirVal;
    }
  };

  /* ---------------------------------------------------------------- templates */
  const TEMPLATE_ASSET_VER = "20261207a";
  const normalizeTemplateName = S.normalizeTemplateName = (raw) =>
    String(raw || "layers")
      .trim()
      .toLowerCase()
      .replace(/\s*[-_]\s*/g, "_")
      .replace(/\s+/g, "_");

  S.template = function (t) {
    const tName = normalizeTemplateName(t && t.name);
    const e = (window.TEMPLATE_INDEX || []).find((x) => normalizeTemplateName(x && x.name) === tName);
    const full = Object.assign({}, e ? e.schema : {}, t, { name: tName });
    S.templates[full.name] = full;
    (full.aliases || []).forEach((a) => (S.templates[normalizeTemplateName(a)] = full));
  };
  S.templateList = () => Object.values(S.templates).filter((t, i, a) => a.indexOf(t) === i);
  S.writeIncludes = function (prefix = "") {
    (window.THEME_FILES || []).forEach((f) => document.write(`<script src="${prefix}../themes/${f}?v=${TEMPLATE_ASSET_VER}"><\/script>`));
    (window.TEMPLATE_INDEX || []).forEach((t) => {
      if (t.css) document.write(`<link rel="stylesheet" href="${t.css}?v=${TEMPLATE_ASSET_VER}" data-tpl-css="${t.name}">`);
      document.write(`<script src="${t.js}?v=${TEMPLATE_ASSET_VER}" data-tpl-js="${t.name}"><\/script>`);
    });
  };
  S.ensureTemplateLoaded = async function (rawName) {
    const tname = normalizeTemplateName(rawName);
    if (S.templates[tname]) return S.templates[tname];
    if (typeof document !== "undefined" && document.readyState === "loading") {
      await new Promise((resolve) => {
        const done = () => {
          document.removeEventListener("DOMContentLoaded", done);
          window.removeEventListener("load", done);
          resolve();
        };
        document.addEventListener("DOMContentLoaded", done, { once: true });
        window.addEventListener("load", done, { once: true });
        setTimeout(done, 1500);
      });
    }
    if (S.templates[tname]) return S.templates[tname];
    if (typeof document !== "undefined" && document.head && /^[a-z0-9_]+$/.test(tname)) {
      const idxEntry = (window.TEMPLATE_INDEX || []).find((x) => normalizeTemplateName(x && x.name) === tname);
      const cssHref = (idxEntry && idxEntry.css) || `../templates/${tname}/style.css`;
      const jsSrc = (idxEntry && idxEntry.js) || `../templates/${tname}/template.js`;
      if (!document.querySelector(`link[data-tpl-css="${tname}"]`)) {
        const link = document.createElement("link");
        link.rel = "stylesheet";
        link.href = `${cssHref}?v=${TEMPLATE_ASSET_VER}`;
        link.setAttribute("data-tpl-css", tname);
        document.head.appendChild(link);
      }
      await new Promise((resolve) => {
        const sc = document.createElement("script");
        sc.src = `${jsSrc}?v=${TEMPLATE_ASSET_VER}`;
        sc.async = true;
        sc.setAttribute("data-tpl-js", tname);
        sc.onload = () => resolve();
        sc.onerror = () => resolve();
        document.head.appendChild(sc);
        setTimeout(resolve, 2000);
      });
    }
    return S.templates[tname] || null;
  };

  /* ---------------------------------------------------------------- build API given to templates */
  const RTL_CURSIVE_RE = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/;

  function splitGraphemes(str) {
    if (typeof Intl !== "undefined" && typeof Intl.Segmenter === "function") {
      try {
        const seg = new Intl.Segmenter(undefined, { granularity: "grapheme" });
        return Array.from(seg.segment(str), (x) => x.segment);
      } catch (_) { /* fallback below */ }
    }
    return Array.from(String(str || ""));
  }

  function wrapHtmlWords(html, unit = "word") {
    const lines = String(html || "").split(/<br\s*\/?>/i);
    return lines.map((line) => {
      if (unit === "line") {
        return `<span class="k-line-mask"><span class="k-line k-unit">${line}</span></span>`;
      }
      const tokens = line.match(/(<[^>]+>|\s+|[^\s<]+)/g) || [];
      const out = [];
      for (const tok of tokens) {
        if (tok.startsWith("<")) {
          out.push(tok);
        } else if (/^\s+$/.test(tok)) {
          out.push(" ");
        } else if ((unit === "char" || unit === "auto") && !RTL_CURSIVE_RE.test(tok) && /[A-Za-z0-9]/.test(tok)) {
          // Latin/English runs can safely split per grapheme cluster without breaking Persian/Arabic cursive shaping
          const chars = splitGraphemes(tok).map((ch) => `<span class="k-word k-char k-unit">${ch}</span>`).join("");
          out.push(`<span class="k-word-group">${chars}</span>`);
        } else {
          // Persian/Arabic words ALWAYS stay intact (preserves cursive ligatures & ZWNJ)
          out.push(`<span class="k-word k-unit">${tok}</span>`);
        }
      }
      return `<span class="k-line">${out.join("")}</span>`;
    }).join("<br>");
  }

  function makeAPI(slide, root) {
    const th = S.theme, L = th.layout, M = th.motion;
    const scam = (slide.layout || "SLIDE").toUpperCase() === "SCAM";
    const base = 0.1;
    const personality = MT.resolveMotionPersonality
      ? MT.resolveMotionPersonality(slide.motionPersonality || slide.motion_personality || (th && th.motionPersonality) || "editorial")
      : { name: "editorial", durScale: 1, staggerScale: 1, stepGap: 0, leadIn: 0, revealMode: "stagger", ease: "vox", bodyEase: "fluid", overshootMult: 0.4, anticipation: false, textPreset: "rise-mask" };
    const pacing = MT.resolveMotionPacing
      ? MT.resolveMotionPacing(slide, personality)
      : { pace: "normal", durMult: 1, staggerMult: 1, stepGap: 0, leadIn: 0, revealMode: "stagger", dimPrevious: false, isStepByStep: false };
    const durTokens = MT.DURATION_TOKENS || { instant: 0.1, micro: 0.18, snappy: 0.32, base: 0.5, expressive: 0.68, dramatic: 0.92, slow: 1.25 };
    const staggerTokens = MT.STAGGER_TOKENS || { tight: 0.028, normal: 0.048, editorial: 0.072, list: 0.085, grid: 0.064, dramatic: 0.115 };
    const overshootRules = MT.OVERSHOOT_RULES || {};
    const marginX = Math.min(L.margin, Math.round(W * 0.05));
    // Top chapter rail (chapter_bar) sits at y≈40–68: push template headers below it so eyebrows never collide.
    const railOn = Boolean(slide.chapter_bar ?? slide.chapterBar) && !/^(viral_podcast|photo_beat|podcast_video|podcast_reel)$/.test(String(slide.template || ""));
    const marginY = Math.min(L.top, Math.round(H * 0.055)) + (railOn && !(H > W + 40) ? 30 : 0);
    const isPortrait = H > W + 40;
    const camRect = S.resolveCamRect(th, W, H);
    const baseBottomMargin = Math.min(L.bottom, Math.round(H * 0.055));
    const portraitScamBottomPad = (scam && isPortrait) ? (H - camRect[1] + 24) : baseBottomMargin;
    const isLtr = Boolean((slide && slide.dir === "ltr") || (th && th.dir === "ltr"));
    const A = {
      slide, root, th, scam, W, H, L, format: S.format, personality, pacing, camRect,
      ltr: isLtr,
      start: isLtr ? "left" : "right",
      end: isLtr ? "right" : "left",
      originStart: isLtr ? "0% 50%" : "100% 50%",
      sign: isLtr ? -1 : 1,
      mx: (x, w = 0) => (isLtr ? (W - x - w) : x),
      fmtNum: (v, dec = 0, thSep = true) => S.fmt(v, dec, thSep),
      dur(tokenOrSec = "base") {
        const raw = typeof tokenOrSec === "number" ? tokenOrSec : (durTokens[tokenOrSec] ?? durTokens.base);
        const mc = S.slide && S.slide.motionCurve;
        const mcScale = mc && Number.isFinite(+mc.durationScale) ? Math.max(0.3, Math.min(2.5, +mc.durationScale)) : 1;
        return +(raw * personality.durScale * pacing.durMult * mcScale).toFixed(3);
      },
      staggerStep(tokenOrSec = "normal") {
        const raw = typeof tokenOrSec === "number" ? tokenOrSec : (staggerTokens[tokenOrSec] ?? staggerTokens.normal);
        const mc = S.slide && S.slide.motionCurve;
        const mcScale = mc && Number.isFinite(+mc.staggerScale) ? Math.max(0.25, Math.min(2.5, +mc.staggerScale)) : 1;
        return +(raw * personality.staggerScale * pacing.staggerMult * mcScale).toFixed(4);
      },
      area: {
        x: marginX, y: marginY, w: W - 2 * marginX, h: H - marginY - portraitScamBottomPad,
        right: W - marginX, bottom: H - portraitScamBottomPad,
        left: (scam && !isPortrait) ? Math.min(L.scamLeft, Math.round(W * 0.34)) : marginX,
        camTop: camRect[1] - 32,
        camRect,
      },
      el(tag, cls, parent, style) {
        const e = document.createElement(tag || "div");
        if (cls) e.className = cls;
        if (style) A.css(e, style);
        (parent || root).appendChild(e);
        return e;
      },
      css(e, st) {
        const isRootDirect = e && (e.parentElement === root || !e.parentElement) && !(e.classList && e.classList.contains("fullbleed"));
        for (const k in st) {
          let v = st[k];
          if (scam && isPortrait && isRootDirect && k === "bottom" && typeof v === "number" && v > 0 && v < portraitScamBottomPad) {
            v = portraitScamBottomPad;
          }
          e.style[k] = (typeof v === "number" && !/opacity|zIndex|fontWeight|lineHeight|flex/.test(k)) ? v + "px" : v;
        }
        return e;
      },
      box(parent, x, y, w, h, cls) {
        let safeH = h;
        if (scam && isPortrait && (parent === root || !parent) && typeof y === "number" && typeof h === "number") {
          const maxH = Math.max(180, (H - portraitScamBottomPad) - y);
          if (y + h > H - portraitScamBottomPad + 12) safeH = maxH;
        }
        return A.el("div", "abs " + (cls || ""), parent, { left: x, top: y, width: w, height: safeH });
      },
      text(parent, str, role, cls, style) {
        const e = A.el("div", `t-${role || "body"} ${cls || ""}`, parent, style);
        e.innerHTML = S.rich(str);
        if (!hasFa(str) && /[A-Za-z]/.test(String(str))) e.setAttribute("dir", "ltr");
        return e;
      },
      /* Wrap an editable element in an outer [data-field-wrap=key] container that holds user
         overrides (x, y, scale) from slide.overrides[key], while GSAP entrance animations act on
         the inner node so user transforms and animation transforms never collide. */
      field(key, el) {
        if (!el) return el;
        if (el.parentElement && el.parentElement.dataset && el.parentElement.dataset.fieldWrap === String(key)) {
          return el.parentElement;
        }
        const wrap = document.createElement("div");
        wrap.dataset.fieldWrap = String(key);
        el.dataset.field = String(key);

        const parent = el.parentNode;
        if (parent) parent.insertBefore(wrap, el);
        wrap.appendChild(el);

        const st = el.style;
        const hasInlinePos = !!(st.left || st.top || st.right || st.bottom);
        const isAbs = st.position === "absolute" ||
          (el.classList && (el.classList.contains("abs") || el.classList.contains("frame") || el.classList.contains("col"))) ||
          (typeof getComputedStyle === "function" && el.isConnected && getComputedStyle(el).position === "absolute");

        if (isAbs || hasInlinePos) {
          wrap.style.position = "absolute";
          for (const p of ["left", "top", "right", "bottom", "zIndex"]) {
            if (st[p]) {
              wrap.style[p] = st[p];
              st[p] = "";
            }
          }
          if (st.width) wrap.style.width = st.width;
          if (st.height) wrap.style.height = st.height;
          if (!wrap.style.width && !wrap.style.height && !hasInlinePos) {
            wrap.style.inset = "0";
          }
          el.style.position = "relative";
        } else if (!isAbs) {
          for (const p of ["flex", "flexGrow", "flexShrink", "flexBasis", "alignSelf", "order", "gridArea", "gridColumn", "gridRow", "marginTop", "marginRight", "marginBottom", "marginLeft"]) {
            if (st[p]) {
              wrap.style[p] = st[p];
              st[p] = "";
            }
          }
          if (st.width && (/%$/.test(st.width) || wrap.style.marginLeft === "auto" || wrap.style.marginRight === "auto")) {
            wrap.style.width = st.width;
            st.width = "100%";
          }
        }

        const allOv = slide && slide.overrides;
        const layoutKey = scam ? "SCAM" : "SLIDE";
        let ov = null;
        if (allOv && typeof allOv === "object") {
          if (allOv[layoutKey] && typeof allOv[layoutKey] === "object" && allOv[layoutKey][key] != null) {
            ov = allOv[layoutKey][key];
          } else if (allOv[key] != null) {
            const raw = allOv[key];
            if (raw && typeof raw === "object" && (raw[layoutKey] != null || raw.SLIDE != null || raw.SCAM != null)) {
              ov = raw[layoutKey] || null;
            } else {
              ov = raw;
            }
          }
        }
        if (ov && typeof ov === "object") {
          const x = (ov.x != null && ov.x !== "" && Number.isFinite(+ov.x)) ? +ov.x : 0;
          const y = (ov.y != null && ov.y !== "" && Number.isFinite(+ov.y)) ? +ov.y : 0;
          const sc = (ov.scale != null && ov.scale !== "" && Number.isFinite(+ov.scale)) ? +ov.scale : 1;
          if (x !== 0 || y !== 0 || sc !== 1) {
            wrap.style.transform = `translate(${x}px, ${y}px) scale(${sc})`;
          }
        }

        return wrap;
      },
      /* shrink every text inside box until nothing overflows */
      fit(box, min = 0.55) {
        const kids = [...box.querySelectorAll("[class*='t-']")].concat(box.className.includes("t-") ? [box] : []);
        kids.forEach((k) => (k.dataset.fs = parseFloat(getComputedStyle(k).fontSize)));
        let k = 1;
        document.body.classList.add("measuring");
        const done = () => document.body.classList.remove("measuring");
        const over = () => {
          const kids2 = [...box.children]; if (!kids2.length) return false;
          const st = getComputedStyle(box);
          const pb = parseFloat(st.paddingBottom) || 0, pr = parseFloat(st.paddingRight) || 0, pl = parseFloat(st.paddingLeft) || 0, pt = parseFloat(st.paddingTop) || 0;
          let top = Infinity, bot = -Infinity, wide = 0;
          kids2.forEach((k2) => { top = Math.min(top, k2.offsetTop); bot = Math.max(bot, k2.offsetTop + k2.offsetHeight); wide = Math.max(wide, k2.scrollWidth); });
          return (bot - Math.min(top, pt)) > box.clientHeight - pb + 2 || top < pt - 2 || wide > box.clientWidth - pl - pr + 2;
        };
        while (over() && k > min) {
          k -= 0.04;
          kids.forEach((e) => (e.style.fontSize = (e.dataset.fs * k).toFixed(1) + "px"));
        }
        done();
        return k;
      },
      at(role, i = 0, extra = 0) {
        const m = M[role] || M.body || { delay: 0.2, stagger: 0.08 };
        const mc = S.slide && S.slide.motionCurve;
        const rawStScale = (mc && Number.isFinite(+mc.staggerScale) ? Math.max(0.25, Math.min(2.5, +mc.staggerScale)) : 1) * personality.staggerScale * pacing.staggerMult;
        const stScale = Math.min(2.35, rawStScale);
        const leadPause = (role === "eyebrow" || role === "title") ? 0 : Math.min(0.26, pacing.leadIn || 0);
        const stepMult = (role === "card" || role === "badge" || role === "number") ? 0.36 : 0.72;
        const cappedGap = Math.min(role === "card" ? 0.44 : 0.88, (pacing.stepGap || 0) * stepMult);
        const itemStepGap = i > 0 ? i * cappedGap : 0;
        return +(base + leadPause + (m.delay || 0) * Math.min(1.45, personality.durScale * pacing.durMult) + i * (m.stagger || 0) * stScale + itemStepGap + extra).toFixed(4);
      },
      /* entrance by role: eyebrow | title | body | card | bubble | badge | image | note
         A1 Motion Audit: token-driven durations, role-aware overshoot rules, slow real-edit pacing, and deterministic anticipation/follow-through */
      enter(e, role, i = 0, extra = 0, over) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        const rule = overshootRules[role] || overshootRules.body || { allowOvershoot: false, maxScale: 1, anticipationPx: 0, followThrough: 0, durToken: "base", defaultEase: "vox" };
        const m = Object.assign({}, M[role] || M.body, over || {});
        const mc = S.slide && S.slide.motionCurve;
        const rawDurScale = (mc && Number.isFinite(+mc.durationScale) ? Math.max(0.3, Math.min(2.5, +mc.durationScale)) : 1) * personality.durScale * pacing.durMult;
        const durScale = Math.min(2.05, rawDurScale);
        const baseDur = m.dur != null ? (typeof m.dur === "string" ? (durTokens[m.dur] ?? 0.5) : m.dur) : (durTokens[rule.durToken] ?? 0.55);
        const dur = +(Math.min(1.35, baseDur * durScale)).toFixed(3);
        const explicit = over && (over.x != null || over.y != null || over.scale != null || over.clipPath != null || over.filter != null || over.rotation != null);
        let from;
        if (explicit || !S.fx) {
          from = { opacity: 0 };
          if (m.x) from.x = m.x;
          if (m.y) from.y = m.y;
          if (m.scale) from.scale = m.scale;
          if (m.clipPath) from.clipPath = m.clipPath;
          if (m.filter) from.filter = m.filter;
          if (m.rotation) from.rotation = m.rotation;
        } else {
          from = S.fx.from(role, m);
        }
        const t = (over && over.at != null) ? over.at : A.at(role, i, extra);
        const to = Object.assign({ opacity: 1, x: 0, y: 0, scale: 1, rotation: 0 }, S.fx ? S.fx.to(from) : {});
        Object.keys(to).forEach((k) => { if (!(k in from)) delete to[k]; });
        if (over && over.toClipPath) to.clipPath = over.toClipPath;

        // Resolve ease respecting role overshoot rules & active motion personality
        let chosenEase = m.ease || (role === "body" || role === "note" ? personality.bodyEase : personality.ease) || rule.defaultEase;
        if (rule.allowOvershoot && !m.ease && personality.overshootMult >= 0.95) {
          chosenEase = personality.overshootMult >= 1.25 ? "pop" : "spring";
        }
        // Protect non-overshoot roles (body, image, note) from accidental bounce
        if (!rule.allowOvershoot && /^(back|spring|pop|overshoot|elastic)/.test(String(chosenEase || ""))) {
          chosenEase = role === "body" || role === "note" ? "fluid" : "vox";
        }

        // Optional deterministic Anticipation & Follow-Through (never applied to body/image/note)
        const wantAnticipation = Boolean((over && over.anticipation) || (personality.anticipation && rule.anticipationPx > 0));
        const motionKeys = Object.keys(from).filter((k) => k !== "opacity");
        if (wantAnticipation && motionKeys.length > 0 && !from.clipPath) {
          const antDur = Math.max(0.06, Math.min(0.11, dur * 0.18));
          const driveDur = Math.max(0.18, dur - antDur);
          const antPose = {};
          motionKeys.forEach((k) => {
            if (k === "y") antPose.y = from.y + Math.sign(from.y || 1) * rule.anticipationPx;
            else if (k === "x") antPose.x = from.x + Math.sign(from.x || 1) * rule.anticipationPx;
            else if (k === "scale") antPose.scale = Math.max(0.76, from.scale * 0.96);
            else antPose[k] = from[k];
          });
          S.tl.fromTo(e, { opacity: from.opacity ?? 0 }, { opacity: to.opacity ?? 1, duration: Math.max(0.16, dur * 0.52), ease: "power2.out", immediateRender: true }, t);
          const mFrom = {};
          const mTo = {};
          motionKeys.forEach((k) => { mFrom[k] = from[k]; mTo[k] = to[k]; });
          S.tl.fromTo(e, mFrom, Object.assign({}, antPose, { duration: antDur, ease: "power1.in", immediateRender: true }), t);
          S.tl.to(e, Object.assign(mTo, { duration: driveDur, ease: S.ease(chosenEase) }), t + antDur);
        } else if ("opacity" in from && motionKeys.length > 0) {
          // Decouple opacity & blur settle (~52% of duration) from transform settle so entrances stay crisp and never ghost
          const opDur = Math.max(0.18, Math.min(0.68, dur * 0.52));
          const crispFrom = { opacity: from.opacity };
          const crispTo = { opacity: to.opacity ?? 1, duration: opDur, ease: "power2.out", immediateRender: true };
          if (from.filter) {
            crispFrom.filter = from.filter;
            crispTo.filter = to.filter || "blur(0px)";
          }
          S.tl.fromTo(e, crispFrom, crispTo, t);
          const mFrom = {};
          const mTo = {};
          motionKeys.filter((k) => k !== "filter").forEach((k) => { mFrom[k] = from[k]; mTo[k] = to[k]; });
          if (Object.keys(mFrom).length > 0) {
            S.tl.fromTo(e, mFrom, Object.assign(mTo, { duration: dur, ease: S.ease(chosenEase), immediateRender: true }), t);
          }
        } else {
          S.tl.fromTo(e, from, Object.assign(to, { duration: dur, ease: S.ease(chosenEase), immediateRender: true }), t);
        }

        e.dataset.end = (t + dur).toFixed(3);
        if (S.fx) {
          if (role === "title") S.fx.cue(t, "whoosh", e.textContent.slice(0, 30));
          else if (role === "bubble") S.fx.cue(t, "bubble", e.textContent.slice(0, 30), { index: i, pitch: i });
          else if (role === "badge") S.fx.cue(t, "ding", e.textContent.slice(0, 30), { index: i, pitch: i });
          else if (role === "card") S.fx.cue(t, "card", e.textContent.slice(0, 30), { index: i, pitch: i });
          else if (role === "eyebrow") S.fx.cue(t, "tick", e.textContent.slice(0, 30));
          else if (role === "image") S.fx.cue(t, "shutter", e.textContent.slice(0, 30));
          else if (role === "bar") S.fx.cue(t, "bar", e.textContent.slice(0, 30), { index: i, pitch: i });
          else if (role === "note") S.fx.cue(t, "whoosh-subtle", e.textContent.slice(0, 30));
        }
        return t + dur;
      },

      /* A2: Dedicated deterministic RTL/LTR Typewriter with animated cursor (preserves Persian cursive ligatures) */
      typewriter(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        const fullText = String(opts.text ?? e.textContent ?? "");
        const graphemes = splitGraphemes(fullText);
        const at = opts.at ?? A.at(opts.role || "title", 0, opts.extra || 0);
        const dur = opts.dur != null ? A.dur(opts.dur) : Math.max(0.45, Math.min(2.4, graphemes.length * 0.036 * personality.durScale));
        e.textContent = "";
        const txtSpan = document.createElement("span");
        txtSpan.className = "k-type-text";
        const cursor = document.createElement("span");
        cursor.className = "k-cursor";
        cursor.textContent = opts.cursorChar || "▍";
        e.appendChild(txtSpan);
        if (opts.cursor !== false) e.appendChild(cursor);

        const proxy = { n: 0 };
        const renderN = (val) => {
          const count = Math.max(0, Math.min(graphemes.length, Math.round(val)));
          txtSpan.textContent = graphemes.slice(0, count).join("");
        };
        renderN(0);
        S.tl.fromTo(e, { opacity: 0.99 }, { opacity: 1, duration: 0.01, immediateRender: true }, at);
        S.tl.to(proxy, {
          n: graphemes.length,
          duration: dur,
          ease: "none",
          onUpdate: () => renderN(proxy.n),
        }, at);
        if (opts.cursor !== false) {
          S.tl.fromTo(cursor, { opacity: 1 }, { opacity: 0, duration: 0.25, repeat: Math.max(2, Math.round(dur * 2.2)), yoyo: true, ease: "steps(1)" }, at);
          S.tl.to(cursor, { opacity: 0, duration: 0.16 }, at + dur + 0.35);
        }
        const end = at + dur;
        e.dataset.end = end.toFixed(3);
        if (S.fx) S.fx.cue(at, "tick", fullText.slice(0, 28));
        return end;
      },

      /* A2: Explicit RTL-safe Highlight, Underline, and Strikethrough text sweeps */
      sweepHighlight(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        e.classList.add("hl");
        if (opts.color) e.style.backgroundImage = `linear-gradient(${S.color(opts.color)}, ${S.color(opts.color)})`;
        const at = opts.at ?? A.at("body", 0, 0.06);
        const dur = opts.dur != null ? A.dur(opts.dur) : A.dur("base");
        S.tl.fromTo(e, { backgroundSize: "0% 44%" }, { backgroundSize: "100% 44%", duration: dur, ease: S.ease(opts.ease || "vox"), immediateRender: true }, at);
        if (S.fx) S.fx.cue(at, "swish", "highlight");
        return at + dur;
      },
      sweepUnderline(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        e.classList.add("ul-on");
        const c = S.color(opts.color || "accent");
        e.style.backgroundImage = `linear-gradient(${c}, ${c})`;
        const at = opts.at ?? A.at("body", 0, 0.08);
        const dur = opts.dur != null ? A.dur(opts.dur) : A.dur("base");
        S.tl.fromTo(e, { backgroundSize: "0% 6px" }, { backgroundSize: "100% 6px", duration: dur, ease: S.ease(opts.ease || "expo"), immediateRender: true }, at);
        return at + dur;
      },
      sweepStrike(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        e.classList.add("strike");
        const c = S.color(opts.color || "danger");
        e.style.backgroundImage = `linear-gradient(${c}, ${c})`;
        const at = opts.at ?? A.at("body", 0, 0.12);
        const dur = opts.dur != null ? A.dur(opts.dur) : A.dur("snappy");
        S.tl.fromTo(e, { backgroundSize: "0% 5px" }, { backgroundSize: "100% 5px", duration: dur, ease: S.ease(opts.ease || "sharp"), immediateRender: true }, at);
        if (S.fx) S.fx.cue(at, "whoosh-subtle", "strike");
        return at + dur;
      },

      /* A2: Counting inline numbers embedded inside Persian/English prose deterministically */
      countText(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        const at = opts.at ?? A.at(opts.role || "title", 0, opts.extra || 0);
        const dur = opts.dur != null ? A.dur(opts.dur) : A.dur("dramatic");
        const html = String(e.innerHTML || "");
        const numSpecs = [];
        const replaced = html.replace(/(<[^>]+>)|([۰-۹0-9][۰-۹0-9٬,٫.]*)/g, (m, tag, numStr) => {
          if (tag) return tag;
          const target = toNum(numStr);
          if (!Number.isFinite(target)) return m;
          const dec = decOf(numStr);
          const useFa = !isLatinDigits() && (/[۰-۹]/.test(numStr) || hasFa(e.textContent || ""));
          const idx = numSpecs.length;
          numSpecs.push({ target, dec, useFa, thousands: /[٬,]/.test(numStr) || Math.abs(target) >= 1000 });
          return `<span class="k-count-num" data-kc="${idx}">${numStr}</span>`;
        });
        if (!numSpecs.length) return A.enter(e, opts.role || "title", 0, opts.extra || 0);
        e.innerHTML = replaced;
        const nodes = [...e.querySelectorAll(".k-count-num")];
        const proxy = { p: 0 };
        const update = () => {
          for (let i = 0; i < numSpecs.length; i += 1) {
            const sp = numSpecs[i];
            const val = sp.target * proxy.p;
            const formatted = sp.useFa ? S.fmt(val, sp.dec, sp.thousands) : val.toFixed(sp.dec);
            if (nodes[i]) nodes[i].textContent = formatted;
          }
        };
        update();
        A.enter(e, opts.role || "title", 0, 0, { at, dur: Math.min(0.45, dur) });
        S.tl.to(proxy, { p: 1, duration: dur, ease: S.ease(opts.ease || "power3"), onUpdate: update }, at);
        const end = at + dur;
        e.dataset.end = end.toFixed(3);
        return end;
      },

      /* A2: Kinetic RTL-safe Persian & English Typography Suite (14 Presets)
         NEVER splits Persian/Arabic cursive words into individual letters (preserves shaping & ZWNJ). */
      kinetic(e, opts = {}) {
        if (!e) return 0;
        if (e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        const slideTextMotion = (S.slide && (S.slide.textMotion || S.slide.text_motion)) || "";
        const presetTable = MT.TEXT_ANIMATION_PRESETS || {};
        let mode = opts.mode || (slideTextMotion && slideTextMotion !== "auto" ? slideTextMotion : "") || personality.textPreset || "rise-mask";
        if (!presetTable[mode] && !["rise-mask", "glide-rtl", "editorial-blur", "pop-clean", "cascade-3d"].includes(mode)) {
          mode = "rise-mask";
        }
        const presetSpec = presetTable[mode] || {};
        const at = opts.at ?? A.at(opts.role || "title", 0, opts.extra || 0);

        if (mode === "typewriter") {
          return A.typewriter(e, Object.assign({}, opts, { at }));
        }
        if (mode === "counting-text") {
          return A.countText(e, Object.assign({}, opts, { at }));
        }

        const rawDur = opts.dur != null ? A.dur(opts.dur) : A.dur(presetSpec.dur || "base");
        // Keep headline/quote word motion silky and cinematic without leaving sentences half-invisible for 5-8s under slow-step presets
        const dur = Math.min(1.05, Math.max(0.42, rawDur));
        const rawStagger = opts.stagger != null
          ? A.staggerStep(opts.stagger)
          : A.staggerStep(presetSpec.stagger || (mode === "glide-rtl" ? "normal" : "tight"));
        const unit = opts.unit || presetSpec.unit || "word";

        let fromBase;
        let easeName = opts.ease || presetSpec.ease;
        if (mode === "editorial-blur") {
          fromBase = { y: opts.y ?? 14, x: opts.x ?? 0, scale: opts.scale ?? 0.985, filter: "blur(8px)" };
          easeName = easeName || "expo";
        } else if (mode === "glide-rtl") {
          fromBase = { x: opts.x ?? 26, y: opts.y ?? 0, scale: opts.scale ?? 1 };
          easeName = easeName || "expo";
        } else if (mode === "pop-clean") {
          fromBase = { y: opts.y ?? 16, x: opts.x ?? 0, scale: opts.scale ?? 0.88 };
          easeName = easeName || "spring";
        } else if (mode === "cascade-3d") {
          fromBase = { y: opts.y ?? 18, x: opts.x ?? 0, scale: opts.scale ?? 0.97, rotationX: -24 };
          easeName = easeName || "power4";
        } else if (mode === "line-curtain") {
          fromBase = { y: opts.y ?? 38, x: 0, clipPath: "inset(0% 0% 100% 0%)" };
          easeName = easeName || "vox";
        } else if (mode === "letter-wave") {
          fromBase = { y: opts.y ?? 22, x: 0, scale: opts.scale ?? 0.92, rotation: -4 };
          easeName = easeName || "spring";
        } else if (mode === "split-reveal") {
          fromBase = { clipPath: "inset(0% 50% 0% 50%)", scale: 0.98 };
          easeName = easeName || "cinematic";
        } else if (mode === "punch-scale") {
          fromBase = { y: opts.y ?? 12, scale: opts.scale ?? 0.82 };
          easeName = easeName || "overshoot";
        } else {
          // rise-mask / highlight-sweep / underline-draw / strike-through
          fromBase = { y: opts.y ?? 20, x: opts.x ?? 0, scale: opts.scale ?? 0.98 };
          easeName = easeName || "power4";
        }
        const ease = S.ease(easeName);

        e.innerHTML = wrapHtmlWords(e.innerHTML, unit);
        const units = [...e.querySelectorAll(".k-unit")];
        if (!units.length) return A.enter(e, opts.role || "title", 0, opts.extra || 0);

        if (mode === "cascade-3d") e.style.perspective = "900px";
        const opDur = Math.max(0.18, Math.min(0.42, dur * 0.52));
        const maxSpread = unit === "char" ? 0.78 : (units.length > 10 ? 0.95 : 0.82);
        const perUnitCap = unit === "char" ? 0.024 : 0.085;
        const spreadFit = units.length > 1 ? (maxSpread / (units.length - 1)) : rawStagger;
        const effStagger = Math.min(rawStagger, perUnitCap, spreadFit);

        units.forEach((w, idx) => {
          const wt = at + idx * effStagger;
          if (mode === "cascade-3d") w.style.transformOrigin = "50% 100%";
          S.tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: opDur, ease: "power2.out", immediateRender: true }, wt);
          const toVars = { y: 0, x: 0, scale: 1, rotation: 0, duration: dur, ease, immediateRender: true };
          if ("filter" in fromBase) toVars.filter = "blur(0px)";
          if ("rotationX" in fromBase) toVars.rotationX = 0;
          if ("clipPath" in fromBase) toVars.clipPath = "inset(0% 0% 0% 0%)";
          S.tl.fromTo(w, fromBase, toVars, wt);
        });
        let end = at + Math.max(0, units.length - 1) * effStagger + dur;

        if (mode === "highlight-sweep") {
          end = Math.max(end, A.sweepHighlight(e, { at: end - dur * 0.35, color: opts.highlightColor }));
        } else if (mode === "underline-draw") {
          end = Math.max(end, A.sweepUnderline(e, { at: end - dur * 0.35, color: opts.underlineColor }));
        } else if (mode === "strike-through") {
          end = Math.max(end, A.sweepStrike(e, { at: end - dur * 0.25, color: opts.strikeColor }));
        }

        e.dataset.end = end.toFixed(3);
        if (S.fx) S.fx.cue(at, "whoosh", e.textContent.slice(0, 30));
        return end;
      },
      /* Animated accent rule / sweep line */
      sweepLine(parent, opts = {}) {
        const cls = "rule " + (opts.cls || "");
        const r = A.el("div", cls.trim(), parent, Object.assign({
          width: (opts.width || 160) + "px",
          height: (opts.height || 6) + "px",
          transformOrigin: opts.origin || (A.scam ? "100% 50%" : "50% 50%"),
        }, opts.style || {}));
        const at = opts.at ?? A.at("body", 1);
        S.tl.fromTo(r, { scaleX: 0, opacity: 0 }, { scaleX: 1, opacity: 1, duration: opts.dur ? A.dur(opts.dur) : A.dur("base"), ease: S.ease(opts.ease || "expo"), immediateRender: true }, at);
        if (S.fx) S.fx.cue(at, "whoosh-subtle", "line");
        return r;
      },
      /* Imperceptible secondary ambient optical glide (never jittery) */
      drift(el, opts = {}) {
        if (!el) return;
        const dx = opts.x ?? 2.0, dy = opts.y ?? 1.2, dur = opts.dur ?? 18;
        S.amb.fromTo(el, { x: -dx, y: -dy }, { x: dx, y: dy, duration: dur, ease: "sine.inOut", yoyo: true, repeat: 99, force3D: true }, 0);
      },
      /* A1: Enhanced Stagger System (honors slow real-edit pacing, step-by-step gap & dim-previous spotlight) */
      stagger(list, role, extraOrOpts = 0) {
        if (!Array.isArray(list) || !list.length) return 0;
        const opts = (typeof extraOrOpts === "object" && extraOrOpts !== null) ? extraOrOpts : { extra: Number(extraOrOpts) || 0 };
        const n = list.length;
        const fromMode = opts.from || (slide && (slide.staggerDirection || slide.stagger_direction)) || "start";
        const rawStep = opts.step != null ? A.staggerStep(opts.step) : A.staggerStep("list");
        const baseStep = +(rawStep + pacing.stepGap).toFixed(4);
        const baseAt = opts.at != null ? opts.at : A.at(role, 0, opts.extra || 0);
        const dimPrev = opts.dimPrevious != null ? Boolean(opts.dimPrevious) : pacing.dimPrevious;
        const dimTo = opts.dimTo ?? 0.54;
        let randOrder = null;
        if (fromMode === "random" && n > 1 && S.fx && S.fx.rngFor) {
          const r = S.fx.rngFor(`${slide._seed || "stag"}:${n}:${role}`);
          randOrder = Array.from({ length: n }, (_, k) => ({ k, w: r() }))
            .sort((a, b) => a.w - b.w)
            .map((x) => x.k);
        }
        let maxEnd = baseAt;
        const resolvedNodes = [];
        for (let i = 0; i < n; i += 1) {
          let orderIdx = i;
          if (fromMode === "end") orderIdx = (n - 1) - i;
          else if (fromMode === "center") orderIdx = Math.abs(i - (n - 1) / 2);
          else if (fromMode === "edges") orderIdx = Math.min(i, (n - 1) - i);
          else if (fromMode === "random" && randOrder) orderIdx = randOrder.indexOf(i);
          const frac = n > 1 ? orderIdx / (n - 1) : 0;
          const curved = opts.curve === "ease-out" ? Math.sqrt(frac) * (n - 1) : orderIdx;
          const itemAt = +(baseAt + curved * baseStep).toFixed(4);
          const end = A.enter(list[i], role, i, 0, Object.assign({}, opts.over || {}, { at: itemAt }));
          const node = (list[i] && list[i].dataset && list[i].dataset.fieldWrap && list[i].firstElementChild) ? list[i].firstElementChild : list[i];
          resolvedNodes.push({ node, at: itemAt, end });
          if (dimPrev && i > 0 && resolvedNodes[i - 1].node) {
            S.tl.to(resolvedNodes[i - 1].node, { opacity: dimTo, duration: 0.34, ease: "power2.out" }, itemAt);
          }
          if (end > maxEnd) maxEnd = end;
        }
        // Restore full clarity after final step so the completed summary frame is crisp
        if (dimPrev && resolvedNodes.length > 1) {
          const restoreAt = +(maxEnd + Math.max(0.45, pacing.stepGap * 0.6)).toFixed(3);
          resolvedNodes.forEach((rn) => {
            if (rn.node) S.tl.to(rn.node, { opacity: 1, duration: 0.42, ease: "power2.out" }, restoreAt);
          });
          maxEnd = restoreAt + 0.42;
        }
        return maxEnd;
      },
      /* Dedicated Real-Edit Step-by-Step Progressive Reveal (items appear cleanly one by one while explaining) */
      stepReveal(list, opts = {}) {
        if (!Array.isArray(list) || !list.length) return 0;
        const role = opts.role || "card";
        const baseAt = opts.at != null ? opts.at : A.at(role, 0, opts.extra || 0.25);
        const minGap = opts.minGap != null ? opts.minGap : 0.62;
        const autoGap = pacing.stepGap > 0
          ? pacing.stepGap
          : +(minGap * Math.max(0.65, personality.staggerScale * pacing.staggerMult)).toFixed(3);
        const stepGap = opts.step != null ? Number(opts.step) : Math.max(0.32, autoGap);
        const dimPrev = opts.dimPrevious != null ? Boolean(opts.dimPrevious) : (pacing.dimPrevious || opts.focus === true);
        const dimTo = opts.dimTo ?? 0.56;
        const sfxName = opts.sfx || "pop";
        let maxEnd = baseAt;
        const nodes = [];
        for (let i = 0; i < list.length; i += 1) {
          const el = list[i];
          const stepAt = +(baseAt + i * stepGap).toFixed(3);
          const over = Object.assign({ at: stepAt }, opts.over || {});
          const end = A.enter(el, role, i, 0, over);
          const inner = (el && el.dataset && el.dataset.fieldWrap && el.firstElementChild) ? el.firstElementChild : el;
          nodes.push(inner);
          if (dimPrev && i > 0 && nodes[i - 1]) {
            S.tl.to(nodes[i - 1], { opacity: dimTo, duration: 0.32, ease: "power2.out" }, stepAt);
          }
          if (typeof opts.onStep === "function") {
            opts.onStep(el, i, stepAt, Math.max(0.2, end - stepAt));
          }
          if (S.fx && sfxName && i > 0) {
            S.fx.cue(stepAt, sfxName, `step-${i + 1}`, { index: i, pitch: i });
          }
          if (end > maxEnd) maxEnd = end;
        }
        if (dimPrev && nodes.length > 1 && opts.restoreAll !== false) {
          const restoreAt = +(maxEnd + Math.max(0.55, stepGap * 0.55)).toFixed(3);
          nodes.forEach((nd) => {
            if (nd) S.tl.to(nd, { opacity: 1, duration: 0.44, ease: "power2.out" }, restoreAt);
          });
          maxEnd = restoreAt + 0.44;
        }
        return maxEnd;
      },
      /* number counting up; tabular digits (Persian or Latin by theme); scale .92 -> 1 */
      count(e, o) {
        if (e && e.dataset && e.dataset.fieldWrap && e.firstElementChild) e = e.firstElementChild;
        const m = M.number || { delay: 0.2, dur: 1.15, scale: 0.92, ease: "power3" };
        const to = toNum(o.to), from = toNum(o.from ?? 0), dec = o.decimals ?? decOf(o.to), th1 = o.thousands !== false;
        const pre = o.prefix ?? "", suf = o.suffix ?? "";
        const digFmt = (str) => (isLatinDigits() ? toLatin(str) : faRaw(str));
        const html = (v) => {
          const n = `<bdi dir="ltr" class="num-core">${esc(digFmt(hasFa(pre) ? "" : pre))}${S.fmt(v, dec, th1)}${esc(digFmt(hasFa(suf) ? "" : suf))}</bdi>`;
          return (hasFa(pre) ? `<span class="num-word">${esc(pre)}</span> ` : "") + n + (hasFa(suf) ? ` <span class="num-word">${esc(suf)}</span>` : "");
        };
        e.classList.add("num");
        e.innerHTML = html(to);
        const core = e.querySelector(".num-core");
        if (core) core.style.minWidth = (core.getBoundingClientRect().width || 120) + "px";
        const obj = { v: from };
        const t = o.at ?? A.at("number");
        const dur = o.dur ?? m.dur;
        const renderVal = () => {
          const c = e.querySelector(".num-core");
          if (c) c.innerHTML = esc(digFmt(hasFa(pre) ? "" : pre)) + S.fmt(obj.v, dec, th1) + esc(digFmt(hasFa(suf) ? "" : suf));
        };
        S.tl.fromTo(obj, { v: from }, {
          v: to, duration: dur, ease: S.ease(o.ease || m.ease), immediateRender: true,
          onUpdate: renderVal,
        }, t);
        renderVal();
        if (o.enter !== false) {
          S.tl.from(e, { opacity: 0, scale: o.scale ?? m.scale ?? 1, duration: Math.min(0.55, dur), ease: S.ease(o.enterEase || m.ease), immediateRender: true }, t);
        }
        e.dataset.end = (t + dur).toFixed(3);
        if (S.fx) { S.fx.cue(t, "count-start", String(o.to)); S.fx.cue(t + dur * 0.85, "count-end", String(o.to)); }
        return t + dur;
      },
      /* image in a rounded frame + counter-scale reveal + continuous silky Ken Burns inside the frame */
      image(parent, src, x, y, w, h, o = {}) {
        const rad = o.radius ?? L.radius;
        const f = A.el("div", "frame" + (o.shadow === false ? "" : " shadow") + (o.border ? " bordered" : ""), parent,
          { left: x, top: y, width: w, height: h, borderRadius: rad + "px" });
        if (o.border) f.style.setProperty("--frame-border", S.color(o.border));
        const inner = A.el("div", "frame-inner", f);
        const cam = A.el("div", "frame-cam", inner);
        if (src) {
          const im = A.el("img", "", cam);
          im.src = src; im.alt = "";
          im.style.objectFit = o.fit || "cover";
          if (o.focus) im.style.objectPosition = o.focus;
          im.onerror = () => { im.remove(); A.placeholder(cam, src); };
          S._imgs.push(im);
          A._imgIndex = (A._imgIndex || 0) + 1;
          let mo = S.fx ? S.fx.imageMotion(o.motion, A._imgIndex) : o.motion;
          if (mo === "depth") { if (o.depth !== false && w * h > 200000 && S.fx) S.fx.depth(src); mo = "breathe"; }
          A.kenburns(im, mo);
        } else A.placeholder(cam, o.name || "");
        if (o.dim) A.el("div", "dim", inner, { opacity: o.dim });
        if (o.enter !== false) {
          const entAt = o.at ?? A.at("image", 0, o.delay || 0);
          let enterOver = o.enterOver || null;
          if (o.reveal === "wipe") {
            enterOver = Object.assign({
              clipPath: `inset(0% 0% 0% 100% round ${rad}px)`,
              toClipPath: `inset(0% 0% 0% 0% round ${rad}px)`,
              dur: 0.72,
              ease: "expo",
              at: entAt,
            }, enterOver || {});
          } else if (o.reveal === "curtain") {
            enterOver = Object.assign({
              clipPath: `inset(7% 7% 7% 7% round ${rad}px)`,
              toClipPath: `inset(0% 0% 0% 0% round ${rad}px)`,
              dur: 0.75,
              ease: "power4",
              at: entAt,
            }, enterOver || {});
          } else if (o.delay) {
            enterOver = Object.assign({ at: entAt }, enterOver || {});
          }
          A.enter(f, "image", 0, o.delay || 0, enterOver);
          // Smooth inner optical counter-scale settle (separate .frame-cam node avoids GSAP conflict with .frame & <img>)
          S.tl.fromTo(cam, { scale: S.capZoom(o.counterScale || 1.06) }, { scale: 1, duration: 0.92, ease: S.ease("power4"), immediateRender: true }, entAt);
        }
        return f;
      },
      placeholder(parent, name) {
        const p = A.el("div", "ph", parent);
        p.innerHTML = `<svg viewBox="0 0 64 48" width="22%"><rect x="2" y="2" width="60" height="44" rx="6" fill="none" stroke="#5a5a5a" stroke-width="3"/><path d="M8 40 L24 22 L34 32 L42 25 L56 40 Z" fill="#4a4a4a"/><circle cx="46" cy="14" r="5" fill="#7a6d2a"/></svg>` +
          (name ? `<div class="ph-name">${esc(String(name).split("/").pop())}</div>` : "");
        return p;
      },
      kenburns(im, motion) {
        const kb = th.kenburns || { period: 28, scale: 0.036, x: -9 }; motion = motion || "breathe";
        if (motion === "none") return;
        const period = Math.max(24, Number(kb.period) || 28);
        const sc = Math.min(S.ZOOM_CAP - 1, Math.min(0.042, Number(kb.scale) || 0.034));
        let a = { scale: 1.0, x: 0, y: 0 }, b = { scale: S.capZoom(1 + sc), x: -7, y: -3 };
        if (motion === "zoom-out") { a = { scale: S.capZoom(1 + sc + 0.006), x: 4, y: 2 }; b = { scale: 1.004, x: -4, y: -2 }; }
        else if (motion === "pan-left") { a = { scale: S.capZoom(1.04), x: 16, y: 0 }; b = { scale: S.capZoom(1.04), x: -16, y: -2 }; }
        else if (motion === "pan-right") { a = { scale: S.capZoom(1.04), x: -16, y: 0 }; b = { scale: S.capZoom(1.04), x: 16, y: 2 }; }
        else if (motion === "gentle-drift") { a = { scale: S.capZoom(1.016), x: -9, y: 4 }; b = { scale: S.capZoom(1.036), x: 9, y: -4 }; }
        S.amb.fromTo(im, a, Object.assign(b, { duration: period, ease: "sine.inOut", yoyo: true, repeat: 99, force3D: true }), 0);
      },
      color: (c) => S.color(c),
      svg(parent, x, y, w, h, viewBox) {
        const ns = "http://www.w3.org/2000/svg", e = document.createElementNS(ns, "svg");
        e.setAttribute("width", w); e.setAttribute("height", h); e.setAttribute("viewBox", viewBox || `0 0 ${w} ${h}`);
        Object.assign(e.style, { position: "absolute", left: x + "px", top: y + "px", overflow: "visible" });
        (parent || root).appendChild(e); return e;
      },
      svgEl(svg, tag, attrs) {
        const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
        for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
        svg.appendChild(e); return e;
      },
      draw(el, at, dur = 0.9, ease = "power3") {
        return A.drawPath(el, { at, dur, ease });
      },
      /* A3: Deterministic SVG Path Draw-On (works in browser & headless Node via analytical length estimation) */
      drawPath(el, opts = {}) {
        if (!el) return 0;
        const at = opts.at ?? A.at("body");
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("expressive"));
        const ease = opts.ease || "vox";
        let L1 = Number(opts.length) || 0;
        if (!L1 && typeof el.getTotalLength === "function") {
          try { L1 = el.getTotalLength(); } catch (_) { L1 = 0; }
        }
        if (!L1) L1 = S.shape.estimateLength(el);
        el.style.strokeDasharray = String(L1);
        el.style.strokeDashoffset = String(L1);
        S.tl.fromTo(el, { strokeDashoffset: L1 }, { strokeDashoffset: 0, duration: dur, ease: S.ease(ease), immediateRender: true }, at);
        if (S.fx && opts.cue !== false) S.fx.cue(at, "swish", "draw");
        return at + dur;
      },
      /* A3: Licence-safe deterministic SVG Path Morph (equal-vertex point interpolation driven by Stage.onSeek) */
      morphPath(pathEl, fromD, toD, opts = {}) {
        if (!pathEl) return 0;
        const at = opts.at ?? A.at("body");
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("expressive"));
        const samples = Math.max(8, Math.min(96, Number(opts.samples) || 24));
        const closed = opts.closed !== undefined ? Boolean(opts.closed) : /Z\s*$/i.test(String(toD || fromD || ""));
        const ptsA = S.shape.samplePath(fromD, samples);
        const ptsB = S.shape.samplePath(toD, samples);
        const easeFn = S.shape.easeProgress(opts.ease || "vox");
        const applyAt = (t) => {
          const u = dur > 0 ? Math.max(0, Math.min(1, (t - at) / dur)) : (t >= at ? 1 : 0);
          const p = easeFn(u);
          pathEl.setAttribute("d", S.shape.interpPointsToPath(ptsA, ptsB, p, closed));
        };
        applyAt(0);
        S.onSeek(applyAt);
        // Register span on timeline so slide duration includes morph completion
        S.tl.to({ _m: 0 }, { _m: 1, duration: dur, ease: "none" }, at);
        return at + dur;
      },
      /* A3: Deterministic Mask Wipe & Liquid Blob Reveal */
      maskWipe(el, direction = "wipe-rtl", opts = {}) {
        if (!el) return 0;
        if (el.dataset && el.dataset.fieldWrap && el.firstElementChild) el = el.firstElementChild;
        const at = opts.at ?? A.at("image");
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("expressive"));
        const ease = opts.ease || "vox";
        const rad = opts.radius != null ? ` round ${opts.radius}px` : "";
        let fromClip = `inset(0% 0% 0% 100%${rad})`;
        let toClip = `inset(0% 0% 0% 0%${rad})`;
        if (direction === "wipe-ltr" || direction === "ltr") {
          fromClip = `inset(0% 100% 0% 0%${rad})`;
        } else if (direction === "wipe-up" || direction === "up") {
          fromClip = `inset(100% 0% 0% 0%${rad})`;
        } else if (direction === "wipe-down" || direction === "down") {
          fromClip = `inset(0% 0% 100% 0%${rad})`;
        } else if (direction === "circle-reveal" || direction === "circle") {
          fromClip = "circle(0% at 50% 50%)";
          toClip = "circle(78% at 50% 50%)";
        } else if (direction === "diagonal-cut" || direction === "diagonal") {
          fromClip = "polygon(100% 0%, 100% 0%, 100% 100%, 100% 100%)";
          toClip = "polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%)";
        } else if (direction === "blob-organic" || direction === "blob") {
          return A.blobReveal(el, opts);
        }
        S.tl.fromTo(el, { clipPath: fromClip, opacity: 0.96 }, { clipPath: toClip, opacity: 1, duration: dur, ease: S.ease(ease), immediateRender: true }, at);
        return at + dur;
      },
      /* A3: Organic liquid/blob clip-path reveal driven deterministically by Stage.onSeek */
      blobReveal(el, opts = {}) {
        if (!el) return 0;
        if (el.dataset && el.dataset.fieldWrap && el.firstElementChild) el = el.firstElementChild;
        const at = opts.at ?? A.at("image");
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("dramatic"));
        const seedNum = Number(opts.seed) || 17;
        const lobes = Math.max(5, Math.min(12, Number(opts.lobes) || 7));
        const easeFn = S.shape.easeProgress(opts.ease || "cinematic");
        const applyAt = (t) => {
          const u = dur > 0 ? Math.max(0, Math.min(1, (t - at) / dur)) : (t >= at ? 1 : 0);
          const p = easeFn(u);
          if (p <= 0.001) {
            el.style.clipPath = "circle(0% at 50% 50%)";
            return;
          }
          if (p >= 0.999) {
            el.style.clipPath = "circle(82% at 50% 50%)";
            return;
          }
          const pts = [];
          const steps = 20;
          const baseR = p * 78;
          const wobble = Math.sin(p * Math.PI) * 11;
          for (let i = 0; i < steps; i += 1) {
            const ang = (i / steps) * Math.PI * 2;
            const r = Math.max(0, baseR + wobble * Math.sin(ang * lobes + seedNum * 1.7 + p * 3.1));
            const px = (50 + Math.cos(ang) * r).toFixed(1);
            const py = (50 + Math.sin(ang) * r).toFixed(1);
            pts.push(`${px}% ${py}%`);
          }
          el.style.clipPath = `polygon(${pts.join(", ")})`;
        };
        applyAt(0);
        S.onSeek(applyAt);
        S.tl.to({ _b: 0 }, { _b: 1, duration: dur, ease: "none" }, at);
        return at + dur;
      },
      /* A3: Line-Art SVG Cascade Reveal across all drawable primitives inside an SVG */
      lineArtReveal(svgEl, opts = {}) {
        if (!svgEl) return 0;
        const nodes = [...svgEl.querySelectorAll("path,line,polyline,polygon,circle,ellipse,rect")];
        const at0 = opts.at ?? A.at("body");
        const step = typeof opts.stagger === "string" ? A.staggerStep(opts.stagger) : (opts.stagger ?? A.staggerStep("editorial"));
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("base"));
        let endMax = at0;
        nodes.forEach((node, idx) => {
          const tEnd = A.drawPath(node, { at: at0 + idx * step, dur, ease: opts.ease || "vox", cue: idx === 0 });
          if (tEnd > endMax) endMax = tEnd;
        });
        return endMax;
      },
      /* Analytical damped harmonic spring reveal (100% deterministic under out-of-order seek(t), zero Math.random) */
      springReveal(el, opts = {}) {
        if (!el) return 0;
        if (el.dataset && el.dataset.fieldWrap && el.firstElementChild) el = el.firstElementChild;
        const at = opts.at ?? A.at(opts.role || "badge", opts.index || 0);
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("expressive"));
        const zeta = Math.max(0.28, Math.min(0.95, Number(opts.dampingRatio) || 0.56));
        const omega = Math.max(6, Math.min(26, Number(opts.freq) || 14));
        const fromY = Number(opts.fromY ?? 26);
        const fromScale = Math.max(0.55, Math.min(1.0, Number(opts.fromScale ?? 0.84)));
        const maxScale = Math.min(S.ZOOM_CAP, Number(opts.maxScale ?? 1.055));
        const easeSpring = (u) => {
          if (u <= 0) return 0;
          if (u >= 1) return 1;
          const tau = u * dur * 1.45;
          const wd = omega * Math.sqrt(Math.max(0.01, 1 - zeta * zeta));
          const env = Math.exp(-zeta * omega * tau);
          const raw = 1 - env * (Math.cos(wd * tau) + (zeta * omega / wd) * Math.sin(wd * tau));
          return Math.min(1 + (maxScale - 1) * 2.2, Math.max(-0.2, raw));
        };
        const applyAt = (t) => {
          if (t < at) {
            el.style.opacity = "0";
            el.style.transform = `translate3d(0px, ${fromY}px, 0px) scale(${fromScale})`;
            return;
          }
          const u = dur > 0 ? Math.max(0, Math.min(1, (t - at) / dur)) : 1;
          const p = easeSpring(u);
          const fade = Math.min(1, u * 3.8);
          const curY = fromY * (1 - p);
          const curScale = Math.min(maxScale, fromScale + (1 - fromScale) * p);
          el.style.opacity = fade.toFixed(3);
          el.style.transform = `translate3d(0px, ${curY.toFixed(2)}px, 0px) scale(${curScale.toFixed(4)})`;
        };
        applyAt(0);
        S.onSeek(applyAt);
        S.tl.to({ _sp: 0 }, { _sp: 1, duration: dur, ease: "none" }, at);
        if (S.fx && opts.cue !== false) S.fx.cue(at, "pop", "spring");
        return at + dur;
      },
      /* Animated SVG connector (straight, elbow, or bezier) with traveling pulse bead & arrowhead */
      connectorLine(svg, x1, y1, x2, y2, opts = {}) {
        if (!svg) return 0;
        const at = opts.at ?? A.at("body", 0, 0.2);
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("expressive"));
        const strokeClr = S.color(opts.color || "accent");
        const sw = Number(opts.strokeWidth || 4);
        const curve = opts.curve || "bezier";
        let d = `M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)}`;
        let cx1 = x1, cy1 = y1, cx2 = x2, cy2 = y2;
        if (curve === "elbow") {
          const midX = (x1 + x2) / 2;
          cx1 = midX; cy1 = y1;
          cx2 = midX; cy2 = y2;
          d = `M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${midX.toFixed(1)} ${y1.toFixed(1)} L ${midX.toFixed(1)} ${y2.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)}`;
        } else if (curve === "bezier") {
          const dx = (x2 - x1) * 0.45;
          cx1 = x1 + dx; cy1 = y1;
          cx2 = x2 - dx; cy2 = y2;
          d = `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${cx1.toFixed(1)} ${cy1.toFixed(1)} ${cx2.toFixed(1)} ${cy2.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
        }
        const pathEl = A.svgEl(svg, "path", {
          d,
          fill: "none",
          stroke: strokeClr,
          "stroke-width": String(sw),
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
          ...(opts.dashed ? { "stroke-dasharray": "10 8" } : {}),
        });
        const estLen = Math.max(24, Math.hypot(x2 - x1, y2 - y1) * 1.25);
        A.drawPath(pathEl, { at, dur, length: estLen, ease: opts.ease || "vox", cue: opts.cue !== false });

        if (opts.arrow !== false) {
          const ang = Math.atan2(y2 - cy2, x2 - cx2);
          const sz = Number(opts.arrowSize || 13);
          const ax1 = x2 - sz * Math.cos(ang - 0.48);
          const ay1 = y2 - sz * Math.sin(ang - 0.48);
          const ax2 = x2 - sz * Math.cos(ang + 0.48);
          const ay2 = y2 - sz * Math.sin(ang + 0.48);
          const head = A.svgEl(svg, "polygon", {
            points: `${x2.toFixed(1)},${y2.toFixed(1)} ${ax1.toFixed(1)},${ay1.toFixed(1)} ${ax2.toFixed(1)},${ay2.toFixed(1)}`,
            fill: strokeClr,
            opacity: "0",
          });
          S.tl.fromTo(head, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.22, ease: S.ease("back"), immediateRender: true }, at + dur * 0.82);
        }
        return at + dur;
      },
      /* Animated SVG Radial Arc / Meter Sweep (clockwise from top 12-o'clock or custom startDeg) */
      meterArc(svg, cx, cy, r, pct, opts = {}) {
        if (!svg) return null;
        const at = opts.at ?? A.at("number", 0);
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("dramatic"));
        const sw = Number(opts.strokeWidth || 22);
        const startDeg = opts.startDeg != null ? Number(opts.startDeg) : -90;
        const sweepMax = opts.maxDeg != null ? Number(opts.maxDeg) : 360;
        const clampedPct = Math.max(0, Math.min(100, Number(pct) || 0));
        const clr = S.color(opts.color || "accent");
        const trackClr = opts.trackColor || "rgba(255,255,255,0.12)";
        const circum = 2 * Math.PI * r;
        const totalArcLen = circum * (sweepMax / 360);
        const targetFill = totalArcLen * (clampedPct / 100);

        const polar = (deg) => {
          const rad = (deg * Math.PI) / 180;
          return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
        };

        let trackD = "";
        if (sweepMax >= 359.9) {
          // Full circle via two 180-deg arcs starting at startDeg
          const p0 = polar(startDeg);
          const pMid = polar(startDeg + 180);
          trackD = `M ${p0[0].toFixed(2)} ${p0[1].toFixed(2)} A ${r} ${r} 0 1 1 ${pMid[0].toFixed(2)} ${pMid[1].toFixed(2)} A ${r} ${r} 0 1 1 ${p0[0].toFixed(2)} ${p0[1].toFixed(2)}`;
        } else {
          const p0 = polar(startDeg);
          const p1 = polar(startDeg + sweepMax);
          const large = sweepMax > 180 ? 1 : 0;
          trackD = `M ${p0[0].toFixed(2)} ${p0[1].toFixed(2)} A ${r} ${r} 0 ${large} 1 ${p1[0].toFixed(2)} ${p1[1].toFixed(2)}`;
        }

        if (opts.showTrack !== false) {
          A.svgEl(svg, "path", {
            d: trackD, fill: "none", stroke: trackClr, "stroke-width": String(sw),
            "stroke-linecap": opts.linecap || "round",
          });
        }
        const arcEl = A.svgEl(svg, "path", {
          d: trackD, fill: "none", stroke: clr, "stroke-width": String(sw),
          "stroke-linecap": opts.linecap || "round",
        });
        arcEl.style.strokeDasharray = `${totalArcLen.toFixed(2)} ${circum.toFixed(2)}`;
        arcEl.style.strokeDashoffset = totalArcLen.toFixed(2);
        const startOffset = totalArcLen;
        const endOffset = Math.max(0, totalArcLen - targetFill);
        S.tl.fromTo(
          arcEl,
          { strokeDashoffset: startOffset },
          { strokeDashoffset: endOffset, duration: dur, ease: S.ease(opts.ease || "power4"), immediateRender: true },
          at
        );
        if (S.fx) S.fx.cue(at, "swish", "meter-arc");
        return { el: arcEl, endAt: at + dur };
      },
      /* Vox-Style Editorial Highlighter Sweep on a specific substring inside a text element */
      highlightSpan(el, phrase, opts = {}) {
        if (!el) return 0;
        if (el.dataset && el.dataset.fieldWrap && el.firstElementChild) el = el.firstElementChild;
        const rawPhrase = String(phrase || "").trim();
        const at = opts.at ?? A.at("body", 0, 0.35);
        const dur = typeof opts.dur === "string" ? A.dur(opts.dur) : (opts.dur ?? A.dur("base"));
        const bgClr = S.color(opts.color || "accent");
        const html = String(el.innerHTML || el.textContent || "");
        if (rawPhrase && html.includes(rawPhrase)) {
          const safe = esc(rawPhrase);
          const hlOrigin = isLtr ? "0% 50%" : "100% 50%";
          el.innerHTML = html.replace(
            rawPhrase,
            `<span class="hl-target" style="position:relative;display:inline-block;padding:0 8px;border-radius:4px;z-index:1;">` +
            `<span class="hl-pen" style="position:absolute;inset:3px 0;background:${bgClr};border-radius:4px;transform-origin:${hlOrigin};transform:scaleX(0);z-index:-1;"></span>` +
            `<span class="hl-txt" style="position:relative;z-index:1;">${safe}</span></span>`
          );
          const pen = el.querySelectorAll ? el.querySelectorAll(".hl-pen")[0] : null;
          const txt = el.querySelectorAll ? el.querySelectorAll(".hl-txt")[0] : null;
          if (pen) {
            S.tl.fromTo(pen, { scaleX: 0 }, { scaleX: 1, duration: dur, ease: S.ease("expo"), immediateRender: true }, at);
          }
          if (txt && opts.contrastText !== false) {
            S.tl.to(txt, { color: opts.textColor || "#121212", duration: Math.min(0.24, dur * 0.5), ease: "power2.out" }, at + dur * 0.18);
          }
          if (S.fx) S.fx.cue(at, "marker", rawPhrase.slice(0, 24));
          return at + dur;
        }
        return A.sweepHighlight(el, { at, dur, color: bgClr });
      },
      /* Ambient concentric focus pulse within zoom cap (1.06) */
      pulseHalo(el, opts = {}) {
        if (!el) return;
        if (el.dataset && el.dataset.fieldWrap && el.firstElementChild) el = el.firstElementChild;
        const dur = Math.max(2.0, Number(opts.dur || 3.4));
        const sc = Math.min(S.ZOOM_CAP, 1.055);
        S.amb.fromTo(el, { scale: 1, opacity: opts.fromOpacity ?? 0.55 }, { scale: sc, opacity: opts.toOpacity ?? 0.9, duration: dur, ease: "sine.inOut", yoyo: true, repeat: 99 }, 0);
      },
      pop(el, at, i = 0) { return A.enter(el, "badge", i, 0, at != null ? { at } : null); },
      list: (v) => (S.T ? S.T.list(v) : (Array.isArray(v) ? v : [])),
      data: (v) => (S.T ? S.T.data(v) : (Array.isArray(v) ? v : [])),
      tone: (v) => (S.T ? S.T.tone(v) : null),
      resolveUrl(u) {
        if (!u || typeof u !== "string") return "";
        const clean = u.trim();
        if (!clean) return "";
        if (/^(https?:|file:|data:|blob:|\/projects\/|\/assets\/)/.test(clean)) return clean;
        if (/^assets\//.test(clean)) return "/" + clean;
        const proj = (slide && (slide._projectName || slide.projectName)) || "";
        if (proj) return `/projects/${encodeURIComponent(proj)}/img/${encodeURIComponent(clean.replace(/^img\//, ""))}`;
        return clean;
      },
    };
    return A;
  }

  /* A3: Pure-math licence-safe SVG geometry helpers */
  S.shape = {
    estimateLength(el) {
      if (!el) return 400;
      const tag = String(el.tagName || "").toLowerCase();
      const attr = (k) => Number(el.getAttribute ? el.getAttribute(k) : 0) || 0;
      if (tag === "circle") return Math.max(10, 2 * Math.PI * (attr("r") || 40));
      if (tag === "ellipse") {
        const a = attr("rx") || 60, b = attr("ry") || 40;
        return Math.max(10, Math.PI * (3 * (a + b) - Math.sqrt((3 * a + b) * (a + 3 * b))));
      }
      if (tag === "rect") return Math.max(10, 2 * ((attr("width") || 100) + (attr("height") || 60)));
      if (tag === "line") return Math.max(10, Math.hypot(attr("x2") - attr("x1"), attr("y2") - attr("y1")));
      const d = (el.getAttribute && (el.getAttribute("d") || el.getAttribute("points"))) || "";
      const pts = S.shape.extractPathPoints(d);
      if (pts.length < 2) return 480;
      let total = 0;
      for (let i = 1; i < pts.length; i += 1) {
        total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      }
      return Math.max(20, Math.round(total));
    },
    extractPathPoints(d) {
      const nums = (String(d || "").match(/[-+]?(?:\d+\.\d+|\d+|\.\d+)/g) || []).map(Number);
      const pts = [];
      for (let i = 0; i < nums.length - 1; i += 2) {
        if (Number.isFinite(nums[i]) && Number.isFinite(nums[i + 1])) pts.push([nums[i], nums[i + 1]]);
      }
      return pts;
    },
    samplePath(d, count = 24) {
      const pts = S.shape.extractPathPoints(d);
      if (!pts.length) return Array.from({ length: count }, () => [0, 0]);
      if (pts.length === 1) return Array.from({ length: count }, () => [pts[0][0], pts[0][1]]);
      const cum = [0];
      for (let i = 1; i < pts.length; i += 1) {
        cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
      }
      const total = cum[cum.length - 1] || 1;
      const out = [];
      for (let k = 0; k < count; k += 1) {
        const target = (k / Math.max(1, count - 1)) * total;
        let seg = 0;
        while (seg < cum.length - 2 && cum[seg + 1] < target) seg += 1;
        const span = (cum[seg + 1] - cum[seg]) || 1;
        const f = Math.max(0, Math.min(1, (target - cum[seg]) / span));
        out.push([
          pts[seg][0] + (pts[seg + 1][0] - pts[seg][0]) * f,
          pts[seg][1] + (pts[seg + 1][1] - pts[seg][1]) * f,
        ]);
      }
      return out;
    },
    interpPointsToPath(ptsA, ptsB, p, closed = false) {
      const n = Math.min(ptsA.length, ptsB.length);
      if (!n) return "";
      const parts = [];
      for (let i = 0; i < n; i += 1) {
        const x = ptsA[i][0] + (ptsB[i][0] - ptsA[i][0]) * p;
        const y = ptsA[i][1] + (ptsB[i][1] - ptsA[i][1]) * p;
        parts.push((i === 0 ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1));
      }
      if (closed) parts.push("Z");
      return parts.join(" ");
    },
    easeProgress(name) {
      const e = S.ease(name || "vox");
      if (typeof e === "function") return e;
      return (u) => 1 - Math.pow(1 - Math.max(0, Math.min(1, u)), 3);
    },
  };

  S.color = function (c) {
    const C = S.theme.colors;
    const alias = { yellow: "accent", red: "danger", white: "text", gray: "muted", grey: "muted", green: "good", "زرد": "accent", "قرمز": "danger", "سفید": "text", "خاکستری": "muted", "سبز": "good" };
    if (!c) return C.text;
    if (alias[c]) c = alias[c];
    return C[c] || c;
  };

  /* ---------------------------------------------------------------- presenter visibility ("hide me")
     Same rule as lib/presenter.js and khordegir/presenter.py. */
  S._presenter = "visible";
  S.presenterMode = function (v) {
    if (v === undefined || v === null || v === "") return "visible";
    if (typeof v === "boolean") return v ? "visible" : "hidden";
    if (typeof v === "object") return ("visible" in v) ? S.presenterMode(Boolean(v.visible)) : S.presenterMode(v.mode);
    const k = String(v).trim().toLowerCase();
    return ["hidden", "hide", "hide-me", "hide_me", "off", "none", "no", "false", "0", "voice", "voice-only", "voiceover",
      "voice-over", "audio", "audio-only", "مخفی", "بدون-من", "بدون من", "پنهان"].includes(k) ? "hidden" : "visible";
  };
  S.presenterLayout = function (layout, presenter) {
    const lay = String(layout || "SLIDE").trim().toUpperCase() || "SLIDE";
    return (S.presenterMode(presenter) === "hidden" && (lay === "SCAM" || lay === "CAM")) ? "SLIDE" : lay;
  };
  S.setPresenter = function (v) { S._presenter = S.presenterMode(v); return S._presenter; };

  /* ---------------------------------------------------------------- auto-fit (every template, every view)
     One shared pass that runs at the end of every Stage.load — editor preview, live/prompter stage, OBS,
     stills and the final render all go through Stage.load, so no template can push text off the frame.
     For every text block (the nearest block-level box around each run of text) inside the slide:
       1. shrink its font (and line-height, all descendants proportionally) until it fits its own box and
          the safe area, down to a floor (FIT.floor × the template's size, never below FIT.minPx);
       2. move it (its positioned container) back inside the safe area when it sits partly outside;
       3. still too big at the floor → let it wrap (white-space: normal) and try again;
       4. last resort → drop trailing words and end with "…".
     Measured in layout space at the settled frame (template tweens done, cinematic camera neutralised);
     the safe area accounts for the cine letterbox and the cine camera's push/track over the beat.
     Opt out per element with data-no-fit (tickers, marquees and decorative numerals are skipped).
     Stage.load returns `fit: [{text, scale, wrapped, ellipsized, moved}]` and keeps it in Stage._fitReport. */
  const FIT = { floor: 0.6, minPx: 16, insetX: 16, insetY: 10, letterbox: 118 };
  S.FIT = FIT;
  const FIT_SKIP = /(^|\s)(cine-ghost|cine-chapnum|cine-flyer|cine-rec|ticker|marquee|crawl|stage-chapter-rail)(\s|$)/;
  function fitTextBlocks(root) {
    const seen = new Set();
    const blocks = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    while (walker.nextNode()) {
      const tn = walker.currentNode;
      if (!tn.nodeValue || !tn.nodeValue.trim()) continue;
      let el = tn.parentElement;
      if (!el || el.closest("svg, [data-no-fit], [data-decorative], script, style")) continue;
      let skip = false;
      for (let p = el; p && p !== root.parentElement; p = p.parentElement) {
        if (FIT_SKIP.test(" " + (typeof p.className === "string" ? p.className : "") + " ")) { skip = true; break; }
      }
      if (skip) continue;
      // the text element a template made (A.text roles t-*, a caption class…) wins over inner line/word wrappers
      const role = el.closest(".t-hero,.t-h1,.t-h2,.t-h3,.t-body,.t-quote,.t-number,.t-value,.t-label,.t-caption,.t-eyebrow,.t-sub,.t-kicker,.vp-viral-text,.vp-stat-lbl,.cine-tease,.cine-slam");
      if (role && root.contains(role)) el = role;
      else while (el && el !== root && /^inline/.test(getComputedStyle(el).display)) el = el.parentElement;
      if (!el || seen.has(el)) continue;
      const cs = getComputedStyle(el);
      if (cs.display === "none" || cs.display === "contents") continue;
      seen.add(el);
      blocks.push(el);
    }
    // deepest first: an inner block is settled before the block that contains it is measured
    const depth = (e) => { let d = 0; for (let p = e; p; p = p.parentElement) d += 1; return d; };
    return blocks.sort((a, b) => depth(b) - depth(a));
  }
  S.fitText = function (stage, opts = {}) {
    stage = stage || document.getElementById("stage");
    if (!stage) return [];
    const report = [];
    const roots = [...stage.querySelectorAll(".content, .cine-tease, .cine-slam")].filter((r) => !r.closest(".cine-ghost") && !(r.parentElement && r.parentElement.closest(".content")));
    if (!roots.length) return report;
    const sr = stage.getBoundingClientRect();
    const k = W / (sr.width || W);
    const frame = { x0: FIT.insetX, y0: FIT.insetY, x1: W - FIT.insetX, y1: H - FIT.insetY };
    const camSafe = opts.camSafe || null;   // safe rect for content under the cine camera (letterbox + push/track)
    const rectOf = (r) => ({ x0: (r.left - sr.left) * k, y0: (r.top - sr.top) * k, x1: (r.right - sr.left) * k, y1: (r.bottom - sr.top) * k });
    const textRect = (el) => {   // glyph boxes of the text itself (not the wrappers' boxes)
      const rs = [];
      const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
      const rg = document.createRange();
      while (tw.nextNode()) {
        const n = tw.currentNode;
        if (!n.nodeValue || !n.nodeValue.trim()) continue;
        if (ownedElsewhere(n, el)) continue;   // a badge / reaction pinned to the box is its own block
        rg.selectNodeContents(n);
        [...rg.getClientRects()].forEach((r) => { if (r.width > 0.5 && r.height > 0.5) rs.push(r); });
      }
      if (!rs.length) return null;
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      rs.forEach((r) => { x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); });
      return rectOf({ left: x0, top: y0, right: x1, bottom: y1 });
    };
    const ownedElsewhere = (n, el) => {
      for (let p = n.parentElement; p && p !== el; p = p.parentElement) {
        const ps = getComputedStyle(p).position;
        if (ps === "absolute" || ps === "fixed") return true;
      }
      return false;
    };
    const shown = (el, root) => {   // visible at the settled frame (hidden alternates and scrolled-away items are left alone)
      if (root.classList.contains("cine-slam")) return true;
      let op = 1;
      for (let p = el; p && p !== stage; p = p.parentElement) {
        const cs = getComputedStyle(p);
        if (cs.visibility === "hidden" || cs.display === "none") return false;
        op *= parseFloat(cs.opacity);
        if (op < 0.05) return false;
      }
      return true;
    };
    const zoomed = (el, root) => {  // inside a template's own zoom/fly camera (chapter_map, zoom_to_detail…): framing is deliberate
      for (let p = el.parentElement; p && p !== root && p !== stage; p = p.parentElement) {
        const t = getComputedStyle(p).transform;
        if (t && t !== "none") {
          const m = t.match(/matrix\(([^)]+)\)/);
          if (m) { const v = m[1].split(",").map(Number); const sc = Math.hypot(v[0], v[1]); if (Math.abs(sc - 1) > 0.03) return true; }
          else if (/matrix3d/.test(t)) return true;
        }
        const sp = getComputedStyle(p).scale;
        if (sp && sp !== "none" && Math.abs(parseFloat(sp) - 1) > 0.03) return true;
      }
      return false;
    };
    const clipRect = (el) => {   // nearest clipping ancestor smaller than the frame (a card, a panel)
      for (let p = el.parentElement; p && p !== stage; p = p.parentElement) {
        const cs = getComputedStyle(p);
        if (/(hidden|clip)/.test(cs.overflow + cs.overflowX + cs.overflowY)) {
          const r = rectOf(p.getBoundingClientRect());
          if (r.x1 - r.x0 < W * 0.97 || r.y1 - r.y0 < H * 0.97) return r;
        }
      }
      return null;
    };
    const safeFor = (el) => Object.assign({}, el.closest(".cine-world") && camSafe ? camSafe : frame);
    const ownOver = (el) => {   // the text runs past its own box (sideways always; downwards when the box clips)
      const t = textRect(el); if (!t) return false;
      const b = rectOf(el.getBoundingClientRect());
      const cs = getComputedStyle(el);
      const clips = /(hidden|clip|auto|scroll)/.test(cs.overflow + cs.overflowY);
      return t.x0 < b.x0 - 3 || t.x1 > b.x1 + 3 || (clips && (t.y1 > b.y1 + 4 || t.y0 < b.y0 - 4));
    };
    const blocks = [];
    roots.forEach((r) => fitTextBlocks(r).forEach((b) => { if (!blocks.some((x) => x.el === b)) blocks.push({ el: b, root: r }); }));
    blocks.forEach(({ el, root }) => {
      const r0 = el.getBoundingClientRect();
      if (!r0.width && !r0.height) return;
      if (!shown(el, root)) return;
      let tr = textRect(el);
      if (!tr) return;
      if (tr.x1 < 0 || tr.y1 < 0 || tr.x0 > W || tr.y0 > H) return;      // parked off-frame on purpose
      const clip = clipRect(el);
      if (clip && (tr.x1 < clip.x0 || tr.x0 > clip.x1 || tr.y1 < clip.y0 || tr.y0 > clip.y1)) return;   // scrolled away inside its panel
      const framed = !zoomed(el, root);
      const safe = framed ? safeFor(el) : { x0: -1e6, y0: -1e6, x1: 1e6, y1: 1e6 };
      const sw = safe.x1 - safe.x0, sh = safe.y1 - safe.y0;
      if (sw < 40 || sh < 20) return;
      const outside = (t) => t.x0 < safe.x0 - 1 || t.y0 < safe.y0 - 1 || t.x1 > safe.x1 + 1 || t.y1 > safe.y1 + 1;
      const tooBig = (t) => (t.x1 - t.x0) > sw + 1 || (t.y1 - t.y0) > sh + 1;
      if (!ownOver(el) && !outside(tr)) return;
      // originals for proportional scaling
      const nodes = [el, ...el.querySelectorAll("*")].filter((n) => !(n instanceof SVGElement));
      const orig = nodes.map((n) => {
        const cs = getComputedStyle(n);
        const fs = parseFloat(cs.fontSize) || 0;
        const lh = cs.lineHeight === "normal" ? null : parseFloat(cs.lineHeight);
        return { n, fs, lh, fsStyle: n.style.fontSize, lhStyle: n.style.lineHeight };
      });
      const baseFs = orig[0].fs || 16;
      const floorK = Math.min(1, Math.max(FIT.floor, FIT.minPx / baseFs));
      let kk = 1;
      const setK = (x) => {
        kk = x;
        orig.forEach((o) => {
          if (!o.fs) return;
          o.n.style.fontSize = (o.fs * x).toFixed(2) + "px";
          if (o.lh) o.n.style.lineHeight = (o.lh * x).toFixed(2) + "px";
        });
      };
      const fitsSize = () => { const t = textRect(el); return t && !ownOver(el) && !tooBig(t); };
      const search = () => {   // largest scale in [floorK, kk] whose text fits its box and the safe size
        if (fitsSize()) return true;
        let lo = floorK, hi = kk;
        setK(lo);
        if (!fitsSize()) return false;
        for (let i = 0; i < 7; i += 1) {
          const mid = (lo + hi) / 2; setK(mid);
          if (fitsSize()) lo = mid; else hi = mid;
        }
        setK(lo);
        return true;
      };
      let moved = false;
      const nudge = () => {   // move the positioned container (or the block itself) back inside the safe area
        const t = textRect(el); if (!t || !outside(t)) return;
        let dx = 0, dy = 0;
        if (t.x1 - t.x0 <= sw) dx = t.x0 < safe.x0 ? safe.x0 - t.x0 : (t.x1 > safe.x1 ? safe.x1 - t.x1 : 0);
        if (t.y1 - t.y0 <= sh) dy = t.y0 < safe.y0 ? safe.y0 - t.y0 : (t.y1 > safe.y1 ? safe.y1 - t.y1 : 0);
        if (!dx && !dy) return;
        let target = null;
        for (let p = el; p && !p.classList.contains("content") && p !== stage; p = p.parentElement) {
          const cs = getComputedStyle(p);
          if (cs.position === "absolute" || cs.position === "fixed") {
            const pr = rectOf(p.getBoundingClientRect());
            if ((pr.x1 - pr.x0) * (pr.y1 - pr.y0) < W * H * 0.85) target = p;
            break;
          }
        }
        let tgt = target || el;
        if (Array.isArray(S._floats) && S._floats.some((f) => f && f.el === tgt)) tgt = el;   // micro-motion owns `translate` there
        const tr2 = tgt.getBoundingClientRect();
        const scale = tgt.offsetWidth ? (tr2.width * k) / tgt.offsetWidth : 1;   // frame px per layout px (content compose scale)
        const lx = dx / (scale || 1), ly = dy / (scale || 1);
        if (tgt === el && !target && getComputedStyle(el).position === "static") {
          el.style.position = "relative";
          el.style.left = ((parseFloat(el.style.left) || 0) + lx).toFixed(1) + "px";
          el.style.top = ((parseFloat(el.style.top) || 0) + ly).toFixed(1) + "px";
        } else {
          // the individual `translate` property composes with GSAP's `transform`, so entrances keep working
          const prev = (tgt.dataset.fitShift || "0 0").split(" ").map(Number);
          const nx = prev[0] + lx, ny = prev[1] + ly;
          tgt.dataset.fitShift = nx.toFixed(1) + " " + ny.toFixed(1);
          tgt.style.translate = nx.toFixed(1) + "px " + ny.toFixed(1) + "px";
        }
        moved = true;
      };
      const ok = () => { const t = textRect(el); return t && !ownOver(el) && !outside(t); };
      let wrapped = false, ellipsized = false;
      search(); nudge();
      if (!ok()) {
        wrapped = true;
        nodes.forEach((n) => { n.style.whiteSpace = "normal"; n.style.overflowWrap = "anywhere"; });
        if (el.style.maxWidth === "" && getComputedStyle(el).maxWidth === "none" && (el.scrollWidth > el.clientWidth + 2)) el.style.maxWidth = sw.toFixed(0) + "px";
        setK(1); search(); nudge();
      }
      if (!ok()) {
        // last resort: trim trailing words, end with an ellipsis
        const texts = () => { const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null); const a = []; while (w.nextNode()) if (w.currentNode.nodeValue.trim()) a.push(w.currentNode); return a; };
        let guard = 400;
        while (!ok() && guard-- > 0) {
          const ts = texts(); if (!ts.length) break;
          const total = ts.reduce((n, x) => n + x.nodeValue.trim().split(/\s+/).length, 0);
          if (total <= 1) break;
          const last = ts[ts.length - 1];
          const v = last.nodeValue.replace(/\s*…$/, "").replace(/\s+$/, "");
          const cut = v.lastIndexOf(" ");
          if (cut <= 0) {
            const host = last.parentElement;
            last.nodeValue = "";
            if (host && host !== el && !host.textContent.trim()) host.remove();
            const ts2 = texts(); if (ts2.length) ts2[ts2.length - 1].nodeValue = ts2[ts2.length - 1].nodeValue.replace(/[\s,;:.—-]+$/, "") + "…";
          } else {
            last.nodeValue = v.slice(0, cut).replace(/[\s,;:.—-]+$/, "") + "…";
          }
          ellipsized = true;
        }
        nudge();
      }
      el.dataset.fit = kk.toFixed(3);
      report.push({ text: (el.textContent || "").trim().slice(0, 60), scale: +kk.toFixed(3), wrapped, ellipsized, moved,
        cls: (typeof el.className === "string" ? el.className : "").split(/\s+/).slice(0, 2).join(" ") });
    });
    return report;
  };
  /* Run the fit at the settled frame (all template entrances done), with the cinematic camera neutralised. */
  S._autoFit = function (stage, settleT) {
    if (S.slide && (S.slide.auto_fit === false || S.slide.autoFit === false)) return [];
    const cams = [...stage.querySelectorAll(".cine-world, .cine-tx")];
    let report = [];
    try {
      S.seek(Math.max(0, settleT));
      const saved = cams.map((c) => c.style.transform);
      cams.forEach((c) => { c.style.transform = "none"; });
      const camSafe = S.cine && S.cine.safeRect ? S.cine.safeRect({ W, H, insetX: FIT.insetX, insetY: FIT.insetY, letterbox: FIT.letterbox }) : null;
      report = S.fitText(stage, { camSafe });
      cams.forEach((c, i) => { c.style.transform = saved[i]; });
    } catch (err) { console.warn("auto-fit failed", err); }
    S._fitReport = report;
    return report;
  };

  /* ---------------------------------------------------------------- pre-blurred backdrops (lag fix)
     A CSS blur on a big photo that moves (Ken Burns, parallax) is re-rasterised on EVERY frame: the main cause of a
     laggy stage on a laptop. An image marked data-preblur="1" is baked once, at load, into a half-size bitmap with its
     computed filter (blur + colour) already applied; the CSS filter is then dropped and only the cheap transform runs
     per frame. Same look (a blurred photo has no detail a half-size bitmap could lose), drawn margin-overscanned so the
     edges never darken. Any failure (tainted file:// canvas, no layout yet) keeps the CSS filter: never a wrong frame. */
  S.preblur = function (im) { if (im) im.dataset.preblur = "1"; return im; };
  S._bakeBlur = async function (im) {
    if (!im || im.dataset.preblurDone || !im.naturalWidth) return false;
    const css = getComputedStyle(im).filter || "";
    if (!/blur\(/.test(css)) return false;
    const w = im.offsetWidth, h = im.offsetHeight;
    if (!(w > 0 && h > 0)) return false;
    const k = 0.5, cw = Math.ceil(w * k), ch = Math.ceil(h * k);
    const blur = parseFloat((/blur\(([\d.]+)px\)/.exec(css) || [])[1] || "0");
    const scaled = css.replace(/blur\(([\d.]+)px\)/, (_, v) => `blur(${(+v * k).toFixed(2)}px)`);
    const m = Math.ceil(blur * k * 2);
    try {
      const cv = document.createElement("canvas"); cv.width = cw; cv.height = ch;
      const g = cv.getContext("2d");
      if (!g || !("filter" in g)) return false;
      g.filter = scaled;
      // object-fit: cover crop of the source, drawn over-scanned by the blur radius
      const ir = im.naturalWidth / im.naturalHeight, er = cw / ch;
      let sw = im.naturalWidth, sh = im.naturalHeight;
      if (ir > er) sw = sh * er; else sh = sw / er;
      g.drawImage(im, (im.naturalWidth - sw) / 2, (im.naturalHeight - sh) / 2, sw, sh, -m, -m, cw + 2 * m, ch + 2 * m);
      const blob = await new Promise((res, rej) => { try { cv.toBlob((b) => (b ? res(b) : rej(new Error("toBlob"))), "image/png"); } catch (e) { rej(e); } });
      const url = URL.createObjectURL(blob);
      im.src = url; await im.decode().catch(() => {});
      im.style.filter = "none"; im.dataset.preblurDone = "1";
      return true;
    } catch (_) { return false; }
  };
  S.bakeBlurs = async function (root) {
    const ims = [...(root || document).querySelectorAll('img[data-preblur="1"]')];
    await Promise.all(ims.map((im) => (im.decode ? im.decode().catch(() => {}) : null)));
    const done = await Promise.all(ims.map((im) => S._bakeBlur(im)));
    return done.filter(Boolean).length;
  };

  /* ---------------------------------------------------------------- load / seek */
  S._imgs = [];
  S._loadSeq = 0;
  S.load = async function (slide, opts = {}) {
    S._loadSeq = (S._loadSeq || 0) + 1;
    const loadSeq = S._loadSeq;
    S._noClipFade = false; // set by a template whose clip opens on the previous clip's last frame (history_map map_transition in: carry)
    if (S.stop) S.stop(false);
    const reqTheme = opts.theme || (slide && slide.theme);
    if (reqTheme) S.useTheme(reqTheme);
    const th = S.theme;
    S.slide = slide = Object.assign({}, slide || {});
    S.scrubInternalLabels(slide); // internal words ("hook", "cold open", "00:00") never reach the frame
    S.applyCleanScreen(slide, opts); // no presentation chrome (eyebrows, chapter chips, counters) unless asked for
    { const stEl = typeof document !== "undefined" && document.getElementById("stage"); if (stEl) stEl.classList.toggle("clean-screen", !!slide._clean_screen); }
    // Presenter visibility ("hide me"): hidden => no camera box anywhere (SCAM/CAM render as full-frame SLIDE).
    const presMode = S.presenterMode(opts.presenter != null ? opts.presenter : (slide.presenter != null ? slide.presenter : S._presenter));
    slide.presenter = presMode;
    if (presMode === "hidden") slide.layout = S.presenterLayout(slide.layout, presMode);
    if (S.tl) S.tl.kill(); if (S.amb) S.amb.kill();
    S.tl = gsap.timeline({ paused: true }); S.amb = gsap.timeline({ paused: true });
    S._imgs = [];
    S._mediaWait = []; S._mediaPending = [];
    S._seekHooks = []; S._timeWarp = null; S._warpUntil = 0; S._settleT = 0;
    if (S._idleTimer) { clearTimeout(S._idleTimer); S._idleTimer = null; }
    S._mascots = [];
    S._liveVoiceActive = false;
    S._clipSeq = 0;

    S.setFormat(opts.format || slide.format || S.format || "16:9");
    const reqFps = opts.fps || slide.fps || (slide.puppet && slide.puppet.performance && slide.puppet.performance.fps);
    if (reqFps) S.fps = Math.max(12, Math.min(120, Math.round(Number(reqFps) || 30)));
    const stage = document.getElementById("stage");
    // Cinematic edit: freeze the outgoing frame as a "ghost" so the next beat cross-transitions through it.
    if (S.cine) S.cine.capture(stage, slide);
    if (S.calm) S.calm.capture(stage, slide); // calm cinema (edit_style: calm): soft cross-transitions through the old frame
    stage.innerHTML = "";
    S.watchDigits(stage); // English video => every digit drawn on the stage stays 0-9 (see S.latinizeDigits)
    if (S.cine) S.cine.hold(stage);
    if (S.calm) S.calm.hold(stage);
    const sceneBgPreset = (slide.puppet && slide.puppet.scene && slide.puppet.scene.background) || (typeof slide.background === "string" ? slide.background : "");
    const isTrans = !!(opts.transparent || slide.transparent || S._transparent || sceneBgPreset === "transparent");
    stage.classList.toggle("stage-transparent", isTrans);
    document.body.classList.toggle("stage-transparent", isTrans);
    document.documentElement.classList.toggle("stage-transparent", isTrans);

    const layout = (slide.layout || "SLIDE").toUpperCase();
    stage.className = "layout-" + layout.toLowerCase() + (isTrans ? " stage-transparent" : "");
    if (S.cine && S.cine.ghostNode) stage.classList.add("cine");
    stage.setAttribute("data-theme-mode", (th.colors && th.colors.isDark === false) ? "light" : "dark");
    const stageDir = (slide.dir === "ltr" || th.dir === "ltr") ? "ltr" : "rtl";
    stage.setAttribute("data-dir", stageDir);
    stage.style.direction = stageDir;
    const surfStyle = String(slide.surfaceStyle || slide.surface_style || "default").trim().toLowerCase();
    stage.setAttribute("data-surface", surfStyle || "default");

    // background
    const bg = document.createElement("div"); bg.className = "bg"; stage.appendChild(bg);
    const bgs = slide.background || {};
    const isNamedPuppetBg = typeof bgs === "string" && Boolean(MT.PUPPET_BACKGROUNDS && MT.PUPPET_BACKGROUNDS[bgs.trim().toLowerCase()]);
    const bgimg = isNamedPuppetBg ? null : (typeof bgs === "string" ? bgs : (bgs.image || slide.bg_image));
    if (bgs && typeof bgs === "object" && bgs.color) bg.style.background = S.color(bgs.color);
    const rawBroll = Array.isArray(slide.broll_images)
      ? slide.broll_images
      : (typeof slide.broll_images === "string"
        ? slide.broll_images.split(/\r?\n|,/).map((x) => x.trim()).filter(Boolean)
        : []);
    const brollList = rawBroll
      .map((item) => (typeof item === "string" ? item.trim() : (item && item.src ? String(item.src).trim() : "")))
      .filter(Boolean);
    const bgBlurPx = Math.max(0, Math.min(24, Number(bgs.blur ?? slide.bg_blur ?? (brollList.length > 0 ? 1.5 : 0)) || 0));
    const isLightTheme = th.colors && th.colors.isDark === false;
    const defaultDim = isLightTheme ? 0.52 : 0.62;
    const dimVal = Math.max(0, Math.min(0.92, Number(bgs.dim ?? slide.bg_dim ?? defaultDim)));
    const brollStyle = String(slide.broll_style || slide.brollStyle || "crossfade-slide").trim().toLowerCase();
    let brollSlides = null;

    const rawTplName = S.normalizeTemplateName(slide.template);
    const skipRedundantBg = rawTplName === "podcast_video" || rawTplName === "podcast_reel" || rawTplName === "photo_beat" || rawTplName === "viral_podcast";
    if (!skipRedundantBg && brollList.length > 1) {
      const wrap = document.createElement("div");
      wrap.className = "bgimg broll-bg";
      wrap.setAttribute("data-bg-layer", "1");
      stage.appendChild(wrap);
      brollSlides = [];
      brollList.forEach((src, bi) => {
        const layer = document.createElement("div");
        layer.className = "broll-slide";
        layer.style.opacity = bi === 0 ? "1" : "0";
        const im = document.createElement("img");
        im.src = src;
        if (bgBlurPx > 0) im.style.filter = `blur(${bgBlurPx}px) saturate(1.06)`;
        im.onerror = () => { layer.style.display = "none"; };
        layer.appendChild(im);
        wrap.appendChild(layer);
        S._imgs.push(im);
        brollSlides.push({ layer, im, idx: bi });
      });
      const scrim = document.createElement("div");
      scrim.className = "bg-scrim";
      scrim.style.opacity = String(dimVal);
      wrap.appendChild(scrim);
    } else if (!skipRedundantBg && (bgimg || brollList.length === 1)) {
      const singleSrc = bgimg || brollList[0];
      const wrap = document.createElement("div"); wrap.className = "bgimg"; wrap.setAttribute("data-bg-layer", "1"); stage.appendChild(wrap);
      const im = document.createElement("img"); im.src = singleSrc;
      if (bgBlurPx > 0) im.style.filter = `blur(${bgBlurPx}px) saturate(1.05)`;
      wrap.appendChild(im); S._imgs.push(im);
      im.onerror = () => wrap.remove();
      const d = document.createElement("div"); d.className = "bg-scrim"; d.style.opacity = String(dimVal); wrap.appendChild(d);
      S.amb.fromTo(im,
        // start at 1.015 so the ±0.6% pan never uncovers a strip at the frame edge
        { scale: 1.015, xPercent: -0.6 },
        { scale: 1.045, xPercent: 0.6, duration: Math.max(22, th.kenburns.period || 26), ease: "sine.inOut", yoyo: true, repeat: 99, force3D: true },
        0
      );
    }
    const FXC = S.fx ? S.fx.setup(slide) : null;
    const g = th.glow ? Object.assign({}, th.glow, FXC ? { x: FXC.glowPos[0], y: FXC.glowPos[1] } : {}) : null;
    if (g && slide.glow !== false) {
      const gl = document.createElement("div"); gl.className = "glow"; stage.appendChild(gl);
      const sz = Math.min(W, H) * g.size;
      Object.assign(gl.style, {
        width: sz + "px", height: sz + "px", left: (W * g.x - sz / 2) + "px", top: (H * g.y - sz / 2) + "px",
        background: `radial-gradient(circle, ${th.colors.glow} 0%, transparent 68%)`,
      });
      const half = g.period / 2;
      S.amb.fromTo(gl, { opacity: g.opacity[0], x: -g.move, y: -g.move * 0.6 },
        { opacity: g.opacity[1], x: g.move, y: g.move * 0.6, duration: half, ease: "sine.inOut", yoyo: true, repeat: 99 }, 0);
    }
    if (S.fx) {
      if (S.fx.livingStage) S.fx.livingStage(stage, slide);
      S.fx.atmosphere(stage, slide);
    }
    // Resolve viseme_track (inline object, JSON string, or relative/local URL) once per load
    if (!slide.visemeTrack && slide.viseme_track) {
      if (typeof slide.viseme_track === "object") {
        slide.visemeTrack = slide.viseme_track;
      } else if (typeof slide.viseme_track === "string") {
        const vtRaw = slide.viseme_track.trim();
        if (vtRaw.startsWith("{")) {
          try { slide.visemeTrack = JSON.parse(vtRaw); } catch (_) { /* ignore malformed inline json */ }
        } else if (typeof fetch === "function" && vtRaw) {
          const url = /^(https?:|file:|\/|data:|blob:)/.test(vtRaw) ? vtRaw : `/${vtRaw.replace(/^\.?\//, "")}`;
          try {
            const resp = await fetch(url);
            if (resp && resp.ok) slide.visemeTrack = await resp.json();
          } catch (_) { /* offline or not served; template falls back to say-track deterministically */ }
        }
      }
    }
    // Resolve prosody_track (inline object, JSON string, URL, or sibling *.prosody.json)
    if (!slide.prosodyTrack) {
      let ptRaw = slide.prosody_track || (slide.mascot && slide.mascot.prosody_track);
      if (!ptRaw && typeof slide.viseme_track === "string" && /\.visemes\.json$/i.test(slide.viseme_track.trim())) {
        ptRaw = slide.viseme_track.trim().replace(/\.visemes\.json$/i, ".prosody.json");
      }
      if (ptRaw && typeof ptRaw === "object") {
        slide.prosodyTrack = ptRaw;
      } else if (typeof ptRaw === "string" && ptRaw.trim()) {
        const cleanPt = ptRaw.trim();
        if (cleanPt.startsWith("{")) {
          try { slide.prosodyTrack = JSON.parse(cleanPt); } catch (_) { /* ignore malformed inline json */ }
        } else if (typeof fetch === "function") {
          const url = /^(https?:|file:|\/|data:|blob:)/.test(cleanPt) ? cleanPt : `/${cleanPt.replace(/^\.?\//, "")}`;
          try {
            const resp = await fetch(url);
            if (resp && resp.ok) slide.prosodyTrack = await resp.json();
          } catch (_) { /* fallback to deterministic synthesis from visemes */ }
        }
      }
    }
    if (slide.mascot && typeof slide.mascot === "object" && !slide.mascot.visemeTrack && slide.mascot.viseme_track && typeof slide.mascot.viseme_track === "object") {
      slide.mascot.visemeTrack = slide.mascot.viseme_track;
    }
    if (slide.mascot && typeof slide.mascot === "object" && !slide.mascot.prosodyTrack && slide.prosodyTrack) {
      slide.mascot.prosodyTrack = slide.prosodyTrack;
    }

    const content = document.createElement("div"); content.className = "content"; stage.appendChild(content);
    const A = makeAPI(slide, content);
    const tname = normalizeTemplateName(slide.template || "layers");
    const tpl = await S.ensureTemplateLoaded(tname);
    await document.fonts.ready;
    if (!tpl) {
      A.text(content, `قالب «${tname}» پیدا نشد`, "h1", "abs center-all");
    } else {
      try { tpl.build(slide, A); }
      catch (err) { console.error(err); A.text(content, "خطا در قالب " + tname + ": " + err.message, "body", "abs err"); }
    }
    const isViralVideoTpl = tname === "podcast_video" || tname === "podcast_reel" || tname === "photo_beat" || tname === "viral_podcast";
    if (S.fx) {
      if (S.fx.logo && !isViralVideoTpl) S.fx.logo(content, slide, A);
      if (S.fx.annotations) S.fx.annotations(content, slide, A);
      S.fx.post(content);
      if (S.fx.applyMicroMotion) S.fx.applyMicroMotion(content, slide);
      if (S.fx.camera && tname !== "photo_beat" && tname !== "viral_podcast") S.fx.camera(stage, content, slide, A);
      if (S.fx.ambience && !isViralVideoTpl) S.fx.ambience(stage, slide, A);
      if (S.fx.stageFrame && !isViralVideoTpl) S.fx.stageFrame(stage, slide, th);
      if (!isViralVideoTpl) S.fx.grain(stage);
    }
    // Optional mascot overlay layer on any slide (in addition to mascot_talk template)
    if (slide.mascot && slide.mascot.enabled !== false && tname !== "mascot_talk" && window.StageMascot) {
      const mCfg = Object.assign({}, slide.mascot, {
        say: slide.mascot.say || slide.say || "",
        visemeTrack: slide.mascot.visemeTrack || slide.visemeTrack || null,
        prosodyTrack: slide.mascot.prosodyTrack || slide.prosodyTrack || null,
        tone: slide.mascot.tone || slide.tone || null,
        puppet: slide.puppet || slide.mascot.puppet || null,
        duration: +slide.duration || estimateSayDuration(slide) || (slide.visemeTrack && Number(slide.visemeTrack.duration)) || th.clip.min,
        seed: slide._seed || slide.seed || "mascot-layer",
        stageW: W,
        stageH: H,
      });
      const mInst = window.StageMascot.createMascotInstance(content, mCfg);
      S.registerMascot(mInst);
      A.field("mascot", mInst.container);
      S.onSeek((t) => { if (!S._liveVoiceActive) mInst.seek(t); });
    }
    // Apply persisted stage-level puppet debug overlay flag if enabled
    if (S._puppetDebug && S._puppetDebug.enabled) {
      S._mascots.forEach((m) => { if (m && m.setDebugOverlay) m.setDebugOverlay(S._puppetDebug); });
    }

    // Phase 5 Item 17: Deterministic RTL/LTR SRT Captions Overlay (hidden when hide_captions is true or on minimal viral video templates)
    const hideAllCaptions = Boolean(
      slide.hide_captions === true ||
      slide.hideCaptions === true ||
      (slide.captions && slide.captions.enabled === false) ||
      (isViralVideoTpl && slide.show_captions !== true)
    );
    let captionCues = null;
    if (!hideAllCaptions) {
      if (Array.isArray(slide.captions) && slide.captions.length) {
        captionCues = slide.captions;
      } else if (typeof slide.captions === "string" && slide.captions.trim() && MT.parseSrt) {
        captionCues = MT.parseSrt(slide.captions);
      } else if (typeof slide.srtText === "string" && slide.srtText.trim() && MT.parseSrt) {
        captionCues = MT.parseSrt(slide.srtText);
      }
    }
    if (captionCues && captionCues.length) {
      const capStyleKey = String(slide.captionStyle || slide.caption_style || "broadcast-box").trim().toLowerCase();
      const capWrap = document.createElement("div");
      capWrap.className = "stage-caption-bar caption-style-" + capStyleKey;
      capWrap.setAttribute("data-caption-style", capStyleKey);
      capWrap.setAttribute("role", "status");
      capWrap.setAttribute("aria-live", "polite");
      capWrap.style.opacity = "0";
      const capInner = document.createElement("span");
      capInner.className = "stage-caption-text";
      capWrap.appendChild(capInner);
      stage.appendChild(capWrap);
      S._captionEl = capWrap;
      const isKaraoke = capStyleKey === "karaoke-gold" || capStyleKey === "shorts-pop";
      S.onSeek((t) => {
        const cue = MT.activeCaptionAt ? MT.activeCaptionAt(captionCues, t) : null;
        if (cue && cue.text) {
          const capDir = cue.dir || (hasFa(cue.text) ? "rtl" : "ltr");
          capWrap.setAttribute("dir", capDir);
          capInner.setAttribute("dir", capDir);
          if (isKaraoke) {
            const words = String(cue.text).trim().split(/\s+/).filter(Boolean);
            const span = Math.max(0.05, (Number(cue.end) || (Number(cue.start) + 2)) - (Number(cue.start) || 0));
            const prog = Math.max(0, Math.min(0.9999, (t - (Number(cue.start) || 0)) / span));
            const activeWordIdx = Math.min(words.length - 1, Math.floor(prog * words.length));
            capInner.innerHTML = words.map((w, wi) => {
              const cls = wi === activeWordIdx ? "cap-word is-active" : (wi < activeWordIdx ? "cap-word is-past" : "cap-word");
              return `<span class="${cls}">${esc(w)}</span>`;
            }).join(" ");
          } else {
            capInner.textContent = cue.text;
          }
          capWrap.style.opacity = "1";
          capWrap.setAttribute("data-active-caption", String(cue.index || 1));
        } else {
          capInner.textContent = "";
          capWrap.style.opacity = "0";
          capWrap.setAttribute("data-active-caption", "");
        }
      });
    } else {
      S._captionEl = null;
    }

    // common extras: source credit + note (hidden when hideAllCaptions or isViralVideoTpl)
    const isPortraitScam = A.scam && (H > W + 40);
    const extraBot = isPortraitScam && A.camRect ? (H - A.camRect[1] + 18) : undefined;
    if (slide.source && !isViralVideoTpl && !hideAllCaptions) {
      const s = A.text(content, slide.source, "caption", "source", extraBot ? { bottom: extraBot } : undefined);
      A.enter(s, "note");
    }
    if (slide.note && !isViralVideoTpl && !hideAllCaptions) {
      const n = A.text(content, slide.note, "caption", "note " + (A.scam ? "note-scam" : ""), extraBot ? { bottom: extraBot + (slide.source ? 36 : 0) } : undefined);
      A.enter(n, "note");
    }
    if (opts.camGuide || S._camGuide) {
      const c = S.resolveCamRect(th, W, H);
      const cg = document.createElement("div");
      cg.className = "camguide";
      Object.assign(cg.style, {
        left: c[0] + "px", top: c[1] + "px", width: (c[2] - c[0]) + "px", height: (c[3] - c[1]) + "px",
        display: layout === "SCAM" ? "flex" : "none",
      });
      const hostName = (slide.podcast && slide.podcast.host) || (stageDir === "ltr" ? "HOST CAM · LIVE PiP" : "دوربین میزبان · زنده");
      cg.innerHTML = `<span class="camguide-pill"><span class="camguide-dot"></span>${esc(hostName)}</span>`;
      stage.appendChild(cg);
    }
    // Transition in (default "soft-fade" matches classic .fadein); calm cinema beats get their own (stage/calm.js)
    const isCalm = Boolean(S.calm && S.calm.isOn(slide)) && !isTrans;
    if (!isTrans && !isCalm && !S._noClipFade) {
      if (S.fx && S.fx.transitionIn) {
        S.fx.transitionIn(stage, slide, th);
      } else {
        const isViralVideo = slide && (slide.template === "podcast_video" || slide.template === "podcast_reel" || slide.template === "photo_beat" || slide.template === "viral_podcast");
        if (!isViralVideo) {
          const fade = document.createElement("div"); fade.className = "fadein"; stage.appendChild(fade);
          if (th.clip.fade > 0) S.tl.fromTo(fade, { opacity: 1 }, { opacity: 0, duration: th.clip.fade, ease: "power1.out", immediateRender: true }, 0);
          else fade.remove();
        }
      }
    }

    S._calmInfo = S.calm ? (isCalm ? S.calm.apply(stage, content, slide, th) : S.calm.apply(stage, content, {}, th)) : null;

    await Promise.all(S._imgs.map((im) => im.decode().catch(() => {})));
    await Promise.all((S._mediaWait || []).map((p) => Promise.resolve(p).catch(() => {})));
    if (loadSeq !== S._loadSeq) return { aborted: true, duration: S._dur || 6 };
    S._baked = await S.bakeBlurs(document.getElementById("stage")); // before the first frame: export and live start identical
    if (loadSeq !== S._loadSeq) return { aborted: true, duration: S._dur || 6 };
    const ent = S.tl.duration();
    S._entrances = ent;
    const sayDur = estimateSayDuration(slide);
    const trackDur = (slide.visemeTrack && Number(slide.visemeTrack.duration)) || (slide.mascot && slide.mascot.visemeTrack && Number(slide.mascot.visemeTrack.duration)) || 0;
    const baseMin = +slide.duration ? +slide.duration : Math.max(th.clip.min, sayDur || 0, trackDur || 0);
    S._dur = Math.max(baseMin, ent + th.clip.hold);

    // Deterministic multi-photo sliding B-Roll backdrop timeline synced across full S._dur
    if (brollSlides && brollSlides.length > 1) {
      const count = brollSlides.length;
      const segDur = Math.max(2.4, S._dur / count);
      const xfade = Math.min(1.15, segDur * 0.28);
      const slideShiftPx = brollStyle === "crossfade" ? 0 : (stageDir === "ltr" ? 56 : -56);
      brollSlides.forEach((bs, bi) => {
        const startT = bi * segDur;
        const holdSpan = segDur + (bi < count - 1 ? xfade : 0);
        const dirSign = bi % 2 === 0 ? 1 : -1;
        // Gentle deterministic Ken Burns capped strictly below STAGE_ZOOM_CAP (1.06)
        S.tl.fromTo(
          bs.im,
          { scale: 1.0, xPercent: -0.7 * dirSign },
          { scale: 1.048, xPercent: 0.7 * dirSign, duration: holdSpan, ease: "none", force3D: true },
          Math.max(0, startT - (bi > 0 ? xfade * 0.5 : 0))
        );
        if (bi > 0) {
          S.tl.fromTo(
            bs.layer,
            { opacity: 0, x: slideShiftPx },
            { opacity: 1, x: 0, duration: xfade, ease: "power2.inOut", force3D: true },
            Math.max(0, startT - xfade * 0.45)
          );
          const prev = brollSlides[bi - 1];
          S.tl.to(
            prev.layer,
            { opacity: 0, x: -slideShiftPx * 0.45, duration: xfade, ease: "power2.inOut", force3D: true },
            Math.max(0, startT - xfade * 0.45)
          );
        }
      });
    }

    // Optional deterministic cinematic reading progress bar (top or bottom edge)
    const rbOpt = slide.reading_bar ?? slide.readingBar;
    if (rbOpt && !isTrans && !isViralVideoTpl) {
      const rbPos = String(rbOpt).toLowerCase() === "top" ? "top" : "bottom";
      const rbWrap = document.createElement("div");
      rbWrap.className = `stage-reading-bar pos-${rbPos}`;
      rbWrap.setAttribute("data-bg-layer", "1");
      const rbFill = document.createElement("div");
      rbFill.className = "stage-reading-bar-fill";
      rbWrap.appendChild(rbFill);
      stage.appendChild(rbWrap);
      S.tl.fromTo(
        rbFill,
        { scaleX: 0 },
        { scaleX: 1, duration: S._dur, ease: "none", force3D: true },
        0
      );
    }

    // Pro YouTuber Top Chapter Breadcrumb Rail (quiet editorial typography, zero pills)
    const chOpt = slide.chapter_bar ?? slide.chapterBar;
    if (chOpt && !isTrans && !isViralVideoTpl) {
      const chWrap = document.createElement("div");
      const logoPos = String(slide.logo_position || "top-right").toLowerCase();
      const alignSide = logoPos.includes("left") ? "side-right" : "side-left";
      chWrap.className = `stage-chapter-rail ${alignSide}`;
      chWrap.setAttribute("data-bg-layer", "1");
      const actLabel = slide.act ? `ACT ${slide.act}` : "";
      const rawEyebrow = String(slide.eyebrow || "").replace(/[*~=_]/g, "").replace(/\s+/g, " ").trim().toLowerCase();
      const rawCh = String(slide._chapter_title_visible ?? slide.chapter_title ?? "")
        .replace(/[*~=_]/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 38);
      // Avoid repeating the slide eyebrow verbatim in the top-left breadcrumb
      const chTitle = rawCh && rawCh.toLowerCase() !== rawEyebrow ? rawCh : "";
      const slideIdxNum = Number(slide._num) || 0;
      const totalSlidesNum = Number(slide._totalSlides) || 0;
      const counterStr = slideIdxNum > 0
        ? (totalSlidesNum > 0
          ? `${String(slideIdxNum).padStart(2, "0")} / ${String(totalSlidesNum).padStart(2, "0")}`
          : String(slideIdxNum).padStart(2, "0"))
        : "";
      const parts = [actLabel, chTitle, counterStr].filter(Boolean);
      const txtEl = document.createElement("div");
      txtEl.className = "stage-chapter-rail-text";
      txtEl.textContent = parts.join(" · ");
      const ruleEl = document.createElement("div");
      ruleEl.className = "stage-chapter-rail-rule";
      chWrap.appendChild(txtEl);
      chWrap.appendChild(ruleEl);
      stage.appendChild(chWrap);
      S.tl.fromTo(chWrap, { opacity: 0, y: -8 }, { opacity: 1, y: 0, duration: 0.85, ease: S.ease("editorial") }, 0.12);
      S.tl.fromTo(ruleEl, { scaleX: 0 }, { scaleX: 1, duration: 1.05, ease: S.ease("editorial") }, 0.28);
    }

    // Pro YouTuber Floating B-Roll Cutaway Frame (SCAM-safe above camera box on 16:9)
    const cutSrc = slide.cutaway_image || slide.cutawayImage;
    if (cutSrc && !isTrans && !(H > W + 40) && !isViralVideoTpl) {
      const resolvedCut = A.resolveUrl ? A.resolveUrl(cutSrc) : cutSrc;
      const cutWrap = document.createElement("div");
      const inScamZone = layout === "SCAM" && W >= 1600;
      cutWrap.className = `stage-cutaway-card ${inScamZone ? "pos-above-cam" : "pos-corner"}`;
      cutWrap.setAttribute("data-bg-layer", "1");

      const frameEl = document.createElement("div");
      frameEl.className = "stage-cutaway-media";
      const cutImg = document.createElement("img");
      cutImg.src = resolvedCut;
      cutImg.alt = String(slide.cutaway_caption || "B-Roll visual");
      cutImg.referrerPolicy = "no-referrer";
      cutImg.onerror = () => cutWrap.remove();
      frameEl.appendChild(cutImg);
      S._imgs.push(cutImg);
      await cutImg.decode().catch(() => {});
      if (loadSeq !== S._loadSeq) return { aborted: true, duration: S._dur || 6 };

      const glint = document.createElement("div");
      glint.className = "stage-cutaway-sheen";
      frameEl.appendChild(glint);
      cutWrap.appendChild(frameEl);

      if (slide.cutaway_caption) {
        const capBar = document.createElement("div");
        capBar.className = "stage-cutaway-caption";
        capBar.innerHTML = S.rich(slide.cutaway_caption);
        cutWrap.appendChild(capBar);
      }
      stage.appendChild(cutWrap);

      const cutAt = slide.cutaway_at != null
        ? Math.max(0.8, Number(slide.cutaway_at))
        : Math.min(2.6, Math.max(1.4, S._dur * 0.14));
      S.tl.fromTo(
        cutWrap,
        { opacity: 0, y: 26, scale: 0.96 },
        { opacity: 1, y: 0, scale: 1, duration: 1.35, ease: S.ease("editorial"), force3D: true },
        cutAt
      );
      S.tl.fromTo(
        cutImg,
        { scale: 1.0, xPercent: -0.6 },
        { scale: 1.045, xPercent: 0.6, duration: Math.max(5, S._dur - cutAt), ease: "none", force3D: true },
        cutAt
      );
      S.tl.fromTo(
        glint,
        { xPercent: -140, opacity: 0 },
        { xPercent: 240, opacity: 0.55, duration: 1.9, ease: "power2.inOut", force3D: true },
        cutAt + 0.9
      );
    }

    // Editorial Mid-Slide Evidence Callout Note (optional string or { label, text, at })
    if (slide.callout && !isTrans && !isViralVideoTpl) {
      const cObj = typeof slide.callout === "string" ? { text: slide.callout } : slide.callout;
      if (cObj && cObj.text) {
        const callWrap = document.createElement("div");
        const inScamZone = layout === "SCAM" && W >= 1600;
        const hasCutaway = Boolean(cutSrc && inScamZone);
        callWrap.className = `stage-editorial-callout ${inScamZone ? (hasCutaway ? "pos-above-cam-low" : "pos-above-cam") : "pos-bottom-corner"}`;
        callWrap.setAttribute("data-bg-layer", "1");
        if (cObj.label) {
          const lbl = document.createElement("div");
          lbl.className = "stage-editorial-callout-label";
          lbl.textContent = String(cObj.label);
          callWrap.appendChild(lbl);
        }
        const body = document.createElement("div");
        body.className = "stage-editorial-callout-body";
        body.innerHTML = S.rich(cObj.text);
        callWrap.appendChild(body);
        stage.appendChild(callWrap);
        const callAt = cObj.at != null
          ? Math.max(1.0, Number(cObj.at))
          : Math.min(4.2, Math.max(2.2, S._dur * 0.24));
        S.tl.fromTo(
          callWrap,
          { opacity: 0, y: 18 },
          { opacity: 1, y: 0, duration: 1.15, ease: S.ease("editorial"), force3D: true },
          callAt
        );
      }
    }

    // Luxury Gold Foil Optical Light-Sweep across hero cards & photo frames
    const sheenOpt = slide.luxury_sheen ?? slide.luxurySheen;
    if (sheenOpt && !isTrans && !isViralVideoTpl) {
      const targets = [...content.querySelectorAll(".card, .pr-frame, .de-photo-frame, .de-quote-card")].slice(0, 3);
      targets.forEach((el, idx) => {
        if (getComputedStyle(el).position === "static") el.style.position = "relative";
        if (getComputedStyle(el).overflow === "visible") el.style.overflow = "hidden";
        const bar = document.createElement("div");
        bar.className = "luxury-sheen-bar";
        bar.setAttribute("data-decorative", "1");
        el.appendChild(bar);
        const startT = Math.min(S._dur * 0.55, 1.8 + idx * 1.1);
        S.tl.fromTo(
          bar,
          { xPercent: -150, opacity: 0 },
          { xPercent: 260, opacity: 0.45, duration: 2.35, ease: "power2.inOut", force3D: true },
          startT
        );
      });
    }

    // Deterministic 35mm Documentary Film Grain Overlay (zero Math.random)
    const grainOpt = slide.film_grain ?? slide.filmGrain;
    if (grainOpt && !isTrans && !isViralVideoTpl) {
      const grainEl = document.createElement("div");
      grainEl.className = "stage-film-grain";
      grainEl.setAttribute("data-bg-layer", "1");
      stage.appendChild(grainEl);
      const grainOffsets = [
        "0px 0px", "-14px 9px", "11px -17px", "-8px -12px", "16px 6px", "-12px 15px",
      ];
      S.onSeek((t) => {
        const idx = Math.abs(Math.floor(t * 12)) % grainOffsets.length;
        grainEl.style.backgroundPosition = grainOffsets[idx];
      });
    }

    // Deterministic Broadcast Lower-Third Overlay (Host / Channel ID Card, SCAM-safe)
    const ltOpt = slide.lower_third ?? slide.lowerThird;
    if (ltOpt && !isTrans && !(H > W + 40) && !isViralVideoTpl) {
      const pod = (slide.podcast && typeof slide.podcast === "object") ? slide.podcast : {};
      const ltObj = (typeof ltOpt === "object" && ltOpt !== null) ? ltOpt : {};
      const ltName = String(ltObj.name || ltObj.host || pod.host || slide.host || "Host").trim();
      const ltRole = String(ltObj.role || ltObj.title || pod.show || pod.showTitle || slide.show || "").trim();
      if (ltName) {
        const ltWrap = document.createElement("div");
        const inScamDock = layout === "SCAM" && W >= 1400;
        const alignClass = inScamDock ? "pos-scam-right" : (stageDir === "ltr" ? "pos-left" : "pos-right");
        ltWrap.className = `stage-lower-third ${alignClass}`;
        ltWrap.setAttribute("data-bg-layer", "1");

        const barEl = document.createElement("div");
        barEl.className = "stage-lower-third-bar";
        const bodyEl = document.createElement("div");
        bodyEl.className = "stage-lower-third-body";
        const nameEl = document.createElement("div");
        nameEl.className = "stage-lower-third-name";
        nameEl.textContent = ltName;
        bodyEl.appendChild(nameEl);
        if (ltRole) {
          const roleEl = document.createElement("div");
          roleEl.className = "stage-lower-third-role";
          roleEl.textContent = ltRole;
          bodyEl.appendChild(roleEl);
        }
        ltWrap.append(barEl, bodyEl);
        stage.appendChild(ltWrap);

        const ltAt = Math.max(0.45, Number(ltObj.at ?? 0.85));
        const holdSec = Math.max(2.6, Math.min(8.0, Number(ltObj.hold ?? 4.8)));
        const exitAt = Math.min(Math.max(ltAt + 1.8, S._dur - 0.75), ltAt + holdSec);
        S.tl.fromTo(ltWrap, { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: 0.72, ease: S.ease("editorial"), immediateRender: true }, ltAt);
        S.tl.fromTo(barEl, { scaleY: 0 }, { scaleY: 1, duration: 0.56, ease: S.ease("vox"), immediateRender: true }, ltAt + 0.08);
        if (exitAt > ltAt + 1.2) {
          S.tl.to(ltWrap, { opacity: 0, y: 12, duration: 0.6, ease: "power2.in" }, exitAt);
        }
      }
    }

    if (!isTrans && S.fx && S.fx.outro) {
      S.fx.outro(stage, content, slide, th, S._dur);
    }
    S._cineInfo = (S.cine && !isTrans) ? S.cine.apply(stage, content, slide, th, S._dur) : null;
    if (S._cineInfo && stage.querySelector('img[data-preblur="1"]:not([data-preblur-done])')) {
      S._baked = (S._baked || 0) + await S.bakeBlurs(stage); // the cine depth plate, added just above
      if (loadSeq !== S._loadSeq) return { aborted: true, duration: S._dur || 6 };
    }
    S._lastCueIdx = -1;
    if (opts.liveLoop !== undefined) S._liveLoop = Boolean(opts.liveLoop);
    // shared auto-fit: no text leaves its box or the safe area, in every view (see S.fitText)
    const fitReport = (loadSeq === S._loadSeq && opts.autoFit !== false)
      ? S._autoFit(stage, S._cineInfo ? S._dur - 0.15 : Math.min(S._dur - 0.1, ent + 0.9)) : [];
    S.latinizeDigits(stage); // sweep once more (no-op for Persian videos); the observer keeps tweens honest
    S.seek(0);
    S.ready = true;
    S._ent = ent; // entrances end: after it only ambient drift moves (Studio low-power preview samples it slower)
    S._armIdleSettle(loadSeq, ent);
    const fxi = S.fx ? {
      variant: S.fx.cur.variant,
      preset: S.fx.cur.preset,
      motion: S.fx.cur.motion,
      transition: S.fx.cur.transition,
      logoMotion: S.fx.cur.logoMotion,
      leak: S.fx.cur.leak,
      dust: S.fx.cur.dust,
    } : {};
    return {
      duration: S._dur,
      entrances: ent,
      sayDuration: sayDur,
      fps: S.fps,
      frames: Math.round(S._dur * S.fps),
      fx: fxi,
      cues: (S.cues || []).sort((a, b) => a.t - b.t),
      cine: S._cineInfo || null,
      calm: S._calmInfo || null,
      fit: fitReport,
    };
  };
  S.setTransparent = function (flag) {
    S._transparent = Boolean(flag);
    const stage = document.getElementById("stage");
    if (stage) stage.classList.toggle("stage-transparent", S._transparent);
    document.body.classList.toggle("stage-transparent", S._transparent);
    document.documentElement.classList.toggle("stage-transparent", S._transparent);
  };
  S.setMicLevel = function (level) {
    const stage = document.getElementById("stage");
    if (!stage) return;
    const lvl = Math.max(0, Math.min(1, Number(level) || 0));
    stage.style.setProperty("--mic-level", lvl.toFixed(3));
    const wave = stage.querySelector(".living-wave");
    if (wave) {
      wave.style.transform = `scaleY(${(1 + lvl * 0.65).toFixed(3)})`;
      wave.style.opacity = (0.55 + lvl * 0.45).toFixed(2);
    }
  };
  S.updateFloat = function (t) {
    const items = S._floats;
    if (!Array.isArray(items) || !items.length) return;
    const cfg = S._floatCfg || { enabled: false, baseAmp: 2, speed: 0.45, style: "silk-glide" };
    if (!cfg.enabled || cfg.baseAmp <= 0) {
      for (let i = 0; i < items.length; i += 1) {
        items[i].el.style.translate = "0px 0px 0px";
        items[i].el.style.rotate = "0deg";
        items[i].el.style.scale = "1";
      }
      return;
    }
    const speed = cfg.speed || 0.45;
    for (let i = 0; i < items.length; i += 1) {
      const it = items[i];
      if (t <= it.startAt) {
        it.el.style.translate = "0px 0px 0px";
        it.el.style.rotate = "0deg";
        it.el.style.scale = "1";
        continue;
      }
      // Quintic C2 smootherstep fade-in over 2.8s so entrance transitions imperceptibly into optical glide
      const u = Math.min(1, (t - it.startAt) / 2.8);
      const fade = u * u * u * (10 - u * (15 - 6 * u));
      const wt = (t - it.startAt) * speed;
      const dx = fade * it.ampX * Math.sin(wt * it.w2 + it.p2);
      const dy = fade * it.ampY * Math.sin(wt * it.w1 + it.p1);
      it.el.style.translate = `${dx.toFixed(3)}px ${dy.toFixed(3)}px 0px`;
      it.el.style.rotate = "0deg";
      if (it.ampScale) {
        const sc = 1 + fade * it.ampScale * Math.sin(wt * it.w3 + it.p3);
        it.el.style.scale = sc.toFixed(5);
      } else {
        it.el.style.scale = "1";
      }
    }
  };
  S.seek = function (t, fireSfx = false) {
    // viral-v1 "but wait" freeze-frame (cine_freeze): template time holds still inside the freeze window;
    // hooks registered after the template (the cinematic layer) keep the real clock.
    const tw = typeof S._timeWarp === "function" ? S._timeWarp(t) : t;
    if (S.tl) S.tl.time(Math.min(tw, S.tl.duration()), false);
    if (S.amb) {
      const ambDur = S.amb.duration();
      const ambTime = S._liveLoop && ambDur > 0 && t >= ambDur ? (t % ambDur) : t;
      S.amb.time(ambTime, false);
    }
    S.updateFloat(t);
    if (Array.isArray(S._seekHooks)) {
      for (let i = 0; i < S._seekHooks.length; i += 1) {
        try { S._seekHooks[i](i < (S._warpUntil || 0) ? tw : t); } catch (_) { /* keep deterministic seek resilient */ }
      }
    }
    if (S._mascots.length && window.parent && window.parent !== window) {
      const now = performance.now ? performance.now() : 0;
      if (!S._lastTelemetryAt || (now - S._lastTelemetryAt) >= 45) {
        S._lastTelemetryAt = now;
        try { window.parent.postMessage({ cmd: "mascotTelemetry", state: S.getMascotState() }, "*"); } catch (_) {}
      }
    }
    if (fireSfx && window.StageSFX && Array.isArray(S.cues) && S.cues.length) {
      const prevT = S._t || 0;
      if (t >= prevT) {
        S.cues.forEach((c) => {
          if (c.t > prevT && c.t <= t && (t - prevT) < 0.25) {
            window.StageSFX.play(c.type, c.vol ?? 0.55, c.opts || {});
          }
        });
      }
    }
    S._t = t;
  };
  S.duration = () => S._dur;
  S.resolveCamRect = function (th, wArg, hArg) {
    const curW = Number(wArg) || W || 1920;
    const curH = Number(hArg) || H || 1080;
    const L = (th && th.layout) || (S.theme && S.theme.layout) || {};
    // Portrait 9:16 (e.g., 1080x1920): dock camera box cleanly at the bottom-center of the vertical frame
    if (curH > curW + 40) {
      const camW = Math.round(curW * 0.44); // 475px on 1080w
      const camH = Math.round(curH * 0.175); // 336px on 1920h
      const x0 = Math.round((curW - camW) / 2);
      const y1 = curH - 48;
      const y0 = y1 - camH;
      return [x0, y0, x0 + camW, y1];
    }
    // Square 1:1 (e.g., 1080x1080): proportional bottom-left dock
    if (Math.abs(curW - curH) <= 40) {
      const camW = Math.round(curW * 0.31);
      const camH = Math.round(curH * 0.24);
      return [24, curH - camH - 24, 24 + camW, curH - 24];
    }
    // Landscape 16:9 (1920x1080)
    return Array.isArray(L.cam) && L.cam.length === 4 ? L.cam.slice() : [24, 740, 584, 1055];
  };
  S.camOverlap = function () {
    if ((S.slide.layout || "").toUpperCase() !== "SCAM") return [];
    const c = S.resolveCamRect(S.theme, W, H), st = document.getElementById("stage").getBoundingClientRect();
    const scaleX = st.width > 0 ? (W / st.width) : 1;
    const scaleY = st.height > 0 ? (H / st.height) : 1;
    const bad = [];
    document.querySelectorAll("#stage .content *").forEach((e) => {
      if (e.closest(".fullbleed") || e.closest(".stage-annotations") || e.matches(".luxury-sheen-bar, .card-sheen") || e.hasAttribute("data-decorative")) return;
      if (e.children.length && !e.matches(".frame,.card,.bubble,.bar,.t-body,.t-h1,.t-hero,.t-label,.t-caption,.t-eyebrow,.t-quote,.num,.stage-logo")) return;
      const r = e.getBoundingClientRect(); if (!r.width || !r.height) return;
      const x0 = (r.left - st.left) * scaleX, y0 = (r.top - st.top) * scaleY;
      const x1 = x0 + r.width * scaleX, y1 = y0 + r.height * scaleY;
      if (x0 < c[2] && x1 > c[0] && y0 < c[3] && y1 > c[1]) bad.push((e.className || e.tagName) + " " + (e.textContent || "").slice(0, 30));
    });
    return bad;
  };

  /* No-stall rule (2026-12-17): a count-up or reveal must never sit at its start value in the Studio / live stage /
     editor. Templates report when their reveal is complete (S.settleAt). (1) While playing, a watchdog keeps the seek
     time on REAL elapsed time even when requestAnimationFrame is throttled or stops (hidden window, off-screen
     recording stage). (2) A stage page that nothing drives (no play, no seek past 0 within 1.2 s) settles at the
     reveal's end. Headless renders/stills/tests (window.__KHORDEGIR_CAPTURE__, or a top-level page that is not the
     live loop) are never touched: they stay a pure function of t. */
  S.settleAt = (sec) => { if (isFinite(sec)) S._settleT = Math.max(S._settleT || 0, +sec); };
  const captureMode = () => Boolean(window.__KHORDEGIR_CAPTURE__) || (!S._liveLoop && window.parent === window);
  S._armIdleSettle = function (loadSeq, ent) {
    if (S._idleTimer) clearTimeout(S._idleTimer);
    S._idleTimer = setTimeout(() => {
      S._idleTimer = null;
      if (loadSeq !== S._loadSeq || S._playing || captureMode()) return;
      if ((S._t || 0) > 0.001) return; // someone seeked: the editor's scrub / settled frame is honest
      const tEnd = Math.min(S._dur || 6, Math.max(S._settleT || 0, ent || 0, 1.8) + 0.05);
      S.seek(tEnd, false);
    }, 1200);
  };
  /* preview playback (editor + live OBS loop): drives the same seek() from the clock */
  /* Preview budget (Studio's embedded stage only; set by stage.html ?studio=1 and the Studio's "previewConfig"
     message): seek() is a pure function of t, so drawing fewer frames shows exactly the same picture, only sampled
     less often. fps caps the frame loop (0 = every display frame), ambientFps applies once a beat's entrances have
     settled and only ambient drift moves (Ken Burns, glow, dust), paused stops the loop entirely (window hidden,
     stage not on screen) and resumes on the real clock. Renders, stills, the editor, the pop-out/OBS stage and the
     desktop recording stage never receive it: they keep drawing every frame. */
  S._preview = { fps: 0, ambientFps: 0, paused: false };
  let raf = null, watchdog = null, playT0 = 0, playKeep = false, lastDrawT = -1;
  const frameCap = (t) => {
    const P = S._preview;
    const settled = Math.max(S._settleT || 0, S._ent || 1.8) + 0.25;
    const dur = S._dur || 0;
    const ambient = P.ambientFps > 0 && t >= settled && !(dur > 0 && t > dur - 1.2 && t < dur + 0.25); // outro: full rate
    return ambient ? P.ambientFps : (P.fps || 0);
  };
  function runLoop() {
    cancelAnimationFrame(raf);
    if (watchdog) clearInterval(watchdog);
    lastDrawT = -1;
    watchdog = setInterval(() => {
      if (!S._playing) { clearInterval(watchdog); watchdog = null; return; }
      const real = (performance.now() - playT0) / 1000;
      if (real - (S._t || 0) > 0.3) { // the frame loop stalled: catch the picture up to real time
        if (playKeep) S.seek(real, false);
        else { S.seek(Math.min(real, S._dur), false); if (real >= S._dur) { S._playing = false; } }
      }
    }, 250);
    const loop = () => {
      const t = (performance.now() - playT0) / 1000;
      const cap = frameCap(t), ending = !playKeep && t >= S._dur;
      if (cap > 0 && lastDrawT >= 0 && !ending && t - lastDrawT < 1 / cap - 0.004) { raf = requestAnimationFrame(loop); return; }
      lastDrawT = t;
      if (playKeep) {
        S.seek(t, true);
        raf = requestAnimationFrame(loop);
      } else {
        S.seek(Math.min(t, S._dur), true);
        if (t < S._dur) raf = requestAnimationFrame(loop);
        else { S._playing = false; S.onEnd && S.onEnd(); }
      }
    };
    raf = requestAnimationFrame(loop);
  }
  function haltLoop() {
    cancelAnimationFrame(raf); raf = null;
    if (watchdog) { clearInterval(watchdog); watchdog = null; }
  }
  S.play = function (from = 0, opts = {}) {
    haltLoop();
    playKeep = opts.liveLoop !== undefined ? Boolean(opts.liveLoop) : Boolean(S._liveLoop);
    playT0 = performance.now() - from * 1000;
    S._playing = true;
    if (!S._preview.paused) runLoop();
  };
  S.stop = (cancelAutoPlay = true) => {
    if (cancelAutoPlay) S._autoPlayCancelled = true;
    haltLoop();
    S._playing = false;
  };
  S.setPreview = function (cfg = {}) {
    const P = S._preview, was = P.paused;
    const num = (v) => Math.max(0, Math.min(120, Number(v) || 0));
    if (cfg.fps !== undefined) P.fps = num(cfg.fps);
    if (cfg.ambientFps !== undefined) P.ambientFps = num(cfg.ambientFps);
    if (cfg.paused !== undefined) P.paused = Boolean(cfg.paused);
    if (P.paused && !was) haltLoop();
    else if (!P.paused && was && S._playing) { // resume on the real clock: the very first frame is already where time is
      const real = (performance.now() - playT0) / 1000;
      S.seek(playKeep ? real : Math.min(real, S._dur), false);
      runLoop();
    }
    return Object.assign({}, P);
  };

  /* editor bridge */
  let bridgeLoadSeq = 0;
  window.addEventListener("message", async (e) => {
    const d = e.data || {};
    if (d.cmd === "load") {
      const seq = ++bridgeLoadSeq;
      S.stop(false);
      S._autoPlayCancelled = false;
      S._camGuide = !!d.camGuide;
      if (d.presenter !== undefined) S.setPresenter(d.presenter);
      if (d.sfxMuted !== undefined && window.StageSFX) window.StageSFX.setMuted(d.sfxMuted);
      if (d.sfxVolume !== undefined && window.StageSFX) window.StageSFX.setVolume(d.sfxVolume);
      const info = await S.load(d.slide, {
        theme: d.theme,
        format: d.format,
        fps: d.fps,
        camGuide: d.camGuide,
        presenter: d.presenter,
        transparent: d.transparent,
        liveLoop: d.liveLoop,
      });
      if (seq !== bridgeLoadSeq || (info && info.aborted)) return;
      if (d.at != null) {
        const seekT = Number(d.at) || 0;
        S.seek(seekT, false);
      } else if (d.autoPlay !== false && !S._autoPlayCancelled) {
        S.play(0, { liveLoop: d.liveLoop });
      } else {
        const settledT = Math.min(S._dur || 6, Math.max(1.8, (info && info.entrances) || 1.8));
        S.seek(settledT, false);
      }
      parent.postMessage({ cmd: "loaded", info, cam: S.camOverlap(), loadSeq: d.loadSeq }, "*");
    } else if (d.cmd === "seek") {
      S.stop();
      S.seek(d.t, Boolean(d.fireSfx));
    } else if (d.cmd === "play") {
      if (d.liveLoop !== undefined) S._liveLoop = Boolean(d.liveLoop);
      S.play(d.from || 0, { liveLoop: d.liveLoop });
    } else if (d.cmd === "sfxConfig" && window.StageSFX) {
      if (d.muted !== undefined) window.StageSFX.setMuted(d.muted);
      if (d.volume !== undefined) window.StageSFX.setVolume(d.volume);
    } else if (d.cmd === "livingConfig" && d.livingStage && S.slide) {
      S.slide.livingStage = Object.assign({}, S.slide.livingStage || {}, d.livingStage);
      if (Array.isArray(S._floats)) {
        S._floats.forEach((it) => {
          it.el.style.translate = "0px 0px 0px";
          it.el.style.rotate = "0deg";
          it.el.style.scale = "1";
        });
      }
      const content = document.querySelector("#stage .content");
      if (content && S.fx && S.fx.applyMicroMotion) {
        content.querySelectorAll(".card-sheen").forEach((el) => el.remove());
        S.fx.applyMicroMotion(content, S.slide);
        S.updateFloat(S._t || 0);
      }
    } else if (d.cmd === "mascotTone") {
      const st = S.setMascotTone(d.tone || {});
      if (st && parent && parent !== window) {
        parent.postMessage({ cmd: "mascotTelemetry", state: st }, "*");
      }
    } else if (d.cmd === "puppetConfig") {
      const st = S.setPuppetConfig(d.puppet || {});
      if (st && parent && parent !== window) {
        parent.postMessage({ cmd: "mascotTelemetry", state: st }, "*");
      }
    } else if (d.cmd === "presenter") {
      S.setPresenter(d.presenter);
    } else if (d.cmd === "previewConfig") {
      S.setPreview(d);
    } else if (d.cmd === "setFps") {
      S.setFps(d.fps || 30);
    } else if (d.cmd === "puppetDebug") {
      S.setPuppetDebug(d.debug !== undefined ? d.debug : d.enabled);
      S.seek(S._t || 0, false);
    } else if (d.cmd === "liveVoice") {
      const st = S.setLiveVoice(d.sample || { active: false }, d.dt || 1 / 60);
      if (st && parent && parent !== window) {
        const now = performance.now ? performance.now() : 0;
        if (!S._lastLiveTelAt || (now - S._lastLiveTelAt) >= 40) {
          S._lastLiveTelAt = now;
          parent.postMessage({ cmd: "mascotTelemetry", state: st }, "*");
        }
      }
    } else if (d.cmd === "liveEmotion") {
      const st = S.setLiveEmotion(d.emotion, d.intensity);
      if (st && parent && parent !== window) {
        parent.postMessage({ cmd: "mascotTelemetry", state: st }, "*");
      }
    } else if (d.cmd === "liveGesture") {
      S.triggerLiveGesture(d.gesture, d.opts || {});
    }
  });
})();
