/* stat_counter — the big-number payoff as an odometer (viral-v2): every digit is a reel that spins and lands
   (right-most fastest), the number punches + glows when it lands, the label and the context line settle, and an
   optional comparison renders as two bars (this vs. that) that grow to scale.
   Fields: value*, label*, prefix, suffix, decimals, eyebrow, context, compare_value, compare_label, value_label,
   color (accent|danger|good), image, count_at (word of say), source. Numbers: Persian digits unless the theme is
   Latin; the figure itself is always isolated left-to-right. Pure function of t. */
Stage.template({
  name: "stat_counter",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("stat_counter needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.label, s.context, s.eyebrow], name: "stat_counter" });
    const col = s.color === "danger" ? X.danger : s.color === "good" ? X.good : X.accent;
    const val = VK.toNum(s.value), dec = s.decimals != null ? Number(s.decimals) : VK.decimalsOf(s.value);
    const plate = VK.backdrop(X, s.image, { dim: 0.8, blur: 8, zoom: [1.04, 1.1], dur: 12 });
    const glow = VK.div(X.root, { position: "absolute", left: "460px", top: "120px", width: "1000px", height: "700px", borderRadius: "50%", background: `radial-gradient(closest-side, ${col}44, transparent)`, opacity: "0" });

    const col0 = VK.div(X.root, { position: "absolute", left: "120px", right: "120px", top: "0", bottom: "0", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", textAlign: "center" });
    let eb = null;
    if (s.eyebrow) { eb = VK.eyebrow(X, col0, s.eyebrow, { justifyContent: "center", marginBottom: "18px" }); }
    // the number (always LTR order)
    const H = 290;
    const numRow = VK.div(col0, { direction: "ltr", display: "flex", alignItems: "flex-end", justifyContent: "center", font: `900 ${H}px/1 ${X.display}`, color: col, height: H * 1.08 + "px", textShadow: `0 20px 80px ${col}55`, fontVariantNumeric: "tabular-nums" });
    const txt = VK.num(val, dec, X.dir);
    const pre = s.prefix ? VK.div(numRow, { fontSize: H * 0.55 + "px", marginRight: "10px", paddingBottom: H * 0.12 + "px" }) : null;
    if (pre) pre.textContent = VK.digits(s.prefix, X.dir);
    const reels = [];
    const digitsN = [...txt].filter((c) => /[0-9۰-۹]/.test(c)).length;
    let di = 0;
    [...txt].forEach((ch) => {
      const d = "0123456789".indexOf(ch) >= 0 ? +ch : "۰۱۲۳۴۵۶۷۸۹".indexOf(ch);
      if (d < 0) { VK.div(numRow, { padding: "0 4px", fontSize: "0.55em", lineHeight: "1", paddingBottom: (H * 0.1).toFixed(0) + "px" }, "", "span").textContent = ch; return; }
      const win = VK.div(numRow, { height: H * 1.08 + "px", overflow: "hidden", position: "relative", display: "inline-block" }, "", "span");
      const strip = VK.div(win, { display: "flex", flexDirection: "column" });
      const fromRight = digitsN - 1 - di;
      const cycles = Math.min(3, 1 + fromRight);
      const total = cycles * 10 + d;
      for (let k = 0; k <= total; k += 1) VK.div(strip, { height: H * 1.08 + "px", lineHeight: H * 1.08 + "px" }).textContent = VK.digits(String(k % 10), X.dir);
      reels.push({ strip, total, i: di });
      di += 1;
    });
    const suf = s.suffix ? VK.div(numRow, { fontSize: H * 0.5 + "px", marginLeft: "8px", paddingBottom: H * 0.12 + "px" }) : null;
    if (suf) suf.textContent = VK.digits(s.suffix, X.dir);

    const label = VK.div(col0, { marginTop: "10px", font: `800 ${X.fa ? 60 : 56}px/1.25 ${X.font}`, color: "#fff", maxWidth: "1500px" }, "t-h1");
    VK.rich(label, s.label || ""); VK.fit(label, { maxH: 150, min: 36 });
    let ctx = null;
    if (s.context) { ctx = VK.div(col0, { marginTop: "16px", font: `500 ${X.fa ? 38 : 36}px/1.45 ${X.font}`, color: "rgba(248,250,252,.78)", maxWidth: "1400px" }, "t-body"); VK.rich(ctx, s.context); }

    // comparison bars
    let bars = null;
    const cmp = s.compare_value != null && s.compare_value !== "" ? VK.toNum(s.compare_value) : null;
    if (cmp != null) {
      bars = VK.div(col0, { marginTop: "34px", width: "1200px", display: "flex", flexDirection: "column", gap: "16px" });
      const mx = Math.max(Math.abs(val), Math.abs(cmp)) || 1;
      const mkBar = (lbl, v, c) => {
        const r = VK.div(bars, { display: "flex", alignItems: "center", gap: "22px" });
        const l = VK.div(r, { width: "260px", textAlign: "start", font: `700 30px/1.2 ${X.font}`, color: X.muted }); VK.rich(l, lbl);
        const tr = VK.div(r, { flex: "1", height: "38px", borderRadius: "10px", background: "rgba(255,255,255,.08)", overflow: "hidden" });
        const f = VK.div(tr, { height: "100%", width: (100 * Math.abs(v) / mx).toFixed(1) + "%", background: c, borderRadius: "10px", transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
        const vl = VK.div(r, { width: "190px", textAlign: "end", font: `900 38px/1 ${X.display}`, color: c, direction: "ltr" });
        vl.textContent = `${VK.digits(s.prefix || "", X.dir)}${VK.num(v, VK.decimalsOf(String(v)) || dec, X.dir)}${VK.digits(s.suffix || "", X.dir)}`;
        return f;
      };
      bars.fills = [mkBar(s.value_label || X.label("This", "این"), val, col), mkBar(s.compare_label || X.label("Compared to", "در مقایسه"), cmp, "rgba(248,250,252,.45)")];
    }

    const tC = X.countAt(s.count_at, 0.3), dur = 1.7; // the count starts within 0.3 s on every clock (no-stall rule)
    const tLand = tC + dur;
    X.cue(tC, "riser-cinematic", "count up"); X.cue(tLand - 0.05, "boom", "number lands");
    X.hold(Math.max(X.clock.end + 0.4, tLand + 1.8));

    X.seek((t) => {
      plate.update(t);
      if (eb) eb.update(t, 0.1);
      // reels sit dim on 0 until the count starts, so the frame is never empty
      numRow.style.opacity = (VK.lerp(0.22, 1, E.smooth((t - tC) / 0.25)) * E.smooth((t - 0.2) / 0.4)).toFixed(3);
      reels.forEach((r) => {
        const u = VK.tw(t, tC + r.i * 0.06, dur - r.i * 0.06, "outExpo");
        r.strip.style.transform = `translate3d(0,${(-r.total * u * H * 1.08).toFixed(1)}px,0)`;
        const blur = (1 - u) * (u > 0 ? 6 : 0);
        r.strip.style.filter = blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : "";
      });
      if (pre) pre.style.opacity = E.smooth((t - tC) / 0.3).toFixed(3);
      if (suf) suf.style.opacity = E.smooth((t - tC - 0.2) / 0.3).toFixed(3);
      const p = VK.pulse(t, tLand, 0.04, 0.5);
      numRow.style.transform = `scale(${(1 + 0.07 * p).toFixed(4)})`;
      glow.style.opacity = (0.35 + 0.65 * p * (t >= tLand - 0.05 ? 1 : 0)).toFixed(3) * E.smooth((t - tC) / 0.5);
      VK.rise(label, t, Math.min(0.45, tC + 0.35), { dist: 26 });
      if (ctx) VK.rise(ctx, t, tLand + 0.15, { dist: 20 });
      if (bars) {
        bars.style.opacity = E.smooth((t - tLand - 0.3) / 0.3).toFixed(3);
        bars.fills.forEach((f, i) => { f.style.transform = `scaleX(${VK.tw(t, tLand + 0.35 + i * 0.18, 0.9, "outQuint").toFixed(3)})`; });
      }
    });
  },
});
