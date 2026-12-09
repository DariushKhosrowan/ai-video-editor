/* countdown_clock — time pressure (viral-more). A big digital timer (mm:ss.cc) counts down inside a ring that
   drains; each second ticks with a pulse; the last 3 seconds go red and shake; at zero the `end_text` stamp slams.
   The countdown starts on `start_at` and runs over `run` seconds of screen time (default = the time left in the
   narration, at most `seconds`), so 60 s can be compressed into a 5 s beat. Fields: seconds*, label, title,
   start_at, run, end_text, style (digital|analog). Pure function of t. */
Stage.template({
  name: "countdown_clock",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("countdown_clock needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.label, s.title, s.end_text], name: "countdown_clock" });
    const plate = VK.backdrop(X, s.image, { dim: 0.85, blur: 10, dur: 14 });
    const secs = Math.max(1, VK.toNum(s.seconds || 10));
    const tS = X.at(s.start_at, 0.6);
    const run = s.run ? VK.toNum(s.run) : Math.min(secs, Math.max(2.5, X.clock.end - tS - 0.3));
    const tZ = tS + run;
    const analog = s.style === "analog";
    const RS = 620, cx = 960, cy = s.title ? 580 : 540;
    const ringBox = VK.div(X.root, { position: "absolute", left: cx - RS / 2 + "px", top: cy - RS / 2 + "px", width: RS + "px", height: RS + "px" });
    const svg = VK.svg(ringBox, RS, RS);
    const r = RS / 2 - 24, C = 2 * Math.PI * r;
    VK.svgEl(svg, "circle", { cx: RS / 2, cy: RS / 2, r, fill: "rgba(8,11,18,.75)", stroke: "rgba(255,255,255,.08)", "stroke-width": 26 });
    for (let i = 0; i < 60; i += 1) { const a = i / 60 * Math.PI * 2, l = i % 5 ? 14 : 30; VK.svgEl(svg, "line", { x1: RS / 2 + Math.sin(a) * (r - 30), y1: RS / 2 - Math.cos(a) * (r - 30), x2: RS / 2 + Math.sin(a) * (r - 30 - l), y2: RS / 2 - Math.cos(a) * (r - 30 - l), stroke: "rgba(255,255,255,.25)", "stroke-width": i % 5 ? 3 : 6 }); }
    const arc = VK.svgEl(svg, "circle", { cx: RS / 2, cy: RS / 2, r, fill: "none", stroke: X.accent, "stroke-width": 26, "stroke-linecap": "round", transform: `rotate(-90 ${RS / 2} ${RS / 2}) scale(1,1)`, "stroke-dasharray": `${C} ${C}` });
    // analog hand
    const hand = analog ? VK.svgEl(svg, "line", { x1: RS / 2, y1: RS / 2, x2: RS / 2, y2: 70, stroke: "#fff", "stroke-width": 10, "stroke-linecap": "round" }) : null;
    if (analog) VK.svgEl(svg, "circle", { cx: RS / 2, cy: RS / 2, r: 18, fill: X.accent });
    const dig = VK.div(ringBox, { position: "absolute", inset: "0", display: "flex", alignItems: "center", justifyContent: "center", direction: "ltr", font: `900 ${analog ? 70 : 150}px/1 ${X.display}`, color: "#fff", fontVariantNumeric: "tabular-nums", paddingTop: analog ? "300px" : "0" });
    let title = null, label = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "60px", left: "0", right: "0", textAlign: "center", font: `900 ${X.fa ? 72 : 68}px/1.15 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxW: 1600, min: 44 }); }
    if (s.label) { label = VK.div(X.root, { position: "absolute", top: cy + RS / 2 + 26 + "px", left: "0", right: "0", textAlign: "center", font: `700 ${X.fa ? 42 : 40}px/1.3 ${X.font}`, color: "rgba(248,250,252,.82)" }); VK.rich(label, s.label); }
    const stamp = s.end_text !== "" ? VK.stamp(X, X.root, s.end_text || X.label("TIME'S UP", "وقت تمام شد"), X.danger, { left: "50%", top: cy - 70 + "px" }) : null;
    if (stamp) { stamp.style.marginLeft = -stamp.offsetWidth / 2 + "px"; }
    // one tick cue per displayed second (≤ 12)
    const nTicks = Math.min(12, Math.floor(secs));
    for (let k = 1; k <= nTicks; k += 1) X.cue(tS + run * (k / nTicks) - run / nTicks, "countdown-beep", "tick");
    X.cue(tZ, "airhorn-lite", "time's up");
    X.hold(Math.max(X.clock.end + 0.4, tZ + 1.8));
    const fmt = (v) => { const m = Math.floor(v / 60), sec = Math.floor(v % 60), cc = Math.floor((v * 100) % 100); return (secs >= 60 ? `${String(m).padStart(2, "0")}:` : "") + `${String(sec).padStart(2, "0")}.${String(cc).padStart(2, "0")}`; };
    X.seek((t) => {
      plate.update(t);
      if (title) VK.rise(title, t, 0.05, { dist: 30 });
      if (label) VK.rise(label, t, 0.25, { dist: 20 });
      const ui = VK.tw(t, 0.05, 0.6, "outBack");
      ringBox.style.opacity = E.smooth(t / 0.25).toFixed(3);
      const u = VK.clamp((t - tS) / run, 0, 1);
      const left = secs * (1 - u);
      const red = left <= 3 && t >= tS;
      const col = red ? X.danger : X.accent;
      arc.setAttribute("stroke-dashoffset", (C * u).toFixed(2));
      arc.setAttribute("stroke", col);
      dig.textContent = VK.digits(fmt(left), X.dir);
      dig.style.color = red ? X.danger : "#fff";
      if (hand) { const a = (1 - u) * 360; hand.setAttribute("transform", `rotate(${a.toFixed(2)} ${RS / 2} ${RS / 2})`); }
      // per-second pulse: phase within the displayed second
      const ph = t >= tS && t < tZ ? 1 - ((left % 1) + 1) % 1 : 1;
      const pulse = t >= tS && t < tZ ? Math.exp(-ph * 6) : 0;
      const sh = red && t < tZ + 0.4 ? VK.shake(t, Math.floor(t * 4) / 4, 0.25, 8, "cc") : { x: 0, y: 0 };
      ringBox.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0) scale(${((0.85 + 0.15 * Math.min(1, ui)) * (1 + 0.025 * pulse)).toFixed(4)})`;
      ringBox.style.filter = red ? `drop-shadow(0 0 ${(30 + 40 * pulse).toFixed(0)}px ${X.danger})` : "";
      if (stamp) { stamp.update(t, tZ, -6); }
    });
  },
});
