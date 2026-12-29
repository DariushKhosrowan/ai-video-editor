Stage.template({
  name: "gauge_meter",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "گیج شاخص", "eyebrow", "abs", {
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

    const minV = Number(s.min_val ?? 0) || 0;
    const maxV = Math.max(minV + 1, Number(s.max_val ?? 100) || 100);
    const curV = Math.max(minV, Math.min(maxV, Number(s.value ?? 72) || 0));
    const pct = ((curV - minV) / (maxV - minV)) * 100;

    const card = A.el("div", "card abs", A.root, {
      left: leftEdge,
      right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      justifyContent: "space-between",
      padding: asp.isPortrait ? "30px 24px" : "30px 44px",
    });
    A.enter(card, "card", 0, 0.1);

    const svgW = asp.isPortrait ? 560 : (A.scam ? 580 : 680);
    const svgH = Math.round(svgW * 0.56);
    const cx = svgW / 2;
    const cy = svgH - 36;
    const r = Math.round(svgW * 0.37);

    const gaugeBox = A.el("div", "", card, {
      position: "relative", width: `${svgW}px`, height: `${svgH}px`, flexShrink: "0",
    });
    const svg = A.svg(gaugeBox, 0, 0, svgW, svgH, `0 0 ${svgW} ${svgH}`);

    // Three color zones along the 180-deg semi-circle (-180 to 0)
    const arcBaseAt = A.at("number", 0, 0.18);
    A.meterArc(svg, cx, cy, r, 100, {
      at: arcBaseAt, dur: 0.55, startDeg: -180, maxDeg: 58, strokeWidth: 28,
      color: "good", showTrack: false, ease: "power3",
    });
    A.meterArc(svg, cx, cy, r, 100, {
      at: arcBaseAt + 0.12, dur: 0.55, startDeg: -119, maxDeg: 58, strokeWidth: 28,
      color: "accent", showTrack: false, ease: "power3",
    });
    A.meterArc(svg, cx, cy, r, 100, {
      at: arcBaseAt + 0.24, dur: 0.55, startDeg: -58, maxDeg: 58, strokeWidth: 28,
      color: "danger", showTrack: false, ease: "power3",
    });

    // Min / Max bounds labels cleanly wired to A.field
    const minEl = A.el("div", "tnum abs", gaugeBox, {
      left: `${cx - r - 30}px`, top: `${cy + 4}px`, fontSize: "22px", fontWeight: 700, color: col.muted,
    });
    minEl.textContent = Stage.fa(minV);
    A.field("min_val", minEl);

    const maxEl = A.el("div", "tnum abs", gaugeBox, {
      left: `${cx + r - 10}px`, top: `${cy + 4}px`, fontSize: "22px", fontWeight: 700, color: col.muted,
    });
    maxEl.textContent = Stage.fa(maxV);
    A.field("max_val", maxEl);

    // Deterministic SVG Needle rotated around (cx, cy) from -90deg (left) to +90deg (right)
    const targetDeg = -90 + (pct / 100) * 180;
    const needleG = A.svgEl(svg, "g", { transform: `rotate(-90 ${cx} ${cy})` });
    A.svgEl(needleG, "polygon", {
      points: `${cx - 9},${cy} ${cx},${cy - r + 26} ${cx + 9},${cy}`,
      fill: col.text || "#F5F5F5",
    });
    A.svgEl(svg, "circle", { cx, cy, r: "20", fill: accent, stroke: isLight ? "#FFFFFF" : "#121212", "stroke-width": "5" });

    const sweepAt = arcBaseAt + 0.25;
    const sweepDur = 1.35;
    const applyNeedleAt = (t) => {
      const u = Math.max(0, Math.min(1, (t - sweepAt) / sweepDur));
      const p = 1 - Math.pow(1 - u, 4);
      const deg = -90 + (targetDeg + 90) * p;
      needleG.setAttribute("transform", `rotate(${deg.toFixed(2)} ${cx} ${cy})`);
    };
    applyNeedleAt(0);
    Stage.onSeek(applyNeedleAt);
    Stage.tl.to({ _g: 0 }, { _g: 1, duration: sweepDur, ease: "none" }, sweepAt);

    // Score readout + Status badge
    const bottomRow = A.el("div", "", card, {
      display: "flex", flexDirection: "column", alignItems: "center", gap: "14px", width: "100%",
    });
    const scoreRow = A.el("div", "", bottomRow, {
      display: "flex", alignItems: "center", justifyContent: "center", gap: "24px", flexWrap: "wrap",
    });
    const valEl = A.el("div", "t-num tnum", scoreRow, {
      fontSize: asp.isPortrait ? "72px" : "86px", fontWeight: 900, color: accent, lineHeight: 1.0,
    });
    A.field("value", valEl);
    A.count(valEl, { to: curV, from: minV, at: sweepAt, dur: sweepDur, ease: "power4" });

    const pillClr = pct >= 67 ? A.color("danger") : (pct >= 34 ? accent : A.color("good"));
    const statusEl = A.el("div", "", scoreRow, {
      padding: "12px 28px", borderRadius: "999px",
      background: `${pillClr}24`, border: `2px solid ${pillClr}`,
      color: pillClr, fontWeight: 900, fontSize: "28px",
    });
    statusEl.textContent = s.status_label || "وضعیت متعادل";
    A.field("status_label", statusEl);
    A.springReveal(statusEl, { at: sweepAt + sweepDur * 0.72, fromY: 16, fromScale: 0.85 });

    if (s.note) {
      const nt = A.text(bottomRow, s.note, "body", "", {
        fontSize: "25px", color: col.muted, textAlign: "center", maxWidth: "820px",
      });
      A.field("note", nt);
      A.enter(nt, "note", 0, 0, { at: sweepAt + sweepDur + 0.12 });
    }
  },
});
