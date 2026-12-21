/* Viral Podcast Beat (viral_podcast)
   Signature YouTuber Visual Engine:
   - 1 full-bleed animated photograph per ~5-second teleprompter beat
   - Zero presentation chrome (no eyebrows, no bullets, no progress bars, no subtitles)
   - Smooth continuous cosine camera motion (strictly <= 1.048x zoom, zero jump)
   - Localized soft focal gradient ONLY behind optional short viral typography */
Stage.template({
  name: "viral_podcast",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";

    const rawPhoto = String(s.photo || s.image || s.photo1 || "").trim();
    const photoSrc = rawPhoto
      ? (A && typeof A.resolveUrl === "function" ? A.resolveUrl(rawPhoto) : rawPhoto)
      : "/assets/cafe-friends.jpg";

    const motion = String(s.motion || "zoom-in").trim().toLowerCase();
    const visualLook = String(s.visual_look || s.visualLook || "pure-cinema").trim().toLowerCase();
    const fontStyle = String(s.font_style || s.fontStyle || "viral-sans").trim().toLowerCase();
    const textPos = String(s.text_position || s.textPosition || "lower").trim().toLowerCase();

    const sayText = String(s.say || "").trim();
    const sayWords = sayText.split(/\s+/).filter(Boolean).length;
    const estDur = sayWords > 0 ? Math.max(3.5, Math.min(9.5, sayWords / 2.4)) : 5;
    const baseDur = Math.max(3.5, Number(s.duration) || estDur);
    // Smooth unhurried motion period so lingering on a beat in Live Teleprompter never snaps
    const motionPeriod = Math.max(7.2, baseDur * 1.45);

    const root = A.el("div", "vp-root", A.root, { direction: dir });
    root.setAttribute("data-motion", motion);
    root.setAttribute("data-look", visualLook);
    root.setAttribute("data-font-style", fontStyle);
    root.setAttribute("data-text-pos", textPos);

    // 1. Full-Bleed Animated Photograph Canvas
    const canvas = A.el("div", "vp-canvas fullbleed", root);
    // Calm cinema (edit_style: calm, stage/calm.js): eased end-to-end camera moves, focal push-ins, traverses,
    // 2–3 cross-dissolving shots (photos or muted PD/CC clips) per beat. Legacy / fast formats keep the code below.
    const calmRig = Stage.calm && Stage.calm.isOn(s) ? Stage.calm.rig(canvas, s, A, baseDur) : null;
    const img = document.createElement("img");
    img.className = "vp-photo";
    img.src = photoSrc;
    img.alt = "";
    img.onerror = () => img.remove();
    if (!calmRig) {
      canvas.appendChild(img);
      Stage._imgs.push(img);
      A.field("photo", canvas);
    }

    // Smooth cinema camera vectors (zoom strictly capped <= 1.048 via Stage.capZoom)
    const motionVectors = {
      "zoom-in":    { s0: 1.004, s1: 1.047, x0: -0.32, x1: 0.32,  y0: -0.16, y1: 0.16 },
      "zoom-out":   { s0: 1.047, s1: 1.004, x0: 0.32,  x1: -0.32, y0: 0.16,  y1: -0.16 },
      "pan-right":  { s0: 1.032, s1: 1.042, x0: -0.95, x1: 0.95,  y0: -0.10, y1: 0.10 },
      "pan-left":   { s0: 1.042, s1: 1.032, x0: 0.95,  x1: -0.95, y0: 0.10,  y1: -0.10 },
      "drift-up":   { s0: 1.014, s1: 1.046, x0: -0.22, x1: 0.22,  y0: 0.56,  y1: -0.56 },
      "push-drift": { s0: 1.008, s1: 1.046, x0: -0.60, x1: 0.60,  y0: 0.32,  y1: -0.32 },
      "static":     { s0: 1.004, s1: 1.004, x0: 0,     x1: 0,     y0: 0,     y1: 0 },
    };
    const vec = motionVectors[motion] || motionVectors["zoom-in"];

    const updatePhotoAt = (t) => {
      const numT = Math.max(0, Number(t) || 0);
      const wave = 0.5 - 0.5 * Math.cos((numT / motionPeriod) * Math.PI);
      const curX = vec.x0 + (vec.x1 - vec.x0) * wave;
      const curY = vec.y0 + (vec.y1 - vec.y0) * wave;
      const curScale = Stage.capZoom(vec.s0 + (vec.s1 - vec.s0) * wave);
      img.style.transform = `translate3d(${curX.toFixed(3)}%, ${curY.toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
      img.style.transformOrigin = "50% 50%";
    };

    // 2. Selective Short Viral Display Typography (ZERO scrim or text when omitted)
    const rawText = String(s.text || "").trim();
    const plainText = Stage.plain(rawText);
    const rawStat = String(s.stat_value || s.statValue || "").trim();
    const statLabel = Stage.plain(s.stat_label || s.statLabel || "").trim().slice(0, 44);
    const hasOverlay = Boolean(rawText || rawStat);

    if (hasOverlay) {
      const scrim = A.el("div", `vp-text-scrim fullbleed pos-${textPos}`, root);
      Stage.tl.fromTo(scrim, { opacity: 0 }, { opacity: 1, duration: 0.32, ease: "power2.out" }, 0);

      const leftBound = asp.isPortrait ? 50 : (A.scam ? Math.max(660, A.area.left + 20) : 96);
      const rightBound = asp.isPortrait ? 50 : 96;
      const boxWidth = Math.max(440, A.W - leftBound - rightBound);

      let anchorStyle;
      if (textPos === "center") {
        anchorStyle = {
          left: leftBound + "px",
          width: boxWidth + "px",
          top: asp.isPortrait ? "42%" : "50%",
          transform: "translateY(-50%)",
          alignItems: "center",
          textAlign: "center",
        };
      } else if (textPos === "upper-side") {
        anchorStyle = {
          left: leftBound + "px",
          width: boxWidth + "px",
          top: "76px",
          alignItems: isLtr ? "flex-start" : "flex-end",
          textAlign: isLtr ? "left" : "right",
        };
      } else {
        anchorStyle = {
          left: leftBound + "px",
          width: boxWidth + "px",
          bottom: (asp.isPortrait && A.scam && A.camRect ? (A.H - A.camRect[1] + 54) : 76) + "px",
          alignItems: isLtr ? "flex-start" : "flex-end",
          textAlign: isLtr ? "left" : "right",
        };
      }

      const anchor = A.el("div", `vp-text-anchor font-${fontStyle} pos-${textPos}`, root, anchorStyle);

      if (rawStat) {
        const statRow = A.el("div", "vp-stat-row", anchor);
        const numMatch = rawStat.match(/^([^0-9۰-۹+\-−]*?)([+\-−]?\d+(?:[.,٫]\d+)?|[۰-۹]+(?:[٫.,][۰-۹]+)?)([^0-9۰-۹]*)$/);
        const numEl = A.el("div", "vp-stat-num tnum", statRow);
        if (numMatch && A.count) {
          numEl.textContent = rawStat;
          A.count(numEl, {
            to: numMatch[2],
            from: 0,
            prefix: numMatch[1] || "",
            suffix: numMatch[3] || "",
            decimals: Stage.decOf(numMatch[2]),
            at: 0.08,
            dur: 1.05,
          });
        } else {
          numEl.innerHTML = Stage.rich(rawStat);
        }
        A.field("stat_value", numEl);
        if (statLabel) {
          const lbl = A.el("div", "vp-stat-lbl", statRow);
          lbl.textContent = statLabel;
          A.field("stat_label", lbl);
        }
      }

      if (rawText) {
        const len = plainText.length;
        const basePx = fontStyle === "cinema-impact"
          ? (asp.isPortrait ? (len > 24 ? 54 : 68) : (len > 30 ? 64 : (len > 18 ? 78 : 94)))
          : (asp.isPortrait ? (len > 26 ? 44 : 56) : (len > 34 ? 54 : (len > 20 ? 66 : 78)));
        const txtEl = A.el("div", "vp-viral-text", anchor, { fontSize: basePx + "px" });
        txtEl.innerHTML = Stage.rich(rawText);
        A.field("text", txtEl);

        Stage.tl.fromTo(
          txtEl,
          { opacity: 0, y: 20, scale: 0.94, filter: "blur(5px)" },
          { opacity: 1, y: 0, scale: 1, filter: "blur(0px)", duration: 0.4, ease: "power3.out", force3D: true },
          0.06
        );
      }
    }

    if (!calmRig) {
      updatePhotoAt(0);
      Stage.onSeek(updatePhotoAt);
    }
    s.duration = Math.round(baseDur * 10) / 10;
  },
});
