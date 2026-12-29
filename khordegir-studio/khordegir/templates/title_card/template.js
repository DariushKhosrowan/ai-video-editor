Stage.template({
  name: "title_card",   // label, fields, example: see schema.json
  build(s, A) {
    const th = A.th, colColors = th.colors || {};
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";
    const isLight = colColors.isDark === false;

    const hasBgMedia = Boolean(s.bg_image || (Array.isArray(s.broll_images) && s.broll_images.length));
    if (s.image) {
      const wrap = A.el("div", "abs fullbleed", A.root, { inset: 0 });
      A.image(wrap, s.image, 0, 0, A.W, A.H, { radius: 0, shadow: false, motion: s.motion || "breathe", dim: s.dim ?? 0.35, enter: false });
      const bgStop = isLight ? "rgba(247,244,238,.88)" : "rgba(14,14,18,.82)";
      const midStop = isLight ? "rgba(247,244,238,.42)" : "rgba(14,14,18,.45)";
      const clearStop = isLight ? "rgba(247,244,238,0)" : "rgba(14,14,18,0)";
      A.el("div", "abs", wrap, { inset: 0, background: `linear-gradient(to top, ${bgStop} 0%, ${midStop} 42%, ${clearStop} 78%)` });
      A.field("image", wrap);
      Stage.tl.from(wrap, { opacity: 0, duration: 0.8, ease: Stage.ease("power4"), immediateRender: true }, 0);
    } else if (hasBgMedia) {
      // Measured editorial contrast scrim over B-Roll/background photos so photography stays vivid while serif headlines remain crisp
      const scrim = A.el("div", "abs fullbleed", A.root, {
        inset: 0,
        pointerEvents: "none",
        background: isLight
          ? "radial-gradient(ellipse 80% 75% at 62% 48%, rgba(247,244,238,0.82) 0%, rgba(247,244,238,0.42) 65%, rgba(247,244,238,0.16) 100%)"
          : (A.scam
            ? "linear-gradient(90deg, rgba(8,11,19,0.12) 0%, rgba(8,11,19,0.48) 28%, rgba(8,11,19,0.64) 68%, rgba(8,11,19,0.72) 100%)"
            : "radial-gradient(ellipse 84% 76% at 50% 48%, rgba(8,11,19,0.64) 0%, rgba(8,11,19,0.36) 68%, rgba(8,11,19,0.58) 100%)"),
      });
      scrim.setAttribute("data-decorative", "1");
    }

    const center = s.align === "center" || !s.image;
    const left = A.area.left;
    const topY = center ? A.area.y : (A.H * 0.28);
    const col = A.el("div", "col", A.root, {
      right: A.area.x, left, top: topY, bottom: A.scam ? 170 : A.L.bottom + 30,
      justifyContent: "center",
      alignItems: center && !A.scam ? "center" : "flex-start",
      textAlign: center && !A.scam ? "center" : "start",
      gap: "18px",
    });

    if (s.badge && lively) {
      const bd = A.text(col, s.badge, "caption", "badge acc");
      A.enter(bd, "badge");
    }

    if (s.eyebrow) {
      const eyEl = A.text(col, s.eyebrow, "eyebrow", "", {
        fontSize: "21px",
        letterSpacing: A.ltr ? "0.18em" : undefined,
      });
      A.field("eyebrow", eyEl);
      A.enter(eyEl, "eyebrow");
    }

    if (lively && preset === "spotlight") {
      const glow = A.el("div", "abs", A.root, {
        left: center && !A.scam ? "50%" : "68%", top: "48%",
        width: "860px", height: "420px", transform: "translate(-50%, -50%)",
        borderRadius: "999px", pointerEvents: "none",
        background: `radial-gradient(circle, ${colColors.accent || "#F5B700"}22 0%, transparent 70%)`,
      });
      glow.setAttribute("data-decorative", "1");
      Stage.tl.fromTo(glow, { opacity: 0, scale: 0.78 }, { opacity: 1, scale: 1, duration: 0.95, ease: Stage.ease("fluid"), immediateRender: true }, 0.1);
    }

    const t = A.text(col, s.title || "", "hero", "", {
      fontSize: (s.size || (A.ltr ? 86 : 92)) + "px",
      lineHeight: A.ltr ? 1.12 : 1.18,
      maxWidth: "1360px",
      textShadow: isLight ? "none" : "0 8px 32px rgba(0,0,0,0.52)",
    });
    A.field("title", t);

    let titleEnd = A.at("title");
    const explicitTextMotion = s.textMotion || s.text_motion || null;
    if (explicitTextMotion) {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: explicitTextMotion, role: "title" });
    } else if (!lively) {
      titleEnd = A.enter(t, "title");
    } else if (preset === "curtain-editorial") {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "rise-mask", role: "title", stagger: 0.048, y: 24, ease: "vox" });
      A.sweepLine(col, { width: 180, height: 3, origin: center && !A.scam ? "50% 50%" : A.originStart, at: A.at("title") + 0.08 });
    } else if (preset === "split-contrast") {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "glide-rtl", role: "title", stagger: 0.045, ease: "vox" });
    } else if (preset === "minimal-type") {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "editorial-blur", role: "title", stagger: 0.038, ease: "fluid" });
    } else if (preset === "glitch-pop") {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "pop-clean", role: "title", stagger: 0.036, ease: "spring" });
    } else if (preset === "spotlight") {
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "editorial-blur", role: "title", stagger: 0.042, ease: "vox" });
    } else {
      // kinetic-hero
      titleEnd = A.kinetic(t, { at: A.at("title"), mode: "rise-mask", role: "title", stagger: 0.05, y: 24, ease: "vox" });
    }

    if (!s.image && (!lively || preset !== "curtain-editorial")) {
      const r = A.el("div", "rule", col, {
        height: "3px",
        width: lively ? (preset === "spotlight" ? "200px" : "136px") : "110px",
        borderRadius: "2px",
        marginTop: "6px",
        marginBottom: "4px",
      });
      r.style.transformOrigin = center && !A.scam ? "50% 50%" : A.originStart;
      Stage.tl.from(r, { scaleX: 0, duration: 0.85, ease: Stage.ease("vox"), immediateRender: true }, Math.min(1.1, titleEnd * 0.65));
    }

    if (s.subtitle) {
      const subEl = A.text(col, s.subtitle, "body", "", {
        color: isLight ? (colColors.muted || "#475569") : "rgba(226,232,240,0.92)",
        maxWidth: "1120px",
        fontSize: "34px",
        lineHeight: 1.48,
        fontWeight: 500,
        textShadow: isLight ? "none" : "0 4px 18px rgba(0,0,0,0.55)",
      });
      A.field("subtitle", subEl);
      const subAt = Math.min(1.45, Math.max(0.55, titleEnd - 0.18));
      Stage.tl.fromTo(subEl, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.72, ease: Stage.ease("fluid"), immediateRender: true }, subAt);
    }

    A.fit(col, 0.5);
  },
});
