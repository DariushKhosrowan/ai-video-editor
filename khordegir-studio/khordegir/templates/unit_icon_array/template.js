Stage.template({
  name: "unit_icon_array",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "نسبت به زبان تصویر", "eyebrow", "abs", {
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

    const total = Math.max(5, Math.min(50, Math.round(Number(s.total_icons ?? 20) || 20)));
    const hiCount = Math.max(0, Math.min(total, Math.round(Number(s.highlighted_count ?? 7) || 7)));
    const shape = String(s.icon_shape || "person").toLowerCase();

    const cols = total <= 10 ? 5 : 10;
    const rows = Math.ceil(total / cols);

    const mainWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 188 : 152),
      bottom: A.scam ? 105 : 74,
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: "20px",
    });

    const iconsPanel = A.el("div", "card", mainWrap, {
      flex: "1", padding: asp.isPortrait ? "24px" : "34px 40px",
      display: "grid",
      gridTemplateColumns: `repeat(${cols}, 1fr)`,
      gridTemplateRows: `repeat(${rows}, 1fr)`,
      gap: asp.isPortrait ? "12px" : "18px",
      alignItems: "center",
      justifyItems: "center",
      direction: "rtl",
    });
    A.field("total_icons", iconsPanel);
    A.field("icon_shape", iconsPanel);
    A.enter(iconsPanel, "card", 0, 0.1);

    const idleClr = isLight ? "rgba(0,0,0,0.16)" : "rgba(255,255,255,0.18)";
    const iconSvgMarkup = (color) => {
      if (shape === "coin") {
        return `<svg viewBox="0 0 48 48" width="100%" height="100%"><circle cx="24" cy="24" r="19" fill="${color}"/><circle cx="24" cy="24" r="13" fill="none" stroke="rgba(18,18,18,0.45)" stroke-width="2.5"/></svg>`;
      }
      if (shape === "bulb") {
        return `<svg viewBox="0 0 48 48" width="100%" height="100%"><path d="M24 6C16.5 6 11 11.6 11 18.8C11 23.6 13.8 27.6 17 30.6V35H31V30.6C34.2 27.6 37 23.6 37 18.8C37 11.6 31.5 6 24 6Z" fill="${color}"/><rect x="18" y="38" width="12" height="4.5" rx="2" fill="${color}"/></svg>`;
      }
      if (shape === "box") {
        return `<svg viewBox="0 0 48 48" width="100%" height="100%"><rect x="8" y="8" width="32" height="32" rx="8" fill="${color}"/></svg>`;
      }
      return `<svg viewBox="0 0 48 56" width="100%" height="100%"><circle cx="24" cy="14" r="8.5" fill="${color}"/><path d="M9 48C9 35.5 15.5 28 24 28C32.5 28 39 35.5 39 48Z" fill="${color}"/></svg>`;
    };

    const iconSize = total > 25 ? "54px" : (asp.isPortrait ? "64px" : "74px");
    const baseAt = A.at("card", 0, 0.2);

    for (let i = 0; i < total; i += 1) {
      const cell = A.el("div", "", iconsPanel, {
        width: iconSize, height: iconSize, display: "flex", alignItems: "center", justifyContent: "center", position: "relative",
      });
      const baseIcon = A.el("div", "abs", cell, { inset: "0" });
      baseIcon.innerHTML = iconSvgMarkup(idleClr);
      Stage.tl.fromTo(cell, { scale: 0.6, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.25, ease: Stage.ease("spring"), immediateRender: true }, baseAt + i * 0.016);

      if (i < hiCount) {
        const activeIcon = A.el("div", "abs", cell, { inset: "0" });
        activeIcon.innerHTML = iconSvgMarkup(accent);
        const waveAt = baseAt + 0.36 + i * 0.055;
        Stage.tl.fromTo(activeIcon, { opacity: 0, scale: 0.72 }, { opacity: 1, scale: 1, duration: 0.26, ease: Stage.ease("spring"), immediateRender: true }, waveAt);
      }
    }

    const calloutEndAt = baseAt + 0.4 + hiCount * 0.055;
    const footer = A.el("div", "card", mainWrap, {
      padding: "20px 30px",
      display: "flex",
      flexDirection: asp.isPortrait ? "column" : "row",
      alignItems: asp.isPortrait ? "flex-start" : "center",
      justifyContent: "space-between",
      gap: "18px",
      borderRight: `7px solid ${accent}`,
    });

    const calloutBox = A.el("div", "", footer, { display: "flex", alignItems: "center", gap: "18px" });
    const countBadge = A.el("div", "tnum", calloutBox, {
      padding: "8px 20px", borderRadius: "12px", background: `${accent}24`, color: accent,
      fontSize: "34px", fontWeight: 900, flexShrink: "0",
    });
    A.field("highlighted_count", countBadge);
    A.count(countBadge, { to: hiCount, suffix: ` از ${Stage.fa(total)}`, at: baseAt + 0.35, dur: Math.max(0.7, hiCount * 0.05) });

    const calloutTxt = A.text(calloutBox, s.callout || "", "h2", "", {
      fontSize: asp.isPortrait ? "28px" : "32px", fontWeight: 900, color: col.text,
    });
    A.field("callout", calloutTxt);

    const noteEl = A.text(footer, s.note || "", "body", "", {
      fontSize: "23px", color: col.muted, lineHeight: 1.5,
    });
    A.field("note", noteEl);
    if (!s.note) noteEl.style.display = "none";

    A.springReveal(footer, { at: calloutEndAt, fromY: 18, fromScale: 0.94 });
  },
});
