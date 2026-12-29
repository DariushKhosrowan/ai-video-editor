/* Khordegir Studio — Documentary Evidence Spread (`docu_evidence`)
   Johnny Harris / Vox broadcast aesthetic: archival photograph + animated editorial highlighter quote
   + tabular stat callout + slow step-by-step evidence points + optional second inset evidence photo.
   100% deterministic on Stage.tl, zero Math.random, SCAM-safe, LTR/RTL & 16:9/9:16/1:1 responsive. */
Stage.template({
  name: "docu_evidence",
  build(s, A) {
    const isPortrait = Stage.H > Stage.W + 40;
    const isSquare = Math.abs(Stage.W - Stage.H) <= 40;
    const isLtr = Boolean(s.dir === "ltr" || (Stage.theme && Stage.theme.dir === "ltr"));
    const isLight = Stage.theme && Stage.theme.colors && Stage.theme.colors.isDark === false;

    const padX = isPortrait ? 52 : (isSquare ? 56 : 74);
    const leftEdge = (!isPortrait && A.scam) ? 620 : padX;
    const rightEdge = padX;
    const availW = Math.max(460, Stage.W - leftEdge - rightEdge);
    const topY = isPortrait ? 116 : (s.chapter_bar ? 118 : 88);
    const bottomReserve = isPortrait
      ? (A.scam && A.camRect ? (Stage.H - A.camRect[1] + 54) : 108)
      : (s.source ? 92 : 66);
    const availH = Math.max(420, Stage.H - topY - bottomReserve);

    const root = document.createElement("div");
    root.className = "de-root";
    Object.assign(root.style, {
      position: "absolute",
      left: leftEdge + "px",
      top: topY + "px",
      width: availW + "px",
      height: availH + "px",
      display: "flex",
      flexDirection: "column",
      gap: isPortrait ? "22px" : "24px",
      direction: isLtr ? "ltr" : "rtl",
      textAlign: isLtr ? "left" : "right",
    });
    A.root.appendChild(root);

    // Header block (eyebrow + balanced headline)
    const head = document.createElement("div");
    Object.assign(head.style, {
      display: "flex",
      flexDirection: "column",
      gap: "8px",
      flexShrink: "0",
    });
    root.appendChild(head);

    if (s.eyebrow) {
      const eb = document.createElement("div");
      eb.className = "t-eyebrow";
      eb.innerHTML = Stage.rich(s.eyebrow);
      Object.assign(eb.style, {
        color: "var(--c-accent)",
        fontSize: isPortrait ? "22px" : "20px",
        fontWeight: "800",
        letterSpacing: isLtr ? "0.14em" : "0",
      });
      head.appendChild(eb);
      A.field("eyebrow", eb);
      Stage.tl.fromTo(
        eb,
        { opacity: 0, y: 12 },
        { opacity: 1, y: 0, duration: 0.9, ease: Stage.ease("editorial"), force3D: true },
        0.15
      );
    }

    if (s.title) {
      const h1 = document.createElement("div");
      h1.className = "t-h1";
      h1.innerHTML = Stage.rich(s.title);
      Object.assign(h1.style, {
        fontSize: isPortrait ? "48px" : (isSquare ? "44px" : (A.scam ? "48px" : "56px")),
        fontWeight: "800",
        lineHeight: "1.14",
        color: "var(--c-ink)",
        textWrap: "balance",
      });
      head.appendChild(h1);
      A.field("title", h1);
      Stage.tl.fromTo(
        h1,
        { opacity: 0, y: 18 },
        { opacity: 1, y: 0, duration: 1.15, ease: Stage.ease("editorial"), force3D: true },
        0.35
      );
    }

    // Two-column documentary spread (or stacked in portrait)
    const bodyGrid = document.createElement("div");
    Object.assign(bodyGrid.style, {
      flex: "1",
      minHeight: "0",
      display: "grid",
      gridTemplateColumns: isPortrait ? "1fr" : "1.08fr 0.92fr",
      gap: isPortrait ? "22px" : "30px",
      alignItems: "stretch",
    });
    root.appendChild(bodyGrid);

    // Column A: Archival Photograph Sequence (cycles through evidence_photo/photo1..photo4)
    const photoCol = document.createElement("div");
    Object.assign(photoCol.style, {
      position: "relative",
      display: "flex",
      flexDirection: "column",
      minHeight: isPortrait ? "380px" : "0",
    });
    bodyGrid.appendChild(photoCol);

    const slidePhotos = (Stage.T && typeof Stage.T.collectSlidePhotos === "function")
      ? Stage.T.collectSlidePhotos(s, A)
      : [];
    if (Stage.T && typeof Stage.T.mountStoryPhotoSequence === "function" && slidePhotos.length > 0) {
      Stage.T.mountStoryPhotoSequence(photoCol, s, A, {
        photos: slidePhotos,
        minHeight: isPortrait ? "340px" : "360px",
        radius: "16px",
        fieldKey: "evidence_photo",
        captionFieldKey: "photo_caption",
        enterAt: 0.45,
      });
    }

    // Column B: Editorial Quote + Tabular Stat + Step-by-Step Evidence Points
    const textCol = document.createElement("div");
    Object.assign(textCol.style, {
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: "20px",
      minHeight: "0",
    });
    bodyGrid.appendChild(textCol);

    if (s.quote) {
      const qCard = document.createElement("div");
      qCard.className = "de-quote-card";
      Object.assign(qCard.style, {
        position: "relative",
        overflow: "hidden",
        padding: isPortrait ? "24px 26px" : "24px 28px",
        borderRadius: "16px",
        background: isLight ? "rgba(255,255,255,0.94)" : "linear-gradient(165deg, rgba(17,22,34,0.94), rgba(11,15,25,0.96))",
        border: isLight ? "1px solid rgba(15,23,42,0.12)" : "1px solid rgba(255,255,255,0.13)",
        borderTop: "2.5px solid var(--c-accent)",
        boxShadow: "0 20px 52px rgba(0,0,0,0.34)",
      });
      const qLine = document.createElement("div");
      Object.assign(qLine.style, {
        width: "56px",
        height: "3px",
        borderRadius: "2px",
        background: "var(--c-accent)",
        marginBottom: "16px",
      });
      const qTxt = document.createElement("div");
      qTxt.className = "t-quote";
      qTxt.innerHTML = Stage.rich(s.quote);
      Object.assign(qTxt.style, {
        fontSize: isPortrait ? "30px" : (A.scam ? "28px" : "32px"),
        fontWeight: "600",
        lineHeight: "1.46",
        color: "var(--c-ink)",
      });
      qCard.append(qLine, qTxt);
      textCol.appendChild(qCard);
      A.field("quote", qCard);
      Stage.tl.fromTo(
        qCard,
        { opacity: 0, y: 24 },
        { opacity: 1, y: 0, duration: 1.4, ease: Stage.ease("editorial"), force3D: true },
        1.1
      );
    }

    if (s.stat_value || s.stat_label) {
      const statRow = document.createElement("div");
      Object.assign(statRow.style, {
        display: "flex",
        alignItems: "baseline",
        gap: "18px",
        padding: "16px 22px",
        borderRadius: "12px",
        background: isLight ? "rgba(15,23,42,0.05)" : "rgba(255,255,255,0.04)",
        border: isLight ? "1px solid rgba(15,23,42,0.1)" : "1px solid rgba(255,255,255,0.09)",
      });
      const svRaw = String(s.stat_value || "").trim();
      const sv = document.createElement("div");
      Object.assign(sv.style, {
        fontSize: "40px",
        fontWeight: "800",
        color: "var(--c-accent)",
        fontVariantNumeric: "tabular-nums",
        whiteSpace: "nowrap",
      });
      const sl = document.createElement("div");
      sl.innerHTML = Stage.rich(s.stat_label || "");
      Object.assign(sl.style, {
        fontSize: "21px",
        fontWeight: "600",
        color: "var(--c-muted)",
        lineHeight: "1.35",
      });
      statRow.append(sv, sl);
      textCol.appendChild(statRow);
      const statAt = 2.15;
      Stage.tl.fromTo(
        statRow,
        { opacity: 0, y: 18 },
        { opacity: 1, y: 0, duration: 1.2, ease: Stage.ease("editorial"), force3D: true, immediateRender: true },
        statAt
      );
      const svMatch = svRaw.match(/^([^\d\-+۰-۹]*)([-+]?[\d۰-۹]+(?:[,٬][\d۰-۹]+)*(?:[.,٫][\d۰-۹]+)?)(.*)$/);
      if (svMatch && A.count) {
        const [, pre, numStr, suf] = svMatch;
        A.count(sv, {
          to: numStr,
          from: 0,
          prefix: pre,
          suffix: suf,
          decimals: Stage.decOf(numStr),
          at: statAt + 0.28,
          dur: Math.max(1.25, A.dur("dramatic")),
          enter: false,
        });
      } else {
        sv.textContent = svRaw;
      }
    }

    const rawPoints = Array.isArray(s.finding_points)
      ? s.finding_points
      : String(s.finding_points || "").split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
    if (rawPoints.length) {
      const listEl = document.createElement("div");
      Object.assign(listEl.style, {
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      });
      rawPoints.slice(0, 4).forEach((pt, idx) => {
        const row = document.createElement("div");
        Object.assign(row.style, {
          display: "flex",
          alignItems: "flex-start",
          gap: "14px",
          paddingTop: idx > 0 ? "10px" : "0",
          borderTop: idx > 0 ? (isLight ? "1px solid rgba(15,23,42,0.08)" : "1px solid rgba(255,255,255,0.08)") : "none",
        });
        const num = document.createElement("span");
        num.textContent = `0${idx + 1}.`;
        Object.assign(num.style, {
          fontSize: "20px",
          fontWeight: "800",
          color: "var(--c-accent)",
          fontVariantNumeric: "tabular-nums",
          flexShrink: "0",
        });
        const body = document.createElement("div");
        body.innerHTML = Stage.rich(pt);
        Object.assign(body.style, {
          fontSize: "22px",
          fontWeight: "500",
          lineHeight: "1.42",
          color: "var(--c-ink)",
        });
        row.append(num, body);
        listEl.appendChild(row);
        Stage.tl.fromTo(
          row,
          { opacity: 0, y: 16 },
          { opacity: 1, y: 0, duration: 1.15, ease: Stage.ease("editorial"), force3D: true },
          2.8 + idx * 1.35
        );
      });
      textCol.appendChild(listEl);
    }
  },
});
