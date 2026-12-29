/* evidence_doc — research "uncovered" on paper: a study sheet slides into frame, a highlighter sweeps our
   plain-language summary of the finding, the number rises out of the highlight, and the caveat (sample size,
   pilot, etc.) is pinned as large as the number and STAYS on screen. Grey lines stand in for body text —
   nothing on the sheet pretends to quote the paper. */
Stage.template({
  name: "evidence_doc",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), danger = A.color("danger"), muted = A.th.colors.muted;
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f };
    const smooth = (u) => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); };
    const root = A.el("div", "ed-root fullbleed", A.root, { position: "absolute", inset: "0", direction: "ltr", fontFamily: "Inter,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");

    const paper = A.el("div", "ed-paper", root, { position: "absolute", left: "120px", top: "150px", width: "860px", height: "820px", background: "#F4F0E6",
      boxShadow: "0 50px 120px rgba(0,0,0,.6), 0 2px 0 rgba(255,255,255,.4) inset", transformOrigin: "50% 60%", padding: "62px 70px", color: "#1F2937", overflow: "hidden" });
    const jr = A.el("div", "", paper, { font: "700 20px/1.3 Inter,sans-serif", letterSpacing: ".16em", color: "#6B7280", textTransform: "uppercase" }); jr.textContent = s.paper_label || "Journal article";
    const ttl = A.el("div", "", paper, { font: "800 42px/1.18 Georgia,'Times New Roman',serif", color: "#111827", margin: "18px 0 10px" }); ttl.textContent = s.paper_title || "";
    const au = A.el("div", "", paper, { font: "italic 500 24px/1.3 Georgia,serif", color: "#4B5563", marginBottom: "34px" }); au.textContent = s.paper_authors || "";
    const lines = [];
    const mkLines = (n, r) => { for (let i = 0; i < n; i += 1) lines.push(A.el("div", "", paper, { height: "14px", borderRadius: "7px", background: "#D6D0C3", margin: "0 0 18px", width: (62 + ((i * 37 + r) % 34)) + "%" })); };
    mkLines(4, 3);
    const hlWrap = A.el("div", "", paper, { position: "relative", margin: "10px 0 28px", padding: "6px 4px" });
    const hl = A.el("div", "", hlWrap, { position: "absolute", left: "-8px", right: "-8px", top: "0", bottom: "0", background: "rgba(245,183,0,.55)", transformOrigin: "0 50%", borderRadius: "6px", mixBlendMode: "multiply" });
    const sent = A.el("div", "", hlWrap, { position: "relative", font: "700 38px/1.32 Inter,Vazirmatn,sans-serif", color: "#111827" });
    sent.innerHTML = S.rich(s.sentence || "");
    sent.querySelectorAll("*").forEach((e) => { e.style.color = "#9A3412"; });
    mkLines(5, 11);

    // right column: the number + the caveat, equal weight
    const col = A.el("div", "ed-col", root, { position: "absolute", left: "1060px", right: "110px", top: "150px", bottom: "120px", display: "flex", flexDirection: "column", justifyContent: "center" });
    const ey = A.el("div", "t-eyebrow", col, { color: accent, font: "800 26px Inter,sans-serif", letterSpacing: ".2em", marginBottom: "12px" }); ey.textContent = s.eyebrow || "";
    const num = A.el("div", "t-number", col, { font: "900 250px/1 Montserrat,Vazirmatn,sans-serif", color: A.color(s.color || "accent"), letterSpacing: "-.02em" });
    const statTxt = String(s.stat || "");
    const m = statTxt.match(/^([^0-9]*)([0-9.,]+)(.*)$/);
    const statV = m ? Number(m[2].replace(/,/g, "")) : 0, pre = m ? m[1] : "", suf = m ? m[3] : statTxt;
    const lab = A.el("div", "t-h1", col, { font: "700 40px/1.25 Inter,Vazirmatn,sans-serif", color: "#F8FAFC", marginTop: "6px" }); lab.innerHTML = S.rich(s.label || "");
    const cav = A.el("div", "ed-caveat", col, { marginTop: "34px", display: "flex", alignItems: "center", gap: "22px", padding: "18px 26px", border: `3px solid ${danger}`, borderRadius: "16px", background: "rgba(127,29,29,.22)", alignSelf: "flex-start" });
    const cavN = A.el("div", "", cav, { font: "900 128px/1 Montserrat,sans-serif", color: "#FCA5A5" }); cavN.textContent = s.caveat_value || "";
    const cavT = A.el("div", "", cav, { font: "800 40px/1.18 Inter,sans-serif", color: "#FECACA", maxWidth: "520px" }); cavT.innerHTML = S.rich(s.caveat || "");
    let take = null;
    if (s.takeaway) { take = A.el("div", "t-body", col, { font: "600 31px/1.4 Inter,Vazirmatn,sans-serif", color: "#E2E8F0", marginTop: "26px" }); take.innerHTML = S.rich(s.takeaway); }

    const tCav = clock.t(s.caveat_word || s.caveat_value || "", 0.6) ?? 0.6;
    const tStat = clock.t(s.stat_word || String(statV), 1.4) ?? 1.4;
    const tHl = Math.max(0.5, tStat - 0.5);
    S.onSeek((t) => {
      const pe = smooth(t / 0.8);
      paper.style.transform = `perspective(1800px) translate3d(${(-200 * (1 - pe)).toFixed(1)}px,${(40 * (1 - pe)).toFixed(1)}px,0) rotateY(${(14 - 6 * pe).toFixed(2)}deg) rotateZ(${(-3 + 0.8 * Math.min(1, t / 6)).toFixed(2)}deg) scale(${(1 + 0.04 * Math.min(1, t / 6)).toFixed(3)})`;
      paper.style.opacity = pe.toFixed(3);
      hl.style.transform = `scaleX(${smooth((t - tHl) / 0.7).toFixed(4)})`;
      const ps = smooth((t - tStat) / 0.9);
      num.textContent = pre + S.fmt(statV * ps, 0) + suf;
      num.style.opacity = Math.min(1, ps * 3).toFixed(3);
      num.style.transform = `translateY(${((1 - ps) * 50).toFixed(1)}px)`;
      lab.style.opacity = smooth((t - tStat - 0.3) / 0.5).toFixed(3);
      ey.style.opacity = smooth((t - 0.2) / 0.5).toFixed(3);
      const pc = smooth((t - tCav) / 0.5);
      cav.style.opacity = pc.toFixed(3);
      cav.style.transform = `scale(${(1.15 - 0.15 * pc).toFixed(3)})`;
      if (take) take.style.opacity = smooth((t - tStat - 1.2) / 0.6).toFixed(3);
    });
    if (S.fx && S.fx.cue) { S.fx.cue(0.05, "paper-slide", "sheet in"); S.fx.cue(tHl, "swish", "highlighter"); S.fx.cue(tCav, "stamp-thud", "caveat pinned"); }
    S.tl.to({}, { duration: tStat + 1.6 }, 0);
  },
});
