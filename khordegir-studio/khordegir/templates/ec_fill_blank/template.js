/* ec_fill_blank — English Convey "glow": fill in the blank (viral-v2 family). The sentence lands with an empty slot
   (dashed, blinking caret), the choice chips pop in under it while a timer bar drains (pause-and-guess); on `reveal_at`
   the right chip flies up into the slot and locks in green, the wrong chips fall away struck through, then the Persian
   translation and an optional grammar hint settle.
   Fields: sentence* (answer in [brackets]: "I'm looking forward to [meeting] you."), choices (the right one included),
   translation_fa, hint_fa, guess_seconds (0–6, default 3), reveal_at, eyebrow, image. Pure function of t. */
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
  name: "ec_fill_blank",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.translation_fa, s.hint_fa, s.say], name: "ec_fill_blank" });
    const plate = K.plate(X, s.image, { orb: X.cool, orb2: X.accent });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Fill the gap", "English Convey · جای خالی را پر کن"));
    const raw = String(s.sentence || "");
    const m = raw.match(/\[([^\]]+)\]|_{3,}/);
    const answer = m && m[1] ? m[1].trim() : String(s.answer || "").trim();
    const before = m ? raw.slice(0, m.index) : raw, after = m ? raw.slice(m.index + m[0].length) : "";
    const card = K.glass(X.root, { left: "170px", right: "170px", top: "190px", height: "330px", display: "flex", alignItems: "center", justifyContent: "center", padding: "30px 80px" });
    const line = K.en(X, card, "", { font: `800 80px/1.35 ${K.EN_D}`, color: "#fff", textAlign: "center" }, "t-hero");
    const esc = (x) => K.markEN(X, x);
    line.innerHTML = `${esc(before)}<span class="ck-slot"></span>${esc(after)}`;
    const slot = line.querySelector(".ck-slot");
    Object.assign(slot.style, { display: "inline-block", position: "relative", verticalAlign: "baseline", padding: "0 .2em", margin: "0 .12em", minWidth: "3.2em", textAlign: "center", borderBottom: `7px dashed ${X.accent}`, color: X.good, textShadow: "none" });
    const ansEl = VK.div(slot, { opacity: "0", textShadow: "none" }, "", "span");
    ansEl.textContent = answer || "…";
    const caret = VK.div(slot, { position: "absolute", left: "50%", bottom: "12px", width: "6px", height: "0.9em", background: X.accent, marginLeft: "-3px" });
    VK.fit(line, { maxH: 260, min: 40 });
    A.field && A.field("sentence", line);
    // choices
    const choices = (Array.isArray(s.choices) && s.choices.length ? s.choices : [answer]).map(String).slice(0, 4);
    const row = VK.div(X.root, { position: "absolute", top: "590px", left: "0", right: "0", display: "flex", justifyContent: "center", gap: "30px", direction: "ltr" });
    const chips = choices.map((c) => {
      const el = VK.div(row, { padding: "22px 46px", borderRadius: "999px", background: "rgba(14,19,32,.85)", border: `3px solid rgba(255,255,255,.18)`, font: `800 52px/1 ${K.EN_D}`, color: "#fff", direction: "ltr", position: "relative" });
      el.textContent = c;
      return { el, right: c.trim().toLowerCase() === answer.toLowerCase() };
    });
    const timer = VK.div(X.root, { position: "absolute", top: "730px", left: "560px", right: "560px", height: "12px", borderRadius: "6px", background: "rgba(255,255,255,.1)", overflow: "hidden", opacity: "0" });
    const tf = VK.div(timer, { height: "100%", width: "100%", background: X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    const bottom = VK.div(X.root, { position: "absolute", top: "770px", left: "220px", right: "220px", display: "flex", flexDirection: "column", alignItems: "center", gap: "14px" });
    let tr = null, hint = null;
    if (s.translation_fa) tr = K.auto(X, bottom, s.translation_fa, { font: `700 ${X.fa ? 48 : 44}px/1.45 ${X.fa ? K.FA : K.EN}`, color: "#fff", textAlign: "center" }, "t-body");
    if (s.hint_fa) {
      hint = VK.div(bottom, { display: "flex", alignItems: "center", gap: "16px", padding: "12px 28px", borderRadius: "18px", background: `${X.cool}1f`, border: `2px solid ${X.cool}55` });
      const ic = VK.div(hint, { font: `900 30px/1 ${K.EN_D}`, color: X.cool }); ic.textContent = "i";
      Object.assign(ic.style, { width: "40px", height: "40px", borderRadius: "50%", border: `3px solid ${X.cool}`, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: "0" });
      K.auto(X, hint, s.hint_fa, { font: `600 ${X.fa ? 34 : 32}px/1.4 ${X.fa ? K.FA : K.EN}`, color: "#E0F2FE" });
    }
    // geometry for the flight (stage px), measured once at build (no transforms applied yet)
    const sr = K.rel(slot, X.root);
    const rightChip = chips.find((c) => c.right) || chips[0];
    const cr = K.rel(rightChip.el, X.root);
    const fly = VK.div(X.root, { position: "absolute", left: cr.x + "px", top: cr.y + "px", width: cr.w + "px", height: cr.h + "px", borderRadius: "999px", background: X.good, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center",
      font: `800 52px/1 ${K.EN_D}`, opacity: "0", boxShadow: `0 0 40px ${X.good}88`, zIndex: "5", direction: "ltr" });
    fly.textContent = rightChip.el.textContent;
    const scale = VK.clamp(parseFloat(getComputedStyle(slot).fontSize) / 52, 0.5, 1.6);
    const dx = sr.x + sr.w / 2 - (cr.x + cr.w / 2), dy = sr.y + sr.h / 2 - (cr.y + cr.h / 2);
    const tS = 0.3, tC = 1.0;
    const tCh = chips.map((_, i) => tC + i * 0.14);
    const guess = VK.clamp(Number(s.guess_seconds ?? 3), 0, 6);
    const tG = (tCh[tCh.length - 1] || tC) + 0.5;
    const tR = Math.max(tG + guess, X.clock.t(s.reveal_at, 0, tG) || 0);
    X.cue(tS, "card", "sentence"); tCh.forEach((t) => X.cue(t, "pop", "choice"));
    if (guess) X.cue(tG, "countdown-beep", "think");
    X.cue(tR, "whoosh-whip", "fly"); X.cue(tR + 0.45, "success-chord", "locked");
    X.hold(Math.max(X.clock.end + 0.4, tR + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      const cu = VK.tw(t, tS, 0.6, "outQuint");
      VK.set(card, { o: E.smooth((t - tS) / 0.25), y: (1 - cu) * 40, s: 0.96 + 0.04 * cu });
      const landed = t >= tR + 0.45;
      caret.style.opacity = landed ? "0" : (Math.floor(t * 2.2) % 2 ? 0.15 : 1).toFixed(2);
      ansEl.style.opacity = landed ? "1" : "0"; slot.style.color = X.good;
      slot.style.borderBottom = landed ? `7px solid ${X.good}` : `7px dashed ${X.accent}`;
      slot.style.background = landed ? `${X.good}22` : "transparent";
      slot.style.borderRadius = "12px 12px 0 0";
      chips.forEach((c, i) => {
        const u = VK.tw(t, tCh[i], 0.5, "outBack");
        const v = VK.tw(t, tR, 0.5, "outCubic");
        let o = E.smooth((t - tCh[i]) / 0.2);
        if (c === rightChip) o *= t >= tR ? 0 : 1;
        else o *= 1 - 0.7 * v;
        VK.set(c.el, { o, y: (1 - u) * 40 + (c === rightChip ? 0 : 30 * v), s: 0.85 + 0.15 * u });
        if (c !== rightChip) { c.el.style.textDecoration = t >= tR ? "line-through" : "none"; c.el.style.textDecorationColor = X.danger; c.el.style.textDecorationThickness = "5px"; }
      });
      const fu = VK.tw(t, tR, 0.45, "inOutCubic");
      fly.style.opacity = (t >= tR && t < tR + 0.6 ? 1 - E.smooth((t - tR - 0.45) / 0.15) : 0).toFixed(3);
      fly.style.transform = `translate3d(${(dx * fu).toFixed(1)}px,${(dy * fu - Math.sin(fu * Math.PI) * 80).toFixed(1)}px,0) scale(${VK.lerp(1, scale, fu).toFixed(3)})`;
      const pop = VK.pulse(t, tR + 0.45, 0.04, 0.5);
      slot.style.transform = `scale(${(1 + 0.12 * pop).toFixed(3)})`;
      const inG = guess > 0 && t >= tG - 0.15 && t < tR + 0.2;
      timer.style.opacity = (inG ? Math.min(E.smooth((t - tG + 0.15) / 0.2), 1 - E.smooth((t - tR) / 0.2)) : 0).toFixed(3);
      const tl = guess ? VK.clamp((t - tG) / Math.max(0.1, tR - tG), 0, 1) : 1;
      tf.style.transform = `scaleX(${(1 - tl).toFixed(4)})`; tf.style.background = tl > 0.75 ? X.danger : X.accent;
      if (tr) VK.rise(tr, t, tR + 0.75, { dist: 20, dur: 0.55 });
      if (hint) VK.rise(hint, t, tR + 1.15, { dist: 14, dur: 0.5, ease: "outBack" });
    });
  },
});
})();
