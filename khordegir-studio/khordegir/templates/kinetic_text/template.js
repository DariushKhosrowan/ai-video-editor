Stage.template({
  name: "kinetic_text",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const hasBgMedia = Boolean(s.bg_image || (Array.isArray(s.broll_images) && s.broll_images.length));
    const hasPhoto = Boolean(s.image && !asp.isPortrait);
    const centered = !hasPhoto && String(s.align || "center").toLowerCase() === "center";
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;
    const rightEdge = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (A.scam ? 110 : 88);

    // Measured editorial contrast scrim over background photography so kinetic typography stays razor-sharp
    if (hasBgMedia && !isLight) {
      A.el("div", "abs fullbleed", A.root, {
        inset: 0,
        pointerEvents: "none",
        background: "radial-gradient(ellipse 84% 78% at 58% 50%, rgba(7,10,18,0.52) 0%, rgba(6,9,16,0.82) 100%)",
      });
    }

    // Subtle atmospheric radial spotlight behind the kinetic phrase
    const glow = A.el("div", "abs", A.root, {
      left: centered ? `${leftEdge + (A.W - leftEdge - rightEdge) * 0.5}px` : `${leftEdge + 260}px`,
      top: "50%",
      width: asp.isPortrait ? "680px" : "920px",
      height: asp.isPortrait ? "340px" : "420px",
      transform: "translate(-50%, -50%)",
      borderRadius: "999px",
      pointerEvents: "none",
      background: `radial-gradient(circle, ${A.color("accent")}1E 0%, transparent 72%)`,
    });
    Stage.tl.fromTo(glow, { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: A.dur("dramatic"), ease: Stage.ease("fluid"), immediateRender: true }, 0.08);

    const outer = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: rightEdge,
      top: asp.padTop,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
    });

    const spread = hasPhoto
      ? A.el("div", "", outer, {
        display: "grid",
        gridTemplateColumns: "1.14fr 0.86fr",
        gap: "28px",
        alignItems: "center",
      })
      : outer;

    const wrap = A.el("div", "", spread, {
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      alignItems: centered ? "center" : "flex-start",
      textAlign: centered ? "center" : "start",
      gap: "24px",
    });

    if (s.eyebrow) {
      const eyWrap = A.el("div", "", wrap, {
        display: "inline-flex",
        alignItems: "center",
        gap: "12px",
      });
      if (centered) A.el("span", "", eyWrap, { width: "22px", height: "2px", background: A.color("accent"), opacity: 0.85 });
      const ey = A.text(eyWrap, s.eyebrow, "eyebrow", "", {
        color: A.color("accent"),
        letterSpacing: A.ltr ? "0.18em" : "0.02em",
        fontSize: asp.isPortrait ? "22px" : "21px",
        fontWeight: 700,
      });
      A.el("span", "", eyWrap, { width: "22px", height: "2px", background: A.color("accent"), opacity: 0.85 });
      A.field("eyebrow", ey);
      A.enter(eyWrap, "eyebrow", 0, 0);
    }

    const hero = A.text(wrap, s.text || "", "hero", "", {
      fontSize: asp.isPortrait ? "64px" : (hasPhoto ? "64px" : (A.scam ? "76px" : "88px")),
      lineHeight: 1.22,
      maxWidth: hasPhoto ? "100%" : "96%",
      textShadow: hasBgMedia && !isLight ? "0 10px 36px rgba(0,0,0,0.72)" : "0 8px 30px rgba(0,0,0,0.48)",
    });
    A.field("text", hero);
    const titleEnd = A.kinetic(hero, {
      at: A.at("title"),
      mode: s.textMotion || s.text_motion || "rise-mask",
      role: "title",
      stagger: 0.055,
      ease: "vox",
    });

    A.sweepLine(wrap, {
      width: asp.isPortrait ? 140 : 170,
      height: 3,
      origin: centered ? "50% 50%" : A.originStart,
      at: Math.min(1.15, Math.max(A.at("title") + 0.14, titleEnd - 0.18)),
    });

    if (s.subtext) {
      const sub = A.text(wrap, s.subtext, "body", "", {
        color: isLight ? "rgba(15,23,42,0.76)" : "rgba(226,232,240,0.88)",
        fontSize: asp.isPortrait ? "30px" : (hasPhoto ? "28px" : "32px"),
        // centered: let the subtext be wider than a short hero line (no "Two quiet / words." wraps)
        maxWidth: hasPhoto ? "98%" : (centered ? "1100px" : "84%"),
        width: centered ? "max-content" : undefined,
        textShadow: hasBgMedia && !isLight ? "0 4px 18px rgba(0,0,0,0.72)" : undefined,
      });
      A.field("subtext", sub);
      A.enter(sub, "body", 0, Math.max(0, titleEnd - A.at("body")));
    }

    if (hasPhoto) {
      const photoFrame = A.el("div", "card", spread, {
        position: "relative",
        minHeight: "420px",
        padding: "0",
        overflow: "hidden",
        background: isLight ? "#e2e8f0" : "#0b0f18",
        border: `1px solid ${isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.14)"}`,
        boxShadow: "0 28px 72px rgba(0,0,0,0.48)",
      });
      const im = document.createElement("img");
      im.src = s.image;
      im.alt = String(s.image_caption || s.eyebrow || "Editorial photo");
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

    A.fit(outer, 0.52);
  },
});
