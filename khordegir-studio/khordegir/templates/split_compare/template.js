Stage.template({
  name: "split_compare",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 96 : 80));

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: h.bottom + 24,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "20px",
    });

    const row = A.el("div", "", wrap, {
      position: "relative",
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: asp.isPortrait ? "24px" : "34px",
      alignItems: "stretch",
      flex: "1",
      maxHeight: asp.isPortrait ? "none" : "520px",
    });

    const buildSide = (icon, title, body, toneKey, keys, idx) => {
      const tone = Stage.T.tone(toneKey) || (toneKey === "muted" ? "muted" : "accent");
      const cls = "card" + (tone === "danger" ? " dng-b" : tone === "accent" ? " acc-b" : "");
      const card = A.el("div", cls, row, {
        position: "relative",
        padding: asp.isPortrait ? "26px 26px" : "32px 34px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-start",
        gap: "16px",
        textAlign: "start",
        borderTop: `6px solid ${A.color(tone)}`,
      });
      const head = A.el("div", "", card, {
        display: "flex",
        alignItems: "center",
        gap: "14px",
      });
      if (icon) {
        const ic = A.el("div", "", head, { fontSize: "48px", lineHeight: 1 });
        ic.textContent = icon;
        A.field(keys.icon, ic);
      }
      const ti = A.text(head, title || "", "h2", "", {
        fontSize: asp.isPortrait ? "36px" : "38px",
        color: tone === "muted" ? col.text : A.color(tone),
      });
      A.field(keys.title, ti);

      const lines = String(body || "").split("\n").map((x) => x.trim()).filter(Boolean);
      const bodyBox = A.el("div", "", card, {
        display: "flex",
        flexDirection: "column",
        gap: "12px",
        marginTop: "6px",
      });
      A.field(keys.body, bodyBox);
      if (lines.length <= 1) {
        A.text(bodyBox, lines[0] || "", "body", "", {
          fontSize: asp.isPortrait ? "30px" : "32px",
          lineHeight: 1.5,
          color: col.text,
        });
      } else {
        lines.forEach((ln) => {
          const item = A.el("div", "", bodyBox, { display: "flex", alignItems: "flex-start", gap: "12px" });
          A.el("span", "", item, {
            width: "10px",
            height: "10px",
            borderRadius: "50%",
            background: A.color(tone),
            marginTop: "15px",
            flexShrink: "0",
          });
          A.text(item, ln, "body", "", {
            fontSize: asp.isPortrait ? "28px" : "29px",
            lineHeight: 1.48,
            color: col.body || col.text,
          });
        });
      }
      A.enter(card, "card", idx, 0);
      return card;
    };

    buildSide(s.a_icon, s.a_title, s.a_body, s.a_tone || "muted", { icon: "a_icon", title: "a_title", body: "a_body" }, 0);
    buildSide(s.b_icon, s.b_title, s.b_body, s.b_tone || "accent", { icon: "b_icon", title: "b_title", body: "b_body" }, 1);

    // Center VS badge (between the two cards)
    if (!asp.isPortrait) {
      const vs = A.el("div", "abs", row, {
        left: "50%",
        top: "50%",
        transform: "translate(-50%, -50%)",
        width: "66px",
        height: "66px",
        borderRadius: "50%",
        background: A.color("accent"),
        color: "#090D16",
        fontWeight: 900,
        fontSize: "24px",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        boxShadow: `0 12px 30px rgba(0,0,0,0.5), 0 0 0 6px ${col.bg || "#090D16"}`,
        zIndex: 5,
      });
      vs.textContent = "VS";
      A.enter(vs, "badge", 0, 0.12);
    }

    if (s.verdict) {
      const verd = A.text(wrap, s.verdict, "caption", "card", {
        position: "relative",
        padding: "14px 24px",
        fontSize: "24px",
        color: col.muted,
        textAlign: "center",
        borderRadius: "12px",
      });
      A.field("verdict", verd);
      A.enter(verd, "note", 0, 0.08);
    }

    A.fit(wrap, 0.55);
  },
});
