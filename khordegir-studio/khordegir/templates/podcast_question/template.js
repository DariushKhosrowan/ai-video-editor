Stage.template({
  name: "podcast_question",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const th = A.th, colColors = th.colors || {};
    const isLight = colColors.isDark === false;
    const isLtr = Boolean(A.ltr || s.dir === "ltr" || (th && th.dir === "ltr"));
    const accent = A.color("accent");
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";
    const padX = asp.isPortrait ? 48 : A.area.x;
    const left = asp.isPortrait ? 48 : (A.scam ? A.area.left : padX);
    const right = padX;
    const topY = asp.isPortrait ? 104 : ((s.chapter_bar || s.chapterBar) ? 116 : A.area.y + 20);
    const bottomY = asp.isPortrait
      ? (A.scam && A.camRect ? (A.H - A.camRect[1] + 36) : 112)
      : (A.scam ? 116 : 96);
    const hairline = isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.12)";

    const card = A.el("div", "col card acc-b podcast-card-surface", A.root, {
      right,
      left,
      top: topY,
      bottom: bottomY,
      padding: asp.isPortrait ? "34px 32px" : "44px 52px",
      gap: "22px",
      alignItems: "stretch",
      justifyContent: "center",
      direction: isLtr ? "ltr" : "rtl",
      textAlign: isLtr ? "left" : "right",
      boxShadow: (lively && preset === "spotlight") ? `0 20px 52px ${accent}22` : undefined,
    });

    if (lively && preset === "editorial-mark") {
      const mark = A.el("div", "abs", card, {
        [isLtr ? "right" : "left"]: "44px",
        top: "20px",
        fontSize: "160px",
        fontWeight: 900,
        lineHeight: 0.8,
        color: accent,
        opacity: 0.12,
        pointerEvents: "none",
      });
      mark.setAttribute("data-decorative", "1");
      mark.textContent = isLtr ? "?" : "؟";
      Stage.tl.from(mark, { opacity: 0, scale: 0.85, duration: 0.7, ease: Stage.ease("vox"), immediateRender: true }, 0.14);
    }

    // Unboxed studio metadata strip (no pill badges)
    const topRow = A.el("div", "", card, {
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      gap: "16px",
      flexWrap: "wrap",
      paddingBottom: "14px",
      borderBottom: `1px solid ${hairline}`,
      width: "100%",
    });

    const badgeGroup = A.el("div", "", topRow, {
      display: "flex",
      alignItems: "center",
      gap: "12px",
    });
    if (s.badge) {
      const dot = A.el("span", "", badgeGroup, {
        width: "8px",
        height: "8px",
        borderRadius: "2px",
        background: accent,
        flexShrink: 0,
      });
      dot.setAttribute("data-decorative", "1");
      const bd = A.text(badgeGroup, s.badge, "eyebrow", "acc", {
        fontSize: "18px",
        letterSpacing: isLtr ? "0.14em" : "0",
        fontWeight: 700,
      });
      A.field("badge", bd);
      A.enter(bd, "eyebrow", 0, 0, lively ? { ease: "vox" } : {});
    }
    if (s.author) {
      const au = A.text(topRow, s.author, "caption", "mut", {
        fontSize: "17px",
        fontWeight: 600,
        letterSpacing: isLtr ? "0.10em" : "0",
      });
      A.field("author", au);
      A.enter(au, "eyebrow", 0, 0, lively ? { ease: "fluid" } : {});
    }

    const slidePhotos = (Stage.T && typeof Stage.T.collectSlidePhotos === "function")
      ? Stage.T.collectSlidePhotos(s, A)
      : [];
    const hasPhoto = Boolean(slidePhotos.length || (s.image && String(s.image).trim()));
    const mainGrid = A.el("div", "", card, {
      display: "grid",
      gridTemplateColumns: (!asp.isPortrait && hasPhoto) ? "1.12fr 0.88fr" : "1fr",
      gap: "28px",
      alignItems: "center",
      width: "100%",
    });

    const textPane = A.el("div", "", mainGrid, {
      display: "flex",
      flexDirection: "column",
      gap: "20px",
    });

    const qText = s.title || s.text || "";
    const autoSize = s.size || (asp.isPortrait ? 48 : (qText.length > 90 ? 46 : 56));
    const qEl = A.text(textPane, qText, "hero", "", {
      fontSize: autoSize + "px",
      lineHeight: 1.3,
      maxWidth: "100%",
    });
    A.field("title", qEl);
    const kinMode = preset === "glitch-pop" ? "pop-clean" : preset === "spotlight" ? "editorial-blur" : "rise-mask";
    if (lively) {
      A.kinetic(qEl, { at: A.at("title"), mode: kinMode, role: "title", stagger: 0.044, ease: preset === "glitch-pop" ? "spring" : "vox" });
    } else {
      A.enter(qEl, "title");
    }

    const pts = A.list(s.items);
    const rowNodes = [];
    if (pts.length) {
      const listWrap = A.el("div", "", textPane, {
        display: "flex",
        flexDirection: "column",
        gap: "12px",
        marginTop: "6px",
        width: "100%",
      });
      A.field("items", listWrap);
      pts.forEach((pt, idx) => {
        const row = A.el("div", "", listWrap, {
          display: "flex",
          alignItems: "flex-start",
          gap: "14px",
          padding: "8px 12px",
          borderRadius: "8px",
          borderTop: idx > 0 ? `1px solid ${hairline}` : "none",
        });
        const idxLabel = isLtr ? `0${idx + 1}.` : `${Stage.fa("0" + (idx + 1))}.`;
        const idxEl = A.el("span", "tnum", row, { fontSize: "20px", fontWeight: 800, color: accent, flexShrink: 0, paddingTop: "4px" });
        idxEl.textContent = idxLabel;
        const bodyEl = A.text(row, pt, "body", "", { fontSize: asp.isPortrait ? "24px" : "25px", lineHeight: 1.4 });
        A.enter(row, "card", idx, 0.25, lively ? { ease: "vox" } : {});
        rowNodes.push({ row, bodyEl });
      });
    }

    if (hasPhoto && !asp.isPortrait && Stage.T && typeof Stage.T.mountStoryPhotoSequence === "function") {
      Stage.T.mountStoryPhotoSequence(mainGrid, s, A, {
        photos: slidePhotos,
        heightPx: 360,
        radius: "12px",
        onBeatChange(activeIdx, totalScenes) {
          if (totalScenes > 1 && rowNodes.length > 1) {
            const activeRow = Math.min(rowNodes.length - 1, activeIdx);
            rowNodes.forEach((rn, i) => {
              rn.row.style.background = i === activeRow
                ? (isLight ? "rgba(15,23,42,0.05)" : "rgba(255,255,255,0.045)")
                : "transparent";
            });
          }
        },
      });
    }

    A.enter(card, "card", 0, 0, lively ? { ease: "vox" } : {});
    A.fit(card, 0.58);
  },
});
