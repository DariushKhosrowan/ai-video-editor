Stage.template({
  name: "punch_in",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const tone = Stage.T.tone(s.tone) || (s.tone === "good" ? "good" : "accent");
    const accentCol = A.color(tone);
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 90);
    const cx = leftEdge + (A.W - leftEdge - rightEdge) * 0.5;

    // Dramatic halo glow behind punch-in statement (zoom strictly within Stage.ZOOM_CAP)
    const halo = A.el("div", "abs", A.root, {
      left: cx + "px",
      top: "49%",
      width: asp.isPortrait ? "640px" : "880px",
      height: asp.isPortrait ? "340px" : "440px",
      transform: "translate(-50%, -50%)",
      borderRadius: "999px",
      pointerEvents: "none",
      background: `radial-gradient(circle, ${accentCol}2E 0%, transparent 70%)`,
    });
    Stage.tl.fromTo(halo, { opacity: 0, scale: 0.72 }, { opacity: 1, scale: Stage.capZoom(1.04), duration: A.dur("expressive"), ease: Stage.ease("vox"), immediateRender: true }, 0.08);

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

    if (s.eyebrow) {
      const ey = A.text(box, s.eyebrow, "eyebrow", "badge " + (tone === "danger" ? "dng" : "acc"), {
        padding: "10px 24px",
        fontSize: "24px",
        letterSpacing: A.ltr ? "0.16em" : undefined,
      });
      A.field("eyebrow", ey);
      A.enter(ey, "badge", 0, 0);
    }

    const plate = A.el("div", "card" + (tone === "danger" ? " dng-b" : " acc-b"), box, {
      position: "relative",
      padding: asp.isPortrait ? "36px 28px" : "46px 56px",
      borderWidth: "2px",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      gap: "18px",
      maxWidth: "96%",
      boxShadow: `0 24px 68px rgba(0,0,0,0.48), 0 0 0 1px ${accentCol}44`,
    });

    const txt = A.text(plate, s.text || "", "hero", "", {
      fontSize: asp.isPortrait ? "64px" : (A.scam ? "78px" : "92px"),
      fontWeight: 900,
      lineHeight: 1.16,
      letterSpacing: A.ltr ? "-0.015em" : undefined,
      color: col.text,
    });
    A.field("text", txt);

    // Crisp punch-in scale reveal strictly honoring Stage zoom cap <= 1.06
    Stage.tl.fromTo(
      plate,
      { opacity: 0, scale: 0.90, y: 24 },
      { opacity: 1, scale: 1, y: 0, duration: A.dur("base"), ease: Stage.ease("spring"), immediateRender: true },
      A.at("title")
    );
    if (Stage.fx) Stage.fx.cue(A.at("title"), "whoosh", String(s.text || "").slice(0, 28));

    if (s.caption) {
      const cap = A.text(plate, s.caption, "body", "", {
        fontSize: asp.isPortrait ? "28px" : "32px",
        color: col.muted,
        maxWidth: "900px",
      });
      A.field("caption", cap);
      A.enter(cap, "body", 0, 0.22);
    }

    A.fit(box, 0.54);
  },
});
