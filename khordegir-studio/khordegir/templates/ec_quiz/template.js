/* ec_quiz — English Convey "glow": a mini quiz with countdown and reveal (viral-v2 family). The question builds word by
   word, the English options pop in as lettered cards, a big ring counts down 3-2-1 with beeps (pause-and-guess), then
   the right card fills green with a ✓, the others dim with a small shake, an "+XP" chip bursts out of the ring and a
   one-line Persian explanation settles.
   Fields: question*, options* (2–4, English), answer* (1-based), explain_fa, guess_seconds (0–6, default 3), reveal_at,
   xp (default 10), eyebrow, image. Pure function of t. */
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
  name: "ec_quiz",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const opts = VK.items(s.options).slice(0, 4);
    const X = VK.ctx(s, A, { texts: [s.question, s.explain_fa, s.say], name: "ec_quiz" });
    const ans = VK.clamp(Number(s.answer) || 1, 1, Math.max(1, opts.length));
    const plate = K.plate(X, s.image, { orb: X.accent, orb2: X.good });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Quick quiz", "English Convey · کوییز"));
    const q = VK.div(X.root, { position: "absolute", top: "160px", left: "200px", right: "200px", textAlign: "center", font: `900 ${K.hasFa(s.question) ? 64 : 60}px/1.32 ${K.hasFa(s.question) ? K.FA : K.EN_D}`, color: "#fff", direction: K.hasFa(s.question) ? "rtl" : "ltr" }, "t-hero");
    const qw = K.hasFa(s.question) ? K.wordsFA(X, q, s.question || "") : K.wordsEN(X, q, s.question || "");
    VK.fit(q, { maxH: 190, min: 40 });
    // options: 2×2 grid (always LTR: they are English answers, A–D)
    const grid = VK.div(X.root, { position: "absolute", top: "390px", left: "190px", right: "190px", display: "grid", gridTemplateColumns: opts.length > 2 ? "1fr 1fr" : `repeat(${opts.length}, 1fr)`, gap: "28px 34px", direction: "ltr" });
    const L = ["A", "B", "C", "D"];
    const cards = opts.map((o, i) => {
      const c = VK.div(grid, { position: "relative", height: "138px", borderRadius: "28px", background: "rgba(14,19,32,.78)", border: "3px solid rgba(255,255,255,.14)", display: "flex", alignItems: "center", gap: "26px", padding: "0 34px", overflow: "hidden" });
      const fill = VK.div(c, { position: "absolute", inset: "0", background: X.good, transformOrigin: "0 50%", transform: "scaleX(0)", opacity: ".92" });
      const b = VK.div(c, { position: "relative", flexShrink: "0", width: "78px", height: "78px", borderRadius: "20px", background: X.accent, color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 42px/1 ${K.EN_D}` });
      b.textContent = L[i];
      const tx = K.en(X, c, o.text || "", { position: "relative", flex: "1", font: `800 44px/1.2 ${K.EN_D}`, color: "#fff", whiteSpace: "nowrap" });
      VK.fit(tx, { maxW: opts.length > 2 ? 560 : 1300 / opts.length, min: 26 });
      return { c, fill, b, tx, right: i + 1 === ans };
    });
    // countdown ring
    const ring = VK.ring(X, X.root, { size: 170, stroke: 14, color: X.accent });
    Object.assign(ring.style, { left: "875px", top: opts.length > 2 ? "735px" : "590px", opacity: "0" });
    const xp = VK.pill(X, X.root, `+${VK.digits(String(Number(s.xp) || 10), X.dir)} XP`, { size: 44, bg: X.good, color: "#fff", style: { position: "absolute", left: "960px", top: opts.length > 2 ? "765px" : "620px", opacity: "0", boxShadow: `0 0 50px ${X.good}88`, direction: "ltr" } });
    const burst = K.burst(X, X.root, { x: 960, y: (opts.length > 2 ? 820 : 675), key: "quiz:" + (s.question || ""), n: 22 });
    let expl = null;
    if (s.explain_fa) {
      expl = K.auto(X, X.root, s.explain_fa, { position: "absolute", left: "260px", right: "260px", top: opts.length > 2 ? "905px" : "780px", textAlign: "center", font: `600 ${X.fa ? 40 : 38}px/1.45 ${X.fa ? K.FA : K.EN}`, color: "#E2E8F0" }, "t-body");
      VK.fit(expl, { maxH: 120, min: 28 });
    }
    // timing
    const tw = VK.wordTimes(X, qw, 0.35, 0.11).map((t) => Math.min(t, 3.0));
    const tQ = (tw[tw.length - 1] || 0.4) + 0.25;
    const tO = cards.map((_, i) => tQ + 0.1 + i * 0.15);
    const guess = VK.clamp(Number(s.guess_seconds ?? 3), 0, 6);
    const tG = (tO[tO.length - 1] || tQ) + 0.5;
    const tR = Math.max(tG + guess, X.clock.t(s.reveal_at, 0, tG) || 0);
    tO.forEach((t) => X.cue(t, "pop", "option"));
    for (let k = 0; k < Math.ceil(guess); k += 1) X.cue(tR - Math.ceil(guess) + k, "countdown-beep", "guess");
    X.cue(tR, "success-chord", "answer"); X.cue(tR + 0.35, "cash-ding", "xp");
    X.hold(Math.max(X.clock.end + 0.4, tR + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      qw.forEach((w, i) => VK.rise(w.el, t, tw[i], { dist: 30, dur: 0.45, ease: "outBack", blur: 6 }));
      const v = VK.tw(t, tR, 0.45, "outExpo");
      cards.forEach((c, i) => {
        const u = VK.tw(t, tO[i], 0.55, "outBack");
        let o = E.smooth((t - tO[i]) / 0.2);
        if (!c.right) o *= 1 - 0.6 * v;
        const sh = !c.right ? VK.shake(t, tR + 0.05, 0.3, 6, "q" + i) : { x: 0, y: 0 };
        VK.set(c.c, { o, x: sh.x, y: (1 - u) * 50, s: (0.9 + 0.1 * u) * (c.right ? 1 + 0.05 * VK.pulse(t, tR + 0.1, 0.06, 0.8) : 1) });
        c.fill.style.transform = `scaleX(${(c.right ? v : 0).toFixed(4)})`;
        if (c.right) { c.c.style.borderColor = t >= tR ? X.good : "rgba(255,255,255,.14)"; c.b.textContent = t >= tR ? "✓" : L[i]; c.b.style.background = t >= tR ? "#fff" : X.accent; c.b.style.color = t >= tR ? X.good : "#0B0F17"; }
      });
      const inG = guess > 0 && t >= tG - 0.2 && t < tR + 0.2;
      ring.style.opacity = (inG ? Math.min(E.smooth((t - tG + 0.2) / 0.2), 1 - E.smooth((t - tR) / 0.2)) : 0).toFixed(3);
      if (guess > 0) ring.set(1 - VK.clamp((t - tG) / Math.max(0.1, tR - tG), 0, 1), VK.digits(String(Math.max(1, Math.ceil(tR - t))), X.dir));
      ring.style.transform = `scale(${(1 + 0.1 * (inG ? VK.pulse(t, tR - Math.ceil(Math.max(0, tR - t)), 0.02, 0.3) : 0)).toFixed(3)})`;
      const xu = VK.tw(t, tR + 0.3, 0.5, "outBack");
      xp.style.opacity = E.smooth((t - tR - 0.3) / 0.12).toFixed(3);
      xp.style.transform = `translate(-50%, ${((1 - xu) * 30 - 10 * Math.max(0, Math.min(1, (t - tR - 1.6)))).toFixed(1)}px) scale(${(0.4 + 0.6 * xu).toFixed(3)})`;
      burst.update(t, tR + 0.3);
      if (expl) VK.rise(expl, t, tR + 0.7, { dist: 20, dur: 0.55 });
    });
  },
});
})();
