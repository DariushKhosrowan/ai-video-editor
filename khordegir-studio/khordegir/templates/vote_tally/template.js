/* vote_tally — a legislature's vote board (viral-v2): YES and NO counters roll up side by side, a split bar fills to
   the real proportion (optional `needed` threshold line, e.g. 2/3 for a veto override), the margin chip lands and a
   result stamp (PASSED / FAILED / OVERRIDDEN …) slams on `result_at`.
   WHO voted is always on screen: `body` (the chamber banner, e.g. "US HOUSE OF REPRESENTATIVES · DEC 10, 2026" — not an
   eyebrow, so clean-screen never hides it), `subtitle` (the question put to them) and `unit` ("lawmakers": the columns
   read "213 / lawmakers YES"). The count starts <= 0.3 s after the beat appears (X.countAt) on every clock.
   Fields: yeas*, nays* (not yes/no: YAML reads those as booleans), yes_label, no_label, unit, body, title, subtitle, eyebrow, result, result_color (good|danger|accent), needed (0–1 share
   of all votes, e.g. 0.667), needed_label, count_at, result_at, image, source. Colours come from the theme (good /
   danger / accent). Pure function of t. */
Stage.template({
  name: "vote_tally",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("vote_tally needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.title, s.subtitle, s.body, s.yes_label, s.no_label], name: "vote_tally" });
    const yes = Math.max(0, VK.toNum(s.yeas)), no = Math.max(0, VK.toNum(s.nays));
    const tot = yes + no || 1;
    const plate = VK.backdrop(X, s.image, { dim: 0.78, blur: 6, zoom: [1.05, 1.12], dur: 12 });
    const col = VK.div(X.root, { position: "absolute", left: "160px", right: "160px", top: "110px", bottom: "120px", display: "flex", flexDirection: "column", alignItems: "center" });
    let eb = null;
    if (s.eyebrow) eb = VK.eyebrow(X, col, s.eyebrow, { justifyContent: "center", marginBottom: "14px" });
    let body = null, title = null, sub = null;
    if (s.body) { body = VK.div(col, { font: `900 ${X.fa ? 40 : 36}px/1.15 ${X.display}`, letterSpacing: X.fa ? "0" : ".12em", color: X.accent, textAlign: "center", padding: "10px 26px", border: `3px solid ${X.accent}`, borderRadius: "12px", background: "rgba(8,12,20,.7)", marginBottom: "18px", whiteSpace: "nowrap" }, "t-label"); VK.rich(body, s.body); VK.fit(body, { maxW: 1560, maxH: 70, min: 22 }); }
    if (s.title) { title = VK.div(col, { font: `800 ${X.fa ? 58 : 54}px/1.2 ${X.font}`, color: "#fff", textAlign: "center", maxWidth: "1500px" }, "t-h1"); VK.rich(title, s.title); VK.fit(title, { maxW: 1500, maxH: 140, min: 34 }); }
    if (s.subtitle) { sub = VK.div(col, { font: `700 ${X.fa ? 48 : 46}px/1.25 ${X.font}`, color: "rgba(248,250,252,.94)", textAlign: "center", maxWidth: "1560px", marginTop: title ? "10px" : "0" }, "t-h2"); VK.rich(sub, s.subtitle); VK.fit(sub, { maxW: 1560, maxH: 120, min: 30 }); }
    const board = VK.div(col, { marginTop: "34px", width: "1400px", display: "flex", justifyContent: "space-between", direction: "ltr" });
    const unit = s.unit ? String(s.unit) : "";
    const side = (lbl, c) => {
      const b = VK.div(board, { width: "620px", padding: "26px 0 18px", borderRadius: "28px", background: "rgba(8,12,20,.72)", border: `4px solid ${c}`, textAlign: "center", boxShadow: `0 0 60px ${c}33` });
      if (!unit) { const l = VK.div(b, { font: `900 46px/1 ${X.display}`, letterSpacing: X.fa ? "0" : ".14em", color: c }); VK.rich(l, lbl); }
      const n = VK.div(b, { font: `900 ${unit ? 210 : 230}px/1.05 ${X.display}`, color: "#fff", fontVariantNumeric: "tabular-nums", textShadow: `0 10px 60px ${c}66` });
      if (unit) { const l = VK.div(b, { font: `900 44px/1.1 ${X.display}`, letterSpacing: X.fa ? "0" : ".06em", color: c }); VK.rich(l, X.fa ? `${lbl} ${unit}` : `${unit} ${lbl}`); }
      return { b, n };
    };
    const Y = side(s.yes_label || X.label("YES", "موافق"), X.good), N = side(s.no_label || X.label("NO", "مخالف"), X.danger);
    const barWrap = VK.div(col, { marginTop: "34px", width: "1400px", height: "46px", borderRadius: "14px", background: "rgba(255,255,255,.08)", position: "relative", overflow: "visible", direction: "ltr" });
    const by = VK.div(barWrap, { position: "absolute", left: "0", top: "0", bottom: "0", width: "0", borderRadius: "14px 0 0 14px", background: X.good });
    const bn = VK.div(barWrap, { position: "absolute", right: "0", top: "0", bottom: "0", width: "0", borderRadius: "0 14px 14px 0", background: X.danger });
    let need = null, needL = null;
    const nd = s.needed != null && s.needed !== "" ? VK.toNum(s.needed) : null;
    if (nd != null && nd > 0 && nd < 1) {
      need = VK.div(barWrap, { position: "absolute", left: (nd * 100).toFixed(2) + "%", top: "-22px", bottom: "-22px", width: "6px", marginLeft: "-3px", background: "#fff", boxShadow: "0 0 16px #fff", opacity: "0" });
      needL = VK.div(barWrap, { position: "absolute", left: (nd * 100).toFixed(2) + "%", top: "62px", transform: "translateX(-50%)", font: `800 30px/1 ${X.font}`, color: "#fff", whiteSpace: "nowrap", opacity: "0" });
      needL.textContent = s.needed_label || X.label("2/3 needed", "دو سوم لازم است");
    }
    const margin = VK.pill(X, col, "", { size: 34, style: { marginTop: nd ? "80px" : "36px", opacity: "0" } });
    const mtxt = Math.abs(yes - no);
    margin.textContent = X.label(`Margin: ${mtxt} vote${mtxt === 1 ? "" : "s"}`, `اختلاف: ${VK.digits(String(mtxt), X.dir)} رأی`);
    let stamp = null;
    if (s.result) {
      const rc = s.result_color === "danger" ? X.danger : s.result_color === "accent" ? X.accent : X.good;
      stamp = VK.stamp(X, X.root, s.result, rc, { left: "50%", top: nd ? "830px" : "800px", marginLeft: "-280px", width: "560px", textAlign: "center", boxSizing: "border-box" });
    }
    // a fast roll that has LANDED by 0.6 s: the hook number is readable at once on every clock (2026-12-17 fix)
    const t0 = X.countAt(s.count_at, 0.1, 0.15), dur = 0.45;
    const tEnd = t0 + dur;
    const tRes = stamp ? Math.max(tEnd + 0.3, X.at(s.result_at, tEnd + 0.5) || tEnd + 0.5) : tEnd;
    X.cue(t0, "riser-cinematic", "count"); X.cue(tEnd, "success-chord", "count lands"); if (stamp) X.cue(tRes, "stamp-thud", "result");
    X.hold(Math.max(X.clock.end + 0.4, tRes + 1.6));
    X.settle(tRes + 0.6);
    X.seek((t) => {
      plate.update(t);
      if (eb) eb.update(t, 0.05);
      if (body) VK.rise(body, t, 0.05);
      if (title) VK.rise(title, t, 0.1);
      if (sub) VK.rise(sub, t, 0.14);
      VK.set(board, { o: E.smooth((t - 0.15) / 0.3), y: (1 - VK.tw(t, 0.15, 0.6)) * 40 });
      const u = E.outExpo(VK.clamp((t - t0) / dur, 0, 1));
      Y.n.textContent = VK.digits(String(Math.round(yes * u)), X.dir);
      N.n.textContent = VK.digits(String(Math.round(no * u)), X.dir);
      by.style.width = ((yes / tot) * 100 * u).toFixed(2) + "%";
      bn.style.width = ((no / tot) * 100 * u).toFixed(2) + "%";
      const land = VK.pulse(t, tEnd, 0.05, 0.4);
      const win = yes >= no ? Y : N;
      win.b.style.transform = `scale(${(1 + 0.05 * land).toFixed(3)})`;
      if (need) { const o = E.smooth((t - tEnd + 0.2) / 0.3); need.style.opacity = o.toFixed(3); needL.style.opacity = o.toFixed(3); }
      VK.set(margin, { o: E.smooth((t - tEnd - 0.1) / 0.25), y: (1 - VK.tw(t, tEnd - 0.1, 0.5, "outBack")) * 20 });
      if (stamp) {
        stamp.update(t, tRes, -7);
        const sh = VK.shake(t, tRes + 0.2, 0.4, 14, "vt");
        col.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      }
    });
  },
});
