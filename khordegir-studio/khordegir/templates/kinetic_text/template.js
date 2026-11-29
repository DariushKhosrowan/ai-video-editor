Stage.template({
  name: "kinetic_text",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const centered = String(s.align || "center").toLowerCase() === "center";
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 88);

    // Subtle atmospheric radial spotlight behind the kinetic phrase
    const glow = A.el("div", "abs", A.root, {
      left: centered ? `${leftEdge + (A.W - leftEdge - rightEdge) * 0.5}px` : `${leftEdge + 260}px`,
      top: "50%",
      width: asp.isPortrait ? "680px" : "920px",
      height: asp.isPortrait ? "340px" : "420px",
      transform: "translate(-50%, -50%)",
      borderRadius: "999px",
      pointerEvents: "none",
      background: `radial-gradient(circle, ${A.color("accent")}1E 0%, transparent 72%)`,
    });
    Stage.tl.fromTo(glow, { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: A.dur("dramatic"), ease: Stage.ease("fluid"), immediateRender: true }, 0.08);

    const wrap = A.el("div", "col", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      justifyContent: "center",
      alignItems: centered ? "center" : "flex-start",
      textAlign: centered ? "center" : "start",
      gap: "24px",
    });

    if (s.eyebrow) {
      const ey = A.text(wrap, s.eyebrow, "eyebrow", "badge acc", {
        padding: "8px 20px",
        letterSpacing: A.ltr ? "0.14em" : "0.02em",
        fontSize: asp.isPortrait ? "24px" : "24px",
      });
      A.field("eyebrow", ey);
      A.enter(ey, "eyebrow", 0, 0);
    }

    const hero = A.text(wrap, s.text || "", "hero", "", {
      fontSize: asp.isPortrait ? "64px" : (A.scam ? "76px" : "88px"),
      lineHeight: 1.24,
      maxWidth: "96%",
    });
    A.field("text", hero);
    const titleEnd = A.kinetic(hero, {
      at: A.at("title"),
      mode: s.textMotion || s.text_motion || "rise-mask",
      role: "title",
      stagger: 0.055,
      ease: "vox",
    });

    A.sweepLine(wrap, {
      width: asp.isPortrait ? 180 : 240,
      height: 6,
      origin: centered ? "50% 50%" : A.originStart,
      at: Math.max(A.at("title") + 0.14, titleEnd - 0.18),
    });

    if (s.subtext) {
      const sub = A.text(wrap, s.subtext, "body", "", {
        color: col.muted,
        fontSize: asp.isPortrait ? "30px" : "34px",
        maxWidth: "86%",
      });
      A.field("subtext", sub);
      A.enter(sub, "body", 0, Math.max(0, titleEnd - A.at("body")));
    }

    A.fit(wrap, 0.52);
  },
});
