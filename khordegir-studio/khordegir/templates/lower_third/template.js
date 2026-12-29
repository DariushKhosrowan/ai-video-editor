Stage.template({
  name: "lower_third",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 116 : 96);

    // Broadcast lower-third spotlight card positioned cleanly above bottom safe zone & clear of SCAM camera
    const stageWrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.isPortrait ? "34%" : "48%",
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "flex-end",
      alignItems: "flex-start",
      gap: "14px",
    });

    if (s.tag) {
      const tagEl = A.text(stageWrap, s.tag, "eyebrow", "", {
        padding: "8px 20px",
        borderRadius: "10px",
        background: A.color("accent"),
        color: "#090D16",
        fontWeight: 900,
        fontSize: "23px",
        letterSpacing: A.ltr ? "0.14em" : undefined,
      });
      A.field("tag", tagEl);
      A.enter(tagEl, "badge", 0, 0);
    }

    const plate = A.el("div", "card acc-b", stageWrap, {
      position: "relative",
      width: "100%",
      maxWidth: asp.isPortrait ? "100%" : "1140px",
      padding: asp.isPortrait ? "28px 28px" : "34px 42px",
      borderInlineStart: `10px solid ${A.color("accent")}`,
      display: "flex",
      flexDirection: "column",
      gap: "12px",
      textAlign: "start",
    });

    const nameEl = A.text(plate, s.name || "", "hero", "", {
      fontSize: asp.isPortrait ? "44px" : "58px",
      lineHeight: 1.2,
      color: col.text,
    });
    A.field("name", nameEl);

    if (s.role) {
      const roleEl = A.text(plate, s.role, "body", "", {
        fontSize: asp.isPortrait ? "28px" : "32px",
        lineHeight: 1.48,
        color: col.muted,
      });
      A.field("role", roleEl);
    }

    A.enter(plate, "card", 0, 0.06, {
      x: A.ltr ? -46 : 46,
      y: 0,
      ease: "vox",
    });
    A.sweepLine(plate, {
      width: 180,
      height: 5,
      origin: A.originStart,
      at: A.at("card", 0) + 0.18,
    });

    A.fit(plate, 0.58);
  },
});
