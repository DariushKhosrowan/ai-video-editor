Stage.template({
  name: "waterfall_chart",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");
    const goodClr = A.color("good");
    const dangerClr = A.color("danger");

    const ey = A.text(A.root, s.eyebrow || "جریان تغییرات تجمعی", "eyebrow", "abs", {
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

    const unit = s.unit != null ? String(s.unit) : "";
    const unitBadge = A.text(A.root, unit ? `واحد: ${unit}` : "", "caption", "abs", {
      left: leftEdge, top: topY + 8, fontSize: "22px", color: col.muted,
    });
    A.field("unit", unitBadge);
    if (unit) A.enter(unitBadge, "note");

    const rawSteps = Array.isArray(s.steps) ? s.steps : Stage.T.list(s.steps);
    const parsed = (rawSteps.length ? rawSteps : [
      { label: "شروع", delta: 100, isStart: true },
      { label: "هزینه", delta: -35 },
      { label: "افزایش", delta: 15 },
    ]).slice(0, 7).map((st, idx) => {
      if (st && typeof st === "object") {
        return { label: String(st.label || `گام ${idx + 1}`), delta: Number(st.delta ?? st.value ?? 0) || 0, isStart: idx === 0 || st.isStart === true };
      }
      const p = String(st).split("|");
      return { label: (p[0] || `گام ${idx + 1}`).trim(), delta: Number(p[1] || 0) || 0, isStart: idx === 0 };
    });

    // Build running totals (left->right chronological waterfall; final column is Total)
    let cum = 0;
    const colsData = parsed.map((st, idx) => {
      const start = idx === 0 && st.isStart ? 0 : cum;
      cum = start + st.delta;
      const end = cum;
      return {
        label: st.label,
        delta: st.delta,
        low: Math.min(start, end),
        high: Math.max(start, end),
        endVal: end,
        kind: idx === 0 && st.isStart ? "base" : (st.delta >= 0 ? "pos" : "neg"),
      };
    });
    const finalTotal = cum;
    colsData.push({
      label: s.total_label || "نتیجه نهایی",
      delta: finalTotal,
      low: Math.min(0, finalTotal),
      high: Math.max(0, finalTotal),
      endVal: finalTotal,
      kind: "total",
    });

    const panelTop = topY + (asp.isPortrait ? 186 : 150);
    const panelBot = A.scam ? 105 : 74;
    const panelW = Math.max(460, A.W - padX - leftEdge);
    const panelH = Math.max(360, A.H - panelTop - panelBot);

    const panel = A.el("div", "card abs", A.root, {
      left: leftEdge, right: padX, top: panelTop, bottom: panelBot, padding: "24px",
    });
    A.field("steps", panel);
    A.enter(panel, "card", 0, 0.1);

    const svgW = panelW - 48;
    const svgH = panelH - 48;
    const svg = A.svg(panel, 24, 24, svgW, svgH, `0 0 ${svgW} ${svgH}`);

    const allPoints = [0, ...colsData.flatMap((c) => [c.low, c.high])];
    const minYVal = Math.min(...allPoints);
    const maxYVal = Math.max(10, ...allPoints) * 1.1;
    const spanY = Math.max(1, maxYVal - minYVal);

    const padTop = 52;
    const padBot = 68;
    const plotH = Math.max(150, svgH - padTop - padBot);
    const yAt = (v) => padTop + plotH - ((v - minYVal) / spanY) * plotH;

    // Zero baseline
    const yZero = yAt(0);
    A.drawPath(A.svgEl(svg, "line", {
      x1: 12, y1: yZero, x2: svgW - 12, y2: yZero,
      stroke: isLight ? "rgba(0,0,0,0.22)" : "rgba(255,255,255,0.22)",
      "stroke-width": "2",
    }), { at: 0.2, dur: 0.35 });

    const n = colsData.length;
    const slotW = (svgW - 40) / n;
    const barW = Math.min(110, Math.max(40, slotW * 0.62));
    const baseAt = A.at("card", 0, 0.28);

    colsData.forEach((c, idx) => {
      const cx = 20 + idx * slotW + slotW / 2;
      const xLeft = cx - barW / 2;
      const yTop = yAt(c.high);
      const yBot = yAt(c.low);
      const barH = Math.max(8, yBot - yTop);
      const barClr = c.kind === "total" ? accent : (c.kind === "base" ? "#4FC3F7" : (c.kind === "pos" ? goodClr : dangerClr));
      const growFromBottom = c.delta >= 0 || c.kind === "total" || c.kind === "base";

      const barRect = A.svgEl(svg, "rect", {
        x: xLeft.toFixed(1),
        y: yTop.toFixed(1),
        width: barW.toFixed(1),
        height: barH.toFixed(1),
        rx: "8",
        fill: barClr,
      });
      barRect.style.transformOrigin = growFromBottom ? `${cx}px ${yBot}px` : `${cx}px ${yTop}px`;
      const stepAt = baseAt + idx * 0.26;
      Stage.tl.fromTo(barRect, { scaleY: 0, opacity: 0.2 }, { scaleY: 1, opacity: 1, duration: 0.45, ease: Stage.ease("power4"), immediateRender: true }, stepAt);

      // Value badge above/below bar
      const sign = c.kind === "base" || c.kind === "total" ? "" : (c.delta > 0 ? "+" : "−");
      const valTag = A.el("div", "tnum abs", panel, {
        left: `${24 + cx - 64}px`,
        top: `${24 + yTop - 38}px`,
        width: "128px",
        textAlign: "center",
        fontSize: c.kind === "total" ? "27px" : "23px",
        fontWeight: 900,
        color: barClr,
      });
      valTag.innerHTML = `<bdi dir="ltr">${sign}${Stage.fa(Math.abs(c.delta))}</bdi>`;
      A.enter(valTag, "note", idx, 0, { at: stepAt + 0.16 });

      // Column label at bottom
      const lblTag = A.el("div", "abs", panel, {
        left: `${24 + cx - slotW / 2}px`,
        top: `${svgH - 30}px`,
        width: `${slotW}px`,
        textAlign: "center",
        fontSize: asp.isPortrait ? "19px" : "22px",
        fontWeight: c.kind === "total" ? 900 : 700,
        color: c.kind === "total" ? accent : col.text,
      });
      lblTag.textContent = c.label;
      if (c.kind === "total") A.field("total_label", lblTag);
      A.enter(lblTag, "body", idx, 0, { at: stepAt });

      // Dashed connector bridge to next column
      if (idx < colsData.length - 1) {
        const nextCx = 20 + (idx + 1) * slotW + slotW / 2;
        const bridgeY = yAt(c.endVal);
        const br = A.svgEl(svg, "line", {
          x1: (xLeft + barW).toFixed(1),
          y1: bridgeY.toFixed(1),
          x2: (nextCx - barW / 2).toFixed(1),
          y2: bridgeY.toFixed(1),
          stroke: isLight ? "rgba(0,0,0,0.28)" : "rgba(255,255,255,0.32)",
          "stroke-width": "2.5",
          "stroke-dasharray": "6 5",
        });
        A.drawPath(br, { at: stepAt + 0.3, dur: 0.25, cue: false });
      }
    });
  },
});
