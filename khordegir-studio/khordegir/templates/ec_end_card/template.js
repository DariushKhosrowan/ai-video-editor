/* ec_end_card — English Convey "glow": the phrase of the video, as the closing card (viral-v2 family). A ribbon
   ("Phrase of the video") drops, the phrase lands huge with a glow and a light sweep, the IPA and the Persian meaning
   settle, then the comment CTA pulses on the reading-start side and the next-video card slides in on the other
   side (the end-screen slot).
   Fields: phrase*, meaning_fa*, ipa, cta, next_title, next_image, eyebrow, image. Pure function of t. */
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
  name: "ec_end_card",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.meaning_fa, s.cta, s.next_title, s.say], name: "ec_end_card" });
    const plate = K.plate(X, s.image, { orb: X.accent, orb2: "#A78BFA" });
    const rays = VK.div(X.root, { position: "absolute", left: "960px", top: "330px", width: "1800px", height: "1800px", marginLeft: "-900px", marginTop: "-900px", borderRadius: "50%",
      background: `repeating-conic-gradient(from 0deg, ${X.accent}14 0deg 6deg, transparent 6deg 18deg)`, maskImage: "radial-gradient(circle, #000 0%, transparent 62%)", WebkitMaskImage: "radial-gradient(circle, #000 0%, transparent 62%)", opacity: "0" });
    const rib = VK.div(X.root, { position: "absolute", top: "96px", left: "50%", padding: "14px 46px", background: X.accent, color: "#0B0F17", font: `900 ${X.fa ? 36 : 30}px/1 ${X.fa ? K.FA : K.EN_D}`,
      letterSpacing: X.fa ? "0" : ".14em", textTransform: X.fa ? "none" : "uppercase", clipPath: "polygon(0 0, 100% 0, 96% 50%, 100% 100%, 0 100%, 4% 50%)", whiteSpace: "nowrap" });
    rib.innerHTML = K.markFA(X, s.eyebrow || X.label("Phrase of the video", "عبارت این ویدیو"));
    const ph = K.en(X, X.root, s.phrase || "", { position: "absolute", left: "100px", right: "100px", top: "190px", textAlign: "center", font: `900 160px/1.08 ${K.EN_D}`, color: "#fff", whiteSpace: "nowrap",
      textShadow: `0 0 60px ${X.accent}55, 0 12px 40px rgba(0,0,0,.5)` }, "t-hero");
    A.field && A.field("phrase", ph);
    VK.fit(ph, { maxW: 1720, min: 70 });
    // light sweep clipped to the letters: a twin of the phrase painted with a moving highlight
    const gloss = K.en(X, X.root, K.plain(s.phrase || ""), { position: "absolute", left: "100px", right: "100px", top: "190px", textAlign: "center", font: `900 ${ph.style.fontSize || "160px"}/1.08 ${K.EN_D}`, whiteSpace: "nowrap",
      color: "transparent", backgroundImage: "linear-gradient(105deg, transparent 38%, rgba(255,255,255,.95) 50%, transparent 62%)", backgroundSize: "300% 100%", backgroundRepeat: "no-repeat",
      WebkitBackgroundClip: "text", backgroundClip: "text", pointerEvents: "none", opacity: "0" });
    if (ph.style.fontSize) gloss.style.fontSize = ph.style.fontSize;
    let ipa = null;
    if (s.ipa) ipa = K.ipa(X, X.root, s.ipa, { position: "absolute", left: "0", right: "0", top: "390px", textAlign: "center", fontSize: "48px", color: "#CBD5E1" });
    const mean = K.auto(X, X.root, s.meaning_fa || "", { position: "absolute", left: "260px", right: "260px", top: "470px", textAlign: "center", font: `800 ${X.fa ? 56 : 50}px/1.45 ${X.fa ? K.FA : K.EN}`, color: "#fff" }, "t-body");
    VK.fit(mean, { maxH: 170, min: 34 });
    // CTA (start side) + next video (end side)
    const cta = VK.div(X.root, { position: "absolute", bottom: "110px", [X.start]: "130px", width: "760px", padding: "34px 40px", borderRadius: "30px", background: "#fff", color: "#0B0F17", boxShadow: "0 30px 80px rgba(0,0,0,.45)",
      display: "flex", flexDirection: "column", gap: "12px" });
    const ck = VK.div(cta, { font: `800 ${X.fa ? 28 : 24}px/1 ${X.fa ? K.FA : K.EN}`, color: "#B45309", letterSpacing: X.fa ? "0" : ".14em", textTransform: X.fa ? "none" : "uppercase" });
    ck.innerHTML = K.markFA(X, X.label("Your turn", "نوبت توست"));
    const ct = K.auto(X, cta, s.cta || X.label("Comment one sentence with it ↓", "با این عبارت یک جمله کامنت کن ↓"), { font: `800 ${X.fa ? 44 : 40}px/1.4 ${X.fa ? K.FA : K.EN}`, color: "#0B0F17" });
    ct.querySelectorAll(".ck-lat").forEach((b) => { b.style.color = "#B45309"; });
    VK.fit(ct, { maxH: 130, min: 28 });
    let next = null;
    if (s.next_title || s.next_image) {
      next = VK.div(X.root, { position: "absolute", bottom: "110px", [X.end]: "130px", width: "620px", borderRadius: "26px", overflow: "hidden", background: "#111827", boxShadow: "0 30px 80px rgba(0,0,0,.5)", border: "3px solid rgba(255,255,255,.14)" });
      const th = VK.div(next, { position: "relative", height: "300px", background: `linear-gradient(150deg, #1E293B, #0F172A)` });
      if (s.next_image) VK.img(th, X.res(s.next_image));
      VK.div(th, { position: "absolute", inset: "0", background: "linear-gradient(180deg, transparent 40%, rgba(0,0,0,.75))" });
      const play = VK.div(th, { position: "absolute", left: "50%", top: "50%", width: "110px", height: "110px", margin: "-55px 0 0 -55px", borderRadius: "50%", background: "rgba(255,255,255,.92)", display: "flex", alignItems: "center", justifyContent: "center" });
      VK.div(play, { width: "0", height: "0", borderTop: "24px solid transparent", borderBottom: "24px solid transparent", borderLeft: "38px solid #0B0F17", marginLeft: "10px" });
      const lab = VK.pill(X, th, X.label("NEXT VIDEO", "ویدیوی بعدی"), { size: 24, style: { position: "absolute", top: "18px", [X.start]: "18px" } });
      void lab;
      if (s.next_title) { const nt = K.auto(X, next, s.next_title, { padding: "20px 28px 24px", font: `800 ${X.fa ? 36 : 32}px/1.35 ${X.fa ? K.FA : K.EN_D}`, color: "#fff" }); VK.fit(nt, { maxH: 110, min: 24 }); }
    }
    const tR = 0.15, tP = 0.45, tM = 1.35;
    const tC = Math.max(2.2, Math.min(X.clock.end * 0.55, 4));
    X.cue(tR, "whoosh", "ribbon"); X.cue(tP, "vine-boom", "phrase"); X.cue(tP + 0.6, "sparkle-magic", "shine"); X.cue(tC, "pop", "cta"); if (next) X.cue(tC + 0.35, "whoosh-silk", "next video");
    X.hold(Math.max(X.clock.end + 0.4, tC + 3));
    X.seek((t) => {
      plate.update(t);
      rays.style.opacity = (0.9 * E.smooth((t - tP) / 0.6)).toFixed(3);
      rays.style.transform = `rotate(${(t * 6).toFixed(2)}deg)`;
      const ru = VK.tw(t, tR, 0.5, "outBack");
      rib.style.opacity = E.smooth((t - tR) / 0.15).toFixed(3);
      rib.style.transform = `translate(-50%, ${((1 - ru) * -60).toFixed(1)}px)`;
      const pu = VK.tw(t, tP, 0.28, "inExpo");
      ph.style.opacity = (t >= tP ? 1 : 0).toFixed(2);
      ph.style.transform = `scale(${VK.lerp(1.9, 1, pu).toFixed(4)})`;
      ph.style.textShadow = `0 0 ${(50 + 40 * Math.abs(Math.sin(Math.max(0, t - tP) * 1.6))).toFixed(1)}px ${X.accent}66, 0 12px 40px rgba(0,0,0,.5)`;
      const sh = VK.shake(t, tP + 0.28, 0.35, 14, "endcard");
      X.root.style.translate = `${sh.x.toFixed(1)}px ${sh.y.toFixed(1)}px`;
      const gu = VK.clamp((t - tP - 0.6) / 1.0, 0, 1);
      gloss.style.opacity = (gu > 0 && gu < 1 ? 1 : 0).toFixed(2);
      gloss.style.backgroundPosition = `${(100 - gu * 100).toFixed(1)}% 0`;
      gloss.style.transform = ph.style.transform;
      if (ipa) VK.rise(ipa, t, tP + 0.5, { dist: 14, dur: 0.45, blur: 0 });
      VK.rise(mean, t, tM, { dist: 22, dur: 0.6 });
      const cu = VK.tw(t, tC, 0.6, "outBack");
      VK.set(cta, { o: E.smooth((t - tC) / 0.2), x: (1 - cu) * -80 * X.sign, s: 1 + 0.025 * Math.sin(Math.max(0, t - tC - 0.6) * 5) * (t > tC + 0.6 ? 1 : 0) });
      if (next) { const nu = VK.tw(t, tC + 0.35, 0.7, "outQuint"); VK.set(next, { o: E.smooth((t - tC - 0.35) / 0.2), x: (1 - nu) * 120 * X.sign }); }
    });
  },
});
})();
