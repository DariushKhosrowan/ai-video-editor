Stage.template({
  name: "radar_spider",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const clrA = A.color("accent");
    const clrB = "#4FC3F7";

    const ey = A.text(A.root, s.eyebrow || "پروفایل چندبعدی", "eyebrow", "abs", {
      right: padX, top: topY, color: clrA, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "42px" : "48px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const rawAxes = Array.isArray(s.axes) ? s.axes : Stage.T.list(s.axes);
    const axes = (rawAxes.length ? rawAxes : [
      { label: "سرعت", a: 88, b: 45 },
      { label: "دقت", a: 45, b: 92 },
      { label: "پایداری", a: 60, b: 84 },
      { label: "هزینه", a: 80, b: 40 },
      { label: "انعطاف", a: 74, b: 68 },
    ]).slice(0, 8).map((ax, i) => {
      if (ax && typeof ax === "object") {
        return {
          label: String(ax.label || `بُعد ${i + 1}`),
          a: Math.max(0, Math.min(100, Number(ax.a ?? ax.v1 ?? 50) || 0)),
          b: ax.b != null || ax.v2 != null ? Math.max(0, Math.min(100, Number(ax.b ?? ax.v2) || 0)) : null,
        };
      }
      const p = String(ax).split("|");
      return {
        label: (p[0] || `بُعد ${i + 1}`).trim(),
        a: Math.max(0, Math.min(100, Number(p[1] || 50) || 50)),
        b: p[2] != null ? Math.max(0, Math.min(100, Number(p[2]) || 0)) : null,
      };
    });
    const hasB = axes.some((a) => a.b != null) || Boolean(s.series_b_name);

    const isVert = asp.isPortrait || A.scam;
    const gridWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 186 : 150),
      bottom: A.scam ? 105 : 74,
      display: "grid",
      gridTemplateColumns: isVert ? "1fr" : "1.2fr 0.8fr",
      gap: "24px",
      alignItems: "center",
    });

    const radarCard = A.el("div", "card", gridWrap, {
      height: "100%", padding: "20px", display: "flex", alignItems: "center", justifyContent: "center", position: "relative",
    });
    A.field("axes", radarCard);
    A.enter(radarCard, "card", 0, 0.1);

    const boxSize = isVert ? (A.scam ? 470 : 540) : 600;
    const cx = boxSize / 2;
    const cy = boxSize / 2;
    const maxR = Math.round(boxSize * 0.34);
    const radarStage = A.el("div", "", radarCard, {
      position: "relative", width: `${boxSize}px`, height: `${boxSize}px`,
    });
    const svg = A.svg(radarStage, 0, 0, boxSize, boxSize, `0 0 ${boxSize} ${boxSize}`);

    const gridClr = isLight ? "rgba(0,0,0,0.12)" : "rgba(255,255,255,0.13)";
    const angleFor = (idx) => -Math.PI / 2 + (idx / axes.length) * Math.PI * 2;
    const ptsStr = (radii) =>
      axes.map((_, i) => {
        const ang = angleFor(i);
        return `${(cx + radii[i] * Math.cos(ang)).toFixed(1)},${(cy + radii[i] * Math.sin(ang)).toFixed(1)}`;
      }).join(" ");

    // 4 concentric polygonal rings
    [0.25, 0.5, 0.75, 1.0].forEach((lvl) => {
      A.svgEl(svg, "polygon", {
        points: ptsStr(axes.map(() => maxR * lvl)),
        fill: "none", stroke: gridClr, "stroke-width": lvl === 1 ? "2.5" : "1.5",
      });
    });

    // Radial axes & outer labels
    axes.forEach((ax, i) => {
      const ang = angleFor(i);
      const ex = cx + maxR * Math.cos(ang);
      const eyPos = cy + maxR * Math.sin(ang);
      const line = A.svgEl(svg, "line", { x1: cx, y1: cy, x2: ex.toFixed(1), y2: eyPos.toFixed(1), stroke: gridClr, "stroke-width": "1.5" });
      A.drawPath(line, { at: 0.18 + i * 0.04, dur: 0.35, cue: false });

      const lx = cx + (maxR + 48) * Math.cos(ang);
      const ly = cy + (maxR + 44) * Math.sin(ang);
      const lblEl = A.el("div", "abs", radarStage, {
        left: `${(lx - 76).toFixed(0)}px`, top: `${(ly - 18).toFixed(0)}px`, width: "152px",
        textAlign: "center", fontSize: "21px", fontWeight: 700, color: col.text,
      });
      lblEl.textContent = ax.label;
      A.enter(lblEl, "note", i, 0.1);
    });

    // Animated polygons for Series A & Series B via Stage.onSeek
    const polyA = A.svgEl(svg, "polygon", { points: ptsStr(axes.map(() => 0)), fill: `${clrA}38`, stroke: clrA, "stroke-width": "4" });
    const polyB = hasB ? A.svgEl(svg, "polygon", { points: ptsStr(axes.map(() => 0)), fill: `${clrB}2E`, stroke: clrB, "stroke-width": "3.5" }) : null;
    const growAt = A.at("body", 0, 0.3);
    const growDur = 1.2;

    const applyAt = (t) => {
      const u = Math.max(0, Math.min(1, (t - growAt) / growDur));
      const p = 1 - Math.pow(1 - u, 4);
      polyA.setAttribute("points", ptsStr(axes.map((ax) => maxR * (ax.a / 100) * p)));
      if (polyB) {
        const uB = Math.max(0, Math.min(1, (t - (growAt + 0.25)) / growDur));
        const pB = 1 - Math.pow(1 - uB, 4);
        polyB.setAttribute("points", ptsStr(axes.map((ax) => maxR * ((ax.b ?? 0) / 100) * pB)));
      }
    };
    applyAt(0);
    Stage.onSeek(applyAt);
    Stage.tl.to({ _rd: 0 }, { _rd: 1, duration: growDur + 0.3, ease: "none" }, growAt);

    // Legend & Note sidebar
    const side = A.el("div", "card", gridWrap, {
      padding: "28px 30px", display: "flex", flexDirection: "column", gap: "18px",
      justifyContent: "center",
    });
    A.enter(side, "card", 1, 0.14);

    const rowA = A.el("div", "", side, {
      display: "flex", alignItems: "center", gap: "12px", padding: "12px 16px",
      borderRadius: "12px", background: `${clrA}1A`, borderRight: `5px solid ${clrA}`,
    });
    const txtA = A.text(rowA, s.series_a_name || "سری اول", "h2", "", { fontSize: "26px", fontWeight: 800, color: clrA });
    A.field("series_a_name", txtA);

    const rowB = A.el("div", "", side, {
      display: "flex", alignItems: "center", gap: "12px", padding: "12px 16px",
      borderRadius: "12px", background: `${clrB}1A`, borderRight: `5px solid ${clrB}`,
    });
    const txtB = A.text(rowB, s.series_b_name || "سری دوم", "h2", "", { fontSize: "26px", fontWeight: 800, color: clrB });
    A.field("series_b_name", txtB);
    if (!hasB) rowB.style.display = "none";

    const ntBox = A.text(side, s.note || "", "body", "", {
      fontSize: "24px", lineHeight: 1.65, color: col.text,
    });
    A.field("note", ntBox);
    if (s.note) A.enter(ntBox, "note", 0, 0, { at: growAt + 0.9 });
  },
});
