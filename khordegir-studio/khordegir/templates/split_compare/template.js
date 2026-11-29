Stage.template({
  name: "split_compare",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 96 : 80));

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: h.bottom + 24,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "24px",
    });

    const row = A.el("div", "", wrap, {
      position: "relative",
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: asp.isPortrait ? "24px" : "36px",
      alignItems: "stretch",
    });

    const isLight = col.isDark === false;
    const svgIcons = {
      ask: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M9.5 9.5a2.5 2.5 0 0 1 4.8.8c0 1.7-2.3 2.2-2.3 2.2"/><line x1="12" y1="15.5" x2="12.01" y2="15.5"/></svg>',
      refuse: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="8" y1="12" x2="16" y2="12"/></svg>',
      fear: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>',
      mind: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9 12l2 2 4-4"/></svg>',
      taste: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/></svg>',
      alt: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="3"/><line x1="9" y1="12" x2="15" y2="12"/></svg>',
      limit: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
      principle: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7l-2 6h4l-2-6z"/><path d="M19 7l-2 6h4l-2-6z"/></svg>',
      front: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/></svg>',
      back: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><line x1="1" y1="1" x2="23" y2="23"/></svg>',
      speech: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/></svg>',
      case: '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    };

    const hasAnyPhoto = Boolean(s.a_image || s.b_image);

    const buildSide = (icon, title, body, imgSrc, toneKey, keys, idx) => {
      const tone = Stage.T.tone(toneKey) || (toneKey === "muted" ? "muted" : "accent");
      const accentColor = tone === "muted" ? (isLight ? "rgba(15,23,42,0.32)" : "rgba(148,163,184,0.45)") : A.color(tone);
      const card = A.el("div", "card", row, {
        position: "relative",
        padding: "0",
        minHeight: asp.isPortrait ? "auto" : (hasAnyPhoto ? "420px" : "340px"),
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-start",
        textAlign: "start",
        background: isLight
          ? "rgba(255,255,255,0.92)"
          : (tone === "danger"
            ? "linear-gradient(165deg, rgba(42,16,22,0.90), rgba(14,17,27,0.94))"
            : (tone === "accent"
              ? "linear-gradient(165deg, rgba(24,31,48,0.94), rgba(13,18,30,0.96))"
              : "linear-gradient(165deg, rgba(17,23,36,0.90), rgba(11,15,25,0.94))")),
        border: `1px solid ${tone === "accent" ? "rgba(245,183,0,0.32)" : (tone === "danger" ? "rgba(239,68,68,0.34)" : "rgba(255,255,255,0.11)")}`,
        borderTop: `2.5px solid ${accentColor}`,
        overflow: "hidden",
      });

      if (imgSrc) {
        const photoH = asp.isPortrait ? 156 : 220;
        const photoWrap = A.el("div", "", card, {
          position: "relative",
          width: "100%",
          height: photoH + "px",
          overflow: "hidden",
          flexShrink: "0",
          background: isLight ? "#e2e8f0" : "#0b0f18",
          borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
        });
        const im = document.createElement("img");
        im.src = imgSrc;
        im.alt = String(title || "Comparison photo");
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
          photoWrap.style.background = isLight ? "#e5e0d6" : "#111827";
        };
        photoWrap.appendChild(im);
        Stage._imgs.push(im);
        A.kenburns(im, idx % 2 === 0 ? "gentle-drift" : "breathe");
        const scrim = A.el("div", "", photoWrap, {
          position: "absolute",
          inset: "0",
          pointerEvents: "none",
          background: isLight
            ? "linear-gradient(180deg, transparent 55%, rgba(255,255,255,0.22) 100%)"
            : "linear-gradient(180deg, rgba(8,10,16,0.05) 45%, rgba(11,15,25,0.58) 100%)",
        });
        scrim.setAttribute("data-decorative", "1");
        A.field(keys.image, photoWrap);
      }

      const contentBox = A.el("div", "", card, {
        padding: asp.isPortrait ? "24px 26px" : (hasAnyPhoto ? "24px 32px 28px" : "38px 40px 40px"),
        display: "flex",
        flexDirection: "column",
        gap: hasAnyPhoto ? "14px" : "20px",
        flex: "1",
      });

      const metaBar = A.el("div", "", contentBox, {
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "12px",
        paddingBottom: hasAnyPhoto ? "10px" : "14px",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
      });

      const numKicker = A.el("div", "tnum", metaBar, {
        fontSize: "16px",
        fontWeight: 700,
        letterSpacing: A.ltr ? "0.18em" : "0",
        color: tone === "muted" ? (col.muted || "#94A3B8") : A.color(tone),
      });
      numKicker.textContent = A.ltr ? `0${idx + 1}` : Stage.fa(`۰${idx + 1}`);

      const iconKey = String(icon || "").trim().toLowerCase();
      if (iconKey && !hasAnyPhoto) {
        const ic = A.el("div", "", metaBar, {
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          color: tone === "muted" ? (col.muted || "#94A3B8") : A.color(tone),
          fontSize: "28px",
          lineHeight: 1,
          opacity: "0.9",
        });
        if (svgIcons[iconKey]) {
          ic.innerHTML = svgIcons[iconKey];
        } else {
          ic.textContent = String(icon).trim();
        }
        A.field(keys.icon, ic);
      }

      const ti = A.text(contentBox, title || "", "h1", "", {
        fontSize: asp.isPortrait ? "32px" : (hasAnyPhoto ? "34px" : "38px"),
        lineHeight: 1.2,
        color: tone === "muted" ? col.text : (tone === "accent" ? A.color("accent") : col.text),
      });
      A.field(keys.title, ti);

      const lines = String(body || "").split("\n").map((x) => x.trim()).filter(Boolean);
      const bodyBox = A.el("div", "", contentBox, {
        display: "flex",
        flexDirection: "column",
        gap: hasAnyPhoto ? "10px" : "14px",
        marginTop: "2px",
      });
      A.field(keys.body, bodyBox);
      if (lines.length <= 1) {
        A.text(bodyBox, lines[0] || "", "body", "", {
          fontSize: asp.isPortrait ? "26px" : (hasAnyPhoto ? "27px" : "30px"),
          lineHeight: 1.5,
          color: col.body || col.text,
        });
      } else {
        lines.forEach((ln) => {
          const item = A.el("div", "", bodyBox, { display: "flex", alignItems: "flex-start", gap: "14px" });
          A.el("span", "", item, {
            width: "14px",
            height: "2px",
            borderRadius: "1px",
            background: accentColor,
            marginTop: "19px",
            flexShrink: "0",
          });
          A.text(item, ln, "body", "", {
            fontSize: asp.isPortrait ? "24px" : (hasAnyPhoto ? "25px" : "27px"),
            lineHeight: 1.46,
            color: col.body || col.text,
          });
        });
      }
      A.enter(card, "card", idx, 0);
      return card;
    };

    buildSide(s.a_icon, s.a_title, s.a_body, s.a_image, s.a_tone || "muted", { icon: "a_icon", title: "a_title", body: "a_body", image: "a_image" }, 0);
    buildSide(s.b_icon, s.b_title, s.b_body, s.b_image, s.b_tone || "accent", { icon: "b_icon", title: "b_title", body: "b_body", image: "b_image" }, 1);

    // Architectural obsidian + warm gold VS medallion
    if (!asp.isPortrait) {
      const vs = A.el("div", "abs tnum", row, {
        left: "50%",
        top: "50%",
        transform: "translate(-50%, -50%)",
        width: "58px",
        height: "58px",
        borderRadius: "50%",
        background: isLight ? "#FAF8F4" : "#0B101C",
        color: A.color("accent"),
        border: `1.5px solid ${A.color("accent")}`,
        fontWeight: 800,
        fontSize: "18px",
        letterSpacing: "0.08em",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        boxShadow: `0 12px 30px rgba(0,0,0,0.52), 0 0 0 6px ${col.bg || "#090D16"}`,
        zIndex: 5,
      });
      vs.textContent = "VS";
      A.enter(vs, "badge", 0, 0.12);
    }

    if (s.verdict) {
      const verd = A.text(wrap, s.verdict, "caption", "", {
        position: "relative",
        padding: "14px 4px 0",
        fontSize: "22px",
        color: col.muted,
        textAlign: "start",
        borderTop: `1px solid ${isLight ? "rgba(15,23,42,0.1)" : "rgba(255,255,255,0.1)"}`,
      });
      A.field("verdict", verd);
      A.enter(verd, "note", 0, 0.08);
    }

    A.fit(wrap, 0.55);
  },
});
