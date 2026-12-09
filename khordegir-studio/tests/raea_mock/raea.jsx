// Minimal stand-in for the `raea` package — ONLY for Khordegir's tests: it lets the exported edit.tsx be bundled and
// its React tree rendered at any frame in Chromium, so the composition logic (timing, transitions, layouts) is
// checked without a GPU or a RAEA install. It is not RAEA and draws nothing RAEA-specific.
import React, { createContext, useContext } from "react";
const Frame = createContext(0);
export const useCurrentFrame = () => useContext(Frame);
export const useVideoConfig = () => ({ fps: 30, width: 1920, height: 1080, durationInFrames: 1 });
const ease = {
  linear: (t) => t, exp: (t) => (t <= 0 ? 0 : Math.pow(2, 10 * t - 10)), cubic: (t) => t * t * t,
  in: (f) => f, out: (f) => (t) => 1 - f(1 - t), inOut: (f) => (t) => (t < 0.5 ? f(2 * t) / 2 : 1 - f(2 * (1 - t)) / 2),
};
export const Easing = ease;
export function interpolate(x, inR, outR, o = {}) {
  let i = 0; while (i < inR.length - 2 && x > inR[i + 1]) i += 1;
  let t = (x - inR[i]) / (inR[i + 1] - inR[i] || 1);
  if (o.extrapolateLeft === "clamp" && t < 0) t = 0;
  if (o.extrapolateRight === "clamp" && t > 1) t = 1;
  if (o.easing) t = o.easing(t);
  return outR[i] + (outR[i + 1] - outR[i]) * t;
}
export function spring({ frame, fps = 30, config = {} }) {
  if (frame <= 0) return 0;
  const k = config.stiffness || 100, c = config.damping || 10, m = 1, w = Math.sqrt(k / m), z = c / (2 * Math.sqrt(k * m)), t = frame / fps;
  if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
  const wd = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t));
}
export const AbsoluteFill = ({ style, children }) => <div style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, display: "flex", flexDirection: "column", ...style }}>{children}</div>;
export const Img = (p) => <img {...p} />;
export const staticFile = (p) => `public/${p}`;
let ROOT = null;
export const registerRoot = (r) => { ROOT = r; };
export const getRoot = () => ROOT;
export const Composition = () => null;
function Seq({ from, dur, children }) {
  const f = useContext(Frame);
  if (f < from || f >= from + dur) return null;
  return <Frame.Provider value={f - from}><AbsoluteFill>{children}</AbsoluteFill></Frame.Provider>;
}
export function Series({ children }) {
  let at = 0; const out = [];
  React.Children.toArray(children).forEach((ch, i) => { const off = ch.props.offset || 0; const from = at + off; out.push(<Seq key={i} from={from} dur={ch.props.durationInFrames}>{ch.props.children}</Seq>); at = from + ch.props.durationInFrames; });
  return <>{out}</>;
}
Series.Sequence = () => null;
export const renderAt = (Comp, f) => <Frame.Provider value={f}><Comp /></Frame.Provider>;
