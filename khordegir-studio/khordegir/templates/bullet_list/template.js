Stage.template({
  name: "bullet_list",   // label, fields, example: see schema.json
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const col = A.th.colors || {};
    const isLight = col.isDark === false;
    const h = Stage.T.header(A, s, { titleRole: "h1", fieldTitle: true, fieldEyebrow: true });
    const items = Stage.T.list(s.items);
    const cols = +(s.columns || 1), numbered = String(s.numbered) !== "false";
    const hasPhoto = Boolean(s.image && cols === 1 && !asp.isPortrait);
    const preset = (Stage.fx && Stage.fx.cur && Stage.fx.cur.preset) || "classic";
    const lively = preset !== "classic";

    const left = A.area.left, right = A.area.x;
    const top = h.bottom + 32, bottom = A.scam ? 104 : 94;
    const spread = hasPhoto
      ? A.el("div", "abs", A.root, {
        left, right, top, bottom,
        display: "grid",
        gridTemplateColumns: "1.18fr 0.82fr",
        gap: "26px",
        alignItems: "center",
      })
      : null;

    const grid = hasPhoto
      ? A.el("div", "", spread, {
        display: "grid",
        gap: "16px",
        gridTemplateColumns: "1fr",
        alignContent: "center",
      })
      : A.el("div", "abs", A.root, {
        left, right, top, bottom,
        display: "grid", gap: cols > 1 ? "22px" : "18px",
        gridTemplateColumns: `repeat(${cols}, 1fr)`,
        alignContent: "center",
      });
    A.field("items", grid);

    if (lively && preset === "timeline-rail" && cols === 1 && !hasPhoto) {
      const rail = A.el("div", "abs", A.root, {
        [A.start]: (A.ltr ? left : right) - 18,
        top: top + 16,
        bottom: bottom + 16,
        width: "3px",
        borderRadius: "2px",
        background: A.color("accent"),
        transformOrigin: "50% 0%",
      });
      Stage.tl.from(rail, { scaleY: 0, opacity: 0, duration: A.dur("expressive"), ease: Stage.ease("vox"), immediateRender: true }, A.at("card", 0));
    }

    items.forEach((it, i) => {
      const o = typeof it === "string" ? { text: it } : it;
      const tone = Stage.T.tone(o.tone);
      const isFocus = lively && preset === "spotlight-focus" && (tone === "accent" || (i === 0 && !items.some((x) => typeof x === "object" && Stage.T.tone(x.tone) === "accent")));
      const accentClr = tone === "danger" ? A.color("danger") : ((tone === "accent" || isFocus) ? A.color("accent") : (isLight ? "rgba(15,23,42,0.22)" : "rgba(255,255,255,0.20)"));
      const card = A.el("div", "card", grid, {
        position: "relative",
        display: "flex",
        alignItems: "center",
        gap: hasPhoto ? "18px" : "24px",
        padding: cols > 1 ? "26px 30px" : (hasPhoto ? "19px 26px" : "22px 32px"),
        minHeight: cols > 1 ? "170px" : "auto",
        borderRadius: "14px",
        background: isLight
          ? "rgba(255,255,255,0.88)"
          : (tone === "danger"
            ? "linear-gradient(155deg, rgba(42,16,22,0.84), rgba(14,17,27,0.90))"
            : ((tone === "accent" || isFocus)
              ? "linear-gradient(155deg, rgba(24,31,48,0.92), rgba(12,17,28,0.94))"
              : "linear-gradient(155deg, rgba(16,22,35,0.84), rgba(11,15,24,0.88))")),
        border: `1px solid ${tone === "danger" ? "rgba(239,68,68,0.34)" : ((tone === "accent" || isFocus) ? "rgba(245,183,0,0.36)" : (isLight ? "rgba(15,23,42,0.10)" : "rgba(255,255,255,0.10)"))}`,
        borderTop: `2.5px solid ${accentClr}`,
      });
      if (numbered) {
        const idxStr = String(o.n || i + 1).padStart(2, "0");
        A.text(card, A.ltr ? idxStr : Stage.fa(idxStr), "caption", "tnum", {
          color: tone ? A.color(tone) : A.color("accent"),
          fontSize: hasPhoto ? "23px" : "26px",
          fontWeight: 800,
          minWidth: hasPhoto ? "38px" : "46px",
          textAlign: "start",
          letterSpacing: A.ltr ? "0.1em" : undefined,
        });
      }
      const tc = A.el("div", "", card, { display: "flex", flexDirection: "column", gap: "6px" });
      if (o.kicker) A.text(tc, o.kicker, "eyebrow", "", { fontSize: "19px", color: A.color(tone || "accent") });
      const itemTextEl = A.text(tc, o.text, "h2", "", {
        fontSize: (cols > 1 ? 33 : (hasPhoto ? 30 : 35)) + "px",
        fontWeight: 700,
        lineHeight: 1.38,
        color: col.text,
      });
      if (lively && preset === "cascade-rows") {
        A.kinetic(itemTextEl, { at: A.at("card", i) + 0.04, mode: "glide-rtl", role: "body", stagger: 0.032, ease: "vox" });
      }
      const enterOpts = !lively ? {} : (preset === "minimal-clean"
        ? { ease: "fluid", y: 12 }
        : preset === "cascade-rows"
          ? { ease: "vox", x: A.ltr ? -26 : 26, y: 0 }
          : { ease: "vox" });
      A.enter(card, "card", i, 0, enterOpts);
    });

    if (hasPhoto && spread) {
      const photoFrame = A.el("div", "card", spread, {
        position: "relative",
        minHeight: "390px",
        height: "100%",
        padding: "0",
        overflow: "hidden",
        background: isLight ? "#e2e8f0" : "#0b0f18",
        border: `1px solid ${isLight ? "rgba(15,23,42,0.12)" : "rgba(255,255,255,0.14)"}`,
        boxShadow: "0 28px 72px rgba(0,0,0,0.48)",
      });
      const im = document.createElement("img");
      im.src = s.image;
      im.alt = String(s.image_caption || s.title || "Supporting photo");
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
        photoFrame.style.background = isLight ? "#e5e0d6" : "#111827";
      };
      photoFrame.appendChild(im);
      Stage._imgs.push(im);
      A.kenburns(im, "gentle-drift");
      if (s.image_caption) {
        const scrim = A.el("div", "", photoFrame, {
          position: "absolute",
          inset: "0",
          pointerEvents: "none",
          background: "linear-gradient(180deg, transparent 48%, rgba(6,8,14,0.86) 100%)",
        });
        scrim.setAttribute("data-decorative", "1");
        A.text(photoFrame, s.image_caption, "caption", "", {
          position: "absolute",
          left: "20px",
          right: "20px",
          bottom: "18px",
          fontSize: "19px",
          fontWeight: 600,
          lineHeight: 1.4,
          color: "#F8FAFC",
          textShadow: "0 2px 10px rgba(0,0,0,0.75)",
        });
      }
      A.field("image", photoFrame);
      A.enter(photoFrame, "image", 0, 0.16);
    }

    A.fit(spread || grid, 0.55);
  },
});
