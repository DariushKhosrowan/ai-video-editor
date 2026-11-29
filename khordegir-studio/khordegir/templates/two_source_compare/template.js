Stage.template({
  name: "two_source_compare",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const padX = asp.isPortrait ? asp.padX : A.area.x;
    const leftEdge = asp.isPortrait ? asp.padX : A.area.left;

    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const topY = h.bottom + 24;
    const botY = asp.isPortrait ? asp.padBot : (s.source ? 96 : (A.scam ? 96 : 80));

    const wrap = A.el("div", "abs", A.root, {
      left: leftEdge,
      right: padX,
      top: topY,
      bottom: botY,
      display: "flex",
      flexDirection: "column",
      justifyContent: "center",
      gap: "20px",
    });

    const grid = A.el("div", "", wrap, {
      display: "grid",
      gridTemplateColumns: asp.isPortrait ? "1fr" : "1fr 1fr",
      gap: asp.isPortrait ? "22px" : "30px",
      alignItems: "stretch",
    });

    const leftImg = s.a_image || s.left_image || "";
    const rightImg = s.b_image || s.right_image || "";
    const hasAnyPhoto = Boolean(leftImg || rightImg);

    const buildPanel = (srcName, headline, angle, imgSrc, tone, idx, fieldPrefix, imgKey) => {
      const accentColor = A.color(tone);
      const card = A.el("div", "card", grid, {
        position: "relative",
        padding: "0",
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-start",
        textAlign: "start",
        overflow: "hidden",
        background: isLight
          ? "rgba(255,255,255,0.92)"
          : (tone === "danger"
            ? "linear-gradient(165deg, rgba(42,16,22,0.90), rgba(14,17,27,0.94))"
            : "linear-gradient(165deg, rgba(22,29,45,0.94), rgba(12,16,27,0.96))"),
        border: `1px solid ${tone === "danger" ? "rgba(239,68,68,0.34)" : "rgba(245,183,0,0.32)"}`,
        borderTop: `2.5px solid ${accentColor}`,
      });

      if (imgSrc) {
        const photoH = asp.isPortrait ? 148 : 204;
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
        im.alt = String(srcName || "Evidence photo");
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
        A.kenburns(im, idx % 2 === 0 ? "gentle-drift" : "breathe");
        const scrim = A.el("div", "", pWrap, {
          position: "absolute",
          inset: "0",
          pointerEvents: "none",
          background: isLight
            ? "linear-gradient(180deg, transparent 55%, rgba(255,255,255,0.22) 100%)"
            : "linear-gradient(180deg, rgba(8,10,16,0.05) 45%, rgba(11,15,25,0.58) 100%)",
        });
        scrim.setAttribute("data-decorative", "1");
        A.field(imgKey, pWrap);
      }

      const inner = A.el("div", "", card, {
        padding: asp.isPortrait ? "24px 26px" : (hasAnyPhoto ? "24px 30px 26px" : "36px 38px"),
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: hasAnyPhoto ? "14px" : "20px",
        flex: "1",
      });

      const topRow = A.el("div", "", inner, {
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: `1px solid ${isLight ? "rgba(0,0,0,0.09)" : "rgba(255,255,255,0.10)"}`,
        paddingBottom: "10px",
      });
      const srcEl = A.text(topRow, srcName || "", "eyebrow", "", {
        color: accentColor,
        fontSize: "20px",
        fontWeight: 800,
        letterSpacing: A.ltr ? "0.14em" : undefined,
      });
      A.field(fieldPrefix + "_source", srcEl);

      const numTag = A.el("span", "tnum", topRow, {
        fontSize: "15px",
        fontWeight: 700,
        letterSpacing: A.ltr ? "0.14em" : undefined,
        color: col.muted,
      });
      numTag.textContent = A.ltr ? `CASE 0${idx + 1}` : Stage.fa(`پرونده ۰${idx + 1}`);

      const hlEl = A.text(inner, headline || "", "h2", "", {
        fontSize: asp.isPortrait ? "29px" : (hasAnyPhoto ? "30px" : "36px"),
        lineHeight: 1.38,
        color: col.text,
      });
      A.field(fieldPrefix + "_headline", hlEl);

      if (angle) {
        const angEl = A.text(inner, angle, "body", "", {
          color: col.muted,
          fontSize: hasAnyPhoto ? "22px" : "24px",
          lineHeight: 1.44,
          paddingTop: "12px",
          borderTop: `1px solid ${isLight ? "rgba(0,0,0,0.09)" : "rgba(255,255,255,0.09)"}`,
        });
        A.field(fieldPrefix + "_angle", angEl);
      }

      const slideX = A.ltr ? (idx === 0 ? -24 : 24) : (idx === 0 ? 24 : -24);
      A.enter(card, "card", idx, 0, { x: slideX, y: 0, ease: "vox" });
    };

    buildPanel(s.left_source, s.left_headline, s.left_angle, leftImg, "accent", 0, "left", "a_image");
    buildPanel(s.right_source, s.right_headline, s.right_angle, rightImg, "danger", 1, "right", "b_image");

    if (s.takeaway) {
      const tk = A.text(wrap, s.takeaway, "caption", "", {
        fontSize: asp.isPortrait ? "22px" : "22px",
        color: col.muted,
        paddingTop: "12px",
        borderTop: `1px solid ${isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)"}`,
      });
      A.field("takeaway", tk);
      A.enter(tk, "note", 0, 0.14, { ease: "fluid" });
    }

    A.fit(wrap, 0.56);
  },
});
