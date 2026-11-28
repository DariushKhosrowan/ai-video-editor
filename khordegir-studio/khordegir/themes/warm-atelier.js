/* Warm Atelier — Kinfolk/Swiss Modern Daylight Ivory + Espresso Ink + Terracotta Copper */
(function () {
  const colors = {
    bg: "#FAF6EF", bg2: "#F1EAE0",
    surface: "#FFFDF9",
    text: "#1B1612", body: "#3C322A", muted: "#786B5E",
    accent: "#C2410C",
    danger: "#B91C1C",
    dangerText: "#991B1B", dangerBadge: "rgba(185,28,28,.12)", accentBadge: "rgba(194,65,12,.12)",
    good: "#15803D",
    card: "rgba(255, 253, 249, 0.94)", cardBorder: "rgba(27, 22, 18, 0.13)", grid: "#E4DCCF", axis: "#786B5E",
    bubbleIn: "#F2ECE3", bubbleOut: "#E4EFE7", bubbleRed: "#FBE9E7",
    glow: "#D97706",
    series: ["#C2410C", "#1E3A8A", "#15803D", "#786B5E", "#B45309"],
    isDark: false
  };
  Stage.defineTheme({
    name: "warm-atelier",
    label: "آتلیه گرم روشن (عاجی و سفال)",
    tokens: colors,
    colors,
    type: {
      number:  { size: 196, weight: 900, lh: 1.05 },
      hero:    { size: 78,  weight: 900, lh: 1.26 },
      h1:      { size: 54,  weight: 800, lh: 1.32 },
      h2:      { size: 42,  weight: 700, lh: 1.35 },
      body:    { size: 34,  weight: 400, lh: 1.66 },
      quote:   { size: 44,  weight: 700, lh: 1.5 },
      eyebrow: { size: 29,  weight: 700, lh: 1.3 },
      caption: { size: 24,  weight: 400, lh: 1.4 },
      value:   { size: 64,  weight: 900, lh: 1.1 },
      label:   { size: 32,  weight: 700, lh: 1.35 },
      axis:    { size: 26,  weight: 400, lh: 1.2 }
    },
    ease: {
      power4: [0.16, 1, 0.3, 1],
      power3: [0.22, 1, 0.36, 1],
      back: "back.out(1.18)",
      editorial: [0.22, 1, 0.36, 1],
      snappy: [0.16, 1, 0.3, 1],
      spring: "back.out(1.32)",
      expo: [0.19, 1, 0.22, 1]
    },
    motion: {
      eyebrow: { delay: 0.06, dur: 0.42, y: 12, ease: "editorial" },
      title:   { delay: 0.14, dur: 0.60, y: 22, ease: "editorial" },
      body:    { delay: 0.24, dur: 0.50, x: 18, stagger: 0.10, ease: "power3" },
      card:    { delay: 0.24, dur: 0.55, y: 24, scale: 0.97, stagger: 0.11, ease: "editorial" },
      bubble:  { delay: 0.26, dur: 0.42, y: 12, scale: 0.90, stagger: 0.20, ease: "back" },
      badge:   { delay: 0.30, dur: 0.40, scale: 0.86, ease: "back" },
      image:   { delay: 0.08, dur: 0.68, scale: 0.975, ease: "editorial" },
      number:  { delay: 0.22, dur: 1.18, scale: 0.93, ease: "power3" },
      note:    { delay: 0.55, dur: 0.45, y: 10, ease: "power3" },
      axes:    { delay: 0.00, dur: 0.32, ease: "power3" },
      bar:     { delay: 0.26, dur: 0.68, stagger: 0.09, ease: "power3" },
      line:    { delay: 0.30, dur: 1.24, stagger: 0.16, ease: "power3" }
    },
    kenburns: { period: 26, scale: 0.036, x: -10 },
    glow: { opacity: [0.05, 0.10], move: 20, period: 14, x: 0.82, y: 0.14, size: 1.1 },
    fx: {
      variants: ["rise", "mask", "slide", "scale"],
      motions: { breathe: 3, "gentle-drift": 3, "zoom-out": 1, depth: 2 },
      grain: true, dust: false, leak: false, accent: "underline"
    },
    clip: { fade: 0.34, hold: 2.6, min: 6 },
    layout: { margin: 84, top: 64, bottom: 64, radius: 18, badgeRadius: 10, cam: [24, 740, 584, 1055], scamLeft: 650 }
  });
})();
