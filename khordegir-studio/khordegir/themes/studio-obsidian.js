/* Studio Obsidian — Ultra-clean Linear/Vercel dark surface + Electric Indigo & Cyan */
(function () {
  const colors = {
    bg: "#07090F", bg2: "#0E1320",
    surface: "#121827",
    text: "#F8FAFC", body: "#DCE4F2", muted: "#8E9BB0",
    accent: "#22D3EE",
    danger: "#FB7185",
    dangerText: "#FDA4AF", dangerBadge: "rgba(251,113,133,.18)", accentBadge: "rgba(34,211,238,.16)",
    good: "#34D399",
    card: "rgba(18, 24, 39, 0.86)", cardBorder: "rgba(148, 163, 184, 0.18)", grid: "#1E263A", axis: "#64748B",
    bubbleIn: "#182034", bubbleOut: "#11323B", bubbleRed: "#3B1722",
    glow: "#6366F1",
    series: ["#22D3EE", "#818CF8", "#34D399", "#FB7185", "#FBBF24"],
    isDark: true
  };
  Stage.defineTheme({
    name: "studio-obsidian",
    label: "استودیو ابسیدین مدرن (نیلی و فیروزه‌ای)",
    tokens: colors,
    colors,
    type: {
      number:  { size: 196, weight: 900, lh: 1.05 },
      hero:    { size: 78,  weight: 900, lh: 1.24 },
      h1:      { size: 54,  weight: 800, lh: 1.3 },
      h2:      { size: 42,  weight: 700, lh: 1.35 },
      body:    { size: 34,  weight: 400, lh: 1.65 },
      quote:   { size: 44,  weight: 700, lh: 1.48 },
      eyebrow: { size: 28,  weight: 700, lh: 1.3 },
      caption: { size: 24,  weight: 400, lh: 1.4 },
      value:   { size: 64,  weight: 900, lh: 1.1 },
      label:   { size: 32,  weight: 700, lh: 1.35 },
      axis:    { size: 26,  weight: 400, lh: 1.2 }
    },
    ease: {
      power4: [0.16, 1, 0.3, 1],
      power3: [0.22, 1, 0.36, 1],
      back: "back.out(1.22)",
      editorial: [0.19, 1, 0.22, 1],
      snappy: [0.14, 1, 0.28, 1],
      spring: "back.out(1.38)",
      expo: [0.19, 1, 0.22, 1]
    },
    motion: {
      eyebrow: { delay: 0.05, dur: 0.38, y: 12, ease: "expo" },
      title:   { delay: 0.12, dur: 0.56, y: 24, ease: "expo" },
      body:    { delay: 0.22, dur: 0.48, x: 20, stagger: 0.08, ease: "power4" },
      card:    { delay: 0.22, dur: 0.50, y: 24, scale: 0.965, stagger: 0.09, ease: "expo" },
      bubble:  { delay: 0.25, dur: 0.40, y: 14, scale: 0.9, stagger: 0.18, ease: "back" },
      badge:   { delay: 0.28, dur: 0.38, scale: 0.84, ease: "back" },
      image:   { delay: 0.06, dur: 0.64, scale: 0.975, ease: "expo" },
      number:  { delay: 0.20, dur: 1.12, scale: 0.92, ease: "power3" },
      note:    { delay: 0.50, dur: 0.44, y: 10, ease: "power4" },
      axes:    { delay: 0.00, dur: 0.30, ease: "power3" },
      bar:     { delay: 0.24, dur: 0.64, stagger: 0.08, ease: "power3" },
      line:    { delay: 0.28, dur: 1.18, stagger: 0.14, ease: "power3" }
    },
    kenburns: { period: 24, scale: 0.04, x: -12 },
    glow: { opacity: [0.09, 0.16], move: 28, period: 13, x: 0.78, y: 0.14, size: 1.25 },
    fx: {
      variants: ["rise", "mask", "blur", "slide", "scale"],
      motions: { breathe: 3, "gentle-drift": 2, "zoom-out": 2, depth: 2 },
      grain: true, dust: "random", leak: false, accent: "underline"
    },
    clip: { fade: 0.3, hold: 2.5, min: 6 },
    layout: { margin: 80, top: 64, bottom: 64, radius: 18, badgeRadius: 10, cam: [24, 740, 584, 1055], scamLeft: 650 }
  });
})();
