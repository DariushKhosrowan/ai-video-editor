Stage.template({
  name: "three_cards",   // label, fields, example: see schema.json
  build(s, A) {
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";
    const h = Stage.T.header(A, s, { fieldTitle: true });
    const cards = Array.isArray(s.cards) ? s.cards : Stage.T.list(s.cards).map((x) => ({ label: x }));
    const left = A.area.left, right = A.area.x;
    let top = h.bottom + 30;
    if (s.image) {
      const im = A.image(A.root, s.image, left, top, A.W - left - right, A.scam ? 400 : 520, { motion: s.motion, reveal: lively ? "wipe" : undefined });
      A.field("image", im);
      top += (A.scam ? 400 : 520) + 36;
    }
    const isLight = (A.th.colors && A.th.colors.isDark === false);
    const svgEmblems = {
      fear: '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><line x1="1" y1="1" x2="23" y2="23"/></svg>',
      compass: '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>',
      scale: '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7l-2 6h4l-2-6z"/><path d="M19 7l-2 6h4l-2-6z"/></svg>',
      shield: '<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    };
    const asp = Stage.T.aspect(A);
    const hasCardPhotos = !s.image && cards.some((c) => c && c.image);
    const grid = A.el("div", "abs", A.root, {
      left: asp.isPortrait ? asp.padX : left,
      right: asp.isPortrait ? asp.padX : right,
      top,
      bottom: asp.isPortrait ? asp.padBot : (A.scam ? 110 : 100),
      display: "grid",
      gap: asp.isPortrait ? "18px" : "26px",
      gridTemplateColumns: asp.isPortrait ? "1fr" : `repeat(${cards.length}, 1fr)`,
      alignItems: "stretch",
      alignContent: "center",
    });
    A.field("cards", grid);
    cards.forEach((c, i) => {
      const isCenterFocus = i === Math.floor(cards.length / 2);
      const isHighlight = (lively && preset === "spotlight-cards" && isCenterFocus) || isCenterFocus;
      const card = A.el("div", "card", grid, {
        position: "relative", display: "flex", flexDirection: "column", alignItems: "flex-start", justifyContent: "flex-start",
        minHeight: s.image ? "220px" : (asp.isPortrait ? "auto" : (hasCardPhotos ? "400px" : "360px")),
        padding: "0", textAlign: "start", overflow: "hidden",
        background: isLight
          ? "rgba(255,255,255,0.92)"
          : (isHighlight
            ? "linear-gradient(165deg, rgba(24,31,48,0.95), rgba(13,18,30,0.96))"
            : "linear-gradient(165deg, rgba(16,22,35,0.90), rgba(10,14,24,0.94))"),
        border: `1px solid ${isHighlight ? "rgba(245,183,0,0.34)" : (isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.11)")}`,
        borderTop: `2.5px solid ${isHighlight ? A.color("accent") : (isLight ? "rgba(15,23,42,0.22)" : "rgba(255,255,255,0.22)")}`,
        boxShadow: isHighlight ? "0 24px 60px rgba(0,0,0,0.52)" : undefined,
      });
      if (lively && preset === "floating-trio") card.dataset.float = "true";

      if (c.image && !s.image) {
        const ih = asp.isPortrait ? 130 : 210;
        const pWrap = A.el("div", "", card, {
          position: "relative",
          width: "100%",
          height: ih + "px",
          overflow: "hidden",
          flexShrink: "0",
          background: isLight ? "#e2e8f0" : "#0b0f18",
          borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
        });
        const im = document.createElement("img");
        im.src = c.image;
        im.alt = String(c.label || "Card photo");
        im.referrerPolicy = "no-referrer";
        Object.assign(im.style, {
          position: "absolute",
          inset: "0",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          display: "block",
          willChange: "transform",
        });
        im.onerror = () => {
          im.style.display = "none";
          pWrap.style.background = isLight ? "#e5e0d6" : "#111827";
        };
        pWrap.appendChild(im);
        Stage._imgs.push(im);
        A.kenburns(im, i % 2 === 0 ? "gentle-drift" : "breathe");
      }

      const inner = A.el("div", "", card, {
        padding: asp.isPortrait ? "18px 22px" : (hasCardPhotos ? "22px 26px 26px" : "34px 32px"),
        display: "flex",
        flexDirection: "column",
        gap: "14px",
        width: "100%",
        flex: "1",
      });

      const headRow = A.el("div", "", inner, {
        width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between",
        paddingBottom: "10px",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
      });
      const numEl = A.el("div", "tnum", headRow, {
        fontSize: "16px", fontWeight: 700, letterSpacing: A.ltr ? "0.18em" : "0",
        color: isHighlight ? A.color("accent") : (A.th.colors.muted || "#94A3B8"),
      });
      numEl.textContent = A.ltr ? `0${i + 1}` : Stage.fa(`۰${i + 1}`);

      if (c.icon && !(c.image && !s.image)) {
        const key = String(c.icon).trim().toLowerCase();
        const ic = A.el("div", "", headRow, {
          display: "inline-flex", alignItems: "center", justifyContent: "center",
          color: isHighlight ? A.color("accent") : (A.th.colors.muted || "#94A3B8"),
          fontSize: "34px", lineHeight: 1,
        });
        if (svgEmblems[key]) ic.innerHTML = svgEmblems[key];
        else ic.textContent = c.icon;
      }

      const bodyWrap = A.el("div", "", inner, { display: "flex", flexDirection: "column", gap: "10px", width: "100%" });
      A.text(bodyWrap, c.label, "h1", "", { fontSize: s.image || hasCardPhotos ? "30px" : "38px", lineHeight: 1.2 });
      if (c.text) A.text(bodyWrap, c.text, "body", "", { color: A.th.colors.muted, fontSize: hasCardPhotos ? "24px" : "26px", lineHeight: 1.44 });

      const enterDelay = s.image ? 0.2 : 0;
      if (lively && preset === "elastic-fan") {
        A.enter(card, "card", i, enterDelay, { ease: "spring", rotation: (i - (cards.length - 1) / 2) * -1.8, scale: 0.94, y: 26 });
      } else if (lively && preset === "sweep-grid") {
        A.enter(card, "card", i, enterDelay, {
          ease: "vox",
          clipPath: "inset(0% 0% 0% 100% round 16px)",
          toClipPath: "inset(0% 0% 0% 0% round 16px)",
        });
      } else if (lively && preset === "minimal-cards") {
        A.enter(card, "card", i, enterDelay, { ease: "fluid", y: 14 });
      } else {
        A.enter(card, "card", i, enterDelay, lively ? { ease: "vox" } : {});
      }
    });
    A.fit(grid, 0.52);
  }
});
