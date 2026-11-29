Stage.template({
  name: "percentage_ring",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;

    const ey = A.text(A.root, s.eyebrow || "سهم از کل", "eyebrow", "abs", {
      right: padX, top: topY, color: A.color("accent"), fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "44px" : "50px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const rawRings = Array.isArray(s.rings) ? s.rings : Stage.T.list(s.rings);
    const palette = ["accent", "#4FC3F7", "good", "danger"];
    const rings = (rawRings.length ? rawRings : [
      { label: "شاخص اصلی", percent: 74, color: "accent" },
    ]).slice(0, 3).map((item, idx) => {
      if (item && typeof item === "object") {
        return {
          label: String(item.label || item.name || `شاخص ${idx + 1}`),
          percent: Math.max(0, Math.min(100, Number(item.percent ?? item.value ?? 50) || 0)),
          color: item.color || item.accent || palette[idx % palette.length],
        };
      }
      const parts = String(item).split("|");
      return {
        label: (parts[0] || `شاخص ${idx + 1}`).trim(),
        percent: Math.max(0, Math.min(100, Number((parts[1] || "50").replace(/[^0-9.]/g, "")) || 50)),
        color: palette[idx % palette.length],
      };
    });

    const isSingle = rings.length === 1;
    const stageTop = topY + (asp.isPortrait ? 196 : 162);
    const stageBot = A.scam ? 115 : (s.note ? 168 : 104);
    const container = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: padX,
      top: stageTop,
      bottom: stageBot,
      display: "grid",
      gridTemplateColumns: (asp.isPortrait && rings.length > 1) || (A.scam && rings.length > 2)
        ? "1fr"
        : `repeat(${rings.length}, 1fr)`,
      gap: "24px",
      alignItems: "center",
      justifyItems: "center",
    });
    A.field("rings", container);

    const ringRadius = isSingle ? (asp.isPortrait ? 150 : 164) : (asp.isPortrait ? 92 : (A.scam ? 102 : 124));
    const svgDim = ringRadius * 2 + 56;
    const cx = svgDim / 2;
    const cy = svgDim / 2;
    const trackClr = isLight ? "rgba(0,0,0,0.10)" : "rgba(255,255,255,0.11)";
    let maxEnd = A.at("number", 0, 0.25);

    rings.forEach((rg, idx) => {
      const card = A.el("div", "card", container, {
        width: "100%",
        height: "100%",
        padding: isSingle ? "30px" : "24px",
        display: "flex",
        flexDirection: isSingle && !asp.isPortrait ? "row" : "column",
        alignItems: "center",
        justifyContent: "center",
        gap: isSingle ? "48px" : "18px",
        position: "relative",
      });
      A.enter(card, "card", idx, 0.1);

      const ringWrap = A.el("div", "", card, {
        position: "relative",
        width: `${svgDim}px`,
        height: `${svgDim}px`,
        flexShrink: "0",
      });

      const halo = A.el("div", "abs", ringWrap, {
        inset: "18px",
        borderRadius: "50%",
        background: `radial-gradient(circle, ${A.color(rg.color)}24 0%, transparent 70%)`,
        pointerEvents: "none",
      });
      A.pulseHalo(halo, { dur: 3.6 + idx * 0.4, fromOpacity: 0.45, toOpacity: 0.85 });

      const svg = A.svg(ringWrap, 0, 0, svgDim, svgDim, `0 0 ${svgDim} ${svgDim}`);
      const arcStart = A.at("number", 0, 0.25 + idx * 0.28);
      const res = A.meterArc(svg, cx, cy, ringRadius, rg.percent, {
        at: arcStart,
        dur: 1.35,
        strokeWidth: isSingle ? 28 : 22,
        color: rg.color,
        trackColor: trackClr,
      });

      const centerBox = A.el("div", "abs", ringWrap, {
        inset: "0",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
      });
      const numEl = A.el("div", "t-num tnum", centerBox, {
        fontSize: isSingle ? "82px" : (asp.isPortrait ? "50px" : "58px"),
        fontWeight: 900,
        color: A.color(rg.color),
        lineHeight: 1.0,
      });
      A.count(numEl, {
        to: rg.percent,
        suffix: "٪",
        at: arcStart,
        dur: 1.35,
        ease: "power4",
      });

      const lblEl = A.text(card, rg.label, "h2", "", {
        fontSize: isSingle ? "36px" : "27px",
        fontWeight: 800,
        textAlign: isSingle && !asp.isPortrait ? "right" : "center",
        color: col.text,
        lineHeight: 1.45,
      });
      A.enter(lblEl, "body", idx, 0.35);
      if (res && res.endAt > maxEnd) maxEnd = res.endAt;
    });

    if (s.note) {
      const noteBox = A.el("div", "abs", A.root, {
        left: leftEdge, right: padX, bottom: A.scam ? 42 : 52,
        padding: "16px 26px", borderRadius: "14px",
        background: isLight ? "rgba(0,0,0,0.05)" : "rgba(255,255,255,0.06)",
        borderRight: `6px solid ${A.color("accent")}`,
      });
      const nt = A.text(noteBox, s.note, "body", "", { fontSize: "25px", color: col.text });
      A.field("note", nt);
      A.enter(noteBox, "note", 0, 0, { at: maxEnd + 0.15 });
    }

    if (s.source) {
      const srcEl = A.text(A.root, `منبع: ${s.source}`, "caption", "abs", {
        left: leftEdge, bottom: A.scam ? 16 : 20, fontSize: "20px", color: col.muted,
      });
      A.field("source", srcEl);
      A.enter(srcEl, "note", 0, 0, { at: maxEnd + 0.25 });
    }
  },
});
