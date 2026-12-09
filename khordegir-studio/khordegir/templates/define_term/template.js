/* define_term — dictionary-style definition card (viral-v2). A paper page (light by default — a visual change of
   pace between dark beats) where the term wipes in large in the reading direction, the pronunciation and part
   of speech land as chips, a rule draws, the definition settles with a marker sweeping over its *starred*
   words, and an example line sits under an accent bar.
   Fields: term*, definition*, phonetic, pos, example, paper (light|dark), image (small photo), highlight_at.
   Pure function of t. */
Stage.template({
  name: "define_term",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("define_term needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.term, s.definition], name: "define_term" });
    const light = String(s.paper || "light") !== "dark";
    const ink = light ? "#16130F" : "#F8FAFC", sub = light ? "#5B544A" : "#94A3B8";
    X.root.style.background = light ? "#EFE8DA" : `radial-gradient(ellipse at 50% 38%, #172033 0%, ${X.bg} 72%)`;
    if (light) {
      VK.div(X.root, { position: "absolute", inset: "0", backgroundImage: "repeating-linear-gradient(180deg, transparent 0 62px, rgba(22,19,15,.06) 62px 64px)", opacity: ".8" });
      VK.div(X.root, { position: "absolute", top: "0", bottom: "0", [X.start]: "150px", width: "3px", background: "rgba(220,60,60,.35)" });
      VK.div(X.root, { position: "absolute", inset: "0", background: "radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(60,40,20,.25) 100%)" });
    }
    const col = VK.div(X.root, { position: "absolute", top: "150px", [X.start]: "220px", [X.end]: s.image ? "760px" : "220px" });
    const eb = VK.eyebrow(X, col, s.eyebrow || X.label("Definition", "تعریف"), light ? { color: "#9A5B00" } : null);
    if (light) eb.firstChild.style.background = "#9A5B00";
    const term = VK.div(col, { marginTop: "16px", font: `900 ${X.fa ? 150 : 140}px/1.12 ${X.display}`, color: ink, whiteSpace: "nowrap" }, "t-hero");
    VK.rich(term, s.term || ""); VK.fit(term, { maxW: s.image ? 940 : 1480, min: 70 });
    const chips = VK.div(col, { marginTop: "18px", display: "flex", gap: "16px", alignItems: "center", flexWrap: "wrap" });
    let ph = null, pos = null;
    if (s.phonetic) { ph = VK.div(chips, { font: `600 38px/1 ${X.font}`, color: sub, direction: "ltr", unicodeBidi: "isolate" }); ph.textContent = String(s.phonetic); }
    if (s.pos) pos = VK.pill(X, chips, s.pos, { size: 28, bg: light ? "#16130F" : X.accent, color: light ? "#EFE8DA" : "#0B0F17" });
    const rule = VK.div(col, { marginTop: "34px", height: "5px", width: "100%", background: light ? "#16130F" : X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    const def = VK.div(col, { marginTop: "36px", font: `700 ${X.fa ? 52 : 50}px/1.55 ${X.font}`, color: ink }, "t-body");
    VK.rich(def, s.definition || ""); VK.fit(def, { maxH: 330, min: 34 });
    const marks = [...def.querySelectorAll(".acc")];
    marks.forEach((m) => Object.assign(m.style, { color: ink, backgroundImage: `linear-gradient(${X.accent}, ${X.accent})`, backgroundRepeat: "no-repeat", backgroundPosition: X.fa ? "100% 88%" : "0 88%", backgroundSize: "0% 42%", padding: "0 4px", boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone" }));
    let ex = null;
    if (s.example) {
      ex = VK.div(col, { marginTop: "34px", [X.fa ? "paddingRight" : "paddingLeft"]: "30px", [X.fa ? "borderRight" : "borderLeft"]: `8px solid ${X.accent}`, font: `${X.fa ? "" : "italic "}500 ${X.fa ? 38 : 36}px/1.5 ${X.font}`, color: sub }, "t-body");
      VK.rich(ex, s.example);
    }
    let pic = null;
    if (s.image) {
      pic = VK.frame(X, X.root, s.image, { x: X.fa ? 150 : 1170, y: 210, w: 560, h: 660, radius: 10, border: false });
      Object.assign(pic.style, { boxShadow: "0 30px 70px rgba(40,25,10,.35)", border: "14px solid #fff", borderBottomWidth: "60px" });
    }
    const tT = 0.3, tDef = 1.25;
    const tHi = X.at(s.highlight_at, tDef + 0.9);
    X.cue(tT, "paper-slide", "term"); X.cue(tHi, "swish", "marker");
    X.hold(Math.max(X.clock.end + 0.4, tHi + 2));
    X.seek((t) => {
      eb.update(t, 0.1);
      VK.wipe(term, t, tT, 0.7, X.dir);
      term.style.transform = `translate3d(0,${((1 - VK.tw(t, tT, 0.7)) * 20).toFixed(1)}px,0)`;
      if (ph) VK.rise(ph, t, tT + 0.45, { dist: 14 });
      if (pos) VK.rise(pos, t, tT + 0.55, { dist: 14, ease: "outBack" });
      rule.style.transform = `scaleX(${VK.tw(t, tT + 0.5, 0.8, "outQuint").toFixed(4)})`;
      VK.rise(def, t, tDef, { dist: 24, dur: 0.7 });
      marks.forEach((m, i) => { m.style.backgroundSize = `${(100 * VK.tw(t, tHi + i * 0.3, 0.55, "outCubic")).toFixed(1)}% 42%`; });
      if (ex) VK.rise(ex, t, tDef + 0.6, { dist: 18 });
      if (pic) { pic.update(t); const u = VK.tw(t, 0.5, 0.8, "outQuint"); VK.set(pic, { o: E.smooth((t - 0.5) / 0.3), y: (1 - u) * 60, r: (X.fa ? -3 : 3) * u + (1 - u) * 8 * X.sign }); }
    });
  },
});
