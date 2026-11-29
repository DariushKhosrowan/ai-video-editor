Stage.template({
  name: "waffle_chart",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "نمایش سهم از ۱۰۰٪", "eyebrow", "abs", {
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

    const pct = Math.max(0, Math.min(100, Math.round(Number(s.percent ?? 68) || 0)));
    const isVert = asp.isPortrait || A.scam;
    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 152),
      bottom: A.scam ? 96 : 74,
      display: "grid",
      gridTemplateColumns: isVert ? "1fr" : "1.15fr 0.85fr",
      gap: isVert ? "24px" : "42px",
      alignItems: "center",
    });

    // RTL 10x10 SVG waffle grid filling top-right -> left -> bottom
    const gridCard = A.el("div", "card", wrap, {
      padding: "26px",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
    });
    const gridSize = isVert ? (A.scam ? 430 : 480) : 520;
    const svg = A.svg(gridCard, 0, 0, gridSize, gridSize, `0 0 ${gridSize} ${gridSize}`);
    svg.style.position = "relative";
    svg.style.left = "0";
    svg.style.top = "0";

    const gap = 8;
    const cell = (gridSize - gap * 9) / 10;
    const baseFill = isLight ? "rgba(0,0,0,0.10)" : "rgba(255,255,255,0.11)";
    const baseAt = A.at("card", 0, 0.22);

    for (let i = 0; i < 100; i += 1) {
      const row = Math.floor(i / 10);
      const colRtl = i % 10;
      const x = (9 - colRtl) * (cell + gap);
      const y = row * (cell + gap);
      const rect = A.svgEl(svg, "rect", {
        x: x.toFixed(1),
        y: y.toFixed(1),
        width: cell.toFixed(1),
        height: cell.toFixed(1),
        rx: "6",
        fill: baseFill,
      });
      const isFilled = i < pct;
      const appearAt = baseAt + i * 0.008;
      Stage.tl.fromTo(rect, { scale: 0.65, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.22, ease: Stage.ease("spring"), immediateRender: true }, appearAt);
      if (isFilled) {
        const fillAt = baseAt + 0.35 + i * 0.012;
        Stage.tl.to(rect, { fill: accent, duration: 0.18, ease: "power2.out" }, fillAt);
      }
    }

    // Right / Bottom Summary Panel
    const infoCard = A.el("div", "card", wrap, {
      padding: isVert ? "24px 28px" : "34px 36px",
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "22px",
      borderTop: `7px solid ${accent}`,
    });
    A.enter(infoCard, "card", 1, 0.14);

    const numEl = A.el("div", "t-num tnum", infoCard, {
      fontSize: isVert ? "88px" : "116px",
      fontWeight: 900,
      color: accent,
      lineHeight: 1.0,
    });
    A.field("percent", numEl);
    A.count(numEl, { to: pct, suffix: "٪", at: baseAt + 0.32, dur: 1.45, ease: "power4" });

    const leg = A.el("div", "", infoCard, { display: "flex", flexDirection: "column", gap: "12px" });
    const row1 = A.el("div", "", leg, { display: "flex", alignItems: "center", gap: "12px" });
    A.el("span", "", row1, { width: "22px", height: "22px", borderRadius: "6px", background: accent, flexShrink: "0" });
    const hlLbl = A.text(row1, s.highlight_label || "سهم برجسته", "h2", "", { fontSize: "28px", fontWeight: 800, color: col.text });
    A.field("highlight_label", hlLbl);

    const row2 = A.el("div", "", leg, { display: "flex", alignItems: "center", gap: "12px" });
    A.el("span", "", row2, { width: "22px", height: "22px", borderRadius: "6px", background: baseFill, flexShrink: "0" });
    const restLbl = A.text(row2, s.rest_label || "سایر موارد", "body", "", { fontSize: "24px", color: col.muted });
    A.field("rest_label", restLbl);

    if (s.takeaway) {
      const tw = A.el("div", "", infoCard, {
        padding: "14px 18px",
        borderRadius: "12px",
        background: isLight ? "rgba(0,0,0,0.04)" : "rgba(255,255,255,0.06)",
        borderRight: `5px solid ${accent}`,
      });
      const twTxt = A.text(tw, s.takeaway, "body", "", { fontSize: "24px", lineHeight: 1.55, color: col.text });
      A.field("takeaway", twTxt);
      A.springReveal(tw, { at: baseAt + 1.45, fromY: 16, fromScale: 0.94 });
    }
  },
});
