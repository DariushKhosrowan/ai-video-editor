/* Sage Botanical — Calm Documentary Deep Forest Slate + Warm Sand + Emerald Mint */
(function () {
  const colors = {
    bg: "#0B1614", bg2: "#122320",
    surface: "#152A26",
    text: "#F5F2EA", body: "#DED8CA", muted: "#8DA89F",
    accent: "#34D399",
    danger: "#F87171",
    dangerText: "#FCA5A5", dangerBadge: "rgba(248,113,113,.18)", accentBadge: "rgba(52,211,153,.16)",
    good: "#34D399",
    card: "rgba(21, 42, 38, 0.88)", cardBorder: "rgba(167, 243, 208, 0.16)", grid: "#1F3B35", axis: "#6B8E85",
    bubbleIn: "#18332E", bubbleOut: "#1E4639", bubbleRed: "#451E22",
    glow: "#10B981",
    series: ["#34D399", "#FCD34D", "#60A5FA", "#F87171", "#F5F2EA"],
    isDark: true
  };
  Stage.defineTheme({
    name: "sage-botanical",
    label: "جنگل زمردی آرام (مستند و داستان‌گویی)",
    tokens: colors,
    colors,
    type: {
      number:  { size: 196, weight: 900, lh: 1.05 },
      hero:    { size: 78,  weight: 900, lh: 1.26 },
      h1:      { size: 54,  weight: 700, lh: 1.32 },
      h2:      { size: 42,  weight: 700, lh: 1.35 },
      body:    { size: 34,  weight: 400, lh: 1.66 },
      quote:   { size: 44,  weight: 700, lh: 1.5 },
      eyebrow: { size: 30,  weight: 700, lh: 1.3 },
      caption: { size: 24,  weight: 400, lh: 1.4 },
      value:   { size: 64,  weight: 900, lh: 1.1 },
      label:   { size: 32,  weight: 700, lh: 1.35 },
      axis:    { size: 26,  weight: 400, lh: 1.2 }
    },
    ease: {
      power4: [0.16, 1, 0.3, 1],
      power3: [0.22, 1, 0.36, 1],
      back: "back.out(1.18)",
      editorial: [0.25, 1, 0.35, 1],
      snappy: [0.16, 1, 0.3, 1],
      spring: "back.out(1.3)",
      expo: [0.19, 1, 0.22, 1]
    },
    motion: {
      eyebrow: { delay: 0.06, dur: 0.42, y: 12, ease: "editorial" },
      title:   { delay: 0.14, dur: 0.62, y: 24, ease: "editorial" },
      body:    { delay: 0.24, dur: 0.52, x: 20, stagger: 0.10, ease: "power3" },
      card:    { delay: 0.24, dur: 0.56, y: 26, scale: 0.965, stagger: 0.11, ease: "editorial" },
      bubble:  { delay: 0.26, dur: 0.44, y: 14, scale: 0.9, stagger: 0.20, ease: "back" },
      badge:   { delay: 0.32, dur: 0.42, scale: 0.86, ease: "back" },
      image:   { delay: 0.06, dur: 0.72, scale: 0.97, ease: "editorial" },
      number:  { delay: 0.22, dur: 1.20, scale: 0.92, ease: "power3" },
      note:    { delay: 0.56, dur: 0.46, y: 10, ease: "power3" },
      axes:    { delay: 0.00, dur: 0.32, ease: "power3" },
      bar:     { delay: 0.26, dur: 0.70, stagger: 0.09, ease: "power3" },
      line:    { delay: 0.32, dur: 1.26, stagger: 0.16, ease: "power3" }
    },
    kenburns: { period: 26, scale: 0.038, x: -10 },
    glow: { opacity: [0.08, 0.15], move: 24, period: 14, x: 0.80, y: 0.14, size: 1.2 },
    fx: {
      variants: ["rise", "blur", "mask", "scale"],
      motions: { breathe: 4, "gentle-drift": 3, "zoom-out": 1, depth: 2 },
      grain: true, dust: "random", leak: false, accent: "underline"
    },
    clip: { fade: 0.35, hold: 2.6, min: 6 },
    layout: { margin: 80, top: 64, bottom: 64, radius: 18, badgeRadius: 10, cam: [24, 740, 584, 1055], scamLeft: 650 }
  });
})();
