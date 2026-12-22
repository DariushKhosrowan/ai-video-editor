/* price_tag — "how much does it cost?" (viral-more). A price tag swings in on its string (damped pendulum), the
   price rolls up on `count_at` and lands with a cash ding and a burst of coins; an optional old price on the tag
   gets struck through on `strike_at`; an optional product photo sits in a frame on the other side.
   Fields: value*, prefix, suffix (currency), label (what it is), old_value, strike_at, caption, image, count_at,
   color (accent|danger|good). Numbers isolated LTR with Persian digits in a Persian deck. Pure function of t. */
Stage.template({
  name: "price_tag",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("price_tag needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.label, s.caption], name: "price_tag" });
    const col = s.color === "danger" ? X.danger : s.color === "good" ? X.good : X.accent;
    const plate = VK.backdrop(X, null, { glow: true });
    const val = VK.toNum(s.value), dec = VK.decimalsOf(s.value);
    const hasImg = Boolean(s.image);
    const tagCx = hasImg ? (X.fa ? 1340 : 580) : 960;
    // string from the top edge to the tag hole; the whole rig rotates around the pin
    const PIN = { x: tagCx, y: -10 };
    const rig = VK.div(X.root, { position: "absolute", left: PIN.x + "px", top: PIN.y + "px", width: "0", height: "0", transformOrigin: "0 0" });
    VK.div(rig, { position: "absolute", left: "-2px", top: "0", width: "4px", height: "250px", background: "linear-gradient(#BFA98A,#8C7A5E)" });
    const TW = 820, TH = 560;
    const tag = VK.div(rig, { position: "absolute", left: -TW / 2 + "px", top: "235px", width: TW + "px", height: TH + "px" });
    const tsvg = VK.svg(tag, TW, TH);
    VK.svgEl(tsvg, "path", { d: `M ${TW / 2} 0 L ${TW - 40} 120 Q ${TW} 140 ${TW} 190 L ${TW} ${TH - 40} Q ${TW} ${TH} ${TW - 40} ${TH} L 40 ${TH} Q 0 ${TH} 0 ${TH - 40} L 0 190 Q 0 140 40 120 Z`, fill: col, stroke: "rgba(0,0,0,.25)", "stroke-width": 4 });
    VK.svgEl(tsvg, "circle", { cx: TW / 2, cy: 64, r: 22, fill: "#0B0F17" });
    VK.svgEl(tsvg, "path", { d: `M 30 200 L ${TW - 30} 200`, stroke: "rgba(0,0,0,.18)", "stroke-width": 3, "stroke-dasharray": "14 10" });
    tag.style.filter = "drop-shadow(0 40px 60px rgba(0,0,0,.55))";
    const inner = VK.div(tag, { position: "absolute", left: "40px", right: "40px", top: "215px", bottom: "36px", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", color: "#0B0F17", textAlign: "center" });
    let lab = null;
    if (s.label) { lab = VK.div(inner, { font: `800 ${X.fa ? 46 : 42}px/1.25 ${X.font}`, maxWidth: TW - 100 + "px" }); VK.rich(lab, s.label); VK.fit(lab, { maxH: 120, min: 28 }); }
    let old = null, strike = null;
    if (s.old_value) {
      old = VK.div(inner, { position: "relative", font: `800 54px/1.1 ${X.display}`, color: "rgba(11,15,23,.55)", direction: X.dir, marginTop: "6px" });
      VK.div(old, { direction: "ltr", unicodeBidi: "isolate" }, "", "span").textContent = `${VK.digits(s.prefix || "", X.dir)}${VK.num(VK.toNum(s.old_value), VK.decimalsOf(s.old_value), X.dir)}`;
      if (s.suffix) VK.div(old, { fontSize: "36px" }, "", "span").textContent = " " + s.suffix;
      strike = VK.div(old, { position: "absolute", left: "-8px", right: "-8px", top: "52%", height: "8px", background: X.danger, borderRadius: "4px", transform: "scaleX(0) rotate(-6deg)", transformOrigin: X.fa ? "100% 50%" : "0 50%" });
    }
    const num = VK.div(inner, { font: `900 ${s.old_value ? 150 : 170}px/1 ${X.display}`, direction: "ltr", fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap", marginTop: "4px" });
    const cur = s.suffix ? VK.div(inner, { font: `800 ${X.fa ? 46 : 42}px/1.1 ${X.font}`, marginTop: "4px" }) : null;
    if (cur) cur.textContent = s.suffix;
    VK.fit(num, { maxW: TW - 120, min: 70 });
    let note = null;
    if (s.caption) { note = VK.div(X.root, { position: "absolute", left: "0", right: "0", bottom: "60px", textAlign: "center", font: `600 ${X.fa ? 40 : 38}px/1.4 ${X.font}`, color: "rgba(248,250,252,.85)", padding: "0 200px" }); VK.rich(note, s.caption); }
    let fr = null;
    if (hasImg) fr = VK.frame(X, X.root, s.image, { x: X.fa ? 150 : 1150, y: 190, w: 620, h: 700, radius: 34 });
    // coins
    const coinLayer = VK.div(X.root, { position: "absolute", inset: "0", pointerEvents: "none" });
    const P = VK.particles(`${s._seed || ""}:coins`, 22, { angle: -Math.PI / 2, spread: Math.PI * 1.3, speed: 1100 });
    const coins = P.map((p) => { const c = VK.div(coinLayer, { position: "absolute", width: "46px", height: "46px", marginLeft: "-23px", marginTop: "-23px", borderRadius: "50%", background: "radial-gradient(circle at 35% 30%, #FFF3B0, #F5B700 55%, #B07D00)", boxShadow: "inset 0 -4px 0 rgba(0,0,0,.25)", opacity: "0" }); return { c, p }; });

    const tIn = 0.1;
    const tC = Math.max(0.9, X.at(s.count_at, 1.0)), dur = 1.5, tLand = tC + dur;
    const tStrike = s.old_value ? X.at(s.strike_at, tLand + 0.5) : null;
    X.cue(tIn, "whoosh", "tag swings in"); X.cue(tC, "riser-cinematic", "price rolls"); X.cue(tLand - 0.05, "cash-ding", "price lands");
    if (tStrike != null) X.cue(tStrike, "swish", "old price struck");
    X.hold(Math.max(X.clock.end + 0.4, (tStrike || tLand) + 1.8));
    const cx0 = tagCx, cy0 = 235 + 215 + 160;
    X.seek((t) => {
      // pendulum: enters from the side, swings and settles (analytic damped cosine)
      const u = t - tIn;
      const a0 = 38 * X.sign;
      const ang = u < 0 ? a0 : a0 * Math.exp(-2.4 * u) * Math.cos(5.2 * u) + (VK.pulse(t, tLand, 0.04, 0.6) * 2.5);
      rig.style.transform = `rotate(${(-ang).toFixed(3)}deg)`;
      rig.style.opacity = E.smooth(u / 0.2).toFixed(3);
      const p = VK.tw(t, tC, dur, "outExpo");
      num.textContent = `${VK.digits(s.prefix || "", X.dir)}${VK.num(val * p, dec, X.dir)}`;
      num.style.opacity = t < tC ? "0.25" : "1";
      num.style.transform = `scale(${(1 + 0.08 * VK.pulse(t, tLand, 0.04, 0.45)).toFixed(4)})`;
      if (lab) lab.style.opacity = E.smooth((t - tIn - 0.4) / 0.3).toFixed(3);
      if (old) old.style.opacity = E.smooth((t - tIn - 0.5) / 0.3).toFixed(3);
      if (strike) strike.style.transform = `scaleX(${VK.tw(t, tStrike, 0.3, "outCubic").toFixed(3)}) rotate(-6deg)`;
      if (fr) { fr.update(t); VK.rise(fr, t, 0.3, { dist: 50, dur: 0.8 }); }
      if (note) VK.rise(note, t, tLand + 0.3, { dist: 20 });
      const g = t - tLand;
      coins.forEach(({ c, p }) => {
        if (g < 0 || g > 1.6) { c.style.opacity = "0"; return; }
        const x = cx0 + p.vx * g * 0.9, y = cy0 + p.vy * g * 0.9 + 0.5 * 2600 * g * g;
        c.style.opacity = (1 - E.smooth((g - 1.1) / 0.5)).toFixed(3);
        c.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) scale(${p.s.toFixed(2)},${(p.s * Math.abs(Math.cos(g * 9 + p.r1 * 6))).toFixed(3)})`;
      });
    });
  },
});
