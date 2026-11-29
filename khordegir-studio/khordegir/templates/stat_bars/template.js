Stage.template({
  name: "stat_bars",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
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
    const hasPhoto = Boolean(s.image && !asp.isPortrait);

    const container = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: h.bottom + 26,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: asp.isPortrait ? "24px" : "20px",
    });

    const spread = hasPhoto
      ? A.el("div", "", container, {
        display: "grid",
        gridTemplateColumns: "1.18fr 0.82fr",
        gap: "28px",
        alignItems: "stretch",
      })
      : container;

    const barsCol = hasPhoto
      ? A.el("div", "", spread, {
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: "18px",
      })
      : spread;

    const listBox = A.el("div", "", barsCol, {
      display: "flex",
      flexDirection: "column",
      gap: asp.isPortrait ? "20px" : (hasPhoto ? "16px" : "18px"),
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
      const barColor = barTone === "muted" ? (col.series && col.series[1] ? col.series[1] : "#64748B") : A.color(barTone);
      const pct = Math.max(4, Math.min(100, (Math.abs(r.value) / maxVal) * 100));

      const card = A.el("div", "card", listBox, {
        position: "relative",
        padding: asp.isPortrait ? "22px 24px" : (hasPhoto ? "20px 26px" : "24px 32px"),
        display: "flex",
        flexDirection: "column",
        gap: hasPhoto ? "12px" : "14px",
        background: isLight
          ? "rgba(255,255,255,0.88)"
          : (isHl
            ? "linear-gradient(155deg, rgba(24,31,48,0.94), rgba(12,17,28,0.96))"
            : "linear-gradient(155deg, rgba(16,22,35,0.84), rgba(11,15,24,0.88))"),
        border: `1px solid ${isHl ? (barTone === "danger" ? "rgba(239,68,68,0.42)" : "rgba(245,183,0,0.42)") : (isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)")}`,
        borderTop: isHl ? `2.5px solid ${barColor}` : undefined,
        boxShadow: isHl ? "0 20px 48px rgba(0,0,0,0.42)" : undefined,
      });

      const topLine = A.el("div", "", card, {
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        gap: "16px",
      });

      const leftLbl = A.el("div", "", topLine, {
        display: "flex",
        alignItems: "baseline",
        gap: "14px",
      });
      A.text(leftLbl, A.ltr ? `0${i + 1}` : Stage.fa(`۰${i + 1}`), "caption", "tnum", {
        fontSize: "16px",
        fontWeight: 700,
        letterSpacing: A.ltr ? "0.14em" : undefined,
        color: isHl ? barColor : col.muted,
      });
      A.text(leftLbl, r.label, "h2", "", {
        fontSize: asp.isPortrait ? "30px" : (hasPhoto ? "28px" : "32px"),
        fontWeight: 700,
        color: isHl ? col.text : (col.body || col.text),
      });

      const valEl = A.el("div", "t-value tnum", topLine, {
        fontSize: asp.isPortrait ? "38px" : (hasPhoto ? "38px" : "44px"),
        fontWeight: 800,
        color: isHl ? barColor : col.text,
      });

      const track = A.el("div", "", card, {
        position: "relative",
        width: "100%",
        height: asp.isPortrait ? "10px" : "12px",
        borderRadius: "4px",
        background: isLight ? "rgba(15,23,42,0.08)" : "rgba(255,255,255,0.08)",
        overflow: "hidden",
      });
      const fill = A.el("div", "", track, {
        width: pct.toFixed(2) + "%",
        height: "100%",
        borderRadius: "4px",
        background: isHl
          ? `linear-gradient(90deg, ${barColor}, ${barColor}DD)`
          : barColor,
        transformOrigin: A.originStart,
      });

      const cardAt = A.at("card", i, 0);
      const barAt = Math.max(A.at("bar", i, 0.08), +(cardAt + 0.30).toFixed(3));
      A.enter(card, "card", i, 0, { at: cardAt });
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

    if (s.unit && !hasPhoto) {
      const unitEl = A.text(barsCol, s.unit, "caption", "", {
        fontSize: "22px",
        color: col.muted,
        paddingInlineStart: "4px",
      });
      A.field("unit", unitEl);
      A.enter(unitEl, "note", 0, 0.14);
    }

    if (hasPhoto && Stage.T && typeof Stage.T.mountStoryPhotoSequence === "function") {
      Stage.T.mountStoryPhotoSequence(spread, s, A, {
        minHeight: "380px",
        radius: "16px",
      });

      if (s.unit) {
        const unitEl = A.text(container, s.unit, "caption", "", {
          fontSize: "21px",
          color: col.muted,
          paddingInlineStart: "4px",
        });
        A.field("unit", unitEl);
        A.enter(unitEl, "note", 0, 0.14);
      }
    }

    A.fit(container, 0.56);
  },
});
