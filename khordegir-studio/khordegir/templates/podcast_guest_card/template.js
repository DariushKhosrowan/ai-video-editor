Stage.template({
  name: "podcast_guest_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "مهمان پادکست", "eyebrow", "abs", {
      right: padX, top: topY, color: accent, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const card = A.el("div", "card abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      padding: asp.isPortrait ? "34px" : "44px 52px",
      borderTop: `8px solid ${accent}`,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "22px",
    });
    A.enter(card, "card", 0, 0.15);

    const nameEl = A.text(card, s.guest_name || "", "h1", "", { fontSize: asp.isPortrait ? "46px" : "54px", fontWeight: 900, color: accent });
    A.field("guest_name", nameEl);

    const titleEl = A.text(card, s.guest_title || "", "h2", "", { fontSize: "32px", fontWeight: 700, color: col.text });
    A.field("guest_title", titleEl);

    if (s.bio) {
      const bioEl = A.text(card, s.bio, "body", "", { fontSize: "26px", lineHeight: 1.6, color: col.muted });
      A.field("bio", bioEl);
    }

    if (s.quote) {
      const qBox = A.el("div", "", card, {
        padding: "18px 24px", borderRadius: "12px",
        background: col.isDark === false ? "rgba(0,0,0,0.04)" : "rgba(255,255,255,0.05)",
        borderRight: `5px solid ${accent}`,
      });
      const qTxt = A.text(qBox, `«${s.quote}»`, "body", "", { fontSize: "26px", fontWeight: 700, color: col.text });
      A.field("quote", qTxt);
      A.springReveal(qBox, { at: A.at("card", 0, 0.45), fromY: 16 });
    }
  },
});
