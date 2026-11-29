Stage.template({
  name: "study_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 96 : 80));

    const stack = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: asp.isPortrait ? "22px" : "20px",
    });

    // Top metadata bar: eyebrow + sample pill
    const metaRow = A.el("div", "", stack, {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      flexWrap: "wrap",
      gap: "14px",
    });
    if (s.eyebrow) {
      const ey = A.text(metaRow, s.eyebrow, "eyebrow", "", {
        letterSpacing: A.ltr ? "0.14em" : undefined,
        fontSize: "24px",
      });
      A.field("eyebrow", ey);
      A.enter(ey, "eyebrow", 0, 0);
    }
    if (s.sample) {
      const sm = A.text(metaRow, s.sample, "caption", "badge acc", {
        padding: "8px 18px",
        fontSize: "23px",
      });
      A.field("sample", sm);
      A.enter(sm, "badge", 0, 0.08);
    }

    // Dossier header card: Authors + Journal + Finding
    const mainCard = A.el("div", "card", stack, {
      position: "relative",
      padding: asp.isPortrait ? "28px 28px" : "30px 38px",
      borderInlineStart: `7px solid ${A.color("accent")}`,
      display: "flex",
      flexDirection: "column",
      gap: "14px",
      textAlign: "start",
    });

    const citeRow = A.el("div", "", mainCard, {
      display: "flex",
      flexDirection: "column",
      gap: "4px",
      paddingBottom: "12px",
      borderBottom: `1px solid ${col.cardBorder || "rgba(255,255,255,0.12)"}`,
    });
    if (s.authors) {
      const au = A.text(citeRow, s.authors, "h2", "", {
        fontSize: asp.isPortrait ? "34px" : "36px",
        color: col.text,
      });
      A.field("authors", au);
    }
    if (s.journal) {
      const jn = A.text(citeRow, s.journal, "caption", "", {
        fontSize: asp.isPortrait ? "22px" : "23px",
        color: col.muted,
        fontStyle: "italic",
      });
      A.field("journal", jn);
    }

    const findEl = A.text(mainCard, s.finding || "", "h1", "", {
      fontSize: asp.isPortrait ? "38px" : "42px",
      lineHeight: 1.36,
      color: col.text,
    });
    A.field("finding", findEl);
    A.enter(mainCard, "card", 0, 0);

    // Parse stats lines: "Label: Value | tone" or array of objects
    const parseStats = (raw) => {
      if (!raw) return [];
      if (Array.isArray(raw)) return raw;
      return String(raw).split("\n").map((l) => l.trim()).filter(Boolean).map((line) => {
        const [lhs, toneRaw] = line.split("|").map((x) => x.trim());
        const colonIdx = lhs.indexOf(":");
        if (colonIdx > 0) {
          return {
            label: lhs.slice(0, colonIdx).trim(),
            value: lhs.slice(colonIdx + 1).trim(),
            tone: toneRaw || "accent",
          };
        }
        return { label: lhs, value: "", tone: toneRaw || "accent" };
      });
    };

    const stats = parseStats(s.stats);
    if (stats.length) {
      const statGrid = A.el("div", "", stack, {
        display: "grid",
        gridTemplateColumns: asp.isPortrait ? "1fr" : `repeat(${Math.min(stats.length, 3)}, 1fr)`,
        gap: "20px",
      });
      A.field("stats", statGrid);
      stats.forEach((st, i) => {
        const tone = Stage.T.tone(st.tone) || (st.tone === "muted" ? "muted" : "accent");
        const borderCls = tone === "danger" ? " dng-b" : tone === "accent" ? " acc-b" : "";
        const card = A.el("div", "card" + borderCls, statGrid, {
          position: "relative",
          padding: "24px 28px",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          textAlign: "start",
        });
        A.text(card, st.label || "", "caption", "", {
          fontSize: "23px",
          fontWeight: 700,
          color: col.muted,
          textTransform: A.ltr ? "uppercase" : undefined,
          letterSpacing: A.ltr ? "0.06em" : undefined,
        });
        const valRaw = String(st.value || "").trim();
        const numMatch = valRaw.match(/^([^\d\-+۰-۹]*)([-+]?[\d۰-۹]+(?:[.,٫][\d۰-۹]+)?)(.*)$/);
        const valEl = A.el("div", "t-value tnum", card, {
          fontSize: asp.isPortrait ? "64px" : "76px",
          fontWeight: 900,
          lineHeight: 1.05,
          color: A.color(tone),
        });
        if (numMatch) {
          const [, pre, numStr, suf] = numMatch;
          A.count(valEl, {
            to: numStr,
            from: 0,
            prefix: pre,
            suffix: suf,
            decimals: Stage.decOf(numStr),
            at: A.at("number", 0, 0.1 + i * 0.14),
            dur: 0.95,
          });
        } else {
          valEl.innerHTML = Stage.rich(valRaw);
        }
        A.enter(card, "card", i + 1, 0.04);
      });
    }

    if (s.caveat) {
      const cav = A.text(stack, s.caveat, "caption", "", {
        fontSize: "23px",
        color: col.muted,
        paddingInlineStart: "6px",
      });
      A.field("caveat", cav);
      A.enter(cav, "note", 0, 0.1);
    }

    A.fit(stack, 0.56);
  },
});
