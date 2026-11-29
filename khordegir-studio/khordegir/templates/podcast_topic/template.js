/* Khordegir Studio — YouTube English Podcast Topic Slide (`podcast_topic`)
   Authentic English YouTube video-podcast layout (Diary of a CEO / Modern Wisdom / Ali Abdaal style):
   - Modes: split-frame (default), backdrop-quote, chapter-beat
   - Unboxed editorial metadata header (no pills), balanced serif/sans headline,
     hairline-divided numbered points (01/02/03), zero-to-target stat count-up via A.count,
     framed photo with gentle Ken Burns (<= 1.044) & optional inset photo,
     and bottom deterministic waveform & progress hairline driven via Stage.onSeek.
   - 100% deterministic, SCAM-safe across 16:9 / 9:16 / 1:1, LTR & RTL aware. */
Stage.template({
  name: "podcast_topic",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const isLtr = Boolean(A.ltr || s.dir === "ltr" || (A.th && A.th.dir === "ltr"));
    const accent = A.color("accent");
    const textInk = col.text || (isLight ? "#0F172A" : "#F8FAFC");
    const bodyInk = col.body || (isLight ? "#334155" : "#E2E8F0");
    const mutedInk = col.muted || (isLight ? "#64748B" : "#94A3B8");
    const hairline = isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.12)";
    const subHairline = isLight ? "rgba(15,23,42,0.08)" : "rgba(255,255,255,0.08)";

    const styleMode = String(s.podcast_style || s.podcastStyle || "split-frame").trim().toLowerCase();
    const totalDur = Math.max(6, Number(s.duration) || 14);
    const alignStart = isLtr ? "left" : "right";
    const alignEnd = isLtr ? "right" : "left";

    const podMeta = (s.podcast && typeof s.podcast === "object") ? s.podcast : {};
    const showName = String(s.show || podMeta.show || podMeta.showTitle || "").trim();
    const hostName = String(s.host || podMeta.host || "").trim();
    const epTag = String(s.episode || (s._num ? `TOPIC ${String(s._num).padStart(2, "0")}` : "")).trim();

    // SCAM-safe stage boundaries
    const padX = asp.isPortrait ? 48 : (asp.isSquare ? 52 : 68);
    const leftEdge = asp.isPortrait ? 48 : (A.scam ? A.area.left : padX);
    const rightEdge = A.W - padX;
    const availW = Math.max(440, rightEdge - leftEdge);
    const topY = asp.isPortrait ? 104 : ((s.chapter_bar || s.chapterBar) ? 114 : 82);
    const hasLowerThird = !asp.isPortrait && Boolean(s.lower_third || s.lowerThird);
    const bottomReserve = asp.isPortrait
      ? (A.scam && A.camRect ? (A.H - A.camRect[1] + 34) : 96)
      : (s.source ? 88 : (hasLowerThird ? 72 : 56));
    const availH = Math.max(400, A.H - topY - bottomReserve);

    const wrap = A.el("div", "pt-root", A.root, {
      position: "absolute",
      left: leftEdge,
      top: topY,
      width: availW,
      height: availH,
      display: "flex",
      flexDirection: "column",
      justifyContent: "space-between",
      gap: asp.isPortrait ? "16px" : "20px",
      direction: isLtr ? "ltr" : "rtl",
      textAlign: alignStart,
    });

    // Helper: attach count-up when stat_value contains a leading/embedded numeric value
    const mountStatBlock = (parent, statVal, statLbl, enterAt) => {
      const svRaw = String(statVal || "").trim();
      const row = A.el("div", "", parent, {
        display: "flex",
        alignItems: "baseline",
        gap: "16px",
        padding: "14px 18px",
        borderRadius: "10px",
        background: isLight ? "rgba(15,23,42,0.04)" : "rgba(255,255,255,0.04)",
        border: `1px solid ${hairline}`,
      });
      const sv = A.el("div", "tnum", row, {
        fontSize: asp.isPortrait ? "38px" : "42px",
        fontWeight: 800,
        color: accent,
        whiteSpace: "nowrap",
        lineHeight: 1.04,
      });
      const sl = A.el("div", "", row, {
        fontSize: asp.isPortrait ? "19px" : "20px",
        fontWeight: 500,
        lineHeight: 1.34,
        color: bodyInk,
      });
      sl.innerHTML = Stage.rich(statLbl || "");
      Stage.tl.fromTo(
        row,
        { opacity: 0, y: 14 },
        { opacity: 1, y: 0, duration: 0.72, ease: Stage.ease("editorial"), immediateRender: true, force3D: true },
        enterAt
      );
      const svMatch = svRaw.match(/^([^\d\-+۰-۹]*)([-+]?[\d۰-۹]+(?:[,٬][\d۰-۹]+)*(?:[.,٫][\d۰-۹]+)?)(.*)$/);
      if (svMatch && A.count) {
        const [, pre, numStr, suf] = svMatch;
        A.count(sv, {
          to: numStr,
          from: 0,
          prefix: pre,
          suffix: suf,
          decimals: Stage.decOf(numStr),
          at: enterAt + 0.24,
          dur: Math.max(1.2, A.dur("dramatic")),
          enter: false,
        });
      } else {
        sv.textContent = svRaw;
      }
      return row;
    };

    const slidePhotos = (Stage.T && typeof Stage.T.collectSlidePhotos === "function")
      ? Stage.T.collectSlidePhotos(s, A)
      : [];

    // Helper: multi-photo story sequence frame with Ken Burns, segmented progress rail & beat captions
    const mountPhotoCard = (parent, heightPx, onBeatChange) => {
      if (Stage.T && typeof Stage.T.mountStoryPhotoSequence === "function") {
        const mounted = Stage.T.mountStoryPhotoSequence(parent, s, A, {
          photos: slidePhotos,
          heightPx,
          onBeatChange,
        });
        return mounted.frame;
      }
      return A.el("div", "", parent, {});
    };

    // 1) Top unboxed Studio Metadata Strip (strictly zero pills)
    const metaStrip = A.el("div", "", wrap, {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      gap: "16px",
      paddingBottom: "12px",
      borderBottom: `1px solid ${hairline}`,
      flexShrink: 0,
    });

    const leftMeta = A.el("div", "", metaStrip, {
      display: "flex",
      alignItems: "center",
      gap: "12px",
      minWidth: 0,
    });
    const dot = A.el("span", "", leftMeta, {
      width: "8px",
      height: "8px",
      borderRadius: "2px",
      background: accent,
      flexShrink: 0,
    });
    dot.setAttribute("data-decorative", "1");

    const ebText = s.eyebrow || (isLtr ? "PODCAST DISCUSSION" : "بحث پادکست");
    const eb = A.text(leftMeta, ebText, "eyebrow", "", {
      fontSize: asp.isPortrait ? "18px" : "17px",
      fontWeight: 700,
      letterSpacing: isLtr ? "0.15em" : "0",
      color: accent,
      whiteSpace: "nowrap",
      overflow: "hidden",
      textOverflow: "ellipsis",
    });
    A.field("eyebrow", eb);
    A.enter(eb, "eyebrow", 0, 0);

    const rightMeta = A.el("div", "", metaStrip, {
      display: "flex",
      alignItems: "center",
      gap: "16px",
      flexShrink: 0,
    });

    if (slidePhotos.length > 1) {
      const reelTag = A.el("div", "tnum", rightMeta, {
        fontSize: "14px",
        fontWeight: 700,
        letterSpacing: isLtr ? "0.13em" : "0",
        color: accent,
        whiteSpace: "nowrap",
      });
      reelTag.textContent = isLtr
        ? `${slidePhotos.length} VISUAL SCENES`
        : `${Stage.fa(String(slidePhotos.length))} صحنه تصویری`;
    }

    if (epTag) {
      const ep = A.el("div", "tnum", rightMeta, {
        fontSize: "16px",
        fontWeight: 600,
        letterSpacing: isLtr ? "0.14em" : "0",
        color: mutedInk,
        whiteSpace: "nowrap",
        flexShrink: 0,
      });
      ep.textContent = isLtr ? epTag.toUpperCase() : Stage.fa(epTag);
      A.field("episode", ep);
      A.enter(ep, "eyebrow", 0, 0.08);
    }

    // 2) Main Content Area by `podcast_style`
    const mainArea = A.el("div", "", wrap, {
      flex: "1 1 0",
      minHeight: 0,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
    });

    const pts = A.list(s.points || s.items).slice(0, 4);
    const hasStat = Boolean(s.stat_value || s.stat_label);
    const titleMotion = s.text_motion || s.textMotion || "editorial-blur";

    if (styleMode === "chapter-beat") {
      // Chapter Beat: crisp oversized chapter marker + balanced topic headline + multi-scene visual frame
      const chRow = A.el("div", "", mainArea, {
        display: "grid",
        gridTemplateColumns: (!asp.isPortrait && slidePhotos.length) ? "1.08fr 0.92fr" : "1fr",
        gap: asp.isPortrait ? "22px" : "34px",
        alignItems: "center",
        height: "100%",
      });

      const leftCol = A.el("div", "", chRow, {
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: "16px",
      });

      if (s.number || s.prefix) {
        const chapIdx = A.el("div", "tnum", leftCol, {
          display: "flex",
          alignItems: "baseline",
          gap: "12px",
          fontSize: asp.isPortrait ? "26px" : "28px",
          fontWeight: 800,
          letterSpacing: isLtr ? "0.16em" : "0",
          color: accent,
        });
        const numLabel = `${s.prefix || (isLtr ? "PART " : "بخش ")}${isLtr ? (s.number || "") : Stage.fa(s.number || "")}`.trim();
        chapIdx.textContent = numLabel;
        A.enter(chapIdx, "eyebrow", 0, 0.06);
      }

      const h1 = A.text(leftCol, s.title || "", "hero", "", {
        fontSize: asp.isPortrait ? "54px" : (A.scam ? "58px" : "68px"),
        lineHeight: 1.1,
        fontWeight: 800,
        color: textInk,
      });
      A.field("title", h1);
      if (titleMotion === "typewriter") A.typewriter(h1, { at: 0.25 });
      else A.kinetic(h1, { at: 0.22, mode: titleMotion === "auto" ? "editorial-blur" : titleMotion, role: "title", stagger: 0.04 });

      if (s.subtitle) {
        const sub = A.text(leftCol, s.subtitle, "body", "", {
          fontSize: asp.isPortrait ? "26px" : "27px",
          lineHeight: 1.44,
          color: bodyInk,
          maxWidth: "680px",
        });
        A.field("subtitle", sub);
        A.enter(sub, "body", 0, 0.24);
      }

      if (hasStat) {
        mountStatBlock(leftCol, s.stat_value, s.stat_label, 1.1);
      }

      if (slidePhotos.length) {
        mountPhotoCard(chRow, asp.isPortrait ? 320 : 420);
      }
    } else if (styleMode === "backdrop-quote") {
      // Backdrop Quote: atmospheric crossfading photo-backed focal statement + live multi-scene story strip
      const panel = A.el("div", "", mainArea, {
        position: "relative",
        flex: "1 1 0",
        minHeight: 0,
        borderRadius: "16px",
        overflow: "hidden",
        border: `1px solid ${hairline}`,
        background: isLight ? "rgba(255,255,255,0.90)" : "rgba(11,15,24,0.90)",
        boxShadow: "0 28px 72px rgba(0,0,0,0.44)",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: asp.isPortrait ? "26px 24px" : "30px 40px",
        gap: "18px",
      });

      const bgLayers = [];
      if (slidePhotos.length) {
        const bgWrap = A.el("div", "", panel, {
          position: "absolute",
          inset: "0",
          overflow: "hidden",
          pointerEvents: "none",
        });
        slidePhotos.forEach((ph, idx) => {
          const bgImg = document.createElement("img");
          bgImg.src = ph.src;
          bgImg.alt = "";
          bgImg.referrerPolicy = "no-referrer";
          Object.assign(bgImg.style, {
            position: "absolute",
            inset: "0",
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: idx === 0 ? (isLight ? "0.14" : "0.24") : "0",
            filter: "blur(3px) saturate(1.06)",
            pointerEvents: "none",
          });
          bgImg.onerror = () => bgImg.remove();
          bgWrap.appendChild(bgImg);
          Stage._imgs.push(bgImg);
          Stage.tl.fromTo(bgImg, { scale: 1.0 }, { scale: 1.044, duration: totalDur, ease: "none", force3D: true }, 0);
          bgLayers.push(bgImg);
        });

        const scrim = A.el("div", "", panel, {
          position: "absolute",
          inset: "0",
          background: isLight
            ? "linear-gradient(160deg, rgba(255,255,255,0.88) 0%, rgba(248,245,238,0.93) 100%)"
            : "linear-gradient(155deg, rgba(8,11,19,0.80) 0%, rgba(10,14,24,0.91) 100%)",
          pointerEvents: "none",
        });
        scrim.setAttribute("data-decorative", "1");
      }

      const fgTop = A.el("div", "", panel, {
        position: "relative",
        zIndex: 2,
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      });

      const accentBar = A.el("div", "", fgTop, {
        width: "64px",
        height: "3px",
        borderRadius: "2px",
        background: accent,
      });
      Stage.tl.fromTo(accentBar, { scaleX: 0, transformOrigin: A.originStart }, { scaleX: 1, duration: 0.75, ease: "power3.out" }, 0.16);

      const h1 = A.text(fgTop, s.title || s.quote || "", "hero", "", {
        fontSize: asp.isPortrait ? "40px" : (String(s.title || s.quote || "").length > 68 ? "42px" : "48px"),
        lineHeight: 1.16,
        fontWeight: 800,
        color: textInk,
      });
      A.field("title", h1);
      if (titleMotion === "typewriter") A.typewriter(h1, { at: 0.25 });
      else A.kinetic(h1, { at: 0.22, mode: titleMotion === "auto" ? "editorial-blur" : titleMotion, role: "title", stagger: 0.036 });

      if (s.subtitle) {
        const sub = A.text(fgTop, s.subtitle, "body", "", {
          fontSize: asp.isPortrait ? "23px" : "24px",
          lineHeight: 1.42,
          color: bodyInk,
        });
        A.field("subtitle", sub);
        A.enter(sub, "body", 0, 0.28);
      }

      if (s.quote && s.title) {
        const qBox = A.el("div", "", fgTop, {
          paddingTop: "10px",
          borderTop: `1px solid ${hairline}`,
        });
        const qEl = A.text(qBox, s.quote, "quote", "", {
          fontSize: asp.isPortrait ? "23px" : "25px",
          lineHeight: 1.4,
          color: accent,
          fontWeight: 600,
        });
        A.field("quote", qEl);
        A.enter(qEl, "body", 1, 0.36);
      }

      const fgBottom = A.el("div", "", panel, {
        position: "relative",
        zIndex: 2,
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      });

      if (hasStat) {
        mountStatBlock(fgBottom, s.stat_value, s.stat_label, 1.05);
      }

      // Multi-photo Visual Story Filmstrip inside backdrop-quote so changing images are prominent
      const filmCards = [];
      if (slidePhotos.length >= 1 && !asp.isPortrait) {
        const showPhotos = slidePhotos.slice(0, 4);
        const stripGrid = A.el("div", "", fgBottom, {
          display: "grid",
          gridTemplateColumns: `repeat(${showPhotos.length}, 1fr)`,
          gap: "14px",
          paddingTop: "6px",
        });
        showPhotos.forEach((ph, idx) => {
          const card = A.el("div", "", stripGrid, {
            position: "relative",
            height: hasStat ? "142px" : "172px",
            borderRadius: "10px",
            overflow: "hidden",
            border: idx === 0 ? `1.5px solid ${accent}` : `1px solid ${hairline}`,
            borderTop: idx === 0 ? `2.5px solid ${accent}` : `1px solid ${hairline}`,
            background: "#090d16",
            boxShadow: idx === 0 ? "0 14px 34px rgba(0,0,0,0.48)" : "0 8px 20px rgba(0,0,0,0.3)",
            opacity: idx === 0 ? 1 : 0.62,
          });
          const cim = document.createElement("img");
          cim.src = ph.src;
          cim.alt = String(ph.caption || `Scene ${idx + 1}`);
          cim.referrerPolicy = "no-referrer";
          Object.assign(cim.style, {
            position: "absolute",
            inset: "0",
            width: "100%",
            height: "100%",
            objectFit: "cover",
            display: "block",
            willChange: "transform",
          });
          cim.onerror = () => { cim.style.display = "none"; };
          card.appendChild(cim);
          Stage._imgs.push(cim);
          Stage.tl.fromTo(
            cim,
            { scale: 1.0, xPercent: idx % 2 === 0 ? -0.6 : 0.6 },
            { scale: 1.044, xPercent: idx % 2 === 0 ? 0.6 : -0.6, duration: totalDur, ease: "none", force3D: true },
            0.2
          );

          const cScrim = A.el("div", "", card, {
            position: "absolute",
            inset: "0",
            background: "linear-gradient(180deg, rgba(6,8,14,0.10) 30%, rgba(6,8,14,0.88) 100%)",
            pointerEvents: "none",
          });
          cScrim.setAttribute("data-decorative", "1");

          const cBadge = A.el("div", "tnum", card, {
            position: "absolute",
            top: "8px",
            [alignStart]: "10px",
            fontSize: "12px",
            fontWeight: 800,
            letterSpacing: isLtr ? "0.12em" : "0",
            color: idx === 0 ? accent : "#E2E8F0",
            textShadow: "0 1px 6px rgba(0,0,0,0.9)",
          });
          cBadge.textContent = isLtr ? `SCENE 0${idx + 1}` : `صحنه ${Stage.fa("0" + (idx + 1))}`;

          const cCap = A.el("div", "", card, {
            position: "absolute",
            left: "10px",
            right: "10px",
            bottom: "8px",
            fontSize: "15px",
            fontWeight: 600,
            lineHeight: 1.3,
            color: "#F8FAFC",
            textShadow: "0 1px 8px rgba(0,0,0,0.9)",
            display: "-webkit-box",
            WebkitLineClamp: "2",
            WebkitBoxOrient: "vertical",
            overflow: "hidden",
          });
          cCap.innerHTML = Stage.rich(ph.caption || s.image_caption || "");
          if (idx === 0) A.field("image_caption", cCap);
          A.enter(card, "card", idx, 0.34);
          filmCards.push({ card, badge: cBadge });
        });
        A.field("image", stripGrid);
      } else if (pts.length) {
        const grid = A.el("div", "", fgBottom, {
          display: "grid",
          gridTemplateColumns: (!asp.isPortrait && pts.length > 1) ? `repeat(${Math.min(3, pts.length)}, 1fr)` : "1fr",
          gap: "16px",
          paddingTop: "12px",
          borderTop: `1px solid ${hairline}`,
        });
        pts.slice(0, 3).forEach((pt, idx) => {
          const itemText = typeof pt === "string" ? pt : (pt && pt.text ? pt.text : "");
          const cell = A.el("div", "", grid, { display: "flex", gap: "10px", alignItems: "flex-start" });
          const nEl = A.el("span", "tnum", cell, {
            fontSize: "17px", fontWeight: 800, color: accent, flexShrink: 0, paddingTop: "3px",
          });
          nEl.textContent = isLtr ? `0${idx + 1}` : Stage.fa(`0${idx + 1}`);
          A.text(cell, itemText, "body", "", {
            fontSize: "20px", lineHeight: 1.4, color: bodyInk, fontWeight: 500,
          });
          A.enter(cell, "card", idx, 0.38);
        });
      }

      if (slidePhotos.length > 1) {
        const n = Math.min(4, slidePhotos.length);
        const beatDur = totalDur / n;
        const syncBackdropBeat = (t) => {
          const clampedT = Math.max(0, Math.min(totalDur, Number(t) || 0));
          const activeIdx = Math.min(n - 1, Math.floor(clampedT / Math.max(0.1, beatDur)));
          bgLayers.forEach((im, i) => {
            im.style.opacity = i === activeIdx ? (isLight ? "0.15" : "0.26") : "0";
          });
          filmCards.forEach((fc, i) => {
            const isAct = i === activeIdx;
            fc.card.style.opacity = isAct ? "1" : "0.58";
            fc.card.style.border = isAct ? `1.5px solid ${accent}` : `1px solid ${hairline}`;
            fc.card.style.borderTop = isAct ? `2.5px solid ${accent}` : `1px solid ${hairline}`;
            fc.badge.style.color = isAct ? accent : "#CBD5E1";
          });
        };
        syncBackdropBeat(0);
        if (Array.isArray(Stage._seekHooks)) Stage._seekHooks.push(syncBackdropBeat);
      }

      A.enter(panel, "card", 0, -0.04);
    } else {
      // Default: split-frame (classic English YouTube podcast breakdown: text + points + optional stat | cycling multi-photo story frame)
      const split = A.el("div", "", mainArea, {
        display: "grid",
        gridTemplateColumns: (!asp.isPortrait && slidePhotos.length) ? "1.05fr 0.95fr" : "1fr",
        gap: asp.isPortrait ? "20px" : "30px",
        alignItems: "stretch",
        height: "100%",
        minHeight: 0,
      });

      const colText = A.el("div", "", split, {
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: asp.isPortrait ? "14px" : "16px",
        minHeight: 0,
      });

      const headGroup = A.el("div", "", colText, {
        display: "flex",
        flexDirection: "column",
        gap: "12px",
      });

      const h1 = A.text(headGroup, s.title || "", "h1", "", {
        fontSize: asp.isPortrait ? "42px" : (A.scam ? "44px" : "52px"),
        lineHeight: 1.14,
        fontWeight: 800,
        color: textInk,
      });
      A.field("title", h1);
      if (titleMotion === "typewriter") A.typewriter(h1, { at: 0.22 });
      else A.kinetic(h1, { at: 0.18, mode: titleMotion === "auto" ? "editorial-blur" : titleMotion, role: "title", stagger: 0.036 });

      if (s.subtitle) {
        const sub = A.text(headGroup, s.subtitle, "body", "", {
          fontSize: asp.isPortrait ? "23px" : "24px",
          lineHeight: 1.44,
          color: bodyInk,
        });
        A.field("subtitle", sub);
        A.enter(sub, "body", 0, 0.18);
      }

      if (s.quote) {
        const qWrap = A.el("div", "", colText, {
          padding: "16px 20px",
          borderRadius: "12px",
          background: isLight ? "rgba(15,23,42,0.035)" : "rgba(255,255,255,0.035)",
          border: `1px solid ${hairline}`,
          borderTop: `2px solid ${accent}`,
        });
        const qEl = A.text(qWrap, s.quote, "quote", "", {
          fontSize: asp.isPortrait ? "24px" : "25px",
          lineHeight: 1.44,
          fontWeight: 600,
          color: textInk,
        });
        A.field("quote", qEl);
        A.enter(qWrap, "card", 0, 0.22);
      }

      if (hasStat) {
        mountStatBlock(colText, s.stat_value, s.stat_label, 1.05);
      }

      const pointNodes = [];
      if (pts.length) {
        const listEl = A.el("div", "", colText, {
          display: "flex",
          flexDirection: "column",
          gap: "10px",
        });
        A.field("points", listEl);
        pts.forEach((pt, idx) => {
          const itemText = typeof pt === "string" ? pt : (pt && pt.text ? pt.text : "");
          const row = A.el("div", "", listEl, {
            display: "flex",
            alignItems: "flex-start",
            gap: "14px",
            padding: "8px 12px",
            borderRadius: "8px",
            borderTop: idx > 0 ? `1px solid ${subHairline}` : "none",
            background: idx === 0 && slidePhotos.length > 1
              ? (isLight ? "rgba(15,23,42,0.04)" : "rgba(255,255,255,0.04)")
              : "transparent",
          });
          const num = A.el("span", "tnum", row, {
            fontSize: "18px",
            fontWeight: 800,
            color: accent,
            flexShrink: 0,
            paddingTop: "3px",
          });
          num.textContent = isLtr ? `0${idx + 1}.` : `${Stage.fa("0" + (idx + 1))}.`;
          const body = A.text(row, itemText, "body", "", {
            fontSize: asp.isPortrait ? "22px" : "22px",
            fontWeight: 500,
            lineHeight: 1.4,
            color: idx === 0 && slidePhotos.length > 1 ? textInk : bodyInk,
          });
          Stage.tl.fromTo(
            row,
            { opacity: 0, y: 14 },
            { opacity: 1, y: 0, duration: 0.78, ease: Stage.ease("editorial"), immediateRender: true, force3D: true },
            1.15 + idx * 0.55
          );
          pointNodes.push({ row, num, body });
        });
      }

      if (slidePhotos.length) {
        mountPhotoCard(split, asp.isPortrait ? 290 : 0, (activeIdx, totalScenes) => {
          if (totalScenes > 1 && pointNodes.length > 1) {
            const activePt = Math.min(pointNodes.length - 1, activeIdx);
            pointNodes.forEach((pn, i) => {
              const isAct = i === activePt;
              pn.row.style.background = isAct
                ? (isLight ? "rgba(15,23,42,0.05)" : "rgba(255,255,255,0.045)")
                : "transparent";
              pn.body.style.color = isAct ? textInk : bodyInk;
            });
          }
        });
      }
      A.fit(colText, 0.64);
    }

    // 3) Subtle Podcast Audio Waveform & Host Attribution Footer (deterministic on Stage.onSeek)
    const footer = A.el("div", "", wrap, {
      display: "flex",
      alignItems: "center",
      gap: "18px",
      paddingTop: "10px",
      borderTop: `1px solid ${subHairline}`,
      flexShrink: 0,
      marginInlineEnd: hasLowerThird ? "380px" : "0px",
    });

    const barCount = asp.isPortrait ? 18 : 28;
    const waveBox = A.el("div", "", footer, {
      width: asp.isPortrait ? "130px" : "180px",
      height: "24px",
      display: "flex",
      alignItems: "center",
      gap: "3px",
      flexShrink: 0,
    });
    const rng = Stage.fx ? Stage.fx.rngFor((s._seed || "pt") + ":wave") : (() => 0.5);
    const bars = [];
    for (let i = 0; i < barCount; i += 1) {
      const b = A.el("div", "", waveBox, {
        flex: "1 1 0",
        height: "100%",
        borderRadius: "2px",
        background: i % 4 === 0 ? accent : (isLight ? "rgba(15,23,42,0.22)" : "rgba(255,255,255,0.24)"),
        transformOrigin: "50% 50%",
      });
      bars.push({
        el: b,
        freq: 2.0 + rng() * 3.2,
        phase: rng() * Math.PI * 2,
        env: 0.4 + 0.6 * Math.sin(((i + 0.5) / barCount) * Math.PI),
      });
    }

    const progTrack = A.el("div", "", footer, {
      flex: "1 1 0",
      height: "2px",
      background: subHairline,
      borderRadius: "2px",
      overflow: "hidden",
    });
    const progFill = A.el("div", "", progTrack, {
      width: "100%",
      height: "100%",
      background: accent,
      transformOrigin: A.originStart,
    });

    if (!hasLowerThird) {
      const creditText = [showName, hostName].filter(Boolean).join(" · ") || (isLtr ? "PODCAST EPISODE" : "پادکست");
      const credit = A.el("div", "tnum", footer, {
        fontSize: "15px",
        fontWeight: 600,
        letterSpacing: isLtr ? "0.10em" : "0",
        color: mutedInk,
        whiteSpace: "nowrap",
        flexShrink: 0,
      });
      credit.textContent = isLtr ? creditText.toUpperCase() : creditText;
    }

    const updatePodcastWave = (t) => {
      for (let i = 0; i < bars.length; i += 1) {
        const b = bars[i];
        const w = 0.5 + 0.5 * Math.sin(t * b.freq * Math.PI + b.phase);
        const hScale = Math.max(0.18, Math.min(1, (0.2 + 0.8 * w) * b.env));
        b.el.style.transform = `scaleY(${hScale.toFixed(3)})`;
      }
      const p = Math.max(0, Math.min(1, t / totalDur));
      progFill.style.transform = `scaleX(${p.toFixed(4)})`;
    };
    updatePodcastWave(0);
    if (Array.isArray(Stage._seekHooks)) Stage._seekHooks.push(updatePodcastWave);
  },
});
