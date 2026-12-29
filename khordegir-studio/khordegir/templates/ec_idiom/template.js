/* ec_idiom — English Convey "glow": an idiom card, literal vs real meaning (viral-v2 family). The illustration drops in
   as a tilted print (or a drawn placeholder when there is no image), the idiom wipes in, the word-for-word Persian
   translation appears with a "?" badge — then on `meaning_at` it is struck and dimmed and the real meaning stamps in
   green with a ✓. An optional example sentence (EN + FA) closes the card.
   Fields: idiom*, literal_fa*, meaning_fa*, image, example_en, example_fa, eyebrow, meaning_at. Pure function of t. */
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
  name: "ec_idiom",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.literal_fa, s.meaning_fa, s.say], name: "ec_idiom" });
    const plate = K.plate(X, null, { orb: X.accent });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Idiom", "English Convey · اصطلاح"));
    // illustration slot (end side)
    const PW = 600, PH = 700, px = X.fa ? 130 : 1920 - 130 - PW;
    const pic = VK.div(X.root, { position: "absolute", left: px + "px", top: "200px", width: PW + "px", height: PH + "px", background: "#fff", padding: "18px 18px 86px", borderRadius: "10px",
      boxShadow: "0 40px 90px rgba(0,0,0,.55)", transformOrigin: "50% 0" });
    const inner = VK.div(pic, { position: "relative", width: "100%", height: "100%", overflow: "hidden", borderRadius: "4px", background: `linear-gradient(150deg, #1E293B, #0F172A)` });
    let im = null;
    if (s.image) im = VK.img(inner, X.res(s.image), { transformOrigin: "50% 50%" });
    else {
      const q = VK.div(inner, { position: "absolute", inset: "0", display: "flex", alignItems: "center", justifyContent: "center", font: `900 300px/1 ${K.EN_D}`, color: X.accent, opacity: ".9" });
      q.textContent = "“”";
      VK.div(inner, { position: "absolute", inset: "24px", border: `4px dashed ${X.accent}55`, borderRadius: "8px" });
    }
    const cap = K.en(X, pic, s.caption || K.plain(s.idiom || ""), { position: "absolute", left: "18px", right: "18px", bottom: "22px", textAlign: "center", font: `600 italic 34px/1.2 ${K.EN}`, color: "#1F2937", whiteSpace: "nowrap", overflow: "hidden" });
    VK.fit(cap, { maxW: PW - 40, min: 22 });
    // text column (start side)
    const col = VK.div(X.root, { position: "absolute", top: "190px", [X.start]: "110px", width: "1000px", display: "flex", flexDirection: "column", gap: "26px" });
    const idi = K.en(X, col, s.idiom || "", { font: `900 112px/1.08 ${K.EN_D}`, color: "#fff", textAlign: X.fa ? "right" : "left", whiteSpace: "nowrap" }, "t-hero");
    A.field && A.field("idiom", idi);
    VK.fit(idi, { maxW: 1000, min: 56 });
    const row = (label, txt, col0, big) => {
      const r = VK.div(col, { position: "relative", display: "flex", alignItems: "center", gap: "26px", padding: "24px 30px", borderRadius: "26px", background: "rgba(255,255,255,.06)", border: `2px solid ${col0}44` });
      const badge = VK.div(r, { flexShrink: "0", width: "74px", height: "74px", borderRadius: "50%", background: col0, color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 44px/1 ${K.EN_D}` });
      const box = VK.div(r, { display: "flex", flexDirection: "column", gap: "6px", flex: "1" });
      K.kicker(X, box, label, col0, { fontSize: X.fa ? "26px" : "22px" });
      const tx = K.auto(X, box, txt, { font: `${big ? 800 : 600} ${big ? (X.fa ? 50 : 46) : (X.fa ? 42 : 38)}px/1.4 ${X.fa ? K.FA : K.EN}`, color: big ? "#fff" : "#CBD5E1" }, "t-body");
      VK.fit(tx, { maxH: big ? 150 : 120, min: 28 });
      const strike = VK.div(null, { backgroundRepeat: "no-repeat", backgroundPosition: X.fa ? "100% 56%" : "0 56%", backgroundSize: "0% 5px", boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }, "", "span");
      strike.innerHTML = tx.innerHTML; tx.innerHTML = ""; tx.appendChild(strike);
      return { r, badge, tx, strike };
    };
    const lit = row(X.label("Word for word", "ترجمهٔ کلمه‌به‌کلمه"), s.literal_fa || "", "#94A3B8", false);
    lit.badge.textContent = X.fa ? "؟" : "?";
    lit.strike.style.backgroundImage = `linear-gradient(${X.danger}, ${X.danger})`;
    const real = row(X.label("What it really means", "معنی واقعی"), s.meaning_fa || "", X.good, true);
    real.badge.textContent = "✓"; real.badge.style.fontFamily = "Inter, sans-serif"; real.badge.style.color = "#fff";
    A.field && A.field("meaning_fa", real.tx);
    let ex = null;
    if (s.example_en || s.example_fa) {
      ex = VK.div(col, { display: "flex", flexDirection: "column", gap: "8px", [X.fa ? "paddingRight" : "paddingLeft"]: "28px", [X.fa ? "borderRight" : "borderLeft"]: `6px solid ${X.accent}` });
      if (s.example_en) { const e = K.en(X, ex, s.example_en, { font: `600 italic 36px/1.4 ${K.EN}`, color: "#F8FAFC", textAlign: X.fa ? "right" : "left" }, "t-body"); VK.fit(e, { maxH: 104, min: 26 }); }
      if (s.example_fa) K.auto(X, ex, s.example_fa, { font: `500 32px/1.5 ${K.FA}`, color: "#94A3B8" }, "t-caption");
    }
    const tI = 0.35, tL = 1.3;
    const tM = Math.max(tL + 1.2, X.at(s.meaning_at, Math.max(3.0, X.clock.end * 0.5)) || 0);
    X.cue(0.15, "shutter", "picture"); X.cue(tI, "swish", "idiom"); X.cue(tL, "pop", "literal"); X.cue(tM, "stamp-thud", "real meaning"); X.cue(tM + 0.1, "sparkle-magic", "aha");
    X.hold(Math.max(X.clock.end + 0.4, tM + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      const pu = VK.tw(t, 0.15, 0.9, "spring");
      VK.set(pic, { o: E.smooth((t - 0.15) / 0.2), y: (1 - pu) * -120, r: (X.fa ? -4 : 4) + (1 - pu) * 10 * X.sign });
      if (im) { const u = E.inOutCubic(t / 14); im.style.transform = `scale(${(1.06 + 0.06 * u).toFixed(4)})`; }
      VK.wipe(idi, t, tI, 0.7, "ltr", "outQuint");
      VK.rise(lit.r, t, tL, { dist: 30, dur: 0.55 });
      const m = VK.tw(t, tM, 0.45, "outCubic");
      lit.r.style.opacity = (parseFloat(lit.r.style.opacity || "0") * (1 - 0.45 * m)).toFixed(3);
      lit.strike.style.backgroundSize = `${(100 * m).toFixed(1)}% 5px`;
      const ru = VK.tw(t, tM, 0.55, "outBack");
      VK.set(real.r, { o: E.smooth((t - tM) / 0.15), y: (1 - ru) * 40, s: lerpS(ru) });
      real.r.style.boxShadow = `0 0 ${(10 + 46 * VK.pulse(t, tM + 0.1, 0.06, 1.0)).toFixed(1)}px ${X.good}66`;
      real.badge.style.transform = `scale(${(0.3 + 0.7 * VK.tw(t, tM + 0.15, 0.4, "outBack")).toFixed(3)})`;
      if (ex) VK.rise(ex, t, tM + 0.8, { dist: 18, dur: 0.55 });
    });
    function lerpS(u) { return 1.25 - 0.25 * u; }
  },
});
})();
