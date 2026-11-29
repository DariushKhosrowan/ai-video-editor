Stage.template({
  name: "quote_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const tone = Stage.T.tone(s.tone) || (s.tone === "good" ? "good" : "accent");
    const accentCol = A.color(tone);
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 90);

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "20px",
    });

    if (s.eyebrow) {
      const ey = A.text(wrap, s.eyebrow, "eyebrow", "", {
        color: accentCol,
        letterSpacing: A.ltr ? "0.14em" : undefined,
        fontSize: "25px",
      });
      A.field("eyebrow", ey);
      A.enter(ey, "eyebrow", 0, 0);
    }

    const card = A.el("div", "card" + (tone === "danger" ? " dng-b" : " acc-b"), wrap, {
      position: "relative",
      padding: asp.isPortrait ? "36px 32px" : "44px 50px",
      borderInlineStart: `9px solid ${accentCol}`,
      display: "flex",
      flexDirection: "column",
      gap: "26px",
      overflow: "hidden",
      textAlign: "start",
    });

    // Subtle giant typographic quote glyph watermark
    const mark = A.el("div", "abs", card, {
      top: "-22px",
      [A.end]: "28px",
      fontSize: "210px",
      fontWeight: 900,
      lineHeight: 1,
      color: accentCol,
      opacity: 0.14,
      pointerEvents: "none",
      fontFamily: "Georgia, serif",
    });
    mark.textContent = "“";

    const qEl = A.text(card, s.quote || s.text || "", "quote", "", {
      fontSize: asp.isPortrait ? "42px" : "48px",
      lineHeight: 1.44,
      color: col.text,
      position: "relative",
      zIndex: 2,
    });
    A.field("quote", qEl);

    A.enter(card, "card", 0, 0);
    A.kinetic(qEl, {
      at: A.at("title") + 0.06,
      mode: s.textMotion || s.text_motion || "rise-mask",
      role: "title",
      stagger: 0.036,
      ease: "vox",
    });

    if (s.author || s.role) {
      const foot = A.el("div", "", card, {
        display: "flex",
        alignItems: "center",
        gap: "16px",
        paddingTop: "18px",
        borderTop: `1px solid ${col.cardBorder || "rgba(255,255,255,0.12)"}`,
        position: "relative",
        zIndex: 2,
      });
      A.el("div", "", foot, {
        width: "44px",
        height: "5px",
        borderRadius: "3px",
        background: accentCol,
        flexShrink: "0",
      });
      const attr = A.el("div", "", foot, { display: "flex", flexDirection: "column", gap: "2px" });
      if (s.author) {
        const au = A.text(attr, s.author, "label", "", { fontSize: "28px", color: col.text, fontWeight: 800 });
        A.field("author", au);
      }
      if (s.role) {
        const rl = A.text(attr, s.role, "caption", "", { fontSize: "23px", color: col.muted });
        A.field("role", rl);
      }
      A.enter(foot, "body", 0, 0.25);
    }

    A.fit(wrap, 0.56);
  },
});
