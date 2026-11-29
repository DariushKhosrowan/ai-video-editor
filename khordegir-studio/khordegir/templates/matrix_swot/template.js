Stage.template({
  name: "matrix_swot",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;

    const ey = A.text(A.root, s.eyebrow || "ماتریس SWOT", "eyebrow", "abs", {
      right: padX, top: topY, color: A.color("accent"), fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "42px" : "48px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const gridWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: "20px",
      alignItems: "stretch",
    });

    const cardEls = [];

    // Strengths
    const cardS = A.el("div", "card", gridWrap, {
      padding: asp.isPortrait ? "22px 26px" : "28px 32px",
      borderTop: `7px solid ${A.color("good")}`,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: "14px",
    });
    const lblS = A.text(cardS, "نقاط قوت (Strengths)", "h2", "", { fontSize: "28px", fontWeight: 800, color: A.color("good") });
    A.field("strengths", lblS);
    A.text(cardS, s.strengths || "", "body", "", { fontSize: asp.isPortrait ? "26px" : "28px", lineHeight: 1.6, color: col.text });
    cardEls.push(cardS);

    // Weaknesses
    const cardW = A.el("div", "card", gridWrap, {
      padding: asp.isPortrait ? "22px 26px" : "28px 32px",
      borderTop: `7px solid ${A.color("danger")}`,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: "14px",
    });
    const lblW = A.text(cardW, "نقاط ضعف (Weaknesses)", "h2", "", { fontSize: "28px", fontWeight: 800, color: A.color("danger") });
    A.field("weaknesses", lblW);
    A.text(cardW, s.weaknesses || "", "body", "", { fontSize: asp.isPortrait ? "26px" : "28px", lineHeight: 1.6, color: col.text });
    cardEls.push(cardW);

    // Opportunities
    const cardO = A.el("div", "card", gridWrap, {
      padding: asp.isPortrait ? "22px 26px" : "28px 32px",
      borderTop: `7px solid #38BDF8`,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: "14px",
    });
    const lblO = A.text(cardO, "فرصت‌ها (Opportunities)", "h2", "", { fontSize: "28px", fontWeight: 800, color: "#38BDF8" });
    A.field("opportunities", lblO);
    A.text(cardO, s.opportunities || "", "body", "", { fontSize: asp.isPortrait ? "26px" : "28px", lineHeight: 1.6, color: col.text });
    cardEls.push(cardO);

    // Threats
    const cardT = A.el("div", "card", gridWrap, {
      padding: asp.isPortrait ? "22px 26px" : "28px 32px",
      borderTop: `7px solid #F59E0B`,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: "14px",
    });
    const lblT = A.text(cardT, "تهدیدها (Threats)", "h2", "", { fontSize: "28px", fontWeight: 800, color: "#F59E0B" });
    A.field("threats", lblT);
    A.text(cardT, s.threats || "", "body", "", { fontSize: asp.isPortrait ? "26px" : "28px", lineHeight: 1.6, color: col.text });
    cardEls.push(cardT);

    A.stepReveal(cardEls, { role: "card", at: A.at("card", 0, 0.25), minGap: 0.65, sfx: "card" });
  },
});
