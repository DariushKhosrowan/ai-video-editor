Stage.template({
  name: "myth_vs_fact",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 96 : 80));

    const dangerClr = A.color("danger");
    const factClr = A.color("accent");
    const goodClr = A.color("good");

    const mythImg = s.a_image || s.myth_image || "";
    const factImg = s.b_image || s.fact_image || "";
    const hasAnyPhoto = Boolean(mythImg || factImg);
    const stacked = asp.isPortrait;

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

    const grid = A.el("div", "", wrap, {
      display: "grid",
      gridTemplateColumns: stacked ? "1fr" : "1fr 1fr",
      gap: stacked ? "22px" : "30px",
      alignItems: "stretch",
    });

    const attachTopPhoto = (card, src, altText, key, idx) => {
      if (!src) return;
      const photoH = asp.isPortrait ? 148 : 206;
      const pWrap = A.el("div", "", card, {
        position: "relative",
        width: "100%",
        height: photoH + "px",
        overflow: "hidden",
        flexShrink: "0",
        background: isLight ? "#e2e8f0" : "#0b0f18",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
      });
      const im = document.createElement("img");
      im.src = src;
      im.alt = String(altText || "Documentary photo");
      im.referrerPolicy = "no-referrer";
      Object.assign(im.style, {
        position: "absolute",
        inset: "0",
        width: "100%",
        height: "100%",
        objectFit: "cover",
        display: "block",
        willChange: "transform",
      });
      im.onerror = () => {
        im.style.display = "none";
        pWrap.style.background = isLight ? "#e5e0d6" : "#111827";
      };
      pWrap.appendChild(im);
      Stage._imgs.push(im);
      A.kenburns(im, idx % 2 === 0 ? "gentle-drift" : "breathe");
      const scrim = A.el("div", "", pWrap, {
        position: "absolute",
        inset: "0",
        pointerEvents: "none",
        background: isLight
          ? "linear-gradient(180deg, transparent 55%, rgba(255,255,255,0.22) 100%)"
          : "linear-gradient(180deg, rgba(8,10,16,0.05) 45%, rgba(11,15,25,0.60) 100%)",
      });
      scrim.setAttribute("data-decorative", "1");
      A.field(key, pWrap);
    };

    // Card 1: Expectation / Myth (enters first, gets red editorial strikethrough & yields attention)
    const mythCard = A.el("div", "card", grid, {
      padding: "0",
      background: isLight
        ? "rgba(255,255,255,0.92)"
        : "linear-gradient(165deg, rgba(42,16,22,0.90), rgba(14,17,27,0.94))",
      border: `1px solid ${isLight ? "rgba(220,38,38,0.26)" : "rgba(239,68,68,0.34)"}`,
      borderTop: `2.5px solid ${dangerClr}`,
      display: "flex",
      flexDirection: "column",
      justifyContent: "flex-start",
      position: "relative",
      overflow: "hidden",
      textAlign: "start",
    });
    attachTopPhoto(mythCard, mythImg, s.myth_label || "Expectation", "a_image", 0);

    const mythInner = A.el("div", "", mythCard, {
      padding: stacked ? "22px 24px" : (hasAnyPhoto ? "24px 30px 28px" : "34px 36px"),
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: hasAnyPhoto ? "14px" : "18px",
      flex: "1",
    });

    const mythHead = A.el("div", "", mythInner, {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      gap: "12px",
      paddingBottom: "10px",
      borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
    });
    const mythLbl = A.text(mythHead, s.myth_label || (A.ltr ? "YOU EXPECT" : "باور غلط"), "eyebrow", "", {
      color: dangerClr,
      fontWeight: 800,
      fontSize: stacked ? "20px" : "19px",
      letterSpacing: A.ltr ? "0.14em" : undefined,
    });
    A.field("myth_label", mythLbl);
    const crossMark = A.el("div", "", mythHead, {
      width: "28px",
      height: "28px",
      borderRadius: "6px",
      border: `1.5px solid ${dangerClr}`,
      color: dangerClr,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      fontWeight: 800,
      fontSize: "16px",
      flexShrink: "0",
    });
    crossMark.textContent = "✕";

    const mythBody = A.text(mythInner, s.myth_text || "", "body", "", {
      fontSize: stacked ? "27px" : (hasAnyPhoto ? "29px" : "32px"),
      lineHeight: 1.5,
      color: col.text,
      fontWeight: 600,
    });
    A.field("myth_text", mythBody);

    const mythEnterAt = A.at("card", 0, 0.14);
    A.enter(mythCard, "card", 0, 0, { at: mythEnterAt });
    const strikeAt = mythEnterAt + 0.72;
    A.sweepStrike(mythBody, { at: strikeAt, dur: 0.48, color: dangerClr });
    Stage.tl.to(mythCard, { opacity: 0.66, duration: 0.42, ease: "power2.out" }, strikeAt + 0.35);

    // Card 2: Research / Reality (enters cleanly with springReveal + highlightSpan)
    const factCard = A.el("div", "card", grid, {
      padding: "0",
      background: isLight
        ? "rgba(255,255,255,0.94)"
        : "linear-gradient(165deg, rgba(24,31,48,0.95), rgba(13,18,30,0.96))",
      border: `1px solid ${isLight ? "rgba(180,83,9,0.28)" : "rgba(245,183,0,0.36)"}`,
      borderTop: `2.5px solid ${factClr}`,
      display: "flex",
      flexDirection: "column",
      justifyContent: "flex-start",
      position: "relative",
      overflow: "hidden",
      textAlign: "start",
      boxShadow: "0 24px 60px rgba(0,0,0,0.48)",
    });
    attachTopPhoto(factCard, factImg, s.fact_label || "Research", "b_image", 1);

    const factInner = A.el("div", "", factCard, {
      padding: stacked ? "22px 24px" : (hasAnyPhoto ? "24px 30px 28px" : "34px 36px"),
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: hasAnyPhoto ? "14px" : "18px",
      flex: "1",
    });

    const factHead = A.el("div", "", factInner, {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      gap: "12px",
      paddingBottom: "10px",
      borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
    });
    const factLbl = A.text(factHead, s.fact_label || (A.ltr ? "RESEARCH REALITY" : "واقعیت"), "eyebrow", "", {
      color: factClr,
      fontWeight: 800,
      fontSize: stacked ? "20px" : "19px",
      letterSpacing: A.ltr ? "0.14em" : undefined,
    });
    A.field("fact_label", factLbl);
    const okMark = A.el("div", "", factHead, {
      width: "28px",
      height: "28px",
      borderRadius: "6px",
      border: `1.5px solid ${goodClr}`,
      color: goodClr,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      fontWeight: 800,
      fontSize: "16px",
      flexShrink: "0",
    });
    okMark.textContent = "✓";

    const factBody = A.text(factInner, s.fact_text || "", "body", "", {
      fontSize: stacked ? "27px" : (hasAnyPhoto ? "29px" : "32px"),
      lineHeight: 1.5,
      color: col.text,
      fontWeight: 600,
    });
    A.field("fact_text", factBody);

    const factAt = strikeAt + 0.36;
    const factEnd = A.springReveal(factCard, { at: factAt, fromY: 24, fromScale: 0.94, maxScale: 1.03, dampingRatio: 0.68 });

    const hlPhrase = String(s.highlight_phrase || "").trim();
    if (hlPhrase) {
      A.field("highlight_phrase", factBody);
      A.highlightSpan(factBody, hlPhrase, { at: factAt + 0.42, dur: 0.56, color: factClr });
    }

    if (s.verdict) {
      const verd = A.text(wrap, s.verdict, "caption", "", {
        fontSize: "21px",
        color: col.muted,
        paddingTop: "10px",
        borderTop: `1px solid ${isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)"}`,
      });
      A.field("verdict", verd);
      A.enter(verd, "note", 0, 0, { at: factEnd + 0.08 });
    }

    A.fit(wrap, 0.56);
  },
});
