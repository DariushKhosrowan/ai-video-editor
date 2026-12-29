Stage.template({
  name: "podcast_end",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const th = A.th;
    const colColors = th.colors || {};
    const accent = colColors.accent || "#F5B700";
    const textCol = colColors.text || "#F8FAFC";
    const mutedCol = colColors.muted || "#94A3B8";
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";
    const isLtr = Boolean(A.ltr || (th && th.dir === "ltr"));
    const isLight = colColors.isDark === false;
    const hasBgMedia = Boolean(s.bg_image || (Array.isArray(s.broll_images) && s.broll_images.length));

    if (hasBgMedia && !isLight) {
      A.el("div", "abs fullbleed", A.root, {
        inset: 0,
        pointerEvents: "none",
        background: "radial-gradient(ellipse 88% 82% at 56% 50%, rgba(7,10,18,0.56) 0%, rgba(6,9,16,0.84) 100%)",
      });
    }

    const leftBound = asp.isPortrait ? asp.padX : A.area.left;
    const rightBound = asp.isPortrait ? (A.W - asp.padX) : A.area.right;
    const usableW = Math.max(460, rightBound - leftBound);

    // Header band strictly constrained within [leftBound, rightBound]
    const header = A.el("div", "col", A.root, {
      left: leftBound,
      width: usableW,
      top: asp.isPortrait ? A.area.y + 40 : A.area.y + 18,
      height: asp.isPortrait ? 340 : 270,
      alignItems: "center",
      textAlign: "center",
      gap: "12px",
    });

    if (s.eyebrow) {
      const eyWrap = A.el("div", "", header, {
        display: "inline-flex",
        alignItems: "center",
        gap: "14px",
        paddingBottom: "4px",
      });
      A.el("span", "", eyWrap, {
        width: "26px",
        height: "2px",
        background: accent,
        display: "inline-block",
      });
      const ey = A.text(eyWrap, s.eyebrow, "eyebrow", "acc", {
        letterSpacing: isLtr ? "0.2em" : "0.02em",
        fontWeight: 700,
      });
      A.el("span", "", eyWrap, {
        width: "26px",
        height: "2px",
        background: accent,
        display: "inline-block",
      });
      A.field("eyebrow", ey);
      A.enter(eyWrap, "eyebrow", 0, 0, lively ? { ease: "vox" } : {});
    }

    const fallbackTitle = isLtr
      ? "Keep Thinking *Independently*"
      : "ممنون از همراهی شما در این اپیزود";
    const tEl = A.text(header, s.title || fallbackTitle, "hero", "", {
      fontSize: asp.isPortrait ? "56px" : (A.scam ? "56px" : "68px"),
      lineHeight: 1.14,
      textWrap: "balance",
      maxWidth: `${Math.min(1080, usableW - 24)}px`,
    });
    A.field("title", tEl);
    if (!lively) {
      A.enter(tEl, "title");
    } else if (preset === "minimal-type") {
      A.kinetic(tEl, { at: A.at("title"), mode: "editorial-blur", role: "title", stagger: 0.036, ease: "fluid" });
    } else {
      A.kinetic(tEl, { at: A.at("title"), mode: "rise-mask", role: "title", stagger: 0.044, ease: "vox" });
    }

    if (s.subtitle) {
      const subEl = A.text(header, s.subtitle, "body", "", {
        color: mutedCol,
        fontSize: asp.isPortrait ? "28px" : "26px",
        maxWidth: `${Math.min(920, usableW - 32)}px`,
      });
      A.field("subtitle", subEl);
      A.enter(subEl, "body", 0, 0.14, lively ? { ease: "fluid" } : {});
    }

    // Two architectural Up-Next / Series End-Screen video frames centered cleanly in [leftBound, rightBound]
    const gap = asp.isPortrait ? 24 : 32;
    const cols = asp.isPortrait ? 1 : 2;
    const slotW = cols === 1
      ? usableW
      : Math.floor((usableW - gap) / 2);
    const slotH = asp.isPortrait ? 240 : 320;
    const slotY = asp.isPortrait ? (A.area.y + 410) : (A.area.y + 305);

    const cards = [
      {
        kicker: s.next_video_label || (isLtr ? "01 · UP NEXT" : "۰۱ · ویدیوی بعدی"),
        title: s.next_video_title || (isLtr ? "Recommended Next Essay" : "ویدیوی پیشنهادی بعدی"),
        meta: s.next_video_meta || (isLtr ? "Continue the series" : "ادامهٔ مجموعهٔ تحلیلی"),
      },
      {
        kicker: s.prev_video_label || (isLtr ? "02 · SERIES ARCHIVE" : "۰۲ · اپیزود مرتبط"),
        title: s.prev_video_title || (isLtr ? "Full Documentary Series" : "فهرست کامل اپیزودها"),
        meta: s.prev_video_meta || (isLtr ? "Deep-dive episodes" : "قسمت‌های قبلی و منابع"),
      },
    ];

    cards.forEach((item, idx) => {
      const bx = cols === 1 ? leftBound : (leftBound + idx * (slotW + gap));
      const by = cols === 1 ? (slotY + idx * (slotH + gap)) : slotY;
      const card = A.el("div", "card podcast-card-surface", A.root, {
        left: bx,
        top: by,
        width: slotW,
        height: slotH,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: asp.isPortrait ? "22px 24px" : "26px 28px",
        background: idx === 0
          ? "linear-gradient(155deg, rgba(245, 183, 0, 0.12), rgba(14, 19, 32, 0.90))"
          : "linear-gradient(155deg, rgba(255, 255, 255, 0.05), rgba(14, 19, 32, 0.88))",
        border: idx === 0
          ? "1px solid rgba(245, 183, 0, 0.42)"
          : "1px solid rgba(255, 255, 255, 0.14)",
        borderTop: `2px solid ${idx === 0 ? accent : "rgba(255,255,255,0.28)"}`,
        borderRadius: "12px",
        boxSizing: "border-box",
      });

      const topRow = A.el("div", "", card, {
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "12px",
      });
      A.text(topRow, item.kicker, "mono", idx === 0 ? "acc" : "mut", {
        fontSize: "17px",
        letterSpacing: isLtr ? "0.14em" : "0.02em",
        fontWeight: 700,
      });
      A.text(topRow, "▶", "h2", idx === 0 ? "acc" : "mut", {
        fontSize: "24px",
        lineHeight: 1,
      });

      A.text(card, item.title, "h2", "", {
        fontSize: asp.isPortrait ? "30px" : "30px",
        lineHeight: 1.28,
        color: textCol,
        fontWeight: 700,
      });

      A.text(card, item.meta, "body", "mut", {
        fontSize: "20px",
        borderTop: "1px solid rgba(255, 255, 255, 0.10)",
        paddingTop: "12px",
      });

      A.enter(card, "card", idx, 0.18, lively ? { ease: "vox" } : {});
    });

    // Rectangular broadcast subscribe callout bar anchored cleanly with .abs inside [leftBound, rightBound]
    const ctaText = s.cta || (isLtr
      ? "Subscribe & Share Your Take in the Comments"
      : "عضویت در کانال و ثبت دیدگاه شما در کامنت‌ها");
    const ctaW = Math.min(720, usableW);
    const cta = A.el("div", "abs", A.root, {
      bottom: asp.isPortrait ? asp.padBot : (A.scam ? 110 : 92),
      left: leftBound + Math.round((usableW - ctaW) / 2),
      width: ctaW,
      textAlign: "center",
      padding: "16px 28px",
      fontSize: asp.isPortrait ? "24px" : "25px",
      fontWeight: 700,
      color: "#0b101b",
      background: accent,
      borderRadius: "8px",
      boxShadow: "0 16px 38px rgba(0, 0, 0, 0.45)",
      letterSpacing: isLtr ? "0.02em" : "0",
      boxSizing: "border-box",
    });
    cta.innerHTML = Stage.rich(ctaText);
    A.enter(cta, "badge", 1, 0.35, lively ? { ease: "vox" } : {});
    A.fit(header, 0.6);
  },
});
