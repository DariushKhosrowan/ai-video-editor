/* rehook_card — "but here's the twist" re-hook before a new chapter (viral-v2): the photo pushes in under a light
   leak, a yellow tape strip with the kicker tears across, the open-loop question lands word by word on its spoken
   words, and a "next" chip with a progress arrow promises where the answer is. Calmer than but_wait (no glitch):
   use it at the END of a chapter, right before the next chapter_title.
   Fields: question*, kicker (default BUT HERE'S THE TWIST), next (e.g. "Next · Chapter 3: Eleven times"), image,
   at (word of say for the tape). Pure function of t. */
Stage.template({
  name: "rehook_card",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("rehook_card needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.question, s.kicker, s.next], name: "rehook_card" });
    const plate = VK.backdrop(X, s.image, { dim: 0.66, blur: 2, zoom: [1.02, 1.16], pan: [0, -24], dur: 8 });
    const leak = VK.div(X.root, { position: "absolute", top: "-200px", [X.end]: "-300px", width: "1100px", height: "1100px", borderRadius: "50%", background: "radial-gradient(circle, rgba(255,170,60,.55), rgba(255,90,40,.18) 40%, transparent 70%)", mixBlendMode: "screen", opacity: "0" });
    const tape = VK.div(X.root, { position: "absolute", top: "260px", [X.start]: "-40px", padding: "20px 70px 20px 150px", background: X.accent, color: "#0b0f17", font: `900 ${X.fa ? 50 : 46}px/1 ${X.display}`, letterSpacing: X.fa ? "0" : ".12em", textTransform: X.fa ? "none" : "uppercase", transform: "rotate(-2deg)", boxShadow: "0 18px 50px rgba(0,0,0,.5)", whiteSpace: "nowrap", clipPath: "polygon(0 0,100% 0,98% 50%,100% 100%,0 100%)" });
    VK.rich(tape, s.kicker || X.label("But here's the twist", "اما پیچش ماجرا"));
    const q = VK.div(X.root, { position: "absolute", top: "400px", [X.start]: "150px", [X.end]: "150px", font: `900 ${X.fa ? 88 : 84}px/1.15 ${X.display}`, color: "#fff", textShadow: "0 8px 50px rgba(0,0,0,.8)", textAlign: "start" }, "t-hero");
    const words = VK.words(X, q, s.question || "");
    VK.fit(q, { maxW: 1620, maxH: 330, min: 44 });
    const times = VK.wordTimes(X, words, 0.75, 0.13);
    let nx = null, bar = null;
    if (s.next) {
      nx = VK.div(X.root, { position: "absolute", bottom: "110px", [X.start]: "150px", display: "flex", alignItems: "center", gap: "22px", padding: "16px 30px", borderRadius: "999px", background: "rgba(8,12,20,.8)", border: "2px solid rgba(255,255,255,.18)", font: `800 34px/1 ${X.font}`, color: "#fff" });
      const ar = VK.div(nx, { color: X.accent, fontSize: "40px" }); ar.textContent = X.fa ? "←" : "→";
      VK.rich(VK.div(nx, {}, "", "span"), s.next);
      bar = VK.div(X.root, { position: "absolute", bottom: "80px", [X.start]: "150px", width: "520px", height: "6px", borderRadius: "3px", background: X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
    }
    const tT = Math.max(0.2, X.at(s.at, 0.3) || 0.3);
    const tLast = times.length ? times[times.length - 1] : 1;
    X.cue(0.05, "whoosh-silk", "leak"); X.cue(tT, "paper-tear", "tape"); X.cue(tLast + 0.3, "riser-cinematic", "next");
    X.hold(Math.max(X.clock.end + 0.4, tLast + 1.8));
    X.seek((t) => {
      plate.update(t);
      leak.style.opacity = (0.9 * E.smooth(t / 0.6) * (0.75 + 0.25 * Math.sin(t * 1.3))).toFixed(3);
      leak.style.transform = `translate3d(${(-60 * E.inOutCubic(VK.clamp(t / 6, 0, 1)) * X.sign).toFixed(1)}px,0,0)`;
      const tu = VK.tw(t, tT, 0.45, "outExpo");
      tape.style.opacity = t >= tT ? "1" : "0";
      tape.style.transform = `translate3d(${((1 - tu) * -900 * X.sign).toFixed(1)}px,0,0) rotate(-2deg)`;
      words.forEach((w, i) => { const u = VK.tw(t, times[i], 0.4, "outBack"); VK.set(w.el, { o: E.smooth((t - times[i]) / 0.15), y: (1 - u) * 36, s: 0.9 + 0.1 * u }); });
      if (nx) { VK.rise(nx, t, tLast + 0.3); bar.style.transform = `scaleX(${VK.tw(t, tLast + 0.45, 1.2, "inOutCubic").toFixed(3)})`; }
    });
  },
});
