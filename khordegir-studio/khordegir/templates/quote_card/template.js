Stage.template({
  name: "quote_card",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const tone = Stage.T.tone(s.tone) || (s.tone === "good" ? "good" : "accent");
    const accentCol = A.color(tone);
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 90);

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "20px",
    });

    if (s.eyebrow) {
      const ey = A.text(wrap, s.eyebrow, "eyebrow", "", {
        color: accentCol,
        letterSpacing: A.ltr ? "0.14em" : undefined,
        fontSize: "25px",
      });
      A.field("eyebrow", ey);
      A.enter(ey, "eyebrow", 0, 0);
    }

    const hasPhoto = Boolean(s.image && !asp.isPortrait);
    const spread = hasPhoto
      ? A.el("div", "", wrap, {
        display: "grid",
        gridTemplateColumns: "1.15fr 0.85fr",
        gap: "26px",
        alignItems: "stretch",
      })
      : wrap;

    const isLight = col.isDark === false;
    const card = A.el("div", "card", spread, {
      position: "relative",
      padding: asp.isPortrait ? "38px 34px" : (hasPhoto ? "42px 44px 38px" : "52px 58px 46px"),
      background: isLight
        ? "rgba(255,255,255,0.90)"
        : "linear-gradient(155deg, rgba(16,22,36,0.88), rgba(10,14,24,0.92))",
      border: `1px solid ${tone === "danger" ? "rgba(239,68,68,0.34)" : "rgba(245,183,0,0.28)"}`,
      boxShadow: isLight
        ? "0 24px 60px rgba(15,23,42,0.12)"
        : "0 30px 76px rgba(0,0,0,0.56), inset 0 1px 0 rgba(255,255,255,0.08)",
      backdropFilter: "blur(22px)",
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: hasPhoto ? "22px" : "28px",
      overflow: "hidden",
      textAlign: "start",
    });

    // Refined editorial warm-gold top hairline bar
    const topRule = A.el("div", "", card, {
      width: "68px",
      height: "2.5px",
      borderRadius: "2px",
      background: accentCol,
      position: "relative",
      zIndex: 2,
    });
    Stage.tl.fromTo(topRule, { scaleX: 0, transformOrigin: A.ltr ? "0% 50%" : "100% 50%" }, { scaleX: 1, duration: 0.85, ease: Stage.ease("vox") }, 0.25);

    // Subtle museum serif quotation ornament
    const mark = A.el("div", "abs", card, {
      top: "-14px",
      [A.end]: "36px",
      fontSize: hasPhoto ? "168px" : "200px",
      fontWeight: 700,
      lineHeight: 1,
      color: accentCol,
      opacity: 0.11,
      pointerEvents: "none",
      fontFamily: "Georgia, 'Liberation Serif', serif",
    });
    mark.setAttribute("data-decorative", "1");
    mark.textContent = "“";

    const qEl = A.text(card, s.quote || s.text || "", "quote", "", {
      fontSize: asp.isPortrait ? "42px" : (hasPhoto ? "41px" : "48px"),
      lineHeight: 1.4,
      fontStyle: A.ltr ? "italic" : "normal",
      fontWeight: A.ltr ? 400 : 700,
      color: col.text,
      position: "relative",
      zIndex: 2,
    });
    A.field("quote", qEl);

    A.enter(card, "card", 0, 0);
    A.kinetic(qEl, {
      at: A.at("title") + 0.06,
      mode: s.textMotion || s.text_motion || "rise-mask",
      role: "title",
      stagger: 0.036,
      ease: "vox",
    });

    if (s.author || s.role) {
      const foot = A.el("div", "", card, {
        display: "flex",
        alignItems: "center",
        gap: "16px",
        paddingTop: "18px",
        borderTop: `1px solid ${isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)"}`,
        position: "relative",
        zIndex: 2,
      });
      const attr = A.el("div", "", foot, { display: "flex", flexDirection: "column", gap: "4px" });
      if (s.author) {
        const au = A.text(attr, s.author, "label", "", { fontSize: "24px", color: col.text, fontWeight: 700, letterSpacing: A.ltr ? "0.02em" : "0" });
        A.field("author", au);
      }
      if (s.role) {
        const rl = A.text(attr, s.role, "caption", "", { fontSize: "19px", color: col.muted });
        A.field("role", rl);
      }
      Stage.tl.fromTo(foot, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.65, ease: Stage.ease("fluid"), immediateRender: true }, 1.15);
    }

    if (hasPhoto) {
      const photoFrame = A.el("div", "card", spread, {
        position: "relative",
        minHeight: "400px",
        padding: "0",
        overflow: "hidden",
        background: isLight ? "#e2e8f0" : "#0b0f18",
        border: `1px solid ${isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.14)"}`,
        boxShadow: "0 28px 72px rgba(0,0,0,0.48)",
      });
      const im = document.createElement("img");
      im.src = s.image;
      im.alt = String(s.image_caption || s.author || "Editorial quote photo");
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
        photoFrame.style.background = isLight ? "#e5e0d6" : "#111827";
      };
      photoFrame.appendChild(im);
      Stage._imgs.push(im);
      A.kenburns(im, "gentle-drift");
      if (s.image_caption) {
        const scrim = A.el("div", "", photoFrame, {
          position: "absolute",
          inset: "0",
          pointerEvents: "none",
          background: "linear-gradient(180deg, transparent 48%, rgba(6,8,14,0.86) 100%)",
        });
        scrim.setAttribute("data-decorative", "1");
        A.text(photoFrame, s.image_caption, "caption", "", {
          position: "absolute",
          left: "20px",
          right: "20px",
          bottom: "18px",
          fontSize: "19px",
          fontWeight: 600,
          lineHeight: 1.4,
          color: "#F8FAFC",
          textShadow: "0 2px 10px rgba(0,0,0,0.75)",
        });
      }
      A.field("image", photoFrame);
      A.enter(photoFrame, "image", 0, 0.14);
    }

    A.fit(wrap, 0.56);
  },
});
