Stage.template({
  name: "phone_app_mockup",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "رابط کاربری موبایل", "eyebrow", "abs", {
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

    const rawFeats = Array.isArray(s.features) ? s.features : Stage.T.list(s.features);
    const features = (rawFeats.length ? rawFeats : ["ویژگی اول", "ویژگی دوم", "ویژگی سوم"]).slice(0, 4);

    const grid = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "360px 1fr",
      gap: "36px",
      alignItems: "center",
    });

    const phoneFrame = A.el("div", "card", grid, {
      height: "440px",
      borderRadius: "36px",
      border: `6px solid ${accent}`,
      padding: "24px",
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
    });
    A.enter(phoneFrame, "card", 0, 0.15);

    const appHeader = A.el("div", "", phoneFrame, { textAlign: "center" });
    const appNm = A.text(appHeader, s.app_name || "اپلیکیشن", "h2", "", { fontSize: "28px", fontWeight: 900, color: accent });
    A.field("app_name", appNm);

    const featsWrap = A.el("div", "", grid, { display: "flex", flexDirection: "column", gap: "16px" });
    A.field("features", featsWrap);

    const cardEls = [];
    features.forEach((f, i) => {
      const card = A.el("div", "card", featsWrap, {
        padding: "18px 24px",
        borderRight: `5px solid ${accent}`,
      });
      A.text(card, String(f), "body", "", { fontSize: "26px", fontWeight: 700, color: col.text });
      cardEls.push(card);
    });

    A.stepReveal(cardEls, { role: "card", at: A.at("card", 0, 0.3), minGap: 0.6, sfx: "card" });
  },
});
