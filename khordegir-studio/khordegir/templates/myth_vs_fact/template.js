Stage.template({
  name: "myth_vs_fact",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;

    const dangerClr = A.color("danger");
    const factClr = A.color("accent");
    const goodClr = A.color("good");

    const ey = A.text(A.root, s.eyebrow || "باور غلط در برابر واقعیت", "eyebrow", "abs", {
      right: padX, top: topY, color: factClr, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "44px" : "50px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const stacked = asp.isPortrait || A.scam;
    const grid = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: padX,
      top: topY + (asp.isPortrait ? 186 : 154),
      bottom: A.scam ? 105 : (s.source ? 112 : 76),
      display: "grid",
      gridTemplateColumns: stacked ? "1fr" : "1fr 1fr",
      gap: stacked ? "22px" : "28px",
      alignItems: "stretch",
    });

    // Myth Card (enters first, gets red strikethrough & dims to yield attention)
    const mythCard = A.el("div", "card", grid, {
      padding: stacked ? "28px 30px" : "38px 36px",
      borderTop: `7px solid ${dangerClr}`,
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: "18px",
      position: "relative",
    });

    const mythHead = A.el("div", "", mythCard, { display: "flex", alignItems: "center", gap: "14px" });
    const crossBadge = A.el("div", "", mythHead, {
      width: "44px", height: "44px", borderRadius: "50%", background: dangerClr, color: "#FFFFFF",
      display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, fontSize: "24px", flexShrink: "0",
    });
    crossBadge.textContent = "✕";

    const mythLbl = A.text(mythHead, s.myth_label || "باور غلط", "h2", "", {
      color: dangerClr, fontWeight: 900, fontSize: stacked ? "28px" : "32px",
    });
    A.field("myth_label", mythLbl);

    const mythBody = A.text(mythCard, s.myth_text || "", "body", "", {
      fontSize: stacked ? "28px" : "33px",
      lineHeight: 1.65,
      color: col.text,
      fontWeight: 600,
    });
    A.field("myth_text", mythBody);

    const mythEnterAt = A.at("card", 0, 0.2);
    A.enter(mythCard, "card", 0, 0, { at: mythEnterAt });
    const strikeAt = mythEnterAt + 0.68;
    A.sweepStrike(mythBody, { at: strikeAt, dur: 0.48, color: dangerClr });
    Stage.tl.to(mythCard, { opacity: 0.56, duration: 0.42, ease: "power2.out" }, strikeAt + 0.35);

    // Fact Card (enters after strike with springReveal + highlightSpan)
    const factCard = A.el("div", "card", grid, {
      padding: stacked ? "28px 30px" : "38px 36px",
      borderTop: `7px solid ${factClr}`,
      background: isLight ? "rgba(255,214,0,0.08)" : "rgba(255,214,0,0.06)",
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: "18px",
      position: "relative",
    });

    const factHead = A.el("div", "", factCard, { display: "flex", alignItems: "center", gap: "14px" });
    const okBadge = A.el("div", "", factHead, {
      width: "44px", height: "44px", borderRadius: "50%", background: goodClr, color: "#FFFFFF",
      display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 900, fontSize: "24px", flexShrink: "0",
    });
    okBadge.textContent = "✓";

    const factLbl = A.text(factHead, s.fact_label || "واقعیت", "h2", "", {
      color: factClr, fontWeight: 900, fontSize: stacked ? "28px" : "32px",
    });
    A.field("fact_label", factLbl);

    const factBody = A.text(factCard, s.fact_text || "", "body", "", {
      fontSize: stacked ? "28px" : "33px",
      lineHeight: 1.65,
      color: col.text,
      fontWeight: 700,
    });
    A.field("fact_text", factBody);

    const factAt = strikeAt + 0.42;
    const factEnd = A.springReveal(factCard, { at: factAt, fromY: 28, fromScale: 0.9, maxScale: 1.045, dampingRatio: 0.62 });

    const hlPhrase = String(s.highlight_phrase || "").trim();
    if (hlPhrase) {
      A.field("highlight_phrase", factBody);
      A.highlightSpan(factBody, hlPhrase, { at: factAt + 0.45, dur: 0.58, color: factClr });
    }

    if (s.source) {
      const srcEl = A.text(A.root, `منبع: ${s.source}`, "caption", "abs", {
        right: padX, bottom: A.scam ? 42 : 44, fontSize: "21px", color: col.muted,
      });
      A.field("source", srcEl);
      A.enter(srcEl, "note", 0, 0, { at: factEnd + 0.15 });
    }
  },
});
