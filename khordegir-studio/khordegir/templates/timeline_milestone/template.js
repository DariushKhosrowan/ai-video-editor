Stage.template({
  name: "timeline_milestone",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "نقاط عطف مسیر", "eyebrow", "abs", {
      right: padX, top: topY, color: accent, fontSize: "26px",
    });
    A.field("eyebrow", ey);
    A.enter(ey, "eyebrow");

    const title = A.text(A.root, s.title || "", "h1", "abs", {
      right: padX, left: leftEdge, top: topY + 46,
      fontSize: asp.isPortrait ? "42px" : "48px",
    });
    A.field("title", title);
    A.kinetic(title, { at: A.at("title"), mode: s.textMotion || "rise-mask", role: "title" });

    const rawMs = Array.isArray(s.milestones) ? s.milestones : Stage.T.list(s.milestones);
    const milestones = (rawMs.length ? rawMs : [
      { date: "۱۴۰۰", title: "شروع", desc: "آغاز پروژه" },
      { date: "۱۴۰۲", title: "توسعه", desc: "گسترش قابلیت‌ها" },
      { date: "۱۴۰۳", title: "انتشار", desc: "نسخه نهایی" },
    ]).slice(0, 5).map((m, i) => {
      if (m && typeof m === "object") {
        return { date: String(m.date || `مقطع ${i + 1}`), title: String(m.title || ""), desc: String(m.desc || "") };
      }
      const p = String(m).split("|");
      return { date: (p[0] || `مقطع ${i + 1}`).trim(), title: (p[1] || "").trim(), desc: (p[2] || "").trim() };
    });

    const isVert = asp.isPortrait || A.scam || milestones.length >= 4;
    const listWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 110 : (s.conclusion ? 150 : 80),
      display: "flex",
      flexDirection: isVert ? "column" : "row",
      alignItems: "stretch",
      justifyContent: "space-between",
      gap: "18px",
    });
    A.field("milestones", listWrap);

    const cardEls = [];
    milestones.forEach((ms, i) => {
      const card = A.el("div", "card", listWrap, {
        flex: "1",
        padding: isVert ? "20px 24px" : "26px 22px",
        display: "flex",
        flexDirection: isVert ? "row" : "column",
        alignItems: isVert ? "center" : "flex-start",
        gap: "16px",
        borderRight: isVert ? `6px solid ${accent}` : undefined,
        borderTop: isVert ? undefined : `6px solid ${accent}`,
      });
      A.enter(card, "card", i, 0.12);

      const dateBadge = A.el("div", "tnum", card, {
        padding: "8px 16px", borderRadius: "10px",
        background: `${accent}24`, color: accent, fontWeight: 900, fontSize: "24px", flexShrink: "0",
      });
      dateBadge.textContent = Stage.fa(ms.date);

      const body = A.el("div", "", card, { display: "flex", flexDirection: "column", gap: "8px", flex: "1" });
      A.text(body, ms.title, "h2", "", { fontSize: "28px", fontWeight: 800, color: col.text });
      if (ms.desc) A.text(body, ms.desc, "body", "", { fontSize: "23px", lineHeight: 1.5, color: col.muted });

      cardEls.push(card);
    });

    const endAt = A.stepReveal(cardEls, {
      role: "card", at: A.at("card", 0, 0.28), minGap: 0.72, sfx: "card",
    });

    if (s.conclusion) {
      const foot = A.el("div", "abs", A.root, {
        left: leftEdge, right: padX, bottom: A.scam ? 42 : 48,
        padding: "16px 26px", borderRadius: "14px",
        background: isLight ? "rgba(0,0,0,0.05)" : "rgba(255,255,255,0.06)",
        borderRight: `6px solid ${A.color("good")}`,
      });
      const ft = A.text(foot, s.conclusion, "body", "", { fontSize: "26px", fontWeight: 700, color: col.text });
      A.field("conclusion", ft);
      A.enter(foot, "note", 0, 0, { at: endAt + 0.22 });
    }
  },
});
