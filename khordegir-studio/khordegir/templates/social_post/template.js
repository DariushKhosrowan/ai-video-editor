/* social_post — a tweet / X / Threads post as evidence (viral-more). The card rises, the post's words land as
   they are spoken (else typed in), an optional photo wipes in, then the metrics count up on `count_at` and the
   heart pops red. Light or dark skin. The card's direction follows its own text (a Persian post is RTL, an English
   one LTR, inside any deck). Handles and numbers are isolated LTR.
   Fields: name*, handle, text*, avatar, verified, date, image, replies, reposts, likes, views, count_at,
   skin (dark|light), platform (x|threads|generic), bg (backdrop photo). Pure function of t. */
Stage.template({
  name: "social_post",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("social_post needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text], name: "social_post" });
    const cdir = VK.dirOf({ dir: s.dir }, s.text);
    const cfa = cdir === "rtl";
    const light = s.skin === "light";
    const fg = light ? "#0F1419" : "#E7E9EA", sub = light ? "#536471" : "#71767B", line = light ? "#EFF3F4" : "#2F3336";
    const plate = VK.backdrop(X, s.bg, { dim: 0.78, blur: 10, zoom: [1.04, 1.1], dur: 14 });
    const W = s.image ? 1180 : 1320;
    const card = VK.div(X.root, { position: "absolute", left: (960 - W / 2) + "px", top: "50%", width: W + "px", padding: "46px 54px 34px", borderRadius: "34px",
      background: light ? "#FFFFFF" : "#000000", border: `2px solid ${line}`, boxShadow: "0 50px 120px rgba(0,0,0,.65)", direction: cdir, color: fg, fontFamily: cfa ? X.font : "Inter, Vazirmatn, sans-serif" }, "vk-post");
    const head = VK.div(card, { display: "flex", alignItems: "center", gap: "22px" });
    VK.avatar(X, head, s.name, 100, s.avatar);
    const who = VK.div(head, { flex: "1", minWidth: "0" });
    const nm = VK.div(who, { display: "flex", alignItems: "center", gap: "10px", font: `800 46px/1.2 ${cfa ? X.font : "Inter, Vazirmatn, sans-serif"}` });
    VK.rich(VK.div(nm, { whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }, "", "span"), s.name || "");
    if (s.verified !== false && s.verified !== "false") {
      const vb = VK.div(nm, { width: "38px", height: "38px", flex: "0 0 auto" }, "", "span");
      vb.innerHTML = '<svg viewBox="0 0 24 24" width="38" height="38"><path fill="#1D9BF0" d="M22.25 12c0-1.43-.88-2.67-2.19-3.34.46-1.39.2-2.9-.81-3.91s-2.52-1.27-3.91-.81c-.66-1.31-1.91-2.19-3.34-2.19s-2.67.88-3.33 2.19c-1.4-.46-2.91-.2-3.92.81s-1.26 2.52-.8 3.91c-1.31.67-2.2 1.91-2.2 3.34s.89 2.67 2.2 3.34c-.46 1.39-.21 2.9.8 3.91s2.52 1.26 3.91.81c.67 1.31 1.91 2.19 3.34 2.19s2.68-.88 3.34-2.19c1.39.45 2.9.2 3.91-.81s1.27-2.52.81-3.91c1.31-.67 2.19-1.91 2.19-3.34z"/><path fill="#fff" d="M10.54 16.2l-3.7-3.7 1.42-1.42 2.28 2.28 5.2-5.2 1.42 1.42z"/></svg>';
    }
    const hd = VK.div(who, { marginTop: "4px", font: `500 32px/1.2 Inter, Vazirmatn, sans-serif`, color: sub, direction: cdir });
    if (s.handle) { const h = VK.div(hd, { direction: "ltr", unicodeBidi: "isolate" }, "", "span"); h.textContent = String(s.handle).startsWith("@") ? s.handle : "@" + s.handle; }
    if (s.date) { const d = VK.div(hd, { unicodeBidi: "isolate" }, "", "span"); d.textContent = (s.handle ? "  ·  " : "") + (VK.hasFa(s.date) ? s.date : VK.digits(s.date, cdir)); }
    const logo = VK.div(head, { font: `900 56px/1 Inter, sans-serif`, color: fg, flex: "0 0 auto", opacity: ".9" });
    logo.textContent = s.platform === "threads" ? "@" : s.platform === "generic" ? "•••" : "𝕏";
    const body = VK.div(card, { marginTop: "30px", font: `500 ${cfa ? 62 : 58}px/1.42 ${cfa ? X.font : "Inter, Vazirmatn, sans-serif"}`, color: fg }, "t-h1");
    const words = VK.words(X, body, VK.glue(s.text), { emphColor: "#1D9BF0", gap: "0.26em" });
    VK.fit(body, { maxH: s.image ? 230 : 360, min: 32 });
    let ph = null;
    if (s.image) { ph = VK.frame(X, VK.div(card, { position: "relative", height: "360px", marginTop: "26px" }), s.image, { x: 0, y: 0, w: W - 108, h: 360, radius: 26, shadow: false, zoom: [1.02, 1.08] }); ph.style.position = "absolute"; }
    const metrics = VK.div(card, { marginTop: "26px", paddingTop: "22px", borderTop: `2px solid ${line}`, display: "flex", justifyContent: "space-between", direction: cdir, font: `600 32px/1 Inter, Vazirmatn, sans-serif`, color: sub });
    const ICON = {
      replies: '<path d="M1.75 10c0-4.42 3.58-8 8-8h4.37c4.48 0 8.13 3.64 8.13 8.13 0 2.96-1.6 5.68-4.18 7.11l-8.07 4.47v-3.71h-.07c-4.49.1-8.18-3.51-8.18-8z" fill="none" stroke="currentColor" stroke-width="1.8"/>',
      reposts: '<path d="M4.5 3.88l4.43 4.14-1.37 1.46L5.5 7.55V16c0 1.1.9 2 2 2H13v2H7.5c-2.21 0-4-1.79-4-4V7.55L1.44 9.48.07 8.02 4.5 3.88zM16.5 6H11V4h5.5c2.21 0 4 1.79 4 4v8.45l2.06-1.93 1.37 1.46-4.43 4.14-4.43-4.14 1.37-1.46 2.06 1.93V8c0-1.1-.9-2-2-2z" fill="currentColor"/>',
      likes: '<path d="M16.7 3.3c-1.9 0-3.5 1-4.7 2.7C10.8 4.3 9.2 3.3 7.3 3.3 4.3 3.3 2 5.8 2 8.9c0 6 10 12.1 10 12.1s10-6.1 10-12.1c0-3.1-2.3-5.6-5.3-5.6z" fill="none" stroke="currentColor" stroke-width="1.8"/>',
      views: '<path d="M8.75 21V3h2v18h-2zM18 21V8.5h2V21h-2zM4 21l.004-10h2L6 21H4zm9.248 0v-7h2v7h-2z" fill="currentColor"/>',
    };
    const parse = (v) => { const m = String(v ?? "").replace(/[۰-۹]/g, (d) => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).replace(/[,٬]/g, "").match(/([\d.٫]+)\s*([KkMmB]?)/); return m ? { n: parseFloat(m[1].replace("٫", ".")), suf: m[2].toUpperCase(), dec: VK.decimalsOf(m[1]) } : null; };
    const sufTxt = (suf) => (cfa ? { K: " هزار", M: " میلیون", B: " میلیارد" }[suf] || "" : suf);
    const cells = ["replies", "reposts", "likes", "views"].map((k) => {
      const v = parse(s[k]);
      if (!v) return null;
      const c = VK.div(metrics, { display: "flex", alignItems: "center", gap: "14px" });
      const ic = VK.div(c, { width: "40px", height: "40px", position: "relative" });
      ic.innerHTML = `<svg viewBox="0 0 24 24" width="40" height="40">${ICON[k]}</svg>`;
      const num = VK.div(c, { minWidth: "110px", direction: cfa ? "rtl" : "ltr", fontVariantNumeric: "tabular-nums" });
      return { k, v, c, ic, num };
    }).filter(Boolean);
    const heart = cells.find((c) => c.k === "likes");
    const burst = heart ? VK.div(heart.ic, { position: "absolute", left: "-30px", top: "-30px", width: "100px", height: "100px", borderRadius: "50%", border: "4px solid #F91880", opacity: "0" }) : null;

    const wt = VK.wordTimes(X, words, 0.55, 0.11);
    const tText = wt.length ? wt[wt.length - 1] : 0.6;
    const tCount = Math.max(X.at(s.count_at, tText + 0.6), 0.9);
    X.cue(0.15, "whoosh", "post rises"); X.cue(tCount, "riser-cinematic", "metrics"); if (heart) X.cue(tCount + 1.1, "ding", "like");
    X.hold(Math.max(X.clock.end + 0.4, tCount + 2.4));
    X.seek((t) => {
      plate.update(t);
      const u = VK.tw(t, 0.1, 0.8, "outQuint");
      card.style.opacity = E.smooth((t - 0.1) / 0.3).toFixed(3);
      card.style.transform = `translate3d(0,calc(-50% + ${((1 - u) * 90).toFixed(1)}px),0) scale(${(0.94 + 0.06 * u).toFixed(4)}) rotate(${((1 - u) * -2).toFixed(2)}deg)`;
      words.forEach((w, i) => VK.rise(w.el, t, wt[i], { dist: 18, dur: 0.4, blur: 6 }));
      if (ph) { ph.update(t); ph.style.clipPath = `inset(0 0 ${(100 - VK.tw(t, tText + 0.1, 0.7, "outQuint") * 100).toFixed(1)}% 0 round 26px)`; }
      cells.forEach((c, i) => {
        const p = VK.tw(t, tCount + i * 0.1, 1.4, "outExpo");
        c.num.textContent = t < tCount ? "–" : VK.num(c.v.n * p, c.v.dec, cfa ? "rtl" : "ltr", c.v.suf === "") + sufTxt(c.v.suf);
      });
      if (heart) {
        const th = tCount + 1.1, on = t >= th;
        heart.c.style.color = on ? "#F91880" : sub;
        heart.ic.querySelector("path").setAttribute("fill", on ? "#F91880" : "none");
        heart.ic.style.transform = `scale(${(1 + 0.6 * VK.pulse(t, th, 0.03, 0.35)).toFixed(3)})`;
        const b = VK.tw(t, th, 0.5, "outCubic");
        burst.style.opacity = on && b < 1 ? (1 - b).toFixed(3) : "0";
        burst.style.transform = `scale(${(0.3 + b).toFixed(3)})`;
      }
    });
  },
});
