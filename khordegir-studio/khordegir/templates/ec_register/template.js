/* ec_register — English Convey "glow": how formal is it? A usage meter from formal to casual (viral-v2 family).
   The meter draws in (cool blue = formal → warm orange = casual → pink = slang), then each phrase lands as a numbered
   card while a needle glides to its spot on the meter and drops a numbered pin there (on the item's `at` word, else
   staggered). Formal sits on the reading-start side.
   Fields: items* ([{text, fa, level (0–100 | formal | neutral | casual | slang), at}]), title, eyebrow,
   formal_label, casual_label. Pure function of t. */
(function () {
/* @convey-kit:begin v1 — shared helpers of the English Convey "glow" family (templates/ec_* + convey_english look: glow).
   Source of truth: templates/_convey/kit.js, copied verbatim into every template that uses it by
   `python3 khordegir/templates/_convey/sync_kit.py` (tests/test_convey_glow.py fails when a copy drifts).
   Deterministic (no Math.random / Date), needs stage/viral-kit.js. Mixed text: English is always an isolated LTR block
   or <bdi dir=ltr> run in the English face; Persian keeps Vazirmatn, Persian digits and RTL punctuation. */
/* usage, inside build(): const K = CK(); — lazy, so loading a template never needs viral-kit.js; the file wraps
   itself in an IIFE so `CK` never leaks into the shared global scope of the stage's classic scripts. */
const CK = () => ((Stage.CK && Stage.CK.v === 1) ? Stage.CK : (Stage.CK = (function () {
  const S = Stage, VK = S.VK;
  if (!VK) throw new Error("English Convey glow templates need stage/viral-kit.js");
  const K = { v: 1 };
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  K.EN = "Inter, Montserrat, Vazirmatn, sans-serif";
  K.EN_D = "Montserrat, Inter, Vazirmatn, sans-serif";
  K.FA = "Vazirmatn, Inter, sans-serif";
  K.IPA = "Inter, \"DejaVu Sans\", \"Noto Sans\", sans-serif";
  K.hasFa = (s) => /[\u0600-\u06FF]/.test(String(s ?? ""));
  K.plain = (s) => String(s ?? "").replace(/\*|==|~/g, "");
  /* English markup: *accent*  ~danger~  ==marker== ; newline → <br>. No digit conversion (English keeps 0-9). */
  K.markEN = (X, s) => esc(s)
    .replace(/==([^=]+)==/g, `<span class="ck-hl" style="background:linear-gradient(transparent 58%, ${X.accent}66 58%);padding:0 .08em">$1</span>`)
    .replace(/\*([^*]+)\*/g, `<span class="ck-acc" style="color:${X.accent}">$1</span>`)
    .replace(/~([^~]+)~/g, `<span class="ck-dng" style="color:${X.danger}">$1</span>`)
    .replace(/\n/g, "<br>");
  /* an English block: LTR island inside any page direction */
  K.en = (X, parent, text, style, cls = "") => {
    const e = VK.div(parent, Object.assign({ direction: "ltr", unicodeBidi: "isolate", textAlign: "left", fontFamily: K.EN, textWrapStyle: "balance" }, style || {}), cls);
    e.setAttribute("dir", "ltr"); e.setAttribute("lang", "en");
    e.innerHTML = K.markEN(X, text);
    return e;
  };
  /* Persian rich text: Latin runs (with their own ? ! … and quotes) isolated as <bdi dir=ltr> in the English face, Persian
     digits outside them (unless the theme is Latin-digit), markup *accent* ~danger~ ==marker== __underline__. Stage.rich
     leaves a trailing "?" outside the run, which the RTL paragraph then flips to the wrong end ("?Pretty good"). */
  const LAT = /[A-Za-z][A-Za-z0-9 .,'’&:;\-\/()]*[A-Za-z0-9)]+(?:[?!]+|\.\.\.|…)?|[A-Za-z](?:[?!]+)?/g;
  K.markFA = (X, s) => {
    let h = esc(s);
    const runs = [];
    h = h.replace(LAT, (m) => { runs.push(m); return String.fromCharCode(0xE000 + runs.length - 1); });
    const latinDigits = (S.slide && S.slide.digits === "latin") || (S.theme && (S.theme.digits === "latin"));
    if (!latinDigits && S.fa) h = S.fa(h).replace(/%/g, "٪");
    h = h.replace(/==([^=]+)==/g, `<span class="ck-hl" style="background:linear-gradient(transparent 58%, ${X.accent}66 58%);padding:0 .08em">$1</span>`)
      .replace(/__([^_]+)__/g, `<span style="border-bottom:5px solid ${X.accent};padding-bottom:2px">$1</span>`)
      .replace(/\*([^*]+)\*/g, `<span class="ck-acc acc" style="color:${X.accent}">$1</span>`)
      .replace(/~([^~]+)~/g, `<span class="ck-dng" style="color:${X.danger}">$1</span>`)
      .replace(/\n/g, "<br>");
    return h.replace(/[\uE000-\uE0FF]/g, (c) => `<bdi dir="ltr" lang="en" class="ck-lat" style="font-family:${K.EN};unicode-bidi:isolate">${runs[c.charCodeAt(0) - 0xE000]}</bdi>`);
  };
  K.fa = (X, parent, text, style, cls = "") => {
    const e = VK.div(parent, Object.assign({ direction: "rtl", unicodeBidi: "isolate", textAlign: "right", fontFamily: K.FA, textWrapStyle: "balance" }, style || {}), cls);
    e.setAttribute("dir", "rtl"); e.setAttribute("lang", "fa");
    e.innerHTML = K.markFA(X, text);
    return e;
  };
  /* Persian words as spans (each word keeps its letters joined; *…* groups kept); [{el, word, emph}] */
  K.wordsFA = (X, parent, text, { gap = "0.24em" } = {}) => {
    const out = [];
    (String(text || "").match(/\*[^*]+\*|~[^~]+~|\S+/g) || []).forEach((tk) => {
      const emph = /^\*.*\*$/.test(tk);
      const inner = emph || /^~.*~$/.test(tk) ? tk.slice(1, -1) : tk;
      inner.split(/\s+/).filter(Boolean).forEach((w) => {
        const sp = VK.div(parent, { display: "inline-block", marginInlineEnd: gap }, "ck-word", "span");
        sp.innerHTML = K.markFA(X, w);
        if (emph) sp.style.color = X.accent;
        if (/^~.*~$/.test(tk)) sp.style.color = X.danger;
        out.push({ el: sp, word: w, emph });
      });
    });
    return out;
  };
  /* either, by script */
  K.auto = (X, parent, text, style, cls = "") => (K.hasFa(text) ? K.fa : K.en)(X, parent, text, style, cls);
  /* English words as spans (keeps *accent* / ~danger~ groups); [{el, word, emph, neg}] */
  K.wordsEN = (X, parent, text, { gap = "0.26em", emphColor } = {}) => {
    const out = [];
    (String(text || "").match(/\*[^*]+\*|~[^~]+~|==[^=]+==|\S+/g) || []).forEach((tk) => {
      const emph = /^\*.*\*$/.test(tk), neg = /^~.*~$/.test(tk), hl = /^==.*==$/.test(tk);
      const inner = emph || neg ? tk.slice(1, -1) : hl ? tk.slice(2, -2) : tk;
      inner.split(/\s+/).filter(Boolean).forEach((w) => {
        const sp = VK.div(parent, { display: "inline-block", marginInlineEnd: gap, willChange: "transform,opacity" }, "ck-word", "span");
        sp.textContent = w;
        if (emph) sp.style.color = emphColor || X.accent;
        if (neg) sp.style.color = X.danger;
        out.push({ el: sp, word: w.replace(/[^\w'’-]/g, ""), emph: emph || hl, neg });
      });
    });
    return out;
  };
  /* "break · the · ICE" / "a-WARE" / "ˈaw|kward" → [{t, stress}] (stress = ALL CAPS, a leading ˈ, or *x*) */
  K.syllables = (str) => String(str || "").split(/\s*[·•|\-‧]\s*|\s+/).filter(Boolean).map((p) => {
    let t = p, stress = false;
    if (/^\*.*\*$/.test(t)) { t = t.slice(1, -1); stress = true; }
    if (/^[ˈ']/.test(t)) { t = t.replace(/^[ˈ']/, ""); stress = true; }
    if (!stress && t.length > 1 && /[A-Z]/.test(t) && t === t.toUpperCase()) { stress = true; t = t.toLowerCase(); }
    return { t, stress };
  });
  /* IPA line: /…/ in an IPA-capable face; primary stress ˈ + its syllable in accent, secondary ˌ dimmer */
  K.ipa = (X, parent, ipa, style) => {
    const e = K.en(X, parent, "", Object.assign({ fontFamily: K.IPA, fontWeight: "400", letterSpacing: ".02em" }, style || {}), "ck-ipa");
    const src = esc(String(ipa || ""));
    e.innerHTML = src.replace(/([ˈˌ])([^ˈˌ\s./·]+)/g, (m, mark, syl) => (mark === "ˈ"
      ? `<span style="color:${X.accent};font-weight:600">${mark}${syl}</span>`
      : `<span style="opacity:.85">${mark}${syl}</span>`));
    return e;
  };
  /* frosted card */
  K.glass = (parent, style, cls = "") => VK.div(parent, Object.assign({
    position: "absolute", borderRadius: "34px", background: "linear-gradient(160deg, rgba(255,255,255,.105), rgba(255,255,255,.035))",
    border: "2px solid rgba(255,255,255,.13)", boxShadow: "0 40px 100px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.12)", backdropFilter: "blur(16px)",
  }, style || {}), "ck-glass " + cls);
  /* the family's plate: photo (dim + blur + push) or the dark studio grid, plus a slow accent orb */
  K.plate = (X, src, opts = {}) => {
    const p = VK.backdrop(X, src, Object.assign({ dim: 0.8, blur: src ? 8 : 0, zoom: [1.04, 1.1], dur: 14 }, opts));
    const orb = VK.div(p, { position: "absolute", width: "900px", height: "900px", borderRadius: "50%", top: "-260px", [X.end]: "-200px",
      background: `radial-gradient(circle, ${opts.orb || X.accent}26 0%, transparent 64%)`, pointerEvents: "none" });
    const orb2 = VK.div(p, { position: "absolute", width: "800px", height: "800px", borderRadius: "50%", bottom: "-380px", [X.start]: "-160px",
      background: `radial-gradient(circle, ${opts.orb2 || X.cool}1f 0%, transparent 66%)`, pointerEvents: "none" });
    const up = p.update;
    p.update = (t) => {
      up(t);
      const u = Math.sin(t * 0.45), v = Math.cos(t * 0.37);
      orb.style.transform = `translate3d(${(u * 40 * X.sign).toFixed(1)}px,${(v * 26).toFixed(1)}px,0)`;
      orb2.style.transform = `translate3d(${(-v * 30 * X.sign).toFixed(1)}px,${(u * 20).toFixed(1)}px,0)`;
    };
    return p;
  };
  /* lesson tag (top, reading-start corner): ● ENGLISH CONVEY · eyebrow */
  K.tag = (X, parent, text, style) => {
    const e = VK.div(parent, Object.assign({ position: "absolute", top: "70px", [X.start]: "96px", display: "flex", alignItems: "center", gap: "16px",
      padding: "12px 26px 12px 22px", borderRadius: "999px", background: "rgba(10,14,24,.55)", border: "2px solid rgba(255,255,255,.12)",
      font: `800 ${X.fa ? 28 : 24}px/1 ${X.fa ? K.FA : K.EN}`, color: "#fff", letterSpacing: X.fa ? "0" : ".14em", whiteSpace: "nowrap" }, style || {}), "t-eyebrow ck-tag");
    const dot = VK.div(e, { width: "14px", height: "14px", borderRadius: "50%", background: X.accent, boxShadow: `0 0 18px ${X.accent}` });
    const lab = VK.div(e, {}, "", "span");
    if (K.hasFa(text)) lab.innerHTML = K.markFA(X, text);
    else { lab.textContent = String(text || ""); lab.style.fontFamily = K.EN; lab.style.letterSpacing = ".14em"; lab.style.textTransform = "uppercase"; lab.setAttribute("dir", "ltr"); }
    e.update = (t, t0 = 0.05) => { VK.rise(e, t, t0, { dist: -18, dur: 0.5, blur: 0 }); dot.style.opacity = (0.55 + 0.45 * Math.abs(Math.sin(t * 2.2))).toFixed(3); };
    return e;
  };
  /* a small label above a block: colour bar + text (bilingual by page direction) */
  K.kicker = (X, parent, text, color, style) => {
    const e = VK.div(parent, Object.assign({ display: "flex", alignItems: "center", gap: "14px", font: `800 ${X.fa ? 28 : 24}px/1.2 ${X.fa ? K.FA : K.EN}`,
      color: color || X.accent, letterSpacing: X.fa ? "0" : ".16em", textTransform: X.fa ? "none" : "uppercase" }, style || {}), "t-eyebrow ck-kicker");
    VK.div(e, { width: "40px", height: "6px", borderRadius: "3px", background: color || X.accent, flexShrink: "0" });
    const s = VK.div(e, {}, "", "span");
    if (K.hasFa(text)) s.innerHTML = K.markFA(X, text); else s.textContent = String(text || "");
    return e;
  };
  /* ✓ / ✗ glyph drawn as a stroke inside a disc: el.update(t, t0) */
  K.mark = (X, parent, kind, { size = 120, color, style } = {}) => {
    const col = color || (kind === "check" ? X.good : X.danger);
    const box = VK.div(parent, Object.assign({ position: "absolute", width: size + "px", height: size + "px", borderRadius: "50%", background: col,
      boxShadow: `0 0 0 8px ${col}33, 0 18px 50px ${col}55`, opacity: "0" }, style || {}), "ck-mark");
    const svg = VK.svg(box, size, size);
    const k = size / 100;
    const d = kind === "check" ? `M ${28 * k} ${52 * k} L ${44 * k} ${68 * k} L ${74 * k} ${34 * k}` : `M ${32 * k} ${32 * k} L ${68 * k} ${68 * k} M ${68 * k} ${32 * k} L ${32 * k} ${68 * k}`;
    const p = VK.path(svg, d, { stroke: "#fff", "stroke-width": (11 * k).toFixed(1) });
    box.update = (t, t0) => {
      const u = VK.tw(t, t0, 0.42, "outBack");
      box.style.opacity = (t >= t0 ? 1 : 0).toFixed(2);
      box.style.transform = `scale(${(0.2 + 0.8 * u).toFixed(4)}) rotate(${((1 - u) * (kind === "check" ? -40 : 40)).toFixed(2)}deg)`;
      p.draw(VK.tw(t, t0 + 0.12, 0.32, "outCubic"));
    };
    return box;
  };
  /* deterministic confetti / spark burst around (x, y) in parent px: el.update(t, t0) */
  K.burst = (X, parent, { x, y, n = 18, color, r0 = 40, r1 = 260, key = "burst" } = {}) => {
    const rnd = VK.rng(key);
    const g = VK.div(parent, { position: "absolute", left: x + "px", top: y + "px", width: "0", height: "0", pointerEvents: "none" }, "ck-burst");
    const cols = [color || X.accent, X.good, X.cool, "#fff", "#FF7AB6"];
    const ps = Array.from({ length: n }, (_, i) => {
      const a = (i / n) * Math.PI * 2 + rnd() * 0.4, len = r1 * (0.6 + rnd() * 0.5), w = 8 + rnd() * 10;
      const e = VK.div(g, { position: "absolute", left: "0", top: "0", width: w + "px", height: (w * (rnd() > 0.5 ? 2.4 : 1)) + "px", borderRadius: rnd() > 0.5 ? "50%" : "3px",
        background: cols[i % cols.length], opacity: "0" });
      return { e, a, len, spin: (rnd() - 0.5) * 720 };
    });
    g.update = (t, t0) => {
      const u = VK.clamp((t - t0) / 1.1, 0, 1), m = VK.EASE.outCubic(u);
      ps.forEach((p) => {
        const d = r0 + (p.len - r0) * m;
        p.e.style.opacity = (t < t0 || u >= 1 ? 0 : 1 - u * u).toFixed(3);
        p.e.style.transform = `translate(${(Math.cos(p.a) * d).toFixed(1)}px,${(Math.sin(p.a) * d + 120 * u * u).toFixed(1)}px) rotate(${(p.spin * u).toFixed(1)}deg)`;
      });
    };
    return g;
  };
  /* rect of el in the unscaled px of `root` (immune to a host scale or a cinematic camera on the stage) */
  K.rel = (el, root) => {
    const r = el.getBoundingClientRect(), q = root.getBoundingClientRect();
    const k = (root.offsetWidth || 1920) / (q.width || 1920);
    return { x: (r.left - q.left) * k, y: (r.top - q.top) * k, w: r.width * k, h: r.height * k };
  };
  /* times for English word spans: on the narration word when it is spoken in `say`, else evenly from t0 */
  K.times = (X, words, t0 = 0.4, step = 0.18, maxT = Infinity) => VK.wordTimes(X, words, t0, step).map((t) => Math.min(t, maxT));
  return K;
})()));
/* @convey-kit:end */
Stage.template({
  name: "ec_register",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 5);
    const X = VK.ctx(s, A, { texts: [s.title, ...items.map((i) => i.fa || i.sub), s.say], name: "ec_register" });
    const plate = K.plate(X, s.image, { orb: "#FB923C", orb2: X.cool });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Formal or casual?", "English Convey · رسمی یا خودمانی؟"));
    const NAMED = { formal: 8, neutral: 42, polite: 28, casual: 74, informal: 74, slang: 94 };
    const lvl = (v) => { const k = String(v ?? "").trim().toLowerCase(); if (k in NAMED) return NAMED[k]; const n = VK.toNum(v); return VK.clamp(isFinite(n) ? n : 50, 0, 100); };
    const COLS = ["#38BDF8", "#A5B4FC", "#F8FAFC", "#FB923C", "#F472B6"];
    const colAt = (p) => (p < 20 ? COLS[0] : p < 38 ? COLS[1] : p < 58 ? COLS[2] : p < 85 ? COLS[3] : COLS[4]);
    let title = null;
    if (s.title) title = K.auto(X, X.root, s.title, { position: "absolute", top: "150px", left: "200px", right: "200px", textAlign: "center", font: `900 ${X.fa ? 60 : 56}px/1.25 ${X.fa ? K.FA : K.EN_D}`, color: "#fff" }, "t-h1");
    // cards (stacked, start-aligned)
    const list = VK.div(X.root, { position: "absolute", top: s.title ? "260px" : "190px", left: "200px", right: "200px", display: "flex", flexDirection: "column", gap: "24px" });
    const cards = items.map((it, i) => {
      const p = lvl(it.level), col = colAt(p);
      const c = VK.div(list, { display: "flex", alignItems: "center", gap: "26px", padding: "22px 30px", borderRadius: "22px", background: "rgba(14,19,32,.75)", border: "2px solid rgba(255,255,255,.1)", position: "relative" });
      const num = VK.div(c, { flexShrink: "0", width: "56px", height: "56px", borderRadius: "50%", background: col, color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 30px/1 ${K.EN_D}` });
      num.textContent = VK.digits(String(i + 1), X.dir);
      const en = K.en(X, c, it.text || "", { font: `800 46px/1.2 ${K.EN_D}`, color: "#fff", flex: "1", whiteSpace: "nowrap", textAlign: X.fa ? "right" : "left" });
      VK.fit(en, { maxW: 860, min: 28 });
      const fa = it.fa || it.sub;
      if (fa) { const f = K.auto(X, c, fa, { font: `600 32px/1.3 ${K.FA}`, color: "#94A3B8", whiteSpace: "nowrap", flexShrink: "0", maxWidth: "560px", overflow: "hidden" }); VK.fit(f, { maxW: 560, min: 22 }); }
      return { c, p, col, at: it.at };
    });
    // meter
    const MX0 = 220, MX1 = 1700, MY = 900, MW = MX1 - MX0;
    const xOf = (p) => (X.fa ? MX1 - (p / 100) * MW : MX0 + (p / 100) * MW);
    const meter = VK.div(X.root, { position: "absolute", left: MX0 + "px", top: (MY - 14) + "px", width: MW + "px", height: "28px", borderRadius: "14px",
      background: `linear-gradient(${X.fa ? 270 : 90}deg, ${COLS[0]}, ${COLS[1]} 30%, ${COLS[2]} 48%, ${COLS[3]} 72%, ${COLS[4]})`, transformOrigin: X.fa ? "100% 50%" : "0 50%", boxShadow: "0 0 40px rgba(56,189,248,.18)" });
    const lab = (txt, p, col) => {
      const e = VK.div(X.root, { position: "absolute", top: (MY + 34) + "px", left: xOf(p) + "px", transform: "translateX(-50%)", font: `800 ${X.fa ? 30 : 26}px/1.2 ${X.fa ? K.FA : K.EN}`, color: col, whiteSpace: "nowrap", letterSpacing: X.fa ? "0" : ".12em", textTransform: X.fa ? "none" : "uppercase" });
      e.innerHTML = K.markFA(X, txt); return e;
    };
    const lF = lab(s.formal_label || X.label("Formal", "رسمی · formal"), 6, COLS[0]);
    const lN = lab(X.label("Neutral", "معمولی"), 48, "#CBD5E1");
    const lC = lab(s.casual_label || X.label("Casual / slang", "خودمانی · casual"), 92, COLS[4]);
    const needle = VK.div(X.root, { position: "absolute", top: (MY - 74) + "px", left: "0", width: "0", height: "0", opacity: "0" });
    VK.div(needle, { position: "absolute", left: "-22px", top: "0", width: "44px", height: "44px", borderRadius: "50% 50% 50% 0", transform: "rotate(-45deg)", background: "#fff", boxShadow: "0 8px 24px rgba(0,0,0,.5)" });
    const pins = cards.map((c, i) => {
      const pn = VK.div(X.root, { position: "absolute", top: (MY - 26) + "px", left: xOf(c.p) + "px", width: "52px", height: "52px", marginLeft: "-26px", borderRadius: "50%", background: c.col, border: "4px solid #0B0F17",
        color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 26px/1 ${K.EN_D}`, opacity: "0", zIndex: "2" });
      pn.textContent = VK.digits(String(i + 1), X.dir);
      return pn;
    });
    const tM = 0.3;
    let last = tM + 0.7;
    const times = cards.map((c) => { const t = Math.max(last + 0.55, X.at(c.at, last + 0.9) || 0); last = t; return t; });
    X.cue(tM, "whoosh-silk", "meter"); times.forEach((t) => X.cue(t, "pop", "phrase"));
    X.hold(Math.max(X.clock.end + 0.4, last + 2.2));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      if (title) VK.rise(title, t, 0.1, { dist: 20, dur: 0.5 });
      meter.style.transform = `scaleX(${VK.tw(t, tM, 0.9, "outQuint").toFixed(4)})`;
      [lF, lN, lC].forEach((l, i) => { l.style.opacity = E.smooth((t - tM - 0.4 - i * 0.12) / 0.3).toFixed(3); });
      let cur = -1;
      cards.forEach((c, i) => {
        VK.rise(c.c, t, times[i], { dist: 30, dur: 0.5, ease: "outBack", blur: 4 });
        if (t >= times[i]) cur = i;
        const active = cur === i && i === cards.findIndex((_, j) => j === cur);
        c.c.style.borderColor = t >= times[i] && (i === cards.length - 1 ? true : t < times[i + 1]) ? c.col : "rgba(255,255,255,.1)";
        const pu = VK.tw(t, times[i] + 0.45, 0.4, "outBack");
        pins[i].style.opacity = E.smooth((t - times[i] - 0.45) / 0.12).toFixed(3);
        pins[i].style.transform = `scale(${pu.toFixed(3)})`;
        void active;
      });
      if (cur >= 0) {
        const from = cur > 0 ? cards[cur - 1].p : 50, to = cards[cur].p;
        const u = VK.tw(t, times[cur], 0.5, "outQuint");
        needle.style.opacity = "1";
        needle.style.transform = `translate3d(${xOf(VK.lerp(from, to, u)).toFixed(1)}px,${(-6 * Math.abs(Math.sin(u * Math.PI))).toFixed(1)}px,0)`;
      } else needle.style.opacity = "0";
    });
  },
});
})();
