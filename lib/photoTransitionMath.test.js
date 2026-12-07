import test from "node:test";
import assert from "node:assert/strict";
import { computeContinuousShotStates } from "./photoTransitionMath.js";

test("computeContinuousShotStates guarantees zero jump in scale, x, y, and opacity across every transition seam", () => {
  const count = 4;
  const segDur = 4.0;
  const xDur = 1.0;

  // Starts cleanly at t=0 on shot 0 at full opacity (no fade from black or last photo)
  const atZero = computeContinuousShotStates({ t: 0, count, segDur, xDur });
  assert.equal(atZero.activeShotIdx, 0);
  assert.equal(atZero.layers[0].opacity, 1);
  assert.equal(atZero.layers[3].opacity, 0);

  // Check every seam k = 1..8 (including wrap-around from shot 3 -> shot 0!)
  for (let k = 1; k <= 8; k += 1) {
    const seamT = k * segDur;
    const before = computeContinuousShotStates({ t: seamT - 0.001, count, segDur, xDur });
    const after = computeContinuousShotStates({ t: seamT + 0.001, count, segDur, xDur });

    const arrivingIdx = k % count;
    const layerBefore = before.layers[arrivingIdx];
    const layerAfter = after.layers[arrivingIdx];

    // Before seam: arriving shot is on top at ~1.0 opacity; after seam: it is active at 1.0 opacity
    assert.ok(layerBefore.opacity > 0.999, `Seam ${k}: incoming opacity should reach ~1 before seam`);
    assert.equal(layerAfter.opacity, 1, `Seam ${k}: active opacity must be 1 after seam`);

    // Zero jump in scale, x, y across the seam
    assert.ok(Math.abs(layerBefore.scale - layerAfter.scale) < 0.0005, `Seam ${k}: scale jumped (${layerBefore.scale} -> ${layerAfter.scale})`);
    assert.ok(Math.abs(layerBefore.x - layerAfter.x) < 0.005, `Seam ${k}: x jumped (${layerBefore.x} -> ${layerAfter.x})`);
    assert.ok(Math.abs(layerBefore.y - layerAfter.y) < 0.005, `Seam ${k}: y jumped (${layerBefore.y} -> ${layerAfter.y})`);

    // Zoom strictly capped <= 1.05
    assert.ok(layerBefore.scale <= 1.05 && layerAfter.scale <= 1.05);
  }

  // Mid-crossfade must keep underlying shot at opacity 1 (zero dip to black)
  const midFade = computeContinuousShotStates({ t: segDur - xDur / 2, count, segDur, xDur });
  assert.equal(midFade.layers[0].opacity, 1);
  assert.ok(midFade.layers[1].opacity > 0.45 && midFade.layers[1].opacity < 0.55);
  assert.equal(midFade.layers[0].zIndex, 2);
  assert.equal(midFade.layers[1].zIndex, 3);
});
