Stage.template({
  name: "chat_messenger",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const padX = asp.isPortrait ? 48 : A.area.x;
    const leftEdge = asp.isPortrait ? 48 : A.area.left;
    const topY = asp.isPortrait ? 90 : A.area.y;
    const accent = A.color("accent");

    const ey = A.text(A.root, s.eyebrow || "گفتگوی پیام‌رسان", "eyebrow", "abs", {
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

    const rawMsgs = Array.isArray(s.messages) ? s.messages : Stage.T.list(s.messages);
    const messages = (rawMsgs.length ? rawMsgs : [
      "A: سلام و درود",
      "B: سلام، بفرمایید؟",
    ]).slice(0, 5).map((m, i) => {
      const str = String(m);
      const isB = str.startsWith("B:") || i % 2 !== 0;
      const clean = str.replace(/^[AB]:\s*/, "").trim();
      return { isB, text: clean };
    });

    const chatWrap = A.el("div", "abs", A.root, {
      left: leftEdge, right: padX,
      top: topY + (asp.isPortrait ? 190 : 154),
      bottom: A.scam ? 105 : 74,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "16px",
    });
    A.field("messages", chatWrap);

    const bubbleEls = [];
    messages.forEach((msg, i) => {
      const bubble = A.el("div", "card", chatWrap, {
        alignSelf: msg.isB ? "flex-start" : "flex-end",
        maxWidth: "75%",
        padding: "16px 22px",
        borderRadius: "16px",
        background: msg.isB ? (col.isDark === false ? "rgba(0,0,0,0.07)" : "rgba(255,255,255,0.08)") : `${accent}24`,
        borderRight: msg.isB ? undefined : `5px solid ${accent}`,
      });
      A.text(bubble, msg.text, "body", "", { fontSize: "26px", lineHeight: 1.5, color: col.text });
      bubbleEls.push(bubble);
    });

    A.stepReveal(bubbleEls, { role: "bubble", at: A.at("bubble", 0, 0.25), minGap: 0.65, sfx: "pop" });
  },
});
