Stage.template({
  name: "formula_equation",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "فرمول مفهومی", "eyebrow", "abs", {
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

    const rawTerms = Array.isArray(s.terms) ? s.terms : Stage.T.list(s.terms);
    const terms = (rawTerms.length ? rawTerms : [
      { symbol: "M", label: "انگیزه", op: "×" },
      { symbol: "A", label: "توانایی", op: "×" },
      { symbol: "P", label: "محرک", op: "=" },
    ]).slice(0, 4).map((t, i, arr) => {
      if (t && typeof t === "object") {
        return {
          symbol: String(t.symbol || `X${i + 1}`),
          label: String(t.label || ""),
          op: String(t.op || (i === arr.length - 1 ? "=" : "×")),
        };
      }
      const p = String(t).split("|");
      return {
        symbol: (p[0] || `X${i + 1}`).trim(),
        label: (p[1] || "").trim(),
        op: (p[2] || (i === arr.length - 1 ? "=" : "×")).trim(),
      };
    });

    const stacked = asp.isPortrait;
    const eqWrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: padX,
      top: topY + (asp.isPortrait ? 190 : 165),
      bottom: A.scam ? 148 : 138,
      display: "flex",
      flexDirection: stacked ? "column" : "row-reverse",
      alignItems: "center",
      justifyContent: "center",
      gap: stacked ? "14px" : "18px",
      direction: "ltr",
    });
    A.field("terms", eqWrap);

    const series = ["#4FC3F7", "#34D399", "#BA68C8", "#F97316"];
    const stepNodes = [];
    const opNodes = [];

    // Order left-to-right for standard mathematical equation clarity: Result = Term1 x Term2 ...
    const resCard = A.el("div", "card", eqWrap, {
      flex: stacked ? "0 0 auto" : "1.1",
      width: stacked ? "100%" : undefined,
      padding: stacked ? "20px 26px" : "30px 26px",
      borderTop: `7px solid ${accent}`,
      background: isLight ? "rgba(255,214,0,0.14)" : "rgba(255,214,0,0.10)",
      display: "flex",
      flexDirection: stacked ? "row" : "column",
      alignItems: "center",
      justifyContent: "center",
      gap: "12px",
      position: "relative",
    });
    const resSym = A.el("div", "tnum", resCard, {
      fontSize: stacked ? "54px" : (A.scam ? "64px" : "78px"),
      fontWeight: 900,
      color: accent,
      lineHeight: 1.0,
    });
    resSym.textContent = s.result_symbol || "B";
    A.field("result_symbol", resSym);

    const resLbl = A.text(resCard, s.result_label || "نتیجه", "h2", "", {
      fontSize: stacked ? "28px" : "26px", fontWeight: 900, color: col.text, textAlign: "center",
    });
    A.field("result_label", resLbl);

    const eqSign = A.el("div", "", eqWrap, {
      fontSize: "46px", fontWeight: 900, color: accent, flexShrink: "0", padding: "0 4px",
    });
    eqSign.textContent = "=";

    terms.forEach((tm, idx) => {
      const clr = series[idx % series.length];
      const box = A.el("div", "card", eqWrap, {
        flex: stacked ? "0 0 auto" : "1",
        width: stacked ? "100%" : undefined,
        padding: stacked ? "16px 24px" : "26px 20px",
        borderTop: `6px solid ${clr}`,
        display: "flex",
        flexDirection: stacked ? "row" : "column",
        alignItems: "center",
        justifyContent: "center",
        gap: "10px",
      });
      const sym = A.el("div", "tnum", box, {
        fontSize: stacked ? "44px" : (A.scam ? "54px" : "66px"),
        fontWeight: 900,
        color: clr,
        lineHeight: 1.0,
      });
      sym.textContent = tm.symbol;
      A.text(box, tm.label, "body", "", {
        fontSize: stacked ? "26px" : "24px", fontWeight: 700, color: col.text, textAlign: "center",
      });
      stepNodes.push(box);

      if (idx < terms.length - 1) {
        const op = A.el("div", "", eqWrap, {
          fontSize: "38px", fontWeight: 900, color: col.muted, flexShrink: "0",
        });
        op.textContent = tm.op === "=" ? "×" : tm.op;
        opNodes.push(op);
      }
    });

    const stepEnd = A.stepReveal(stepNodes, {
      role: "card",
      at: A.at("card", 0, 0.22),
      minGap: 0.45,
      sfx: "tick",
      onStep(_el, idx, stepAt) {
        if (opNodes[idx]) A.enter(opNodes[idx], "note", 0, 0, { at: stepAt + 0.14 });
      },
    });
    A.enter(eqSign, "note", 0, 0, { at: stepEnd + 0.1 });
    const resEnd = A.springReveal(resCard, { at: stepEnd + 0.24, fromY: 22, fromScale: 0.86, maxScale: 1.05 });
    A.pulseHalo(resCard, { dur: 3.4, fromOpacity: 0.92, toOpacity: 1 });

    const twBox = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX, bottom: A.scam ? 42 : 44,
      padding: "16px 26px", borderRadius: "14px",
      background: isLight ? "rgba(0,0,0,0.05)" : "rgba(255,255,255,0.06)",
      borderRight: `6px solid ${accent}`,
    });
    const twTxt = A.text(twBox, s.takeaway || "", "body", "", {
      fontSize: "25px", fontWeight: 700, color: col.text,
    });
    A.field("takeaway", twTxt);
    if (s.takeaway) A.enter(twBox, "note", 0, 0, { at: resEnd + 0.15 });
    else twBox.style.display = "none";
  },
});
