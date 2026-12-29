Stage.template({
  name: "slope_chart",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "مقایسه دو مقطع زمانی", "eyebrow", "abs", {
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

    const rawSeries = Array.isArray(s.series) ? s.series : Stage.T.list(s.series);
    const items = (rawSeries.length ? rawSeries : [
      { label: "بخش اول", v1: 30, v2: 52, highlight: true },
      { label: "بخش دوم", v1: 42, v2: 28 },
    ]).slice(0, 6).map((it, i) => {
      if (it && typeof it === "object") {
        return {
          label: String(it.label || it.name || `شاخص ${i + 1}`),
          v1: Number(it.v1 ?? it.from ?? 0) || 0,
          v2: Number(it.v2 ?? it.to ?? 0) || 0,
          highlight: it.highlight === true || i === 0,
        };
      }
      const p = String(it).split("|");
      return {
        label: (p[0] || `شاخص ${i + 1}`).trim(),
        v1: Number(p[1] || 0) || 0,
        v2: Number(p[2] || 0) || 0,
        highlight: i === 0,
      };
    });

    const unit = s.unit != null ? String(s.unit) : Stage.fa("٪");
    const unitBadge = A.text(A.root, unit ? `واحد: ${unit}` : "", "caption", "abs", {
      left: leftEdge, top: topY + 8, fontSize: "22px", color: col.muted,
    });
    A.field("unit", unitBadge);
    if (unit) A.enter(unitBadge, "note");
    const panelTop = topY + (asp.isPortrait ? 186 : 150);
    const panelBot = A.scam ? 105 : 74;
    const cardW = Math.max(460, A.W - padX - leftEdge);
    const cardH = Math.max(360, A.H - panelTop - panelBot);

    const panel = A.el("div", "card abs", A.root, {
      left: leftEdge, right: padX, top: panelTop, bottom: panelBot,
      padding: "24px 32px",
    });
    A.field("series", panel);
    A.enter(panel, "card", 0, 0.1);

    const svgW = cardW - 64;
    const svgH = cardH - 48;
    const svg = A.svg(panel, 32, 24, svgW, svgH, `0 0 ${svgW} ${svgH}`);

    // Chronological left -> right for trend direction; Persian numerical axis aligned cleanly
    const x1 = Math.round(svgW * 0.24);
    const x2 = Math.round(svgW * 0.72);
    const yPadTop = 64;
    const yPadBot = 46;
    const plotH = Math.max(160, svgH - yPadTop - yPadBot);

    const allVals = items.flatMap((d) => [d.v1, d.v2]);
    const minV = Math.min(...allVals);
    const maxV = Math.max(...allVals);
    const span = Math.max(1, maxV - minV);
    const yOf = (v) => yPadTop + plotH - ((v - minV) / span) * plotH;

    // Axis titles (T1 on left, T2 on right)
    const t1El = A.text(panel, s.t1_label || "مقطع اول", "h2", "abs", {
      left: `${32 + x1 - 70}px`, top: "18px", width: "140px", textAlign: "center", color: col.muted, fontSize: "26px",
    });
    A.field("t1_label", t1El);
    A.enter(t1El, "note", 0, 0.1);

    const t2El = A.text(panel, s.t2_label || "مقطع دوم", "h2", "abs", {
      left: `${32 + x2 - 70}px`, top: "18px", width: "140px", textAlign: "center", color: accent, fontSize: "26px",
    });
    A.field("t2_label", t2El);
    A.enter(t2El, "note", 1, 0.14);

    // Draw vertical guide lines
    const guideClr = isLight ? "rgba(0,0,0,0.16)" : "rgba(255,255,255,0.18)";
    A.drawPath(A.svgEl(svg, "line", { x1, y1: yPadTop - 12, x2: x1, y2: svgH - yPadBot + 12, stroke: guideClr, "stroke-width": "3" }), { at: 0.22, dur: 0.4 });
    A.drawPath(A.svgEl(svg, "line", { x1: x2, y1: yPadTop - 12, x2, y2: svgH - yPadBot + 12, stroke: accent, "stroke-width": "3" }), { at: 0.28, dur: 0.4 });

    const palette = [accent, "#4FC3F7", "#34D399", "#BA68C8", "#F97316", "#94A3B8"];
    const baseLineAt = A.at("body", 0, 0.35);

    items.forEach((it, idx) => {
      const y1 = yOf(it.v1);
      const y2 = yOf(it.v2);
      const lineClr = it.highlight ? accent : (it.v2 < it.v1 ? A.color("danger") : palette[(idx + 1) % palette.length]);
      const stAt = baseLineAt + idx * 0.26;

      A.connectorLine(svg, x1, y1, x2, y2, {
        at: stAt,
        dur: 0.65,
        curve: "straight",
        color: lineClr,
        strokeWidth: it.highlight ? 6 : 4,
        arrow: true,
        arrowSize: it.highlight ? 14 : 11,
      });

      const dot1 = A.svgEl(svg, "circle", { cx: x1, cy: y1, r: it.highlight ? "9" : "7", fill: lineClr });
      const dot2 = A.svgEl(svg, "circle", { cx: x2, cy: y2, r: it.highlight ? "11" : "8", fill: lineClr });
      Stage.tl.fromTo(dot1, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.22, immediateRender: true }, stAt);
      Stage.tl.fromTo(dot2, { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.25, immediateRender: true }, stAt + 0.56);

      // Left value label & Right category + value label
      const v1Tag = A.el("div", "tnum abs", panel, {
        left: "16px", top: `${24 + y1 - 16}px`, width: `${Math.max(100, x1 - 12)}px`,
        textAlign: "left", fontSize: "23px", fontWeight: 700, color: col.muted,
      });
      v1Tag.innerHTML = `<bdi dir="ltr">${Stage.fa(it.v1)}${Stage.fa(unit)}</bdi>`;
      A.enter(v1Tag, "note", idx, 0, { at: stAt });

      const v2Tag = A.el("div", "tnum abs", panel, {
        left: `${32 + x2 + 22}px`, right: "20px", top: `${24 + y2 - 18}px`,
        display: "flex", alignItems: "center", justifyContent: "space-between", gap: "10px",
        fontSize: "24px", fontWeight: it.highlight ? 900 : 700, color: it.highlight ? accent : col.text,
      });
      v2Tag.innerHTML = `<span>${it.label}</span><bdi dir="ltr">${Stage.fa(it.v2)}${Stage.fa(unit)}</bdi>`;
      A.enter(v2Tag, "note", idx, 0, { at: stAt + 0.55 });
    });
  },
});
