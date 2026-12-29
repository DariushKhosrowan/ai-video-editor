Stage.template({
  name: "pyramid_stack",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "ساختار هرمی", "eyebrow", "abs", {
      right: padX, top: topY, color: accent, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "42px" : "48px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const rawTiers = Array.isArray(s.tiers) ? s.tiers : Stage.T.list(s.tiers);
    const tiers = (rawTiers.length ? rawTiers : [
      { title: "نوک هرم", desc: "بخش نهایی" },
      { title: "لایه میانی", desc: "تنه اصلی" },
      { title: "پایه هرم", desc: "بنیان محکم" },
    ]).slice(0, 5).map((t, i) => {
      if (t && typeof t === "object") {
        return { title: String(t.title || `طبقه ${i + 1}`), desc: String(t.desc || "") };
      }
      const p = String(t).split("|");
      return { title: (p[0] || `طبقه ${i + 1}`).trim(), desc: (p[1] || "").trim() };
    });

    const stackWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "16px",
      alignItems: "center",
    });
    A.field("tiers", stackWrap);

    const series = [accent, "#38BDF8", "#34D399", "#A78BFA", "#F59E0B"];
    const cardEls = [];
    const n = tiers.length;

    tiers.forEach((tr, i) => {
      const widthPct = Math.round(55 + (i / Math.max(1, n - 1)) * 45);
      const accentC = series[i % series.length];
      const card = A.el("div", "card", stackWrap, {
        width: `${widthPct}%`,
        padding: "20px 28px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "20px",
        borderRight: `6px solid ${accentC}`,
      });
      A.text(card, tr.title, "h2", "", { fontSize: "28px", fontWeight: 800, color: accentC });
      if (tr.desc) A.text(card, tr.desc, "body", "", { fontSize: "23px", color: col.muted });
      cardEls.push(card);
    });

    A.stepReveal(cardEls, { role: "card", at: A.at("card", 0, 0.25), minGap: 0.62, sfx: "card" });
  },
});
