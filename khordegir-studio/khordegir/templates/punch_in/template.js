Stage.template({
  name: "punch_in",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const tone = Stage.T.tone(s.tone) || (s.tone === "good" ? "good" : "accent");
    const accentCol = A.color(tone);
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 90);
    const cx = leftEdge + (A.W - leftEdge - rightEdge) * 0.5;

    // Dramatic radial focus vignette (zoom strictly within Stage.ZOOM_CAP)
    const halo = A.el("div", "abs", A.root, {
      left: cx + "px",
      top: "49%",
      width: asp.isPortrait ? "640px" : "920px",
      height: asp.isPortrait ? "340px" : "460px",
      transform: "translate(-50%, -50%)",
      borderRadius: "999px",
      pointerEvents: "none",
      background: `radial-gradient(circle, ${accentCol}28 0%, transparent 70%)`,
    });
    Stage.tl.fromTo(halo, { opacity: 0, scale: 0.78 }, { opacity: 1, scale: Stage.capZoom(1.04), duration: A.dur("expressive"), ease: Stage.ease("vox"), immediateRender: true }, 0.08);

    const box = A.el("div", "col", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      justifyContent: "center",
      alignItems: "center",
      textAlign: "center",
      gap: "24px",
    });

    // Unboxed architectural eyebrow + hairline rule (zero pill enclosures)
    if (s.eyebrow) {
      const eyWrap = A.el("div", "", box, {
        display: "inline-flex",
        alignItems: "center",
        gap: "14px",
      });
      A.el("span", "", eyWrap, { width: "26px", height: "2px", background: accentCol });
      const ey = A.text(eyWrap, s.eyebrow, "eyebrow", "", {
        fontSize: "21px",
        fontWeight: 700,
        letterSpacing: A.ltr ? "0.2em" : undefined,
        color: accentCol,
      });
      A.el("span", "", eyWrap, { width: "26px", height: "2px", background: accentCol });
      A.field("eyebrow", ey);
      A.enter(eyWrap, "eyebrow", 0, 0);
    }

    const plate = A.el("div", "card", box, {
      position: "relative",
      padding: asp.isPortrait ? "40px 30px" : "52px 64px",
      background: isLight
        ? "rgba(255,255,255,0.92)"
        : "linear-gradient(165deg, rgba(16,22,36,0.92), rgba(9,13,22,0.95))",
      border: `1px solid ${tone === "danger" ? "rgba(239,68,68,0.36)" : "rgba(245,183,0,0.34)"}`,
      borderTop: `3px solid ${accentCol}`,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      gap: "22px",
      maxWidth: "96%",
      boxShadow: `0 28px 72px rgba(0,0,0,0.52)`,
    });

    const txt = A.text(plate, s.text || "", "hero", "", {
      fontSize: asp.isPortrait ? "64px" : (A.scam ? "80px" : "94px"),
      fontWeight: 900,
      lineHeight: 1.14,
      letterSpacing: A.ltr ? "-0.02em" : undefined,
      color: col.text,
    });
    A.field("text", txt);

    // Crisp punch-in scale reveal strictly honoring Stage zoom cap <= 1.06
    Stage.tl.fromTo(
      plate,
      { opacity: 0, scale: 0.92, y: 20 },
      { opacity: 1, scale: 1, y: 0, duration: 0.72, ease: Stage.ease("vox"), immediateRender: true },
      A.at("title")
    );
    if (Stage.fx) Stage.fx.cue(A.at("title"), "whoosh", String(s.text || "").slice(0, 28));

    if (s.caption) {
      const cap = A.text(plate, s.caption, "body", "", {
        fontSize: asp.isPortrait ? "26px" : "29px",
        color: isLight ? "rgba(15,23,42,0.74)" : "rgba(226,232,240,0.86)",
        maxWidth: "860px",
        paddingTop: "14px",
        borderTop: `1px solid ${isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)"}`,
      });
      A.field("caption", cap);
      A.enter(cap, "body", 0, 0.14);
    }

    A.fit(box, 0.54);
  },
});
