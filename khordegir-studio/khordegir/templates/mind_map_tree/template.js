Stage.template({
  name: "mind_map_tree",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "نقشه ذهنی", "eyebrow", "abs", {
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

    const rawBranches = Array.isArray(s.branches) ? s.branches : Stage.T.list(s.branches);
    const branches = (rawBranches.length ? rawBranches : ["شاخه اول", "شاخه دوم", "شاخه سوم", "شاخه چهارم"]).slice(0, 5);

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "center",
      gap: "24px",
    });

    const centerBox = A.el("div", "card", wrap, {
      padding: "24px 44px",
      borderTop: `8px solid ${accent}`,
      background: `${accent}1C`,
    });
    const centerTxt = A.text(centerBox, s.center_title || "هسته مرکزی", "h1", "", { fontSize: "36px", fontWeight: 900, color: accent });
    A.field("center_title", centerTxt);
    A.enter(centerBox, "badge", 0, 0.1);

    const grid = A.el("div", "", wrap, {
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: "18px",
      width: "100%",
    });
    A.field("branches", grid);

    const cardEls = [];
    branches.forEach((b, i) => {
      const card = A.el("div", "card", grid, {
        padding: "20px 24px",
        borderRight: `5px solid #38BDF8`,
      });
      A.text(card, String(b), "body", "", { fontSize: "26px", fontWeight: 700, color: col.text });
      cardEls.push(card);
    });

    A.stepReveal(cardEls, { role: "card", at: A.at("card", 0, 0.45), minGap: 0.55, sfx: "card" });
  },
});
