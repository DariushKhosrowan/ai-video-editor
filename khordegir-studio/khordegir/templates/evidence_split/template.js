/* evidence_split — original study vs. replication as two documents on one desk: the original slides in,
   a moving page edge splits the frame, the replication slides out from behind it, verdict stamps land, and
   (phase "why") the differences between them are drawn as labelled bridges, ending on a caution mark.
   Same layout in both phases so two beats cut on an identical frame. */
Stage.template({
  name: "evidence_split",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), danger = A.color("danger"), muted = A.th.colors.muted;
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f };
    const smooth = (u) => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); };
    const back = (u) => { u = Math.max(0, Math.min(1, u)); const c1 = 1.7, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const phase = String(s.phase || "verdict");
    const cont = phase !== "verdict";
    const root = A.el("div", "es-root fullbleed", A.root, { position: "absolute", inset: "0", direction: "ltr", fontFamily: "Inter,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");

    const title = A.el("div", "t-hero", root, { position: "absolute", left: "120px", right: "120px", top: "64px", font: "900 60px/1.15 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textAlign: "center" });
    title.innerHTML = S.rich(s.title || "");
    const mkDoc = (side, d) => {
      const x = side === "L" ? 150 : 1010;
      const doc = A.el("div", "es-doc", root, { position: "absolute", left: x + "px", top: "200px", width: "760px", height: "640px", background: "#F4F0E6", color: "#111827",
        boxShadow: "0 40px 110px rgba(0,0,0,.6)", padding: "44px 52px", transformOrigin: side === "L" ? "100% 50%" : "0 50%" });
      const k = A.el("div", "", doc, { font: "800 22px Inter,sans-serif", letterSpacing: ".16em", color: side === "L" ? "#92400E" : "#991B1B" }); k.textContent = d.kicker || "";
      const h = A.el("div", "", doc, { font: "800 50px/1.12 Georgia,serif", margin: "14px 0 10px" }); h.textContent = d.headline || "";
      const a = A.el("div", "", doc, { font: "italic 500 26px/1.35 Georgia,serif", color: "#4B5563" }); a.textContent = d.authors || "";
      const lines = A.el("div", "", doc, { marginTop: "30px" });
      for (let i = 0; i < 6; i += 1) A.el("div", "", lines, { height: "13px", borderRadius: "7px", background: "#D6D0C3", margin: "0 0 17px", width: (58 + ((i * 29 + (side === "L" ? 5 : 17)) % 38)) + "%" });
      const f = A.el("div", "", doc, { font: "700 32px/1.3 Inter,Vazirmatn,sans-serif", marginTop: "10px" }); f.innerHTML = S.rich(d.finding || "");
      f.querySelectorAll("*").forEach((e) => { e.style.color = d.ok ? "#B45309" : "#B91C1C"; });
      const stamp = A.el("div", "es-stamp", doc, { position: "absolute", right: "34px", bottom: "34px", font: "900 34px/1 Montserrat,sans-serif", letterSpacing: ".08em",
        color: d.ok ? "#B45309" : "#B91C1C", border: `6px solid ${d.ok ? "#B45309" : "#B91C1C"}`, borderRadius: "12px", padding: "12px 18px", transform: "rotate(-8deg)", background: "rgba(255,255,255,.35)" });
      stamp.textContent = d.stamp || "";
      return { doc, stamp };
    };
    const L = mkDoc("L", { kicker: s.left_kicker, headline: s.left_headline, authors: s.left_authors, finding: s.left_finding, stamp: s.left_stamp, ok: true });
    const R = mkDoc("R", { kicker: s.right_kicker, headline: s.right_headline, authors: s.right_authors, finding: s.right_finding, stamp: s.right_stamp, ok: false });
    const edge = A.el("div", "", root, { position: "absolute", left: "958px", top: "170px", width: "4px", height: "700px", background: `linear-gradient(${accent},rgba(245,183,0,0))`, transformOrigin: "50% 0" });

    // phase "why": bridges listing what changed, then the caution mark
    const diffs = (Array.isArray(s.differences) ? s.differences : S.T.list(s.differences || "")).slice(0, 3);
    const bridges = diffs.map((d, i) => {
      const b = A.el("div", "es-bridge", root, { position: "absolute", left: "560px", width: "800px", top: (430 + i * 104) + "px", display: "flex", justifyContent: "center", zIndex: 5 });
      const chip = A.el("div", "", b, { font: "800 36px/1 Inter,sans-serif", color: "#111", background: accent, borderRadius: "999px", padding: "18px 34px", boxShadow: "0 20px 60px rgba(0,0,0,.55)" });
      const [label, word] = String(d).split("|");
      chip.textContent = label.trim();
      return { b, chip, at: clock.t((word || label.split(/\s+/).pop()).trim(), 1 + i * 0.8) ?? 1 + i * 0.8 };
    });
    let caution = null;
    if (s.caution) {
      caution = A.el("div", "", root, { position: "absolute", left: "0", right: "0", bottom: "70px", textAlign: "center", font: "900 52px/1.1 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", zIndex: 6 });
      caution.innerHTML = S.rich(s.caution);
    }

    const tR = clock.t(s.right_word || "replication", 1.0) ?? 1.0;
    const tStampR = clock.t(s.right_stamp_word || "not", tR + 0.8) ?? tR + 0.8;
    const tStampL = clock.t(s.left_stamp_word || "disputed", tStampR + 1.0) ?? tStampR + 1.0;
    const tCaution = s.caution ? (clock.t(s.caution_word || "caution", 3) ?? 3) : 99;
    S.onSeek((t) => {
      const pl = cont ? 1 : smooth(t / 0.7);
      L.doc.style.transform = `perspective(1800px) translateX(${(cont ? 0 : (1 - pl) * 400).toFixed(1)}px) rotateY(${(8 * pl).toFixed(2)}deg)`;
      L.doc.style.opacity = pl.toFixed(3);
      L.doc.style.left = (150 + (cont ? 0 : (1 - smooth((t - tR + 0.2) / 0.8)) * 430)).toFixed(1) + "px";
      const pr = cont ? 1 : smooth((t - tR + 0.2) / 0.8);
      R.doc.style.transform = `perspective(1800px) translateX(${((1 - pr) * -520).toFixed(1)}px) rotateY(${(-8 * pr).toFixed(2)}deg)`;
      R.doc.style.opacity = pr.toFixed(3);
      edge.style.transform = `scaleY(${pr.toFixed(3)})`;
      const sr = cont ? 1 : back((t - tStampR) / 0.35), sl = cont ? 1 : back((t - tStampL) / 0.35);
      R.stamp.style.opacity = Math.min(1, Math.max(0, sr) * 2).toFixed(3); R.stamp.style.transform = `rotate(-8deg) scale(${(2 - Math.max(0, sr)).toFixed(3)})`;
      L.stamp.style.opacity = Math.min(1, Math.max(0, sl) * 2).toFixed(3); L.stamp.style.transform = `rotate(-8deg) scale(${(2 - Math.max(0, sl)).toFixed(3)})`;
      title.style.opacity = (cont ? 1 : smooth((t - 0.2) / 0.5)).toFixed(3);
      const dim = bridges.length ? smooth((t - (bridges[0].at || 1) + 0.3) / 0.6) : 0;
      [L.doc, R.doc].forEach((d) => { d.style.filter = `brightness(${(1 - 0.6 * dim).toFixed(3)}) blur(${(2.5 * dim).toFixed(2)}px)`; });
      bridges.forEach((b) => { const q = back((t - b.at) / 0.45); b.b.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3); b.chip.style.transform = `scale(${Math.max(0, q).toFixed(3)})`; });
      if (caution) { const q = smooth((t - tCaution) / 0.6); caution.style.opacity = q.toFixed(3); caution.style.transform = `translateY(${((1 - q) * 24).toFixed(1)}px)`; }
    });
    if (S.fx && S.fx.cue) {
      if (!cont) { S.fx.cue(0.05, "paper-slide", "original"); S.fx.cue(tR, "paper-slide", "replication"); S.fx.cue(tStampR, "stamp-thud", "not repeated"); S.fx.cue(tStampL, "stamp-thud", "disputed"); }
      bridges.forEach((b) => S.fx.cue(b.at, "pop", "difference"));
    }
    S.tl.to({}, { duration: 2.5 }, 0);
  },
});
