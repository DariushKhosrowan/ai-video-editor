/* Mazda Living Atlas — optional historical-documentary visual profile.
   Derived from the current mazda-media theme contract. Adds semantic atlas tokens
   without changing the existing default theme, brand, motion APIs or old projects.
   Historical scene renderers are future work; this file is the selectable visual profile.
   The atlas* tokens are the contract's ATLAS_TOKENS (khordegir/history/contract.py); keep both in sync. */
(function () {
  const colors = {
    bg: "#0A0E15", bg2: "#131923", surface: "#141A25",
    text: "#F8F6F0", body: "#E7E2D6", muted: "#A39E92",
    accent: "#D4A52A",
    danger: "#EF4444", dangerText: "#F87171",
    dangerBadge: "rgba(239,68,68,.18)", accentBadge: "rgba(212,165,42,.16)",
    good: "#10B981",
    card: "#141A25", cardBorder: "#2C3546", grid: "#1F2733", axis: "#6B7280",
    bubbleIn: "#1F2733", bubbleOut: "#134E4A", bubbleRed: "rgba(127,29,29,.28)",
    glow: "#E0B43A",
    series: ["#D4A52A", "#38BDF8", "#EF4444", "#10B981", "#A78BFA"],
    isDark: true,

    /* Annotated Living Atlas semantic extension tokens. */
    atlasPaper: "#E9E1D2",
    atlasPaperDeep: "#D8CBB6",
    atlasPaperLight: "#F5F0E7",
    atlasInk: "#292923",
    atlasInkSoft: "#5D5A50",
    atlasRust: "#965447",
    atlasSea: "#607A83",
    atlasOlive: "#788064",
    atlasGold: "#B99A61",
    atlasNight: "#252A2A",
    atlasLine: "#8A8173",
    atlasGrid: "rgba(41,41,35,.12)",
    atlasUncertain: "#858174",
    atlasWater: "#CBD6D3",
    atlasLand: "#E9E1D2",
    atlasHighlight: "#D4A52A"
  };

  Stage.defineTheme({
    name: "mazda-living-atlas",
    label: "Mazda Podcast · Annotated Living Atlas",
    version: "1.0.0", // theme version: bump on any token/type/motion change (part of the history fingerprint)
    brand: {
      channel: "Mazda Podcast",
      handle: "@MazdaPodcast",
      logo: "../assets/logos/mazda-media-512.png",
      mark: "../assets/logos/mazda-media-256.png"
    },
    dir: "ltr",
    digits: "latin",
    motionPersonality: "editorial",
    tokens: colors,
    colors,
    type: {
      number:  { size: 190, weight: 900, lh: 1.04 },
      hero:    { size: 78,  weight: 900, lh: 1.18 },
      h1:      { size: 52,  weight: 800, lh: 1.24 },
      h2:      { size: 40,  weight: 700, lh: 1.30 },
      body:    { size: 32,  weight: 500, lh: 1.56 },
      quote:   { size: 44,  weight: 700, lh: 1.44 },
      eyebrow: { size: 24,  weight: 800, lh: 1.25 },
      caption: { size: 22,  weight: 500, lh: 1.38 },
      value:   { size: 60,  weight: 900, lh: 1.08 },
      label:   { size: 30,  weight: 700, lh: 1.32 },
      axis:    { size: 24,  weight: 500, lh: 1.20 }
    },
    ease: {
      power4: [0.16, 1, 0.3, 1],
      power3: [0.22, 1, 0.36, 1],
      back: "back.out(1.22)",
      editorial: [0.22, 1, 0.36, 1],
      vox: [0.19, 1, 0.22, 1],
      fluid: [0.25, 1, 0.35, 1],
      snappy: [0.16, 1, 0.3, 1],
      spring: "back.out(1.38)",
      expo: [0.19, 1, 0.22, 1]
    },
    motion: {
      eyebrow: { delay: 0.05, dur: 0.36, y: 12, ease: "vox" },
      title:   { delay: 0.12, dur: 0.56, y: 22, ease: "vox" },
      body:    { delay: 0.22, dur: 0.48, x: -20, stagger: 0.09, ease: "fluid" },
      card:    { delay: 0.22, dur: 0.52, y: 24, scale: 0.97, stagger: 0.10, ease: "vox" },
      bubble:  { delay: 0.24, dur: 0.40, y: 14, scale: 0.90, stagger: 0.18, ease: "back" },
      badge:   { delay: 0.28, dur: 0.38, scale: 0.85, ease: "back" },
      image:   { delay: 0.05, dur: 0.65, scale: 0.98, ease: "power4" },
      number:  { delay: 0.20, dur: 1.05, scale: 0.93, ease: "power3" },
      note:    { delay: 0.52, dur: 0.42, y: 10, ease: "fluid" },
      axes:    { delay: 0.00, dur: 0.30, ease: "power3" },
      bar:     { delay: 0.24, dur: 0.68, stagger: 0.10, ease: "power3" },
      line:    { delay: 0.28, dur: 1.15, stagger: 0.14, ease: "power3" }
    },
    kenburns: { period: 22, scale: 0.04, x: -12 },
    glow: { opacity: [0.08, 0.16], move: 24, period: 12, x: 0.78, y: 0.14, size: 1.18 },
    fx: {
      variants: ["rise", "mask", "slide", "blur", "scale"],
      motions: { "breathe": 3, "zoom-out": 2, "gentle-drift": 2, "depth": 1 },
      grain: true, dust: "random", leak: "random", accent: "line"
    },
    clip: { fade: 0.30, hold: 2.4, min: 6 },
    layout: { margin: 80, top: 64, bottom: 64, radius: 18, badgeRadius: 10, cam: [24, 740, 584, 1055], scamLeft: 650 }
  });
})();
