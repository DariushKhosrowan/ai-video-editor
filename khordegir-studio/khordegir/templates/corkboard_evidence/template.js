Stage.template({
  name: "corkboard_evidence",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");
    const dangerClr = A.color("danger");

    const ey = A.text(A.root, s.eyebrow || "تخته شواهد", "eyebrow", "abs", {
      right: padX, top: topY, color: dangerClr, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "42px" : "48px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const rawClues = Array.isArray(s.clues) ? s.clues : Stage.T.list(s.clues);
    const clues = (rawClues.length ? rawClues : ["سرنخ اول", "سرنخ دوم", "سرنخ سوم"]).slice(0, 4);

    const grid = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: "24px",
      alignItems: "stretch",
    });
    A.field("clues", grid);

    const cardEls = [];
    clues.forEach((c, i) => {
      const card = A.el("div", "card", grid, {
        padding: "26px 30px",
        background: col.isDark === false ? "#FFFDF5" : "#1A1A18",
        borderTop: `6px solid ${dangerClr}`,
      });
      A.text(card, String(c), "body", "", { fontSize: "26px", lineHeight: 1.6, color: col.text, fontWeight: 700 });
      cardEls.push(card);
    });

    A.stepReveal(cardEls, { role: "card", at: A.at("card", 0, 0.25), minGap: 0.65, sfx: "card" });
  },
});
