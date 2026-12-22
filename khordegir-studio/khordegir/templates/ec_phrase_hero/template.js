/* ec_phrase_hero — English Convey "glow": the phrase of the lesson as a hero card (viral-v2 family). The English
   phrase pops in word by word on the narration, the IPA line types in under it, the syllables land as chips with
   stress dots (big accent dot = stressed), a ball bounces across them on `stress_at` (the stressed syllable jumps
   and rings), then the natural Persian meaning wipes in right-to-left on `meaning_at`.
   Fields: phrase*, ipa, syllables ("break · the · ICE"), meaning_fa, pos, level, eyebrow, stress_at, meaning_at, image.
   Pure function of t. */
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
  name: "ec_phrase_hero",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.meaning_fa, s.say], name: "ec_phrase_hero" });
    const plate = K.plate(X, s.image);
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Phrase", "English Convey · عبارت درس"));
    let lvl = null;
    if (s.level) {
      lvl = VK.pill(X, X.root, String(s.level), { size: 28, bg: "transparent", color: X.accent, style: { position: "absolute", top: "70px", [X.end]: "96px", border: `3px solid ${X.accent}`, fontFamily: K.EN, direction: "ltr" } });
    }
    const col = VK.div(X.root, { position: "absolute", left: "120px", right: "120px", top: s.meaning_fa ? "190px" : "250px", display: "flex", flexDirection: "column", alignItems: "center" });
    let pos = null;
    if (s.pos) {
      pos = VK.div(col, { padding: "10px 24px", borderRadius: "14px", background: "rgba(255,255,255,.08)", border: "2px solid rgba(255,255,255,.14)", font: `700 30px/1.1 ${K.FA}`, color: "rgba(248,250,252,.86)", marginBottom: "22px" });
      K.auto(X, pos, s.pos, { textAlign: "center", fontWeight: "700" });
    }
    const ph = K.en(X, col, "", { font: `900 150px/1.08 ${K.EN_D}`, color: "#fff", textAlign: "center", whiteSpace: "nowrap", letterSpacing: "-.01em", textShadow: "0 10px 40px rgba(0,0,0,.45)" }, "t-hero");
    A.field && A.field("phrase", ph);
    const words = K.wordsEN(X, ph, s.phrase || "", { gap: "0.24em" });
    VK.fit(ph, { maxW: 1640, min: 72 });
    let ipa = null;
    if (s.ipa) { ipa = K.ipa(X, col, s.ipa, { marginTop: "18px", fontSize: "48px", color: "rgba(226,232,240,.82)", textAlign: "center" }); ipa.classList.add("t-caption"); }

    // syllables: chips with stress dots + a bouncing ball
    const syl = K.syllables(s.syllables || "");
    const row = VK.div(col, { marginTop: syl.length ? "104px" : "0", display: "flex", gap: "18px", justifyContent: "center", direction: "ltr", position: "relative" });
    const chips = syl.map((x) => {
      const c = VK.div(row, { position: "relative", padding: "18px 30px 16px", borderRadius: "22px", minWidth: "96px", textAlign: "center",
        background: x.stress ? `${X.accent}22` : "rgba(255,255,255,.06)", border: `3px solid ${x.stress ? X.accent : "rgba(255,255,255,.14)"}`,
        font: `${x.stress ? 900 : 600} 50px/1 ${K.EN_D}`, color: x.stress ? X.accent : "rgba(248,250,252,.9)", textTransform: x.stress ? "uppercase" : "none" });
      c.textContent = x.t;
      const dot = VK.div(c, { position: "absolute", left: "50%", top: x.stress ? "-34px" : "-26px", width: x.stress ? "24px" : "12px", height: x.stress ? "24px" : "12px",
        marginLeft: x.stress ? "-12px" : "-6px", borderRadius: "50%", background: x.stress ? X.accent : "rgba(248,250,252,.5)", boxShadow: x.stress ? `0 0 22px ${X.accent}` : "none" });
      return { c, dot, stress: x.stress };
    });
    const ball = VK.div(row, { position: "absolute", left: "0", top: "-50px", width: "26px", height: "26px", borderRadius: "50%", background: "#fff", boxShadow: `0 0 20px ${X.accent}`, opacity: "0" });

    let mean = null, kick = null;
    if (s.meaning_fa) {
      const wrap = VK.div(X.root, { position: "absolute", left: "160px", right: "160px", bottom: "86px", display: "flex", justifyContent: "center" });
      mean = K.glass(wrap, { position: "relative", minWidth: "900px", maxWidth: "1500px", padding: "28px 64px 32px", display: "flex", flexDirection: "column", gap: "8px", alignItems: "flex-start" });
      VK.div(mean, { position: "absolute", top: "26px", bottom: "26px", [X.start]: "0", width: "8px", borderRadius: "4px", background: X.good });
      kick = K.kicker(X, mean, X.label("Natural meaning", "یعنی…"), X.good);
      const mt = K.auto(X, mean, s.meaning_fa, { font: `800 ${X.fa ? 52 : 48}px/1.45 ${X.fa ? K.FA : K.EN}`, color: "#fff", maxWidth: "1370px" }, "t-body");
      A.field && A.field("meaning_fa", mt);
      VK.fit(mt, { maxH: 160, min: 34 });
    }

    // timing
    const tw = K.times(X, words, 0.35, 0.2, 2.4);
    const tP = (tw[tw.length - 1] || 0.4) + 0.3;
    const tI = tP + 0.1, tC = tI + 0.35;
    const hop = 0.34;
    const tB = Math.max(tC + 0.25 + chips.length * 0.07, X.at(s.stress_at, tC + 0.6) || 0);
    const tBend = tB + chips.length * hop;
    const tM = Math.max(tBend + 0.2, X.at(s.meaning_at, tBend + 0.35) || 0);
    tw.forEach((t, i) => { if (i < 6) X.cue(t, "pop", "word"); });
    if (ipa) X.cue(tI, "typewriter-key", "ipa");
    chips.forEach((c, i) => { if (c.stress) X.cue(tB + i * hop + hop * 0.92, "ding", "stress"); });
    if (mean) X.cue(tM, "swish", "meaning");
    X.hold(Math.max(X.clock.end + 0.4, tM + 2.2));

    // chip centres (for the ball), measured once at build in row coordinates
    const cx = chips.map((c) => c.c.offsetLeft + c.c.offsetWidth / 2);
    X.seek((t) => {
      plate.update(t); tag.update(t);
      if (lvl) VK.rise(lvl, t, 0.15, { dist: -18, dur: 0.5, blur: 0, ease: "outBack" });
      if (pos) VK.rise(pos, t, 0.15, { dist: 16, dur: 0.5 });
      words.forEach((w, i) => {
        const u = VK.tw(t, tw[i], 0.5, "outBack");
        VK.set(w.el, { o: E.smooth((t - tw[i]) / 0.18), y: (1 - u) * 60, s: 0.6 + 0.4 * u, blur: (1 - VK.tw(t, tw[i], 0.3)) * 10 });
      });
      ph.style.transform = `scale(${(1 + 0.012 * Math.sin(Math.max(0, t - tP) * 1.3)).toFixed(4)})`;
      if (ipa) { VK.wipe(ipa, t, tI, 0.7, "ltr", "outCubic"); }
      chips.forEach((c, i) => {
        const t0 = tC + i * 0.07;
        const u = VK.tw(t, t0, 0.5, "outBack");
        // bounce: the ball lands on chip i at tB + (i + 1) * hop
        const land = tB + (i + 1) * hop - hop * 0.08;
        const sq = VK.pulse(t, land, 0.04, c.stress ? 0.5 : 0.25);
        const k = c.stress ? 0.22 : 0.06;
        c.c.style.opacity = E.smooth((t - t0) / 0.2).toFixed(3);
        c.c.style.transform = `translate3d(0,${((1 - u) * 40 + sq * (c.stress ? -18 : 6)).toFixed(1)}px,0) scale(${(0.8 + 0.2 * u + sq * k).toFixed(4)})`;
        c.dot.style.transform = `scale(${(1 + sq * (c.stress ? 0.9 : 0.4)).toFixed(3)})`;
        if (c.stress) c.c.style.boxShadow = `0 0 ${(10 + 40 * sq).toFixed(1)}px ${X.accent}${t > land ? "88" : "33"}`;
      });
      if (chips.length) {
        const k = (t - tB) / hop;
        const on = t >= tB && t <= tBend + 0.25;
        ball.style.opacity = (on ? Math.min(E.smooth((t - tB) / 0.12), 1 - E.smooth((t - tBend) / 0.25)) : 0).toFixed(3);
        const i = VK.clamp(Math.floor(k), 0, chips.length - 1), f = VK.clamp(k - Math.floor(k), 0, 1);
        const xa = i === 0 && k < 1 ? cx[0] - 70 : cx[Math.max(0, i - 1)], xb = cx[i];
        const x = VK.lerp(k < 1 ? cx[0] - 70 : xa, xb, f);
        const hgt = chips[i] && chips[i].stress ? 58 : 34;
        const y = -Math.sin(f * Math.PI) * hgt;
        ball.style.transform = `translate3d(${(Math.min(x, cx[cx.length - 1]) - 13).toFixed(1)}px,${(y + (k > chips.length ? 0 : 0)).toFixed(1)}px,0)`;
      }
      if (mean) {
        const u = VK.tw(t, tM, 0.7, "outQuint");
        VK.set(mean, { o: E.smooth((t - tM) / 0.25), y: (1 - u) * 50, s: 0.97 + 0.03 * u });
        [...mean.children].slice(1).forEach((ch, j) => { if (j === 1) VK.wipe(ch, t, tM + 0.15, 0.8, X.dir); });
        if (kick) VK.rise(kick, t, tM + 0.05, { dist: 10, dur: 0.4, blur: 0 });
      }
    });
  },
});
})();
