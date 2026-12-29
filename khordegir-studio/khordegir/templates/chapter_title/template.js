/* chapter_title — chapter opener card (viral-v2): letterbox bars slide in, a giant outlined chapter numeral
   drifts behind, the kicker ("فصل ۲" / "CHAPTER 2") wipes in on an accent rule, the title rises word by word
   out of a mask, the subtitle settles, and a segmented progress bar shows "chapter n of N".
   Fields: number*, title*, kicker, subtitle, image (Ken Burns plate), total (default: deck chapter count).
   Pure function of t. */
Stage.template({
  name: "chapter_title",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("chapter_title needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.title, s.subtitle, s.kicker], name: "chapter_title" });
    const n = Math.max(1, Number(VK.toNum(s.number ?? s.current ?? 1)) || 1);
    const total = Math.max(n, Number(s.total) || VK.chapters(s).length || n);
    const plate = VK.backdrop(X, s.image, { dim: 0.6, zoom: [1.08, 1.0], pan: [10, 6], dur: 10 });

    // giant numeral (end side)
    const num = VK.div(X.root, { position: "absolute", top: "40px", [X.end]: "40px", font: `900 760px/1 ${X.display}`, color: "transparent", WebkitTextStroke: `5px ${X.accent}`, opacity: "0", whiteSpace: "nowrap", letterSpacing: "-0.04em" });
    num.textContent = VK.pad2(n, X.dir);
    const numFill = num.cloneNode(true);
    Object.assign(numFill.style, { color: X.accent, WebkitTextStroke: "0", opacity: "0" });
    X.root.appendChild(numFill);

    // letterbox
    const lbT = VK.div(X.root, { position: "absolute", left: "0", right: "0", top: "0", height: "96px", background: "#000", transformOrigin: "50% 0" });
    const lbB = VK.div(X.root, { position: "absolute", left: "0", right: "0", bottom: "0", height: "96px", background: "#000", transformOrigin: "50% 100%" });

    // text block (start side, lower half)
    const block = VK.div(X.root, { position: "absolute", [X.start]: "140px", bottom: "230px", width: "1180px" });
    const kick = VK.eyebrow(X, block, `${s.kicker || X.label("Chapter", "فصل")} ${VK.digits(String(n), X.dir)}`, { fontSize: X.fa ? "38px" : "32px" });
    const tbox = VK.div(block, { marginTop: "26px", font: `900 ${X.fa ? 116 : 112}px/1.12 ${X.display}`, color: "#fff", textShadow: "0 12px 50px rgba(0,0,0,.55)" }, "t-hero");
    const words = VK.words(X, tbox, s.title || "", { gap: "0.26em" });
    // mask each word: outer clips, inner rises
    words.forEach((w) => {
      const inner = document.createElement("span"); inner.innerHTML = w.el.innerHTML; w.el.innerHTML = "";
      Object.assign(inner.style, { display: "inline-block" });
      w.el.appendChild(inner); w.el.style.overflow = "hidden"; w.el.style.verticalAlign = "top"; w.el.style.paddingBottom = "0.08em";
      w.inner = inner;
    });
    VK.fit(tbox, { maxW: 1180, maxH: 290, min: 64 });
    let sub = null;
    if (s.subtitle) { sub = VK.div(block, { marginTop: "22px", font: `500 ${X.fa ? 40 : 38}px/1.45 ${X.font}`, color: "rgba(248,250,252,.82)", maxWidth: "1100px" }, "t-body"); VK.rich(sub, s.subtitle); }

    // progress segments
    const prog = VK.div(X.root, { position: "absolute", [X.start]: "140px", bottom: "150px", display: "flex", gap: "12px", alignItems: "center" });
    const segs = Array.from({ length: total }, (_, i) => {
      const sg = VK.div(prog, { width: Math.max(46, Math.min(120, 720 / total)) + "px", height: "10px", borderRadius: "5px", background: "rgba(255,255,255,.18)", overflow: "hidden" });
      const fill = VK.div(sg, { width: "100%", height: "100%", background: i < n - 1 ? "rgba(255,255,255,.75)" : X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
      return { sg, fill, i };
    });
    const plbl = VK.div(prog, { font: `800 28px/1 ${X.font}`, color: X.muted, marginInlineStart: "18px" });
    plbl.textContent = `${VK.digits(String(n), X.dir)} / ${VK.digits(String(total), X.dir)}`;

    const tw0 = 0.62, step = 0.085;
    const tWords = words.map((w, i) => tw0 + i * step);
    const tEnd = (tWords[tWords.length - 1] || tw0) + 0.5;
    X.cue(0.05, "whoosh-silk", "letterbox");
    X.cue(tEnd - 0.3, "boom", "chapter title lands");
    X.hold(Math.max(X.clock.end + 0.3, tEnd + 1.6));

    X.seek((t) => {
      plate.update(t);
      const lb = VK.tw(t, 0, 0.6, "outQuint");
      lbT.style.transform = `scaleY(${lb.toFixed(3)})`; lbB.style.transform = `scaleY(${lb.toFixed(3)})`;
      const nu = VK.tw(t, 0.1, 1.4, "outQuint");
      num.style.opacity = (0.55 * E.smooth((t - 0.1) / 0.5)).toFixed(3);
      num.style.transform = `translate3d(${(X.sign * (-40 + 40 * nu) - X.sign * t * 6).toFixed(1)}px,${((1 - nu) * 60).toFixed(1)}px,0) scale(${(1.12 - 0.12 * nu).toFixed(4)})`;
      // the numeral fills with colour as a wipe after the title has landed
      numFill.style.transform = num.style.transform;
      numFill.style.opacity = (0.16 * E.smooth((t - tEnd) / 0.6)).toFixed(3);
      kick.update(t, 0.38);
      words.forEach((w, i) => {
        const u = VK.tw(t, tWords[i], 0.7, "outExpo");
        w.inner.style.transform = `translate3d(0,${((1 - u) * 105).toFixed(1)}%,0)`;
        w.el.style.opacity = t >= tWords[i] ? "1" : "0";
      });
      if (sub) VK.rise(sub, t, tEnd - 0.15, { dist: 22, dur: 0.7, blur: 6 });
      prog.style.opacity = E.smooth((t - tEnd) / 0.4).toFixed(3);
      segs.forEach((g) => {
        const k = g.i < n - 1 ? VK.tw(t, tEnd + g.i * 0.06, 0.4, "outQuint") : g.i === n - 1 ? VK.tw(t, tEnd + 0.35, 1.1, "inOutCubic") * 0.999 : 0;
        g.fill.style.transform = `scaleX(${k.toFixed(3)})`;
      });
    });
  },
});
