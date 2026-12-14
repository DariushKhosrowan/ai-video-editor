/* versus_split — "this vs that" clash (viral-v2). Two angled panels slam in from opposite edges with their photos,
   a VS badge hits the seam with a flash and a shake, stat rows compare the two sides with bars growing outward
   from the centre (the better value bold), and on `winner_at` the loser desaturates while the winner gets a
   crown chip. Side A is the reading-start side (right in Persian).
   Fields: a_title*, b_title*, a_image, b_image, a_sub, b_sub, rows [{label, a, b, better}], winner (a|b),
   winner_at, vs_text, winner_label. Pure function of t. */
Stage.template({
  name: "versus_split",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("versus_split needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.a_title, s.b_title], name: "versus_split" });
    const CA = s.a_color || X.cool, CB = s.b_color || X.danger;
    const root = VK.div(X.root, { position: "absolute", inset: "0" });
    // panels: A on the start side, B on the end side; the seam is a slanted line through the centre
    const mkPanel = (side, src, col) => {
      const p = VK.div(root, { position: "absolute", top: "0", bottom: "0", width: "1100px", [side]: "-40px", overflow: "hidden",
        clipPath: side === "right" ? "polygon(14% 0, 100% 0, 100% 100%, 0 100%)" : "polygon(0 0, 86% 0, 100% 100%, 0 100%)", background: "#0b1220" });
      const f = src ? VK.img(p, X.res(src), { opacity: ".78" }) : null;
      VK.div(p, { position: "absolute", inset: "0", background: `linear-gradient(180deg, ${col}33 0%, rgba(5,8,14,.55) 45%, rgba(5,8,14,.94) 100%)` });
      p.img = f; return p;
    };
    const sideA = X.start, sideB = X.end;
    const pA = mkPanel(sideA, s.a_image, CA), pB = mkPanel(sideB, s.b_image, CB);
    const seam = VK.div(root, { position: "absolute", top: "-40px", bottom: "-40px", left: "958px", width: "6px", background: "#fff", transform: "rotate(8.5deg)", boxShadow: "0 0 30px #fff", opacity: "0" });
    const mkHead = (side, title, sub, col) => {
      const h = VK.div(root, { position: "absolute", top: "120px", [side]: "120px", width: "640px", textAlign: side === X.start ? "start" : "end" });
      const tl = VK.div(h, { font: `900 ${X.fa ? 88 : 84}px/1.1 ${X.display}`, color: "#fff", textShadow: "0 10px 40px rgba(0,0,0,.6)" }, "t-hero");
      VK.rich(tl, title); VK.fit(tl, { maxW: 640, maxH: 200, min: 48 });
      const bar = VK.div(h, { height: "8px", width: "140px", background: col, borderRadius: "4px", marginTop: "16px", display: "inline-block" });
      let sb = null;
      if (sub) { sb = VK.div(h, { marginTop: "14px", font: `600 34px/1.35 ${X.font}`, color: "rgba(248,250,252,.82)" }, "t-body"); VK.rich(sb, sub); }
      h.bar = bar; return h;
    };
    const hA = mkHead(sideA, s.a_title || "A", s.a_sub, CA), hB = mkHead(sideB, s.b_title || "B", s.b_sub, CB);
    const vs = VK.div(root, { position: "absolute", left: "880px", top: "160px", width: "160px", height: "160px", borderRadius: "50%", background: X.accent, color: "#0B0F17",
      display: "flex", alignItems: "center", justifyContent: "center", font: `900 70px/1 Montserrat, ${X.font}`, boxShadow: `0 0 0 10px rgba(0,0,0,.35), 0 0 80px ${X.accent}aa`, opacity: "0" });
    vs.textContent = s.vs_text || "VS";
    const flash = VK.div(root, { position: "absolute", inset: "0", background: "#fff", opacity: "0", mixBlendMode: "screen" });

    // stat rows (centre column, bars grow outward)
    const rows = VK.items(s.rows).slice(0, 4).map((r) => ({ label: r.label ?? r.text ?? "", a: r.a, b: r.b, better: r.better }));
    const band = rows.length ? VK.div(root, { position: "absolute", left: "200px", right: "200px", top: (rows.length > 3 ? 440 : 490) + "px", height: rows.length * 118 + 60 + "px", borderRadius: "34px",
      background: "rgba(6,9,16,.78)", border: "2px solid rgba(255,255,255,.10)", backdropFilter: "blur(10px)", boxShadow: "0 40px 100px rgba(0,0,0,.55)", opacity: "0" }) : null;
    const rowsBox = VK.div(root, { position: "absolute", left: "260px", right: "260px", top: rows.length > 3 ? "470px" : "520px" });
    const rEls = rows.map((r, i) => {
      const na = VK.toNum(r.a), nb = VK.toNum(r.b), mx = Math.max(Math.abs(na), Math.abs(nb)) || 1;
      const better = r.better || (na === nb ? "" : (na > nb ? "a" : "b"));
      const row = VK.div(rowsBox, { position: "relative", height: "118px", display: "flex", alignItems: "center", direction: "ltr" });
      // the start side (A) is on the right in RTL
      const leftIsA = !X.fa;
      const mk = (v, n, col, isBetter, align) => {
        const cell = VK.div(row, { flex: "1", display: "flex", alignItems: "center", gap: "18px", justifyContent: align === "left" ? "flex-end" : "flex-start", flexDirection: align === "left" ? "row" : "row-reverse" });
        const val = VK.div(cell, { font: `${isBetter ? 900 : 700} ${isBetter ? 50 : 42}px/1 ${X.display}`, color: isBetter ? "#fff" : "rgba(248,250,252,.6)", minWidth: "130px", textAlign: align === "left" ? "right" : "left" });
        val.textContent = VK.digits(String(v ?? ""), X.dir);
        const tr = VK.div(cell, { width: "420px", height: "26px", borderRadius: "13px", background: "rgba(255,255,255,.08)", display: "flex", justifyContent: align === "left" ? "flex-end" : "flex-start", overflow: "hidden" });
        const fill = VK.div(tr, { width: (100 * Math.abs(n) / mx).toFixed(1) + "%", height: "100%", borderRadius: "13px", background: col, opacity: isBetter ? "1" : ".55", transformOrigin: align === "left" ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
        return { cell, fill, val };
      };
      const left = leftIsA ? mk(r.a, na, CA, better === "a", "left") : mk(r.b, nb, CB, better === "b", "left");
      const lab = VK.div(row, { width: "300px", flex: "0 0 300px", textAlign: "center", font: `800 ${X.fa ? 36 : 32}px/1.2 ${X.font}`, color: "#fff", direction: X.dir, padding: "0 10px" });
      VK.rich(lab, r.label);
      const right = leftIsA ? mk(r.b, nb, CB, better === "b", "right") : mk(r.a, na, CA, better === "a", "right");
      return { row, left, right, lab, i };
    });

    const winner = String(s.winner || "").toLowerCase();
    const tIn = 0.1, tVs = 0.75, tRows = 1.35;
    const tWin = winner ? Math.max(tRows + rows.length * 0.45 + 0.4, X.clock.t(s.winner_at, 0, tRows) || 0) : Infinity;
    let crown = null;
    if (winner === "a" || winner === "b") {
      crown = VK.pill(X, root, `★ ${s.winner_label || X.label("WINNER", "برنده")}`, { size: 34, style: { position: "absolute", top: "64px", [winner === "a" ? sideA : sideB]: "120px", opacity: "0" } });
    }
    X.cue(tIn, "whoosh-whip", "panels"); X.cue(tVs, "vine-boom", "VS"); rows.forEach((r, i) => X.cue(tRows + i * 0.45, "click-mech", "row"));
    if (isFinite(tWin)) X.cue(tWin, "success-chord", "winner");
    X.hold(Math.max(X.clock.end + 0.4, (isFinite(tWin) ? tWin : tRows + rows.length * 0.45) + 1.6));

    X.seek((t) => {
      const u = VK.tw(t, tIn, 0.55, "outExpo");
      // A comes from its own edge (start), B from the end edge
      pA.style.transform = `translate3d(${((X.fa ? 1 : -1) * (1 - u) * 1200).toFixed(1)}px,0,0)`;
      pB.style.transform = `translate3d(${((X.fa ? -1 : 1) * (1 - u) * 1200).toFixed(1)}px,0,0)`;
      [pA, pB].forEach((p) => { if (p.img) p.img.style.transform = `scale(${(1.12 - 0.06 * E.inOutCubic(t / 8)).toFixed(4)})`; });
      seam.style.opacity = E.smooth((t - tVs + 0.1) / 0.1).toFixed(3);
      VK.rise(hA, t, tIn + 0.25, { dist: 30 }); VK.rise(hB, t, tIn + 0.35, { dist: 30 });
      const v = VK.clamp((t - tVs) / 0.22, 0, 1);
      vs.style.opacity = (t >= tVs ? 1 : 0).toFixed(2);
      vs.style.transform = `scale(${VK.lerp(3, 1, E.inExpo(v)).toFixed(3)}) rotate(${((1 - v) * -30).toFixed(1)}deg)`;
      flash.style.opacity = (0.55 * VK.pulse(t, tVs + 0.2, 0.03, 0.35) * (t > tVs ? 1 : 0)).toFixed(3);
      const sh = VK.shake(t, tVs + 0.2, 0.35, 18, "vs");
      root.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      if (band) VK.rise(band, t, tRows - 0.2, { dist: 30, dur: 0.6, blur: 0, scale: 0.03 });
      rEls.forEach((r) => {
        const t0 = tRows + r.i * 0.45;
        VK.rise(r.row, t, t0, { dist: 20, dur: 0.5 });
        [r.left, r.right].forEach((c) => { c.fill.style.transform = `scaleX(${VK.tw(t, t0 + 0.1, 0.8, "outQuint").toFixed(3)})`; });
      });
      if (isFinite(tWin)) {
        const w = E.smooth((t - tWin) / 0.5);
        const loser = winner === "a" ? pB : pA, wp = winner === "a" ? pA : pB;
        loser.style.filter = `grayscale(${w.toFixed(2)}) brightness(${(1 - 0.45 * w).toFixed(2)})`;
        wp.style.filter = `saturate(${(1 + 0.3 * w).toFixed(2)})`;
        if (crown) { const cu = VK.tw(t, tWin, 0.5, "outBack"); VK.set(crown, { o: E.smooth((t - tWin) / 0.15), y: (1 - cu) * -40, s: 0.8 + 0.2 * cu }); }
      }
    });
  },
});
