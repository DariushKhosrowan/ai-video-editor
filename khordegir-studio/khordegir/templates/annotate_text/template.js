/* annotate_text — hand-drawn annotations on a sentence (viral-v2): the editor "marks up" the screen as the
   narrator talks — a circle around one phrase, a marker highlight sweeping over another, an underline, a strike
   through a wrong word, a box, and an arrow with a hand-written note. Each mark draws on its `at` word.
   Shapes are seeded wobbly SVG paths (same yaml → same wobble). Works for RTL and LTR text.
   Fields: text*, marks* [{phrase, kind: circle|highlight|underline|strike|box|arrow, at, note}], eyebrow, title,
   image, paper (dark|light). Pure function of t. */
Stage.template({
  name: "annotate_text",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("annotate_text needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text], name: "annotate_text" });
    const light = String(s.paper || "dark") === "light";
    const ink = light ? "#16130F" : "#F8FAFC";
    if (light) X.root.style.background = "#EFE8DA"; else VK.backdrop(X, s.image, { dim: 0.84, blur: 12, zoom: [1.04, 1.1] });
    const RED = "#FF3B30";
    let eb = null, ttl = null;
    const head = VK.div(X.root, { position: "absolute", top: "110px", [X.start]: "180px", [X.end]: "180px" });
    if (s.eyebrow) eb = VK.eyebrow(X, head, s.eyebrow);
    if (s.title) { ttl = VK.div(head, { marginTop: "10px", font: `900 60px/1.2 ${X.display}`, color: ink }, "t-h1"); VK.rich(ttl, s.title); }
    const box = VK.div(X.root, { position: "absolute", top: s.title ? "330px" : "260px", [X.start]: "200px", [X.end]: "200px", font: `800 ${X.fa ? 84 : 78}px/1.8 ${X.font}`, color: ink, textAlign: "start" }, "t-hero");
    const marks = (Array.isArray(s.marks) ? s.marks : []).filter((m) => m && m.phrase).slice(0, 6).map((m, i) => Object.assign({ kind: "underline" }, m, { i }));
    // split text into plain segments and mark spans (first occurrence of each phrase, in text order)
    const src = String(s.text || "");
    const hits = [];
    marks.forEach((m) => { const at = src.indexOf(m.phrase); if (at >= 0 && !hits.some((h) => at < h.end && at + m.phrase.length > h.at)) hits.push({ at, end: at + m.phrase.length, m }); });
    hits.sort((a, b) => a.at - b.at);
    let pos = 0;
    hits.forEach((h) => {
      if (h.at > pos) VK.rich(VK.div(box, {}, "", "span"), src.slice(pos, h.at));
      const sp = VK.div(box, { position: "relative", zIndex: "1" }, "vk-mark", "span");
      VK.rich(sp, h.m.phrase); h.m.el = sp; pos = h.end;
    });
    if (pos < src.length) VK.rich(VK.div(box, {}, "", "span"), src.slice(pos));
    VK.fit(box, { maxH: 620, min: 40 });
    { const hb = box.getBoundingClientRect().height * (1920 / ((document.getElementById("stage") || document.body).getBoundingClientRect().width || 1920)); box.style.top = Math.max(s.title ? 330 : 240, Math.round((1080 - hb) / 2 + 30)) + "px"; }
    const svg = VK.svg(X.root, 1920, 1080, { zIndex: "2" });
    const hlLayer = VK.div(X.root, { position: "absolute", inset: "0", zIndex: "0", pointerEvents: "none" });
    box.style.zIndex = "1";
    // measure after layout and build each shape
    const shapes = [];
    hits.forEach((h, i) => {
      const m = h.m, rects = [...m.el.getClientRects()].map((r) => { const st = document.getElementById("stage") || document.body; const sr = st.getBoundingClientRect(), k = 1920 / (sr.width || 1920); return { x: (r.left - sr.left) * k, y: (r.top - sr.top) * k, w: r.width * k, h: r.height * k }; }).filter((r) => r.w > 2);
      if (!rects.length) return;
      const bb = rects.reduce((a, r) => ({ x: Math.min(a.x, r.x), y: Math.min(a.y, r.y), x2: Math.max(a.x2, r.x + r.w), y2: Math.max(a.y2, r.y + r.h) }), { x: 1e9, y: 1e9, x2: -1e9, y2: -1e9 });
      const b = { x: bb.x, y: bb.y + 14, w: bb.x2 - bb.x, h: bb.y2 - bb.y - 28 };
      const key = `${s._seed || ""}:${m.phrase}:${i}`;
      const col = m.kind === "strike" ? RED : (m.color ? A.color(m.color) : m.kind === "circle" || m.kind === "box" ? RED : X.accent);
      const sh = { m, kind: m.kind, col };
      if (m.kind === "highlight") {
        sh.bars = rects.map((r) => VK.div(hlLayer, { position: "absolute", left: r.x - 6 + "px", top: r.y + r.h * 0.5 + "px", width: r.w + 12 + "px", height: r.h * 0.36 + "px", background: X.accent, opacity: ".85", borderRadius: "6px", transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" }));
      } else if (m.kind === "arrow") {
        const tipx = b.x + b.w / 2, tipy = b.y - 4;
        const up = b.y - 170 > 130;
        const nx = tipx + (X.fa ? -1 : 1) * 170, ny = up ? b.y - 150 : b.y + b.h + 170;
        const ty2 = up ? tipy : b.y + b.h + 10;
        sh.p = VK.path(svg, `M ${nx.toFixed(1)} ${ny.toFixed(1)} C ${nx.toFixed(1)} ${((ny + ty2) / 2).toFixed(1)}, ${tipx.toFixed(1)} ${(up ? ty2 - 70 : ty2 + 70).toFixed(1)}, ${tipx.toFixed(1)} ${ty2.toFixed(1)}`, { stroke: col, "stroke-width": 7 });
        const a = up ? -1 : 1;
        sh.head = VK.path(svg, `M ${(tipx - 22).toFixed(1)} ${(ty2 + a * 28).toFixed(1)} L ${tipx.toFixed(1)} ${ty2.toFixed(1)} L ${(tipx + 22).toFixed(1)} ${(ty2 + a * 28).toFixed(1)}`, { stroke: col, "stroke-width": 7 });
        if (m.note) { sh.note = VK.div(X.root, { position: "absolute", zIndex: "3", top: (up ? ny - 58 : ny + 6) + "px", [X.fa ? "right" : "left"]: (X.fa ? 1920 - nx - 40 : nx - 40) + "px", font: `800 44px/1.2 ${X.font}`, color: col, whiteSpace: "nowrap", transform: "rotate(-3deg)" }); VK.rich(sh.note, m.note); }
      } else {
        sh.p = VK.path(svg, VK.handPath(m.kind === "box" ? "box" : m.kind === "strike" ? "strike" : m.kind === "circle" ? "circle" : "underline", b, key), { stroke: col, "stroke-width": m.kind === "strike" ? 9 : 7, opacity: ".95" });
        if (m.note && m.kind !== "strike") { sh.note = VK.div(X.root, { position: "absolute", zIndex: "3", top: Math.max(120, b.y - 86) + "px", [X.fa ? "right" : "left"]: (X.fa ? 1920 - (b.x + b.w) : b.x) + "px", font: `800 38px/1.2 ${X.font}`, color: col, whiteSpace: "nowrap", transform: "rotate(-3deg)" }); VK.rich(sh.note, m.note); }
      }
      shapes.push(sh);
    });
    const tText = 0.3;
    const span = Math.max(1, X.clock.end - 1.5);
    shapes.forEach((sh, i) => { sh.t = X.clock.t(sh.m.at, null) ?? (1.2 + (span * i) / Math.max(1, shapes.length)); X.cue(sh.t, sh.kind === "strike" ? "paper-tear" : "swish", sh.kind); });
    X.hold(Math.max(X.clock.end + 0.4, Math.max(1.5, ...shapes.map((x) => x.t)) + 1.4));
    X.seek((t) => {
      if (eb) eb.update(t, 0.05);
      if (ttl) VK.rise(ttl, t, 0.12, { dist: 20 });
      VK.rise(box, t, tText, { dist: 26, dur: 0.7 });
      shapes.forEach((sh) => {
        const u = VK.tw(t, sh.t, sh.kind === "circle" ? 0.55 : 0.4, "outCubic");
        if (sh.bars) sh.bars.forEach((bar, j) => { bar.style.transform = `scaleX(${VK.tw(t, sh.t + j * 0.25, 0.4, "outCubic").toFixed(3)})`; });
        if (sh.p) sh.p.draw(u);
        if (sh.head) sh.head.draw(VK.tw(t, sh.t + 0.35, 0.15, "linear"));
        if (sh.note) { const nu = VK.tw(t, sh.t + 0.3, 0.4, "outBack"); sh.note.style.opacity = E.smooth((t - sh.t - 0.3) / 0.15).toFixed(3); sh.note.style.scale = (0.7 + 0.3 * nu).toFixed(3); }
        if (sh.kind === "strike") sh.m.el.style.opacity = (1 - 0.45 * E.smooth((t - sh.t - 0.2) / 0.3)).toFixed(3);
      });
    });
  },
});
