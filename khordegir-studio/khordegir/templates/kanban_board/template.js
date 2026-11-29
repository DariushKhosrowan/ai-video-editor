Stage.template({
  name: "kanban_board",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 44 : A.area.x;
    const leftEdge = asp.isPortrait ? 44 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "بورد کانبن", "eyebrow", "abs", {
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

    const colsWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr 1fr",
      gap: "18px",
      alignItems: "stretch",
    });

    // Todo
    const boxTodo = A.el("div", "card", colsWrap, {
      padding: "20px", borderTop: `6px solid #60A5FA`, display: "flex", flexDirection: "column", gap: "14px",
    });
    A.field("todo", boxTodo);
    A.text(boxTodo, "ایده‌ها", "h2", "", { fontSize: "26px", fontWeight: 800, color: "#60A5FA" });
    const todos = (Array.isArray(s.todo) ? s.todo : Stage.T.list(s.todo)).slice(0, 3);
    todos.forEach((it, idx) => {
      const tc = A.el("div", "card", boxTodo, { padding: "14px 18px", background: col.isDark === false ? "rgba(0,0,0,0.03)" : "rgba(255,255,255,0.04)" });
      A.text(tc, String(it), "body", "", { fontSize: "22px", color: col.text, fontWeight: 600 });
      A.enter(tc, "card", idx, 0.12);
    });

    // Doing
    const boxDoing = A.el("div", "card", colsWrap, {
      padding: "20px", borderTop: `6px solid ${accent}`, display: "flex", flexDirection: "column", gap: "14px",
    });
    A.field("doing", boxDoing);
    A.text(boxDoing, "در حال انجام", "h2", "", { fontSize: "26px", fontWeight: 800, color: accent });
    const doings = (Array.isArray(s.doing) ? s.doing : Stage.T.list(s.doing)).slice(0, 3);
    doings.forEach((it, idx) => {
      const dc = A.el("div", "card", boxDoing, { padding: "14px 18px", background: col.isDark === false ? "rgba(0,0,0,0.03)" : "rgba(255,255,255,0.04)" });
      A.text(dc, String(it), "body", "", { fontSize: "22px", color: col.text, fontWeight: 600 });
      A.enter(dc, "card", 3 + idx, 0.12);
    });

    // Done
    const boxDone = A.el("div", "card", colsWrap, {
      padding: "20px", borderTop: `6px solid ${A.color("good")}`, display: "flex", flexDirection: "column", gap: "14px",
    });
    A.field("done", boxDone);
    A.text(boxDone, "تکمیل‌شده", "h2", "", { fontSize: "26px", fontWeight: 800, color: A.color("good") });
    const dones = (Array.isArray(s.done) ? s.done : Stage.T.list(s.done)).slice(0, 3);
    dones.forEach((it, idx) => {
      const dnc = A.el("div", "card", boxDone, { padding: "14px 18px", background: col.isDark === false ? "rgba(0,0,0,0.03)" : "rgba(255,255,255,0.04)" });
      A.text(dnc, String(it), "body", "", { fontSize: "22px", color: col.text, fontWeight: 600 });
      A.enter(dnc, "card", 6 + idx, 0.12);
    });
  },
});
