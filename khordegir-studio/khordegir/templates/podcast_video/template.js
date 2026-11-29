/* Ultra-Minimal Viral Full-Screen YouTube Podcast Video (podcast_video)
   100% Full-Bleed 1920x1080 Documentary B-Roll Camera Cuts + Single Minimal Lower-Third Focal Anchor +
   Inline Zero-to-N Count-Up Stat. Zero clutter, zero HUD boxes, zero captions by default.
   Strictly deterministic via Stage.tl & Stage.onSeek; zoom capped <= 1.05; SCAM-safe.
   Seamless continuous cycling with mathematically continuous Ken Burns vectors (zero jumps)
   and harmonic global breathing so photo transitions are buttery smooth. */
Stage.template({
  name: "podcast_video",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";
    const videoStyle = String(s.video_style || s.videoStyle || "cinema-broll").trim().toLowerCase();

    // Collect 3..6 full-screen documentary camera shots for this scene
    const photos = Stage.T.collectSlidePhotos(s, {
      isLtr,
      defaults: [
        { src: "/assets/cafe-friends.jpg", cap: "" },
        { src: "/assets/coworker-office-pause.jpg", cap: "" },
        { src: "/assets/calm-coffee.jpg", cap: "" },
        { src: "/assets/podcast-duo-table.jpg", cap: "" },
      ],
    });

    const sayText = String(s.say || s.subtitle || s.title || "").trim();
    const sayWords = sayText.split(/\s+/).filter(Boolean);
    const estSayDur = sayWords.length > 0 ? Math.max(10, Math.min(48, (sayWords.length / 2.25) + 1.5)) : 14;
    const totalDur = Math.max(Number(s.duration) || 0, estSayDur, Math.max(12, photos.length * 3.6));
    const count = Math.max(1, photos.length);
    const segDur = totalDur / count;
    const xDur = Math.min(1.0, Math.max(0.45, segDur * 0.25));

    const root = A.el("div", "pv-root is-minimal", A.root, { direction: dir });
    root.setAttribute("data-video-style", videoStyle);
    root.setAttribute("data-shot-count", String(count));

    // 1. Full-Bleed 1920x1080 Multi-Shot Camera Canvas
    const canvas = A.el("div", "pv-canvas fullbleed", root);
    
    // Mathematically continuous Ken Burns chain: each shot's start (s0, x0, y0) matches the previous shot's end (s1, x1, y1)
    const baseVectors = [
      { s0: 1.0,   s1: 1.042, x0: -0.4, x1: 0.5,  y0: -0.2, y1: 0.2 },
      { s0: 1.042, s1: 1.010, x0: 0.5,  x1: -0.5, y0: 0.2,  y1: -0.2 },
      { s0: 1.010, s1: 1.045, x0: -0.5, x1: 0.4,  y0: -0.2, y1: 0.3 },
      { s0: 1.045, s1: 1.012, x0: 0.4,  x1: -0.4, y0: 0.3,  y1: -0.2 },
    ];

    const shotLayers = [];
    const shotImgs = [];
    const shotVectors = [];

    photos.forEach((p, idx) => {
      const layer = A.el("div", "pv-shot-layer" + (idx === 0 ? " is-initial" : ""), canvas);
      layer.setAttribute("data-shot-index", String(idx));
      layer.style.opacity = idx === 0 ? "1" : "0";
      layer.style.zIndex = idx === 0 ? "2" : "1";

      const img = document.createElement("img");
      img.className = "pv-shot-img";
      img.src = p.src;
      img.alt = "";
      img.onerror = () => img.remove();
      layer.appendChild(img);
      Stage._imgs.push(img);

      shotLayers.push(layer);
      shotImgs.push(img);

      const v = baseVectors[idx % baseVectors.length];
      if (idx > 0) {
        // Enforce exact continuity with previous shot's endpoint to eliminate any positional/scale jump
        const prevV = shotVectors[idx - 1];
        shotVectors.push({
          s0: prevV.s1,
          s1: v.s1,
          x0: prevV.x1,
          x1: v.x1,
          y0: prevV.y1,
          y1: v.y1,
        });
      } else {
        shotVectors.push(v);
      }
    });

    // Subtle bottom-only cinema vignette
    A.el("div", "pv-cinema-scrim fullbleed", root);

    // 2. Single Ultra-Minimal Typographic Focal Anchor
    const ltLeft = asp.isPortrait ? 48 : (A.scam ? Math.max(648, A.area.left + 12) : 96);
    const ltRight = asp.isPortrait ? 48 : 88;
    const ltWidth = Math.max(440, A.W - ltLeft - ltRight);
    const ltBottom = asp.isPortrait && A.scam && A.camRect
      ? (A.H - A.camRect[1] + 56)
      : 64;

    const lowerThird = A.el("div", "pv-lower-third", root, {
      left: ltLeft + "px",
      width: ltWidth + "px",
      bottom: ltBottom + "px",
    });

    const headBox = A.el("div", "pv-headline-box", lowerThird);

    const rawEyebrow = Stage.plain(s.eyebrow || s.chapter_title || "").replace(/\/\/+/g, "·").trim();
    if (rawEyebrow) {
      const shortEyebrow = rawEyebrow.split("·").slice(0, 2).map((x) => x.trim()).filter(Boolean).join(" · ").slice(0, 34);
      const ey = A.el("div", "pv-eyebrow", headBox);
      ey.textContent = shortEyebrow;
      A.field("eyebrow", ey);
    }

    const rawStat = String(s.stat_value || s.statValue || s.number || "").trim();
    const isChapterNumOnly = /^0?[1-9]$/.test(rawStat) && /PART|ACT|FORCE|فصل|بخش/i.test(rawEyebrow);
    const hasResearchStat = Boolean(rawStat && !isChapterNumOnly);

    if (hasResearchStat) {
      const statRow = A.el("div", "pv-stat-inline", headBox);
      const numMatch = rawStat.match(/^([^0-9۰-۹+\-−]*?)([+\-−]?\d+(?:[.,٫]\d+)?|[۰-۹]+(?:[٫.,][۰-۹]+)?)([^0-9۰-۹]*)$/);
      const numEl = A.el("div", "pv-stat-num tnum", statRow);
      if (numMatch && A.count) {
        numEl.textContent = rawStat;
        A.count(numEl, {
          to: numMatch[2],
          from: 0,
          prefix: numMatch[1] || "",
          suffix: numMatch[3] || "",
          decimals: Stage.decOf(numMatch[2]),
          at: 0.18,
          dur: 1.45,
        });
      } else {
        numEl.innerHTML = Stage.rich(rawStat);
      }
      A.field("stat_value", numEl);

      const rawStatLbl = Stage.plain(s.stat_label || s.statLabel || s.label || "").trim();
      if (rawStatLbl) {
        const cleanStatLbl = rawStatLbl.replace(/\s*\([^)]*\)/g, "").trim().slice(0, 46);
        const lbl = A.el("div", "pv-stat-lbl", statRow);
        lbl.textContent = cleanStatLbl;
        A.field("stat_label", lbl);
      }
    }

    const rawTitle = String(s.title || s.quote || "").trim();
    const plainTitle = Stage.plain(rawTitle);
    const titlePx = asp.isPortrait
      ? (plainTitle.length > 42 ? 38 : 44)
      : (plainTitle.length > 52 ? 42 : (plainTitle.length > 36 ? 48 : 54));
    const titleEl = A.el("h1", "pv-title", headBox, { fontSize: titlePx + "px" });
    titleEl.innerHTML = Stage.rich(rawTitle);
    A.field("title", titleEl);

    const rawSub = String(s.subtitle || "").trim();
    const plainSub = Stage.plain(rawSub).trim();
    const isCommaDump = (plainSub.match(/,/g) || []).length >= 2 && plainSub.length > 70;
    if (!hasResearchStat && s.show_subtitle !== false && plainSub && !isCommaDump && plainSub !== plainTitle) {
      const firstClause = plainSub.split(/(?<=[.!?؟])\s+|\s+—\s+/)[0].trim();
      const shortSub = firstClause.length > 72 ? firstClause.slice(0, 69).trim() + "..." : firstClause;
      const subEl = A.el("div", "pv-subtitle", headBox);
      subEl.textContent = shortSub;
      A.field("subtitle", subEl);
    }

    const progRow = A.el("div", "pv-minimal-progress", headBox);
    const progSegs = [];
    for (let i = 0; i < count; i += 1) {
      const seg = A.el("span", "pv-prog-seg" + (i === 0 ? " is-active" : ""), progRow);
      progSegs.push(seg);
    }

    Stage.tl.fromTo(
      lowerThird,
      { opacity: 0, y: 14 },
      { opacity: 1, y: 0, duration: 0.65, ease: Stage.ease("editorial"), force3D: true },
      0
    );

    const updateAtTime = (t) => {
      const numT = Math.max(0, Number(t) || 0);

      if (count === 1) {
        if (shotLayers[0]) {
          shotLayers[0].style.opacity = "1";
          shotLayers[0].style.zIndex = "2";
          shotLayers[0].style.visibility = "visible";
        }
        if (shotImgs[0]) {
          const kb = shotVectors[0];
          const tau = numT;
          const cycleP = (tau % segDur) / segDur;
          const easeP = 0.5 - 0.5 * Math.cos(cycleP * Math.PI);
          const baseX = kb.x0 + (kb.x1 - kb.x0) * easeP;
          const baseY = kb.y0 + (kb.y1 - kb.y0) * easeP;
          const baseScale = kb.s0 + (kb.s1 - kb.s0) * easeP;
          const breathX = 0.45 * Math.sin(tau * 0.38);
          const breathY = 0.22 * Math.cos(tau * 0.26);
          const breathScale = 0.010 * Math.sin(tau * 0.32);
          const curScale = Stage.capZoom(Math.max(1.01, Math.min(1.048, baseScale + breathScale)));
          shotImgs[0].style.transform = `translate3d(${(baseX + breathX).toFixed(3)}%, ${(baseY + breathY).toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
          shotImgs[0].style.transformOrigin = "50% 50%";
        }
        return;
      }

      // Continuous, infinite cycling through all photos with smooth crossfade and zero jump
      const activeShotIdx = Math.floor(numT / segDur) % count;
      const nextShotIdx = (activeShotIdx + 1) % count;
      const timeInShot = numT % segDur;
      const isCrossfading = timeInShot >= (segDur - xDur);
      const fadeProgress = isCrossfading ? (timeInShot - (segDur - xDur)) / xDur : 0;
      const fadeAlpha = 0.5 - 0.5 * Math.cos(fadeProgress * Math.PI);

      progSegs.forEach((seg, si) => {
        if (si === activeShotIdx) seg.classList.add("is-active");
        else seg.classList.remove("is-active");
      });

      shotLayers.forEach((layer, idx) => {
        if (idx === activeShotIdx) {
          layer.style.opacity = "1";
          layer.style.zIndex = "2";
          layer.style.visibility = "visible";
        } else if (idx === nextShotIdx && isCrossfading) {
          layer.style.opacity = fadeAlpha.toFixed(4);
          layer.style.zIndex = "3";
          layer.style.visibility = "visible";
        } else {
          layer.style.opacity = "0";
          layer.style.zIndex = "1";
          layer.style.visibility = "hidden";
        }
      });

      [activeShotIdx, nextShotIdx].forEach((idx) => {
        const img = shotImgs[idx];
        if (!img) return;
        const kb = shotVectors[idx];
        const tau = numT;
        const shotProgress = Math.min(1, Math.max(0, (numT % segDur) / segDur));
        const easeP = 0.5 - 0.5 * Math.cos(shotProgress * Math.PI);

        const baseX = kb.x0 + (kb.x1 - kb.x0) * easeP;
        const baseY = kb.y0 + (kb.y1 - kb.y0) * easeP;
        const baseScale = kb.s0 + (kb.s1 - kb.s0) * easeP;

        // Unified global harmonic breathing (zero phase jumps)
        const breathX = 0.45 * Math.sin(tau * 0.38);
        const breathY = 0.22 * Math.cos(tau * 0.26);
        const breathScale = 0.010 * Math.sin(tau * 0.32);

        const curX = baseX + breathX;
        const curY = baseY + breathY;
        const curScale = Stage.capZoom(Math.max(1.01, Math.min(1.048, baseScale + breathScale)));

        img.style.transform = `translate3d(${curX.toFixed(3)}%, ${curY.toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
        img.style.transformOrigin = "50% 50%";
      });
    };

    updateAtTime(0);
    Stage.onSeek(updateAtTime);

    Stage.tl.to({}, { duration: 0.01 }, Math.max(0.5, totalDur - 0.05));
    if (!s.duration || Number(s.duration) < totalDur) {
      s.duration = Math.round(totalDur * 10) / 10;
    }
  },
});
