/* Broadcast Graphite — Apple Keynote / Tech Review Matte Charcoal + Coral Crimson & Titanium */
(function () {
  const colors = {
    bg: "#101114", bg2: "#191B20",
    surface: "#1E2026",
    text: "#F9FAFB", body: "#E5E7EB", muted: "#9CA3AF",
    accent: "#FB7185",
    danger: "#EF4444",
    dangerText: "#FCA5A5", dangerBadge: "rgba(239,68,68,.2)", accentBadge: "rgba(251,113,133,.18)",
    good: "#22C55E",
    card: "rgba(27, 29, 35, 0.90)", cardBorder: "rgba(255, 255, 255, 0.11)", grid: "#282B34", axis: "#6B7280",
    bubbleIn: "#23262F", bubbleOut: "#15362E", bubbleRed: "#451A1E",
    glow: "#F43F5E",
    series: ["#FB7185", "#F8FAFC", "#38BDF8", "#FBBF24", "#34D399"],
    isDark: true
  };
  Stage.defineTheme({
    name: "broadcast-graphite",
    label: "گرافیت تکنولوژی (مرجانی و تیتانیوم)",
    tokens: colors,
    colors,
    type: {
      number:  { size: 204, weight: 900, lh: 1.04 },
      hero:    { size: 80,  weight: 900, lh: 1.24 },
      h1:      { size: 54,  weight: 800, lh: 1.3 },
      h2:      { size: 42,  weight: 700, lh: 1.34 },
      body:    { size: 34,  weight: 400, lh: 1.64 },
      quote:   { size: 44,  weight: 700, lh: 1.48 },
      eyebrow: { size: 29,  weight: 700, lh: 1.28 },
      caption: { size: 24,  weight: 400, lh: 1.4 },
      value:   { size: 64,  weight: 900, lh: 1.1 },
      label:   { size: 32,  weight: 700, lh: 1.35 },
      axis:    { size: 26,  weight: 400, lh: 1.2 }
    },
    ease: {
      power4: [0.16, 1, 0.3, 1],
      power3: [0.22, 1, 0.36, 1],
      back: "back.out(1.25)",
      editorial: [0.16, 1, 0.3, 1],
      snappy: [0.12, 1, 0.25, 1],
      spring: "back.out(1.42)",
      expo: [0.19, 1, 0.22, 1]
    },
    motion: {
      eyebrow: { delay: 0.04, dur: 0.34, y: 12, ease: "snappy" },
      title:   { delay: 0.10, dur: 0.50, y: 24, ease: "expo" },
      body:    { delay: 0.20, dur: 0.44, x: 20, stagger: 0.08, ease: "power4" },
      card:    { delay: 0.20, dur: 0.48, y: 24, scale: 0.96, stagger: 0.09, ease: "expo" },
      bubble:  { delay: 0.22, dur: 0.38, y: 14, scale: 0.88, stagger: 0.18, ease: "back" },
      badge:   { delay: 0.26, dur: 0.36, scale: 0.82, ease: "back" },
      image:   { delay: 0.05, dur: 0.58, scale: 0.97, ease: "expo" },
      number:  { delay: 0.18, dur: 1.05, scale: 0.92, ease: "power3" },
      note:    { delay: 0.48, dur: 0.40, y: 10, ease: "power4" },
      axes:    { delay: 0.00, dur: 0.28, ease: "power3" },
      bar:     { delay: 0.22, dur: 0.58, stagger: 0.07, ease: "power3" },
      line:    { delay: 0.26, dur: 1.12, stagger: 0.14, ease: "power3" }
    },
    kenburns: { period: 22, scale: 0.042, x: -14 },
    glow: { opacity: [0.08, 0.15], move: 24, period: 12, x: 0.84, y: 0.12, size: 1.2 },
    fx: {
      variants: ["slide", "mask", "rise", "scale", "blur"],
      motions: { breathe: 3, "zoom-out": 2, "pan-left": 2, depth: 2 },
      grain: true, dust: false, leak: "random", accent: "random"
    },
    clip: { fade: 0.28, hold: 2.4, min: 6 },
    layout: { margin: 80, top: 64, bottom: 64, radius: 20, badgeRadius: 10, cam: [24, 740, 584, 1055], scamLeft: 650 }
  });
})();
