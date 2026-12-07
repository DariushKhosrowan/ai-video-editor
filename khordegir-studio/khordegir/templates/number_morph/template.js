/* number_morph — one continuous data graphic across 1–3 beats: a guessed number, the real number it
   collapses into, and the comparison. Every phase shares the same layout, so consecutive beats cut on an
   identical frame (match cut) and read as ONE animation: 7.2 → (breaks apart) → 2.3 → "≈3×".
   phase: guess | reality | compare.  Timing follows the narration (`say`). */
Stage.template({
  name: "number_morph",
  build(s, A) {
    const S = Stage;
    const W = A.W, H = A.H;
    const accent = A.color("accent"), danger = A.color(s.from_color || "danger"), text = A.color("text"), muted = A.th.colors.muted;
    const phase = String(s.phase || "guess");
    const fromV = Number(String(s.from_value ?? s.from ?? 7.2).replace(/[^0-9.]/g, "")) || 0;
    const toV = Number(String(s.to_value ?? s.to ?? 2.3).replace(/[^0-9.]/g, "")) || 0;
    const dec = Math.max(S.decOf ? S.decOf(String(s.from_value ?? fromV)) : 1, S.decOf ? S.decOf(String(s.to_value ?? toV)) : 1);
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 4 };
    const maxV = Math.max(fromV, toV, 1);
    const root = A.el("div", "nm-root fullbleed", A.root, { position: "absolute", inset: "0", fontFamily: "Montserrat,Vazirmatn,sans-serif", direction: "ltr" });
    root.setAttribute("data-cine-keep", "1");

    // labels
    const ey = A.el("div", "t-eyebrow nm-eyebrow", root, { position: "absolute", left: "140px", top: "150px", color: accent, letterSpacing: ".22em", fontSize: "26px", fontWeight: 800 });
    const eyFrom = A.el("span", "", ey); eyFrom.textContent = s.from_label || "THEIR GUESS";
    const eyTo = A.el("span", "", ey, { position: "absolute", left: "0", top: "0", whiteSpace: "nowrap" }); eyTo.textContent = s.to_label || "REALITY";

    // hero number
    const num = A.el("div", "t-number nm-num", root, { position: "absolute", left: "128px", top: "190px", fontSize: "330px", fontWeight: 900, lineHeight: "1", color: phase === "guess" ? danger : danger, letterSpacing: "-.02em", textShadow: "0 20px 80px rgba(0,0,0,.5)" });
    const unit = A.el("div", "t-h1 nm-unit", root, { position: "absolute", left: "140px", top: "540px", width: "980px", fontSize: "46px", fontWeight: 700, color: text, lineHeight: "1.25" });
    unit.innerHTML = S.rich(s.caption || "people they expected to ask for *one* yes");
    const unit2 = A.el("div", "t-h1 nm-unit2", root, { position: "absolute", left: "140px", top: "540px", width: "980px", fontSize: "46px", fontWeight: 700, color: text, lineHeight: "1.25", opacity: 0 });
    unit2.innerHTML = S.rich(s.to_caption || "people they actually needed, on average");

    // people row: one figure per person asked (fractional last figure)
    const row = A.el("div", "nm-people", root, { position: "absolute", left: "140px", top: "690px", display: "flex", gap: "26px", alignItems: "flex-end" });
    const nFig = Math.ceil(maxV);
    const figs = [];
    for (let i = 0; i < nFig; i += 1) {
      const f = A.el("div", "nm-fig", row, { width: "70px", height: "150px", position: "relative" });
      const head = A.el("div", "", f, { position: "absolute", left: "17px", top: "0", width: "36px", height: "36px", borderRadius: "50%", background: "currentColor" });
      const body = A.el("div", "", f, { position: "absolute", left: "0", top: "44px", width: "70px", height: "106px", borderRadius: "35px 35px 10px 10px", background: "currentColor" });
      const frac = Math.min(1, Math.max(0, fromV - i));
      f.style.color = "rgba(248,250,252,.92)";
      if (frac < 1) { f.style.clipPath = `inset(0 ${((1 - frac) * 100).toFixed(1)}% 0 0)`; }
      figs.push({ el: f, head, body, i });
    }
    // comparison bars (bottom)
    const track = A.el("div", "nm-track", root, { position: "absolute", left: "140px", right: "140px", top: "900px", height: "70px" });
    const barW = W - 280 - 300;
    const barFrom = A.el("div", "", track, { position: "absolute", left: "0", top: "0", height: "26px", width: (barW * fromV / maxV) + "px", borderRadius: "13px", background: danger, transformOrigin: "0 50%" });
    const barTo = A.el("div", "", track, { position: "absolute", left: "0", top: "40px", height: "26px", width: (barW * toV / maxV) + "px", borderRadius: "13px", background: accent, transformOrigin: "0 50%" });
    const lblFrom = A.el("div", "t-label", track, { position: "absolute", left: (barW * fromV / maxV + 18) + "px", top: "-6px", fontSize: "28px", color: danger, fontWeight: 800, whiteSpace: "nowrap" });
    lblFrom.textContent = `${S.fmt(fromV, dec)} guessed`;
    const lblTo = A.el("div", "t-label", track, { position: "absolute", left: (barW * toV / maxV + 18) + "px", top: "34px", fontSize: "28px", color: accent, fontWeight: 800, whiteSpace: "nowrap" });
    lblTo.textContent = `${S.fmt(toV, dec)} needed`;

    // compare-phase hero: the ratio
    const ratio = A.el("div", "nm-ratio", root, { position: "absolute", right: "150px", top: "250px", textAlign: "right", opacity: 0 });
    const ratioN = A.el("div", "t-number", ratio, { fontSize: "300px", fontWeight: 900, lineHeight: "1", color: accent });
    ratioN.textContent = s.ratio || "≈3×";
    const ratioL = A.el("div", "t-h1", ratio, { fontSize: "44px", fontWeight: 700, color: text, maxWidth: "720px", marginLeft: "auto" });
    ratioL.innerHTML = S.rich(s.ratio_label || "more asks expected than needed");

    // timeline -------------------------------------------------------------
    const tFrom = clock.t(String(s.from_value ?? fromV), 0.5) ?? 0.5;
    const tTo = phase === "reality" ? (clock.t(String(s.to_value ?? toV), 1.4) ?? 1.4) : 0;
    const tCmp = phase === "compare" ? (clock.t(s.compare_word || "three", 1.0) ?? 1.0) : 0;
    const fmt = (v) => S.fmt(v, dec);
    const smooth = (u) => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); };
    const startShown = phase !== "guess"; // reality/compare open on the exact last frame of the previous phase

    S.onSeek((t) => {
      let v, morph = 0;
      if (phase === "guess") {
        const p = smooth((t - tFrom + 0.25) / 0.9);
        v = fromV * p;
        num.style.opacity = String(Math.min(1, p * 3));
        num.style.transform = `translateY(${((1 - p) * 40).toFixed(1)}px) scale(${(0.9 + 0.1 * p).toFixed(3)})`;
        num.style.filter = `blur(${((1 - p) * 10).toFixed(1)}px)`;
        figs.forEach((f) => { const q = smooth((t - tFrom - 0.1 * f.i) / 0.4); f.el.style.opacity = q.toFixed(3); f.el.style.transform = `translateY(${((1 - q) * 30).toFixed(1)}px)`; });
        barFrom.style.transform = `scaleX(${smooth((t - tFrom) / 1.1).toFixed(4)})`; barTo.style.opacity = "0"; lblTo.style.opacity = "0";
        lblFrom.style.opacity = smooth((t - tFrom - 0.9) / 0.4).toFixed(3);
        unit.style.opacity = smooth((t - tFrom - 0.2) / 0.5).toFixed(3); eyTo.style.opacity = "0";
      } else {
        morph = phase === "reality" ? smooth((t - tTo + 0.35) / 1.0) : 1;
        v = fromV + (toV - fromV) * morph;
        // the number "breaks apart" through the morph: jitter, blur and colour shift, then settles
        const mid = Math.sin(Math.PI * morph);
        num.style.opacity = "1";
        num.style.filter = `blur(${(mid * 7).toFixed(1)}px)`;
        num.style.transform = `translate(${(mid * Math.sin(t * 60) * 10).toFixed(1)}px,0) scale(${(1 - 0.06 * mid).toFixed(3)})`;
        num.style.color = morph > 0.5 ? accent : danger;
        eyFrom.style.opacity = (1 - smooth(morph * 2)).toFixed(3); eyTo.style.opacity = smooth(morph * 2 - 1).toFixed(3);
        unit.style.opacity = (1 - smooth(morph * 2)).toFixed(3); unit2.style.opacity = smooth(morph * 2 - 1).toFixed(3);
        figs.forEach((f) => {
          const keep = f.i < toV;
          const frac = Math.min(1, Math.max(0, toV - f.i));
          f.el.style.opacity = "1";
          if (!keep) {
            const q = smooth((morph - 0.1 * (f.i - toV)) * 1.6);
            f.el.style.opacity = (1 - q * 0.82).toFixed(3);
            f.el.style.transform = `translateY(${(q * 60).toFixed(1)}px) rotate(${(q * (f.i % 2 ? 9 : -9)).toFixed(1)}deg)`;
            f.el.style.color = "rgba(239,68,68,.75)";
          } else {
            f.el.style.color = morph > 0.5 ? accent : "rgba(248,250,252,.92)";
            f.el.style.transform = "";
            if (frac < 1 && morph > 0.6) f.el.style.clipPath = `inset(0 ${((1 - frac) * 100).toFixed(1)}% 0 0)`;
          }
        });
        barFrom.style.transform = "scaleX(1)"; barFrom.style.opacity = (1 - 0.6 * morph).toFixed(3);
        barTo.style.opacity = "1"; barTo.style.transform = `scaleX(${smooth((morph - 0.2) / 0.8).toFixed(4)})`;
        lblFrom.style.opacity = "1"; lblTo.style.opacity = smooth((morph - 0.7) / 0.3).toFixed(3);
      }
      num.textContent = fmt(v);
      if (phase === "compare") {
        const c = smooth((t - tCmp + 0.2) / 0.8);
        ratio.style.opacity = c.toFixed(3);
        ratio.style.transform = `translateX(${((1 - c) * 60).toFixed(1)}px)`;
        num.style.transform = `translate(${(-c * 0).toFixed(1)}px,${(-c * 20).toFixed(1)}px) scale(${(1 - 0.25 * c).toFixed(3)})`;
        num.style.transformOrigin = "0 50%";
      } else ratio.style.opacity = "0";
      if (!startShown && t < 0.05) num.style.opacity = "0";
    });
    if (S.fx && S.fx.cue) {
      if (phase === "guess") S.fx.cue(tFrom + 0.6, "pop", "number lands");
      if (phase === "reality") { S.fx.cue(tTo - 0.3, "swoosh-reverse", "7.2 collapses"); S.fx.cue(tTo + 0.65, "boom", "2.3 forms (low)"); }
      if (phase === "compare") S.fx.cue(tCmp, "ding", "ratio");
    }
    S.tl.to({}, { duration: Math.max(1.2, (tTo || tCmp || tFrom) + 1.2) }, 0);
  },
});
