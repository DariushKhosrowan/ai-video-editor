/* ec_pronounce — English Convey "glow": a pronunciation tip (viral-v2 family). The word lands huge with its target
   letters (*th*ink) in accent, the IPA sound sits in a badge, a waveform of the word plays (a playhead sweeps and
   lights the bars) on `focus_at`, a mouth diagram shows the position (teeth / round / wide / open / lips) with an
   airflow arrow, and the Persian tip + the common wrong version (red chip) settle.
   Fields: word*, ipa, sound, tip_fa*, wrong_fa, mouth, eyebrow, focus_at, image. Pure function of t. */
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
  name: "ec_pronounce",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.tip_fa, s.wrong_fa, s.say], name: "ec_pronounce" });
    const plate = K.plate(X, s.image, { orb: X.cool, orb2: "#FF7AB6" });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Pronunciation", "English Convey · تلفظ"));
    const mouth = String(s.mouth || "teeth");
    // mouth diagram (end side)
    const D = 520, dx = X.fa ? 150 : 1920 - 150 - D;
    const disc = VK.div(X.root, { position: "absolute", left: dx + "px", top: "210px", width: D + "px", height: D + "px", borderRadius: "50%",
      background: "radial-gradient(circle at 50% 40%, #1E293B, #0B1220)", border: "3px solid rgba(255,255,255,.12)", boxShadow: "0 40px 100px rgba(0,0,0,.5)", overflow: "hidden" });
    const svg = VK.svg(disc, D, D);
    const c = D / 2;
    const shapes = { // lip opening (rx, ry), teeth visible, tongue position
      teeth: { rx: 150, ry: 62, teeth: true, tongue: "between" },
      round: { rx: 70, ry: 70, teeth: false, tongue: "back" },
      wide: { rx: 180, ry: 40, teeth: true, tongue: "low" },
      open: { rx: 130, ry: 110, teeth: true, tongue: "low" },
      lips: { rx: 150, ry: 10, teeth: false, tongue: "low" },
    };
    const sh = shapes[mouth] || shapes.teeth;
    VK.svgEl(svg, "ellipse", { cx: c, cy: c + 10, rx: sh.rx + 46, ry: sh.ry + 40, fill: "#E8798B" });
    VK.svgEl(svg, "ellipse", { cx: c, cy: c + 10, rx: sh.rx, ry: Math.max(6, sh.ry), fill: "#3B0D18" });
    if (sh.teeth) {
      VK.svgEl(svg, "rect", { x: c - sh.rx * 0.78, y: c + 10 - sh.ry + 2, width: sh.rx * 1.56, height: Math.min(30, sh.ry * 0.6), rx: 8, fill: "#F8FAFC" });
      VK.svgEl(svg, "rect", { x: c - sh.rx * 0.7, y: c + 10 + sh.ry - Math.min(26, sh.ry * 0.5) - 2, width: sh.rx * 1.4, height: Math.min(26, sh.ry * 0.5), rx: 8, fill: "#E2E8F0" });
    }
    const tongue = VK.svgEl(svg, "ellipse", { cx: c, cy: sh.tongue === "between" ? c + 12 : sh.tongue === "back" ? c + 30 : c + 10 + sh.ry * 0.5, rx: sh.tongue === "between" ? sh.rx * 0.5 : sh.rx * 0.6, ry: sh.tongue === "between" ? 18 : 22, fill: "#F472B6" });
    // airflow / voice: rings that expand out of the mouth while the word plays
    const rings = [0, 1, 2].map(() => VK.svgEl(svg, "ellipse", { cx: c, cy: c + 10, rx: sh.rx + 50, ry: sh.ry + 44, fill: "none", stroke: X.cool, "stroke-width": 6, opacity: 0 }));
    const mlab = VK.pill(X, X.root, { teeth: X.label("tongue between teeth", "زبان بین دندان‌ها"), round: X.label("round lips", "لب‌ها گرد"), wide: X.label("wide smile", "لب‌ها کشیده"), open: X.label("open jaw", "دهان باز"), lips: X.label("lips together", "لب‌ها روی هم") }[mouth] || mouth,
      { size: 28, bg: "rgba(255,255,255,.1)", color: "#fff", style: { position: "absolute", top: (210 + D + 26) + "px", left: (dx + D / 2) + "px", border: "2px solid rgba(255,255,255,.16)" } });
    // word + sound (start side)
    const col = VK.div(X.root, { position: "absolute", top: "190px", [X.start]: "120px", width: "1060px", display: "flex", flexDirection: "column", gap: "22px", alignItems: X.fa ? "flex-start" : "flex-start" });
    const top = VK.div(col, { display: "flex", alignItems: "center", gap: "30px", direction: "ltr", alignSelf: X.fa ? "flex-start" : "flex-start" });
    let badge = null;
    if (s.sound) {
      badge = VK.div(top, { padding: "10px 26px", borderRadius: "22px", background: X.accent, color: "#0B0F17", font: `700 70px/1.15 ${K.IPA}`, boxShadow: `0 0 40px ${X.accent}55` });
      badge.textContent = `/${String(s.sound).replace(/^\/|\/$/g, "")}/`;
    }
    const word = K.en(X, top, s.word || "", { font: `900 170px/1 ${K.EN_D}`, color: "#fff", whiteSpace: "nowrap" }, "t-hero");
    A.field && A.field("word", word);
    VK.fit(word, { maxW: s.sound ? 760 : 1040, min: 70 });
    const marks = [...word.querySelectorAll(".ck-acc")];
    marks.forEach((m) => Object.assign(m.style, { position: "relative", display: "inline-block", borderBottom: `10px solid ${X.accent}` }));
    let ipa = null;
    if (s.ipa) ipa = K.ipa(X, col, s.ipa, { fontSize: "50px", color: "#CBD5E1", textAlign: X.fa ? "right" : "left", alignSelf: "stretch" });
    // waveform
    const N = 56, WW = 1040, WH = 150;
    const wf = VK.div(col, { position: "relative", width: WW + "px", height: WH + "px", direction: "ltr", marginTop: "6px" });
    const rnd = VK.rng("wave:" + (s.word || ""));
    const wbars = Array.from({ length: N }, (_, i) => {
      const env = Math.sin(Math.PI * (i + 0.5) / N) ** 0.6;
      const h = Math.max(0.12, env * (0.35 + 0.65 * rnd()));
      const b = VK.div(wf, { position: "absolute", left: (i * WW / N + 3) + "px", top: ((1 - h) * WH / 2) + "px", width: (WW / N - 7) + "px", height: (h * WH) + "px", borderRadius: "6px", background: "rgba(255,255,255,.2)", transformOrigin: "50% 50%" });
      return { b, h };
    });
    const head = VK.div(wf, { position: "absolute", top: "-10px", bottom: "-10px", width: "4px", left: "0", background: "#fff", borderRadius: "2px", boxShadow: `0 0 16px ${X.accent}`, opacity: "0" });
    // tip card
    const tip = VK.div(col, { marginTop: "10px", width: "100%", display: "flex", flexDirection: "column", gap: "16px", padding: "26px 34px", borderRadius: "26px", background: "rgba(255,255,255,.07)", border: "2px solid rgba(255,255,255,.12)" });
    K.kicker(X, tip, X.label("Tip", "نکتهٔ تلفظ"), X.cool);
    const tt = K.auto(X, tip, s.tip_fa || "", { font: `700 ${X.fa ? 42 : 38}px/1.5 ${X.fa ? K.FA : K.EN}`, color: "#fff" }, "t-body");
    VK.fit(tt, { maxH: 130, min: 28 });
    let wrong = null;
    if (s.wrong_fa) {
      wrong = VK.div(tip, { display: "flex", alignItems: "center", gap: "14px", alignSelf: "flex-start", padding: "10px 22px", borderRadius: "16px", background: `${X.danger}26`, border: `2px solid ${X.danger}66` });
      const x = VK.div(wrong, { font: "900 30px/1 Inter, sans-serif", color: X.danger }); x.textContent = "✗";
      K.auto(X, wrong, s.wrong_fa, { font: `600 32px/1.3 ${X.fa ? K.FA : K.EN}`, color: "#FECACA" });
    }
    const tW = 0.35;
    const tF = Math.max(1.2, X.at(s.focus_at, 1.4) || 0), play = 1.3;
    const tTip = tF + play + 0.2;
    X.cue(tW, "pop", "word"); X.cue(tF, "riser-cinematic", "play"); X.cue(tF + play, "ding", "sound"); X.cue(tTip, "swish", "tip");
    X.hold(Math.max(X.clock.end + 0.4, tTip + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      const du = VK.tw(t, 0.2, 0.8, "outBack");
      VK.set(disc, { o: E.smooth((t - 0.2) / 0.25), s: 0.7 + 0.3 * du });
      const talk = t >= tF && t <= tF + play;
      const open = talk ? 1 + 0.08 * Math.sin((t - tF) * 18) : 1;
      svg.style.transform = `scale(1,${open.toFixed(4)})`; svg.style.transformOrigin = "50% 50%";
      tongue.setAttribute("transform", `translate(0 ${(talk ? Math.sin((t - tF) * 14) * 3 : 0).toFixed(2)})`);
      rings.forEach((r, i) => {
        const ph = ((t - tF) / 0.9 + i / 3) % 1;
        const live = t >= tF && t <= tF + play + 0.6;
        r.setAttribute("opacity", (live ? (1 - ph) * 0.8 : 0).toFixed(3));
        r.setAttribute("transform", `translate(${c} ${c + 10}) scale(${(1 + ph * 0.55).toFixed(4)}) translate(${-c} ${-(c + 10)})`);
      });
      VK.rise(mlab, t, 0.6, { dist: 14, dur: 0.45, blur: 0 }); mlab.style.translate = "-50% 0";
      const wu = VK.tw(t, tW, 0.55, "outBack");
      VK.set(top, { o: E.smooth((t - tW) / 0.2), y: (1 - wu) * 50, s: 0.85 + 0.15 * wu });
      marks.forEach((m) => { m.style.borderBottomColor = X.accent; m.style.textShadow = `0 0 ${(40 * VK.pulse(t, tF + play * 0.15, 0.1, 0.9)).toFixed(1)}px ${X.accent}`; });
      if (badge) badge.style.transform = `scale(${(1 + 0.12 * VK.pulse(t, tF + play * 0.15, 0.08, 0.6)).toFixed(4)})`;
      if (ipa) VK.wipe(ipa, t, tW + 0.4, 0.6, "ltr");
      const ph = VK.clamp((t - tF) / play, 0, 1);
      head.style.opacity = (t >= tF - 0.1 && t <= tF + play + 0.3 ? 1 - E.smooth((t - tF - play) / 0.3) : 0).toFixed(3);
      head.style.transform = `translateX(${(ph * WW).toFixed(1)}px)`;
      wbars.forEach((w, i) => {
        const x = (i + 0.5) / N;
        const on = ph >= x;
        const bump = talk ? 1 + 0.35 * Math.max(0, 1 - Math.abs(ph - x) * 12) : 1;
        const appear = VK.tw(t, tW + 0.3 + i * 0.008, 0.4, "outCubic");
        w.b.style.transform = `scaleY(${(appear * bump).toFixed(4)})`;
        w.b.style.background = on ? X.accent : "rgba(255,255,255,.2)";
      });
      VK.rise(tip, t, tTip, { dist: 24, dur: 0.6 });
      if (wrong) VK.rise(wrong, t, tTip + 0.5, { dist: 12, dur: 0.45, ease: "outBack" });
    });
  },
});
})();
