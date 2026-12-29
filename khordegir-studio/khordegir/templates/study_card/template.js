Stage.template({
  name: "study_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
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
      gap: asp.isPortrait ? "20px" : "22px",
    });

    // Top unboxed architectural metadata strip: eyebrow + tabular sample readout (zero pill boxes)
    if (s.eyebrow || s.sample) {
      const metaRow = A.el("div", "", stack, {
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: "16px",
        paddingBottom: "8px",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.10)"}`,
      });
      if (s.eyebrow) {
        const ey = A.text(metaRow, s.eyebrow, "eyebrow", "", {
          letterSpacing: A.ltr ? "0.18em" : undefined,
          fontSize: "20px",
          fontWeight: 700,
        });
        A.field("eyebrow", ey);
        A.enter(ey, "eyebrow", 0, 0);
      }
      if (s.sample) {
        const smWrap = A.el("div", "", metaRow, {
          display: "inline-flex",
          alignItems: "center",
          gap: "10px",
        });
        A.el("span", "", smWrap, {
          width: "18px",
          height: "2px",
          background: A.color("accent"),
          borderRadius: "1px",
        });
        const sm = A.text(smWrap, s.sample, "caption", "tnum", {
          fontSize: "19px",
          fontWeight: 700,
          letterSpacing: A.ltr ? "0.08em" : undefined,
          color: A.color("accent"),
        });
        A.field("sample", sm);
        A.enter(smWrap, "eyebrow", 0, 0.06);
      }
    }

    const slidePhotos = (Stage.T && typeof Stage.T.collectSlidePhotos === "function")
      ? Stage.T.collectSlidePhotos(s, A)
      : [];
    const hasPhoto = Boolean((slidePhotos.length || s.image) && !asp.isPortrait);
    const bodyRegion = hasPhoto
      ? A.el("div", "", stack, {
        display: "grid",
        gridTemplateColumns: "1.14fr 0.86fr",
        gap: "24px",
        alignItems: "stretch",
      })
      : stack;

    const textCol = hasPhoto
      ? A.el("div", "", bodyRegion, {
        display: "flex",
        flexDirection: "column",
        gap: "20px",
        justifyContent: "center",
      })
      : stack;

    // Dossier header card: Top gold hairline + citation + high-contrast finding
    const mainCard = A.el("div", "card", textCol, {
      position: "relative",
      padding: asp.isPortrait ? "28px 28px" : (hasPhoto ? "28px 32px" : "34px 40px"),
      background: isLight
        ? "rgba(255,255,255,0.92)"
        : "linear-gradient(160deg, rgba(19,26,41,0.94), rgba(11,15,25,0.95))",
      border: `1px solid ${isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.12)"}`,
      borderTop: `2.5px solid ${A.color("accent")}`,
      display: "flex",
      flexDirection: "column",
      gap: "14px",
      textAlign: "start",
      overflow: "hidden",
    });

    if (s.authors || s.journal) {
      const citeRow = A.el("div", "", mainCard, {
        display: "flex",
        alignItems: "baseline",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: "12px",
        paddingBottom: "12px",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
      });
      if (s.authors) {
        const au = A.text(citeRow, s.authors, "h2", "", {
          fontSize: asp.isPortrait ? "30px" : "29px",
          fontWeight: 700,
          color: col.text,
        });
        A.field("authors", au);
      }
      if (s.journal) {
        const jn = A.text(citeRow, s.journal, "caption", "", {
          fontSize: asp.isPortrait ? "20px" : "19px",
          color: col.muted,
          fontStyle: "italic",
        });
        A.field("journal", jn);
      }
    }

    const findEl = A.text(mainCard, s.finding || "", "h1", "", {
      fontSize: asp.isPortrait ? "36px" : (hasPhoto ? "36px" : "42px"),
      lineHeight: 1.32,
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
      const statGrid = A.el("div", "", textCol, {
        display: "grid",
        gridTemplateColumns: asp.isPortrait ? "1fr" : `repeat(${Math.min(stats.length, 3)}, 1fr)`,
        gap: "18px",
      });
      A.field("stats", statGrid);
      stats.forEach((st, i) => {
        const tone = Stage.T.tone(st.tone) || (st.tone === "muted" ? "muted" : "accent");
        const accentClr = tone === "muted" ? (col.muted || "#94A3B8") : A.color(tone);
        const card = A.el("div", "card", statGrid, {
          position: "relative",
          padding: hasPhoto ? "20px 24px" : "24px 28px 26px",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          textAlign: "start",
          background: isLight
            ? "rgba(255,255,255,0.88)"
            : (tone === "danger"
              ? "linear-gradient(165deg, rgba(44,16,22,0.88), rgba(14,17,27,0.92))"
              : "linear-gradient(165deg, rgba(17,24,39,0.90), rgba(11,15,25,0.94))"),
          border: `1px solid ${tone === "accent" ? "rgba(245,183,0,0.28)" : (tone === "danger" ? "rgba(239,68,68,0.32)" : "rgba(255,255,255,0.11)")}`,
          borderTop: `2.5px solid ${accentClr}`,
          overflow: "hidden",
        });
        A.text(card, st.label || "", "eyebrow", "", {
          fontSize: "16px",
          fontWeight: 700,
          color: col.muted,
          letterSpacing: A.ltr ? "0.14em" : undefined,
        });
        const valRaw = String(st.value || "").trim();
        const numMatch = valRaw.match(/^([^\d\-+۰-۹]*)([-+]?[\d۰-۹]+(?:[,٬][\d۰-۹]+)*(?:[.,٫][\d۰-۹]+)?)(.*)$/);
        const valEl = A.el("div", "t-value tnum", card, {
          fontSize: asp.isPortrait ? "56px" : (hasPhoto ? "58px" : "68px"),
          fontWeight: 800,
          lineHeight: 1.06,
          color: accentClr,
        });
        const cardAt = A.at("card", i + 1, 0.04);
        A.enter(card, "card", i + 1, 0.04, { at: cardAt });
        if (numMatch) {
          const [, pre, numStr, suf] = numMatch;
          A.count(valEl, {
            to: numStr,
            from: 0,
            prefix: pre,
            suffix: suf,
            decimals: Stage.decOf(numStr),
            at: +(cardAt + 0.28).toFixed(3),
            dur: Math.max(1.15, A.dur("dramatic")),
            enter: false,
          });
        } else {
          valEl.innerHTML = Stage.rich(valRaw);
        }
      });
    }

    if (hasPhoto && Stage.T && typeof Stage.T.mountStoryPhotoSequence === "function") {
      Stage.T.mountStoryPhotoSequence(bodyRegion, s, A, {
        photos: slidePhotos,
        minHeight: "420px",
        radius: "16px",
      });
    }

    if (s.caveat) {
      const cav = A.text(textCol, s.caveat, "caption", "", {
        fontSize: "20px",
        color: col.muted,
        paddingInlineStart: "2px",
      });
      A.field("caveat", cav);
      A.enter(cav, "note", 0, 0.1);
    }

    A.fit(stack, 0.56);
  },
});
