/* ec_mistake_fix — English Convey "glow": a common learner mistake gets corrected on screen (viral-v2 family).
   The wrong sentence lands on a card with its ~wrong part~ in red, a red ✗ slams with a shake; on `fix_at` the wrong
   line lifts away struck through, the card turns green, the right sentence rises with its *fixed part* glowing, the
   ✗ becomes a ✓ with a confetti burst, and a one-line Persian "why" settles underneath.
   Fields: wrong*, right*, explain_fa, label, eyebrow, fix_at, image. Pure function of t. */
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
  name: "ec_mistake_fix",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.explain_fa, s.label, s.say], name: "ec_mistake_fix" });
    const plate = K.plate(X, s.image, { orb: X.danger, orb2: X.good });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Fix it", "English Convey · اصلاحش کن"));
    const lab = VK.pill(X, X.root, s.label || X.label("COMMON MISTAKE", "اشتباه رایج"), { size: X.fa ? 36 : 30, bg: X.danger, color: "#fff", style: { position: "absolute", top: "170px", left: "50%" } });
    const labTxt = lab.innerHTML;
    // the wrong line that lifts away (above the card)
    const ghost = K.en(X, X.root, "", { position: "absolute", left: "300px", right: "300px", top: "300px", textAlign: "center", font: `700 48px/1.3 ${K.EN_D}`, color: "rgba(248,250,252,.55)", opacity: "0" });
    const gs = VK.div(ghost, { backgroundImage: `linear-gradient(${X.danger}, ${X.danger})`, backgroundRepeat: "no-repeat", backgroundPosition: "0 55%", backgroundSize: "0% 5px" }, "", "span");
    gs.innerHTML = K.markEN(X, s.wrong || "");
    const card = K.glass(X.root, { left: "250px", right: "250px", top: "400px", height: "300px", display: "flex", alignItems: "center", justifyContent: "center", padding: "30px 120px", overflow: "visible" });
    const edge = VK.div(card, { position: "absolute", inset: "-2px", borderRadius: "34px", border: `4px solid ${X.danger}`, pointerEvents: "none" });
    const wrong = K.en(X, card, s.wrong || "", { position: "absolute", left: "120px", right: "120px", textAlign: "center", font: `800 82px/1.25 ${K.EN_D}`, color: "#fff" }, "t-hero");
    wrong.querySelectorAll(".ck-dng").forEach((b) => Object.assign(b.style, { background: `${X.danger}33`, borderRadius: "12px", padding: "0 .12em", boxShadow: `inset 0 -6px 0 ${X.danger}` }));
    VK.fit(wrong, { maxH: 240, min: 44 });
    const right = K.en(X, card, s.right || "", { position: "absolute", left: "120px", right: "120px", textAlign: "center", font: `800 82px/1.25 ${K.EN_D}`, color: "#fff", opacity: "0" }, "t-hero");
    const fixes = [...right.querySelectorAll(".ck-acc")];
    fixes.forEach((b) => Object.assign(b.style, { color: "#fff", background: X.good, borderRadius: "14px", padding: "0 .16em", boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }));
    VK.fit(right, { maxH: 240, min: 44 });
    A.field && A.field("right", right);
    const cross = K.mark(X, card, "cross", { size: 128, style: { top: "-56px", [X.end]: "-48px" } });
    const check = K.mark(X, card, "check", { size: 128, style: { top: "-56px", [X.end]: "-48px" } });
    const burst = K.burst(X, card, { x: X.fa ? 16 : 1420 - 16, y: 8, key: "mfix:" + (s.right || "") });
    let why = null;
    if (s.explain_fa) {
      why = VK.div(X.root, { position: "absolute", left: "300px", right: "300px", top: "760px", display: "flex", flexDirection: "column", alignItems: "center", gap: "12px" });
      K.kicker(X, why, X.label("Why?", "چرا؟"), X.accent);
      const w = K.auto(X, why, s.explain_fa, { font: `600 ${X.fa ? 44 : 40}px/1.5 ${X.fa ? K.FA : K.EN}`, color: "#E2E8F0", textAlign: "center" }, "t-body");
      VK.fit(w, { maxH: 140, min: 30 });
    }
    const t0 = 0.3, tX = 1.0;
    const tF = Math.max(tX + 1.0, X.at(s.fix_at, Math.max(2.4, X.clock.end * 0.45)) || 0);
    X.cue(t0, "card", "card"); X.cue(tX, "stamp-thud", "wrong"); X.cue(tF, "whoosh", "fix"); X.cue(tF + 0.3, "success-chord", "fixed");
    if (why) X.cue(tF + 0.8, "pop", "why");
    X.hold(Math.max(X.clock.end + 0.4, tF + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      const fx = VK.tw(t, tF, 0.5, "outCubic");
      VK.rise(lab, t, 0.1, { dist: -16, dur: 0.45, blur: 0, ease: "outBack" }); lab.style.translate = "-50% 0";
      lab.style.background = fx > 0.5 ? X.good : X.danger;
      const labNew = s.label_fixed || X.label("NATIVE VERSION", "شکل درست");
      if (fx > 0.5 && lab.dataset.st !== "1") { lab.textContent = labNew; lab.dataset.st = "1"; } else if (fx <= 0.5 && lab.dataset.st === "1") { lab.innerHTML = labTxt; lab.dataset.st = "0"; }
      const cu = VK.tw(t, t0, 0.6, "outQuint");
      VK.set(card, { o: E.smooth((t - t0) / 0.25), y: (1 - cu) * 40, s: 0.96 + 0.04 * cu });
      const sh = VK.shake(t, tX + 0.15, 0.35, 14, "mfix");
      card.style.translate = `${sh.x.toFixed(1)}px ${sh.y.toFixed(1)}px`;
      edge.style.borderColor = fx > 0.5 ? X.good : X.danger;
      edge.style.boxShadow = fx > 0.5 ? `0 0 ${(20 + 40 * VK.pulse(t, tF + 0.3, 0.1, 1)).toFixed(1)}px ${X.good}88` : `0 0 ${(14 + 30 * VK.pulse(t, tX, 0.05, 0.8)).toFixed(1)}px ${X.danger}66`;
      // wrong → lifts into the ghost line
      VK.set(wrong, { o: 1 - fx, y: -60 * fx, s: 1 - 0.1 * fx, blur: 6 * fx });
      VK.set(ghost, { o: 0.9 * E.smooth((t - tF - 0.15) / 0.3), y: (1 - VK.tw(t, tF, 0.6, "outQuint")) * 60 });
      gs.style.backgroundSize = `${(100 * VK.tw(t, tF + 0.35, 0.4, "outCubic")).toFixed(1)}% 5px`;
      const ru = VK.tw(t, tF + 0.15, 0.6, "outBack");
      VK.set(right, { o: E.smooth((t - tF - 0.15) / 0.25), y: (1 - ru) * 50, s: 0.94 + 0.06 * ru });
      fixes.forEach((b) => { b.style.boxShadow = `0 0 ${(30 * VK.pulse(t, tF + 0.5, 0.1, 1.0)).toFixed(1)}px ${X.good}`; });
      cross.update(t, tX);
      if (t >= tF) { const k = 1 - VK.tw(t, tF, 0.25, "outCubic"); cross.style.opacity = k.toFixed(3); cross.style.transform = `scale(${k.toFixed(3)}) rotate(${(90 * (1 - k)).toFixed(1)}deg)`; }
      check.update(t, tF + 0.2);
      burst.update(t, tF + 0.3);
      if (why) VK.rise(why, t, tF + 0.8, { dist: 20, dur: 0.6 });
    });
  },
});
})();
