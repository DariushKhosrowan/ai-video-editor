/**
 * Presenter visibility ("hide me") — one global switch for the whole presentation.
 * Pure ES module, zero DOM: used by the Node server (Project, OBS export) and served to the
 * OBS console / studio deck as /shared/presenter.js. Same rule as khordegir/presenter.py and
 * Stage.presenterLayout in stage/core.js:
 *   presenter: hidden  -> SCAM (slide + camera box) and CAM (camera only) become SLIDE (full-frame),
 *                         no webcam layer / PiP / split screen; narration (say) is untouched.
 *   presenter: visible -> current behaviour (default when the key is missing).
 */

export const PRESENTER_VISIBLE = "visible";
export const PRESENTER_HIDDEN = "hidden";
export const PRESENTER_VALUES = [PRESENTER_VISIBLE, PRESENTER_HIDDEN];

const HIDDEN_WORDS = new Set([
  "hidden", "hide", "hide-me", "hide_me", "off", "none", "no", "false", "0",
  "voice", "voice-only", "voiceover", "voice-over", "audio", "audio-only",
  "مخفی", "بدون-من", "بدون من", "پنهان",
]);
const VISIBLE_WORDS = new Set(["visible", "show", "on", "yes", "true", "1", "camera", "cam", "نمایش", "با-من"]);

export function normalizePresenter(value, fallback = PRESENTER_VISIBLE) {
  if (value === undefined || value === null || value === "") return fallback;
  if (typeof value === "boolean") return value ? PRESENTER_VISIBLE : PRESENTER_HIDDEN;
  if (typeof value === "object") {
    if ("visible" in value) return normalizePresenter(Boolean(value.visible), fallback);
    return normalizePresenter(value.mode, fallback);
  }
  const key = String(value).trim().toLowerCase();
  if (HIDDEN_WORDS.has(key)) return PRESENTER_HIDDEN;
  if (VISIBLE_WORDS.has(key)) return PRESENTER_VISIBLE;
  return fallback;
}

export function isPresenterHidden(value) {
  return normalizePresenter(value) === PRESENTER_HIDDEN;
}

/** Layout actually used for a step/slide once the presenter switch is applied. */
export function effectiveLayout(layout, presenter) {
  const lay = String(layout || "SLIDE").trim().toUpperCase() || "SLIDE";
  if (isPresenterHidden(presenter) && (lay === "SCAM" || lay === "CAM")) return "SLIDE";
  return lay;
}

function firstSentence(text, limit = 90) {
  const clean = String(text || "").replace(/\(pause\)/gi, "").replace(/\s+/g, " ").trim();
  if (!clean) return "";
  const m = clean.match(/^(.+?[.!?…])(\s|$)/);
  let sent = m ? m[1] : clean;
  if (sent.length > limit) sent = `${sent.slice(0, limit).replace(/\s+\S*$/, "").replace(/[,;:]$/, "")}…`;
  return sent;
}

/** Full-frame visual for a camera-only step when the presenter is hidden. */
export function cameraFallbackSlide(slide = {}) {
  const text = String(slide.hidden_text || "").trim() || firstSentence(slide.say);
  const fb = { template: "kinetic_text", text: text || "…", align: "center" };
  if (slide.hidden_eyebrow || slide.eyebrow) fb.eyebrow = slide.hidden_eyebrow || slide.eyebrow;
  if (slide.hidden_image) fb.image = slide.hidden_image;
  return fb;
}

/**
 * Apply the switch to one raw slide (before template normalisation). Returns a NEW object.
 * Keeps the authored layout in `_layout_authored` so the editor can restore it.
 */
export function applyPresenterToSlide(rawSlide, presenter) {
  const s = JSON.parse(JSON.stringify(rawSlide || {}));
  const mode = normalizePresenter(s.presenter, normalizePresenter(presenter));
  const authored = String(s.layout || "").trim().toUpperCase();
  s.presenter = mode;
  if (authored) s._layout_authored = authored;
  if (mode !== PRESENTER_HIDDEN) return s;
  const tpl = String(s.template || s.type || "").trim();
  const camOnly = tpl === "cam" || tpl === "camera" || (authored === "CAM" && !tpl);
  let out = s;
  if (camOnly) {
    const keep = {};
    for (const [k, v] of Object.entries(s)) {
      if (k.startsWith("_") || ["say", "act", "duration", "steps", "seed", "transition", "presenter", "time", "zoom"].includes(k)) keep[k] = v;
    }
    out = { ...keep, ...cameraFallbackSlide(s), _presenter_fallback: true };
  }
  out.layout = "SLIDE";
  if (Array.isArray(out.steps)) {
    out.steps = out.steps.map((st) => (st && typeof st === "object" && st.layout
      ? { ...st, layout: effectiveLayout(st.layout, PRESENTER_HIDDEN) }
      : st));
  }
  return out;
}

/** For the live console: pick the presenter mode (session override wins over project). */
export function resolvePresenter(projectValue, sessionOverride = null) {
  if (sessionOverride !== null && sessionOverride !== undefined && sessionOverride !== "") {
    return normalizePresenter(sessionOverride);
  }
  return normalizePresenter(projectValue);
}
