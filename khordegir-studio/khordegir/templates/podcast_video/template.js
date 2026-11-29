/* Ultra-Minimal Viral Full-Screen YouTube Podcast Video (podcast_video)
   100% Full-Bleed 1920x1080 Documentary B-Roll Camera Cuts + Single Minimal Lower-Third Focal Anchor +
   Inline Zero-to-N Count-Up Stat. Zero clutter, zero HUD boxes, zero captions by default.
   Strictly deterministic via Stage.tl & Stage.onSeek; zoom capped <= 1.05; SCAM-safe.
   Seamless continuous cycling: photos transition endlessly (0 -> 1 -> 2 -> ... -> 0) with organic breathing
   so the scene never clamps or freezes on the last picture while the presenter is speaking. */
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
    const xDur = Math.min(1.0, Math.max(0.45, segDur * 0.22));

    const root = A.el("div", "pv-root is-minimal", A.root, { direction: dir });
    root.setAttribute("data-video-style", videoStyle);
    root.setAttribute("data-shot-count", String(count));

    // 1. Full-Bleed 1920x1080 Multi-Shot Camera Canvas
    const canvas = A.el("div", "pv-canvas fullbleed", root);
    const kenBurnsVectors = [
      { s0: 1.008, s1: 1.045, x0: -0.6, x1: 0.6,  y0: -0.3, y1: 0.3 },
      { s0: 1.044, s1: 1.008, x0: 0.7,  x1: -0.6, y0: 0.3,  y1: -0.3 },
      { s0: 1.010, s1: 1.046, x0: -0.4, x1: 0.7,  y0: 0.4,  y1: -0.4 },
      { s0: 1.042, s1: 1.006, x0: 0.6,  x1: -0.6, y0: -0.4, y1: 0.3 },
    ];

    const shotLayers = [];
    const shotImgs = [];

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
    });

    // Subtle bottom-only cinema vignette — leaves upper 65% of photography completely untouched
    A.el("div", "pv-cinema-scrim fullbleed", root);

    // 2. Single Ultra-Minimal Typographic Focal Anchor (SCAM-safe lower zone)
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

    // Clean, unboxed minimal kicker (no pills, no '//', max 32 chars)
    const rawEyebrow = Stage.plain(s.eyebrow || s.chapter_title || "").replace(/\/\/+/g, "·").trim();
    if (rawEyebrow) {
      const shortEyebrow = rawEyebrow.split("·").slice(0, 2).map((x) => x.trim()).filter(Boolean).join(" · ").slice(0, 34);
      const ey = A.el("div", "pv-eyebrow", headBox);
      ey.textContent = shortEyebrow;
      A.field("eyebrow", ey);
    }

    // Optional Inline Zero-to-N Count-Up Stat (integrated directly above headline, no separate floating box)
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

    // Concise, high-impact display headline (balanced, max 2 lines)
    const rawTitle = String(s.title || s.quote || "").trim();
    const plainTitle = Stage.plain(rawTitle);
    const titlePx = asp.isPortrait
      ? (plainTitle.length > 42 ? 38 : 44)
      : (plainTitle.length > 52 ? 42 : (plainTitle.length > 36 ? 48 : 54));
    const titleEl = A.el("h1", "pv-title", headBox, { fontSize: titlePx + "px" });
    titleEl.innerHTML = Stage.rich(rawTitle);
    A.field("title", titleEl);

    // Ultra-short 1-line subtitle (only if there is no inline stat and subtitle is short & clean)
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

    // Subtle multi-segment minimal shot hairline (zero text, zero numbers)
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
          const kb = kenBurnsVectors[0];
          const tau = numT;
          const cycleP = (tau % segDur) / segDur;
          const easeP = 0.5 - 0.5 * Math.cos(cycleP * Math.PI);
          const baseX = kb.x0 + (kb.x1 - kb.x0) * easeP;
          const baseY = kb.y0 + (kb.y1 - kb.y0) * easeP;
          const baseScale = kb.s0 + (kb.s1 - kb.s0) * easeP;
          const breathX = 0.55 * Math.sin(tau * 0.42);
          const breathY = 0.28 * Math.sin(tau * 0.28);
          const breathScale = 0.012 * Math.sin(tau * 0.35);
          const curScale = Stage.capZoom(Math.max(1.01, Math.min(1.048, baseScale + breathScale)));
          shotImgs[0].style.transform = `translate3d(${(baseX + breathX).toFixed(3)}%, ${(baseY + breathY).toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
          shotImgs[0].style.transformOrigin = "50% 50%";
        }
        return;
      }

      // Continuous, infinite cycling through all photos without ever stopping or freezing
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
        const kb = kenBurnsVectors[idx % kenBurnsVectors.length];
        const tau = numT;
        const shotProgress = Math.min(1, Math.max(0, (numT % segDur) / segDur));
        const easeP = 0.5 - 0.5 * Math.cos(shotProgress * Math.PI);

        const baseX = kb.x0 + (kb.x1 - kb.x0) * easeP;
        const baseY = kb.y0 + (kb.y1 - kb.y0) * easeP;
        const baseScale = kb.s0 + (kb.s1 - kb.s0) * easeP;

        // Subtle organic breathing waves (never static, continuous sway)
        const breathX = 0.55 * Math.sin(tau * 0.42 + idx * 1.7);
        const breathY = 0.28 * Math.sin(tau * 0.28 + idx * 2.3);
        const breathScale = 0.012 * Math.sin(tau * 0.35 + idx * 0.9);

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
