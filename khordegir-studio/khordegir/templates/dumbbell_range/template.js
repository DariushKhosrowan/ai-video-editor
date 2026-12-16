Stage.template({
  name: "dumbbell_range",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");
    const clrA = "#4FC3F7";
    const clrB = accent;

    const ey = A.text(A.root, s.eyebrow || "شکاف دو شاخص", "eyebrow", "abs", {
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

    // Legend bar
    const legTop = topY + (asp.isPortrait ? 168 : 136);
    const legRow = A.el("div", "abs", A.root, {
      right: padX, top: legTop, display: "flex", alignItems: "center", gap: "28px",
    });
    const dotLegA = A.el("div", "", legRow, { display: "flex", alignItems: "center", gap: "10px" });
    A.el("span", "", dotLegA, { width: "18px", height: "18px", borderRadius: "50%", background: clrA });
    const lA = A.text(dotLegA, s.label_a || "گروه اول", "body", "", { fontSize: "24px", fontWeight: 700, color: clrA });
    A.field("label_a", lA);

    const dotLegB = A.el("div", "", legRow, { display: "flex", alignItems: "center", gap: "10px" });
    A.el("span", "", dotLegB, { width: "18px", height: "18px", borderRadius: "50%", background: clrB });
    const lB = A.text(dotLegB, s.label_b || "گروه دوم", "body", "", { fontSize: "24px", fontWeight: 700, color: clrB });
    A.field("label_b", lB);
    A.enter(legRow, "note", 0, 0.12);

    const rawRows = Array.isArray(s.rows) ? s.rows : Stage.T.list(s.rows);
    const rows = (rawRows.length ? rawRows : [
      { label: "شاخص اول", a: 32, b: 82 },
      { label: "شاخص دوم", a: 45, b: 78 },
    ]).slice(0, 6).map((r, i) => {
      if (r && typeof r === "object") {
        return { label: String(r.label || `ردیف ${i + 1}`), a: Number(r.a ?? r.v1 ?? 0) || 0, b: Number(r.b ?? r.v2 ?? 0) || 0 };
      }
      const p = String(r).split("|");
      return { label: (p[0] || `ردیف ${i + 1}`).trim(), a: Number(p[1] || 0) || 0, b: Number(p[2] || 0) || 0 };
    });

    const unit = s.unit != null ? String(s.unit) : Stage.fa("٪");
    const unitBadge = A.text(A.root, unit ? `واحد: ${unit}` : "", "caption", "abs", {
      left: leftEdge, top: topY + 8, fontSize: "22px", color: col.muted,
    });
    A.field("unit", unitBadge);
    if (unit) A.enter(unitBadge, "note");
    const maxVal = Math.max(100, ...rows.flatMap((r) => [Math.abs(r.a), Math.abs(r.b)])) * 1.05;

    const listBox = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX, top: legTop + 56, bottom: A.scam ? 105 : 74,
      display: "flex", flexDirection: "column", justifyContent: "center", gap: "20px",
    });
    A.field("rows", listBox);

    const baseAt = A.at("card", 0, 0.25);
    rows.forEach((row, idx) => {
      const card = A.el("div", "card", listBox, {
        padding: asp.isPortrait ? "18px 22px" : "22px 28px",
        display: "grid",
        gridTemplateColumns: asp.isPortrait ? "1fr" : "280px 1fr 130px",
        alignItems: "center",
        gap: asp.isPortrait ? "12px" : "24px",
      });
      A.enter(card, "card", idx, 0.08);

      A.text(card, row.label, "h2", "", {
        fontSize: asp.isPortrait ? "26px" : "27px", fontWeight: 800, color: col.text,
      });

      const pctA = Math.max(4, Math.min(96, (row.a / maxVal) * 100));
      const pctB = Math.max(4, Math.min(96, (row.b / maxVal) * 100));
      const lo = Math.min(pctA, pctB);
      const hi = Math.max(pctA, pctB);
      const spanPct = Math.max(3, hi - lo);

      // Track reads RTL right-to-left (0% starts from right edge!)
      const track = A.el("div", "", card, {
        position: "relative", height: "42px", display: "flex", alignItems: "center",
      });
      A.el("div", "", track, {
        width: "100%", height: "6px", borderRadius: "6px",
        background: isLight ? "rgba(0,0,0,0.09)" : "rgba(255,255,255,0.10)",
      });

      const bridge = A.el("div", "abs", track, {
        right: `${lo.toFixed(2)}%`,
        width: `${spanPct.toFixed(2)}%`,
        height: "10px",
        top: "16px",
        borderRadius: "6px",
        background: `linear-gradient(270deg, ${clrA}, ${clrB})`,
        transformOrigin: pctA <= pctB ? "100% 50%" : "0% 50%",
      });

      const mkNode = (pctVal, color) => {
        const dot = A.el("div", "abs", track, {
          right: `calc(${pctVal.toFixed(2)}% - 14px)`,
          top: "7px",
          width: "28px", height: "28px", borderRadius: "50%",
          background: color,
          border: `3px solid ${isLight ? "#FFFFFF" : "#121212"}`,
        });
        return dot;
      };
      const dotA = mkNode(pctA, clrA);
      const dotB = mkNode(pctB, clrB);

      const stepAt = baseAt + idx * 0.25;
      Stage.tl.fromTo(dotA, { scale: 0, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.28, ease: Stage.ease("spring"), immediateRender: true }, stepAt);
      Stage.tl.fromTo(bridge, { scaleX: 0 }, { scaleX: 1, duration: 0.55, ease: Stage.ease("power4"), immediateRender: true }, stepAt + 0.14);
      Stage.tl.fromTo(dotB, { scale: 0, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.32, ease: Stage.ease("spring"), immediateRender: true }, stepAt + 0.52);

      const delta = Math.round((row.b - row.a) * 10) / 10;
      const sign = delta > 0 ? "+" : (delta < 0 ? "−" : "");
      const deltaBadge = A.el("div", "tnum", card, {
        padding: "8px 14px", borderRadius: "10px", textAlign: "center",
        background: delta >= 0 ? "rgba(255,214,0,0.16)" : "rgba(229,57,53,0.16)",
        color: delta >= 0 ? accent : A.color("danger"),
        fontWeight: 900, fontSize: "24px",
      });
      deltaBadge.innerHTML = `<bdi dir="ltr">Δ ${sign}${Stage.fa(Math.abs(delta))}${Stage.fa(unit)}</bdi>`;
      A.springReveal(deltaBadge, { at: stepAt + 0.62, fromY: 10, fromScale: 0.85 });
    });
  },
});
