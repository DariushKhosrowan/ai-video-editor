Stage.template({
  name: "timeline",   // label, fields, example: see schema.json
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";
    const h = Stage.T.header(A, s, { fieldTitle: true, fieldEyebrow: true });
    const ev = Array.isArray(s.events) ? s.events : Stage.T.pairs(s.events).map((p) => ({ date: p[0], text: p[1] }));
    const left = asp.isPortrait ? asp.padX : A.area.left;
    const right = asp.isPortrait ? asp.padX : A.area.x;
    const botPad = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 98 : 82));

    const wrap = A.el("div", "abs", A.root, {
      left,
      right,
      top: h.bottom + 24,
      bottom: botPad,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "24px",
    });

    const n = Math.max(1, ev.length);
    const axisTrack = A.el("div", "", wrap, {
      position: "relative",
      width: "100%",
      height: "3px",
      background: isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.14)",
      borderRadius: "2px",
      overflow: "hidden",
    });
    const axisFill = A.el("div", "", axisTrack, {
      position: "absolute",
      inset: 0,
      background: `linear-gradient(90deg, ${A.color("accent")}, ${col.series && col.series[1] ? col.series[1] : A.color("accent")})`,
      transformOrigin: A.originStart,
    });
    A.field("events", axisTrack);
    Stage.tl.fromTo(axisFill, { scaleX: 0 }, { scaleX: 1, duration: A.dur("dramatic"), ease: Stage.ease("vox"), immediateRender: true }, A.at("eyebrow"));

    const grid = A.el("div", "", wrap, {
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : `repeat(${Math.min(n, 4)}, 1fr)`,
      gap: asp.isPortrait ? "18px" : "24px",
      alignItems: "stretch",
    });

    const hasEventPhotos = ev.some((e) => e && (e.image || e.photo));

    ev.forEach((e, i) => {
      const tone = Stage.T.tone(e.tone) || "accent";
      const accentClr = A.color(tone);
      const imgSrc = e.image || e.photo || "";
      const card = A.el("div", "card", grid, {
        position: "relative",
        padding: "0",
        display: "flex",
        flexDirection: "column",
        textAlign: "start",
        overflow: "hidden",
        background: isLight
          ? "rgba(255,255,255,0.92)"
          : "linear-gradient(165deg, rgba(19,26,41,0.94), rgba(11,15,25,0.96))",
        border: `1px solid ${isLight ? "rgba(15,23,42,0.11)" : "rgba(255,255,255,0.11)"}`,
        borderTop: `2.5px solid ${accentClr}`,
      });

      if (imgSrc) {
        const photoH = asp.isPortrait ? 128 : 196;
        const pWrap = A.el("div", "", card, {
          position: "relative",
          width: "100%",
          height: photoH + "px",
          overflow: "hidden",
          flexShrink: "0",
          background: isLight ? "#e2e8f0" : "#0b0f18",
          borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
        });
        const im = document.createElement("img");
        im.src = imgSrc;
        im.alt = String(e.text || "Stage visual");
        im.referrerPolicy = "no-referrer";
        Object.assign(im.style, {
          position: "absolute",
          inset: "0",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          display: "block",
          willChange: "transform",
        });
        im.onerror = () => {
          im.style.display = "none";
          pWrap.style.background = isLight ? "#e5e0d6" : "#111827";
        };
        pWrap.appendChild(im);
        Stage._imgs.push(im);
        A.kenburns(im, i % 2 === 0 ? "breathe" : "gentle-drift");
      }

      const body = A.el("div", "", card, {
        padding: asp.isPortrait ? "18px 22px" : (hasEventPhotos ? "22px 24px 24px" : "28px 28px 30px"),
        display: "flex",
        flexDirection: "column",
        gap: "12px",
        flex: "1",
      });

      const head = A.el("div", "", body, {
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "12px",
        paddingBottom: "10px",
        borderBottom: `1px solid ${isLight ? "rgba(15,23,42,0.09)" : "rgba(255,255,255,0.09)"}`,
      });
      const dateStr = A.ltr ? String(e.date || i + 1).padStart(2, "0") : Stage.fa(String(e.date || i + 1));
      A.text(head, dateStr, "value", "tnum", {
        fontSize: asp.isPortrait ? "32px" : "36px",
        fontWeight: 800,
        lineHeight: 1,
        color: accentClr,
      });
      const stepLabel = A.ltr ? `STAGE ${String(i + 1).padStart(2, "0")}` : `مرحله ${Stage.fa(String(i + 1))}`;
      A.text(head, stepLabel, "mono", "mut", {
        fontSize: "15px",
        letterSpacing: A.ltr ? "0.14em" : "0",
        opacity: 0.72,
      });

      A.text(body, e.text || "", "h2", "", {
        fontSize: asp.isPortrait ? "26px" : "29px",
        fontWeight: 700,
        lineHeight: 1.35,
        color: col.text,
      });

      if (e.detail || e.caption) {
        A.text(body, e.detail || e.caption, "caption", "", {
          fontSize: "20px",
          color: col.muted,
          lineHeight: 1.45,
        });
      }

      A.enter(card, "card", i, 0, lively ? { ease: "vox" } : {});
    });

    A.fit(wrap, 0.56);
  },
});
