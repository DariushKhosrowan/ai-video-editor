Stage.template({
  name: "stat_bars",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 104 : 84));

    const parseItems = (raw) => {
      if (!raw) return [];
      if (Array.isArray(raw)) {
        return raw.map((it) => ({
          label: String(it.label ?? it.name ?? ""),
          value: Stage.toNum(it.value),
          tone: it.tone || null,
        }));
      }
      return String(raw).split("\n").map((l) => l.trim()).filter(Boolean).map((line) => {
        const [lhs, toneRaw] = line.split("|").map((x) => x.trim());
        const colonIdx = lhs.lastIndexOf(":");
        if (colonIdx > 0) {
          const rawLabel = lhs.slice(0, colonIdx).trim();
          const rawVal = lhs.slice(colonIdx + 1).trim();
          return {
            label: rawLabel,
            value: Stage.toNum(rawVal),
            rawVal,
            tone: toneRaw || (/\*[^*]+\*/.test(rawLabel) ? "accent" : null),
          };
        }
        return { label: lhs, value: 0, rawVal: "0", tone: toneRaw || null };
      });
    };

    const rows = parseItems(s.items);
    const hlClean = String(s.highlight || "").replace(/\*/g, "").trim().toLowerCase();
    const maxVal = Math.max(
      Number(s.max) || 0,
      ...rows.map((r) => Math.abs(r.value)),
      1
    );
    const dec = s.decimals != null && s.decimals !== "" ? Number(s.decimals) : 0;
    const suf = s.suffix != null ? String(s.suffix) : "";

    const container = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: h.bottom + 26,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: asp.isPortrait ? "24px" : "22px",
    });

    const listBox = A.el("div", "", container, {
      display: "flex",
      flexDirection: "column",
      gap: asp.isPortrait ? "22px" : "20px",
    });
    A.field("items", listBox);

    rows.forEach((r, i) => {
      const plainLbl = r.label.replace(/\*/g, "").trim().toLowerCase();
      const isHl = Boolean(
        r.tone === "accent" ||
        r.tone === "danger" ||
        (hlClean && plainLbl === hlClean)
      );
      const barTone = r.tone === "danger" ? "danger" : (isHl ? "accent" : "muted");
      const barColor = barTone === "muted" ? (col.series && col.series[1] ? col.series[1] : "#475569") : A.color(barTone);
      const pct = Math.max(4, Math.min(100, (Math.abs(r.value) / maxVal) * 100));

      const card = A.el("div", "card" + (isHl ? (barTone === "danger" ? " dng-b" : " acc-b") : ""), listBox, {
        position: "relative",
        padding: asp.isPortrait ? "20px 24px" : "22px 30px",
        display: "flex",
        flexDirection: "column",
        gap: "12px",
        boxShadow: isHl ? `0 14px 36px ${A.color("accent")}24` : undefined,
      });

      const topLine = A.el("div", "", card, {
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        gap: "16px",
      });

      A.text(topLine, r.label, "h2", "", {
        fontSize: asp.isPortrait ? "30px" : "34px",
        color: isHl ? col.text : (col.body || col.text),
      });

      const valEl = A.el("div", "t-value tnum", topLine, {
        fontSize: asp.isPortrait ? "40px" : "48px",
        fontWeight: 900,
        color: isHl ? barColor : col.text,
      });

      const track = A.el("div", "", card, {
        width: "100%",
        height: asp.isPortrait ? "22px" : "26px",
        borderRadius: "999px",
        background: col.isDark === false ? "rgba(0,0,0,0.08)" : "rgba(255,255,255,0.08)",
        overflow: "hidden",
      });
      const fill = A.el("div", "", track, {
        width: pct.toFixed(2) + "%",
        height: "100%",
        borderRadius: "999px",
        background: isHl
          ? `linear-gradient(90deg, ${barColor}, ${barColor}CC)`
          : barColor,
        transformOrigin: A.originStart,
      });

      const barAt = A.at("bar", i, 0.08);
      A.enter(card, "card", i, 0);
      Stage.tl.fromTo(
        fill,
        { scaleX: 0 },
        { scaleX: 1, duration: A.dur("expressive"), ease: Stage.ease("power3"), immediateRender: true },
        barAt
      );
      A.count(valEl, {
        to: r.value,
        from: 0,
        suffix: suf,
        decimals: dec,
        at: barAt,
        dur: A.dur("expressive"),
        enter: false,
      });
    });

    if (s.unit) {
      const unitEl = A.text(container, s.unit, "caption", "", {
        fontSize: "25px",
        color: col.muted,
        paddingInlineStart: "6px",
      });
      A.field("unit", unitEl);
      A.enter(unitEl, "note", 0, 0.14);
    }

    A.fit(container, 0.56);
  },
});
