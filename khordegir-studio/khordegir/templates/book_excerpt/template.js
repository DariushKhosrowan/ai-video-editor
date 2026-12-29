Stage.template({
  name: "book_excerpt",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "گزیده کتاب", "eyebrow", "abs", {
      right: padX, top: topY, color: accent, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const card = A.el("div", "card abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      padding: asp.isPortrait ? "38px" : "50px 60px",
      borderRight: `8px solid ${accent}`,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "28px",
    });
    A.enter(card, "card", 0, 0.15);

    const qt = A.text(card, s.quote ? `«${s.quote}»` : "", "h1", "", {
      fontSize: asp.isPortrait ? "36px" : "42px", lineHeight: 1.68, fontWeight: 800, color: col.text,
    });
    A.field("quote", qt);

    const refBox = A.el("div", "", card, { display: "flex", alignItems: "center", gap: "12px", paddingTop: "12px" });
    const bTitle = A.text(refBox, s.book_title || "", "h2", "", { fontSize: "28px", fontWeight: 900, color: accent });
    A.field("book_title", bTitle);

    if (s.author) {
      A.text(refBox, `— ${s.author}`, "body", "", { fontSize: "24px", color: col.muted });
      A.field("author", bTitle);
    }
  },
});
