/**
 * Pure deterministic photo crossfade & Ken Burns motion math.
 *
 * Guarantees:
 * 1. Zero dip to black: active shot stays at opacity 1 (zIndex 2) while incoming shot
 *    dissolves in smoothly from 0 -> 1 on top (zIndex 3) during the last xDur seconds.
 * 2. Zero zoom/pan jump across any transition seam (t = k * segDur):
 *    Each visible photo advances along a continuous local age `ageSec` from 0 (start of fade-in)
 *    through `xDur` (becomes activeIdx) to `xDur + segDur` (fully replaced by next shot).
 * 3. Zoom strictly capped <= 1.05.
 */

export const DEFAULT_KB_VECTORS = [
  { s0: 1.006, s1: 1.044, x0: -0.55, x1: 0.55, y0: -0.25, y1: 0.25 },
  { s0: 1.044, s1: 1.006, x0: 0.55,  x1: -0.55, y0: 0.25,  y1: -0.25 },
  { s0: 1.008, s1: 1.045, x0: -0.45, x1: 0.50, y0: 0.25,  y1: -0.25 },
  { s0: 1.043, s1: 1.007, x0: 0.50,  x1: -0.45, y0: -0.25, y1: 0.25 },
];

export function capZoom(scale) {
  return Math.max(1.0, Math.min(1.05, Number(scale) || 1.0));
}

export function computeContinuousShotStates({
  t,
  count,
  segDur,
  xDur,
  vectors = DEFAULT_KB_VECTORS,
}) {
  const numT = Math.max(0, Number(t) || 0);
  const safeCount = Math.max(1, Math.floor(Number(count) || 1));
  const safeSegDur = Math.max(0.5, Number(segDur) || 4);
  const safeXDur = Math.min(safeSegDur * 0.45, Math.max(0.2, Number(xDur) || 0.8));

  if (safeCount === 1) {
    const kb = vectors[0];
    const wave = 0.5 - 0.5 * Math.cos((numT / safeSegDur) * Math.PI);
    const scale = capZoom(kb.s0 + (kb.s1 - kb.s0) * wave);
    const x = kb.x0 + (kb.x1 - kb.x0) * wave;
    const y = kb.y0 + (kb.y1 - kb.y0) * wave;
    return {
      activeShotIdx: 0,
      nextShotIdx: 0,
      isCrossfading: false,
      fadeAlpha: 0,
      layers: [{ idx: 0, opacity: 1, zIndex: 2, visible: true, scale, x, y }],
    };
  }

  const cycleIndex = Math.floor(numT / safeSegDur);
  const activeShotIdx = cycleIndex % safeCount;
  const nextShotIdx = (cycleIndex + 1) % safeCount;
  const timeInShot = numT - cycleIndex * safeSegDur;
  const crossfadeStart = safeSegDur - safeXDur;
  const isCrossfading = timeInShot >= crossfadeStart;
  const fadeP = isCrossfading
    ? Math.min(1, Math.max(0, (timeInShot - crossfadeStart) / safeXDur))
    : 0;
  const fadeAlpha = 0.5 - 0.5 * Math.cos(fadeP * Math.PI);

  const lifeDur = safeSegDur + safeXDur;

  const evalShotTransform = (shotCycle, ageSec) => {
    const kb = vectors[shotCycle % vectors.length];
    const p = Math.min(1, Math.max(0, ageSec / lifeDur));
    return {
      scale: capZoom(kb.s0 + (kb.s1 - kb.s0) * p),
      x: kb.x0 + (kb.x1 - kb.x0) * p,
      y: kb.y0 + (kb.y1 - kb.y0) * p,
    };
  };

  const activeAge = cycleIndex === 0 ? timeInShot : (safeXDur + timeInShot);
  const nextAge = isCrossfading ? (timeInShot - crossfadeStart) : 0;

  const layers = [];
  for (let idx = 0; idx < safeCount; idx += 1) {
    if (idx === activeShotIdx) {
      const tf = evalShotTransform(cycleIndex, activeAge);
      layers.push({
        idx,
        opacity: 1,
        zIndex: 2,
        visible: true,
        ...tf,
      });
    } else if (idx === nextShotIdx && isCrossfading) {
      const tf = evalShotTransform(cycleIndex + 1, nextAge);
      layers.push({
        idx,
        opacity: fadeAlpha,
        zIndex: 3,
        visible: true,
        ...tf,
      });
    } else {
      layers.push({
        idx,
        opacity: 0,
        zIndex: 1,
        visible: false,
        scale: 1.006,
        x: 0,
        y: 0,
      });
    }
  }

  return {
    activeShotIdx,
    nextShotIdx,
    isCrossfading,
    fadeAlpha,
    layers,
  };
}
