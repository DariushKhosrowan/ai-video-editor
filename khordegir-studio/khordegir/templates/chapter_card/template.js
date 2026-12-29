Stage.template({
  name: "chapter_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 56 : A.area.x + 24;
    const leftEdge = asp.isPortrait ? 56 : A.area.left;

    // Asymmetric editorial scrim when background photography is present
    const hasBgMedia = Boolean(s.bg_image || (Array.isArray(s.broll_images) && s.broll_images.length));
    if (hasBgMedia && !isLight) {
      A.el("div", "abs fullbleed", A.root, {
        inset: 0,
        pointerEvents: "none",
        background: A.ltr
          ? "linear-gradient(90deg, rgba(7,10,18,0.88) 0%, rgba(7,10,18,0.68) 54%, rgba(7,10,18,0.34) 100%)"
          : "linear-gradient(270deg, rgba(7,10,18,0.88) 0%, rgba(7,10,18,0.68) 54%, rgba(7,10,18,0.34) 100%)",
      });
    }

    const numStr = A.ltr ? String(s.number || "01").padStart(2, "0") : Stage.fa(String(s.number || "۰۱"));
    const prefixStr = s.prefix != null ? String(s.prefix).trim() : (A.ltr ? "CHAPTER" : "فصل");

    // Center editorial act opener block (zero watermark numerals behind text, zero pill tags)
    const box = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: padX,
      top: "50%",
      transform: "translateY(-50%)",
      display: "flex",
      flexDirection: "column",
      alignItems: "flex-start",
      gap: "24px",
      textAlign: "start",
    });

    const headRow = A.el("div", "", box, {
      display: "flex",
      alignItems: "center",
      gap: "16px",
      flexWrap: "wrap",
    });
    const accentRule = A.el("div", "", headRow, {
      width: "42px",
      height: "3px",
      borderRadius: "2px",
      background: A.color("accent"),
      transformOrigin: A.originStart,
    });
    Stage.tl.fromTo(accentRule, { scaleX: 0 }, { scaleX: 1, duration: 0.65, ease: Stage.ease("vox"), immediateRender: true }, 0.12);

    const chapterLabel = A.text(headRow, `${prefixStr} ${numStr}`.trim(), "eyebrow", "tnum", {
      fontWeight: 700,
      fontSize: asp.isPortrait ? "24px" : "22px",
      letterSpacing: A.ltr ? "0.22em" : undefined,
      color: A.color("accent"),
    });
    A.field("number", chapterLabel);
    A.enter(chapterLabel, "eyebrow", 0, 0);

    if (s.timestamp) {
      const tsEl = A.text(headRow, `·  ${s.timestamp}`, "caption", "tnum", {
        fontSize: "20px",
        fontWeight: 700,
        color: isLight ? "rgba(15,23,42,0.58)" : "rgba(226,232,240,0.68)",
      });
      A.field("timestamp", tsEl);
      A.enter(tsEl, "eyebrow", 0, 0.08);
    }

    const title = A.text(box, (Stage.visibleLabel ? Stage.visibleLabel(s.title || "", s) : (s.title || "")), "hero", "", {
      fontSize: asp.isPortrait ? "66px" : (A.scam ? "84px" : "92px"),
      lineHeight: 1.14,
      maxWidth: "94%",
      textShadow: hasBgMedia && !isLight ? "0 10px 36px rgba(0,0,0,0.65)" : undefined,
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || s.text_motion || "rise-mask", role: "title" });

    // Minimal editorial SVG rule + diamond accent
    const lineW = asp.isPortrait ? 420 : 560;
    const svg = A.svg(box, 0, 0, lineW, 18, `0 0 ${lineW} 18`);
    svg.style.position = "relative";
    A.svgEl(svg, "line", {
      x1: A.ltr ? 0 : lineW,
      y1: 9,
      x2: A.ltr ? (lineW - 36) : 36,
      y2: 9,
      stroke: A.color("accent"),
      "stroke-width": 2.5,
      "stroke-linecap": "round",
    });
    const dx = A.ltr ? (lineW - 18) : 18;
    A.svgEl(svg, "polygon", {
      points: `${dx},3 ${dx + 7},9 ${dx},15 ${dx - 7},9`,
      fill: A.color("accent"),
    });
    A.lineArtReveal(svg, { at: A.at("title") + 0.14, dur: "base" });

    if (s.subtitle) {
      const sub = A.text(box, s.subtitle, "body", "", {
        fontSize: asp.isPortrait ? "32px" : "34px",
        color: isLight ? "rgba(15,23,42,0.78)" : "rgba(226,232,240,0.92)",
        lineHeight: 1.5,
        maxWidth: "84%",
        textShadow: hasBgMedia && !isLight ? "0 4px 20px rgba(0,0,0,0.75)" : undefined,
      });
      A.field("subtitle", sub);
      A.enter(sub, "body", 0, 0.2);
    }
  },
});
