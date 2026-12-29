"""Presenter visibility ("hide me") — one global switch for the whole presentation.

``presenter: hidden`` in video.yaml (or ``--presenter hidden`` on the CLI) removes the host's camera/self
from every slide and every OBS step:

* layouts ``SCAM`` (slide + camera box) and ``CAM`` (camera only) become ``SLIDE`` (full-frame visuals);
  templates then reflow to the full width because ``A.scam`` is false and the camera box is never reserved;
* camera-only steps (template ``cam`` or ``layout: CAM``) get a full-frame visual instead of the webcam:
  the slide's own fields if it has a real template, otherwise a ``kinetic_text`` card built from
  ``hidden_text`` (or the first sentence of ``say``);
* the narration (``say``) is untouched, so the teleprompter and voice recording work exactly the same.

``presenter: visible`` (the default, also used when the key is missing) keeps the current behaviour.
``presenter: corner | side | full`` (Presenter Studio, ``presenter_studio.py``) are visible too; the layout is kept in
``presenter_layout`` for the cutout engine.
Same rule is implemented in ``lib/presenter.js`` (Node server / OBS console) and ``stage/core.js`` (stage).
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional

VISIBLE = "visible"
HIDDEN = "hidden"
PRESENTER_VALUES = (VISIBLE, HIDDEN)

_HIDDEN_WORDS = {
    "hidden", "hide", "hide-me", "hide_me", "off", "none", "no", "false", "0",
    "voice", "voice-only", "voiceover", "voice-over", "audio", "audio-only",
    "مخفی", "بدون-من", "بدون من", "پنهان",
}
_VISIBLE_WORDS = {"visible", "show", "on", "yes", "true", "1", "camera", "cam", "نمایش", "با-من"}


def normalize_presenter(value: Any, default: str = VISIBLE) -> str:
    """Map any user spelling (bool, 'hide me', 'off', Persian) to 'visible' | 'hidden'."""
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return VISIBLE if value else HIDDEN
    if isinstance(value, dict):  # presenter: {visible: false} / {mode: hidden}
        if "visible" in value:
            return normalize_presenter(bool(value.get("visible")), default)
        return normalize_presenter(value.get("mode"), default)
    key = str(value).strip().lower()
    if key in _HIDDEN_WORDS:
        return HIDDEN
    if key in _VISIBLE_WORDS:
        return VISIBLE
    return default


def is_hidden(value: Any) -> bool:
    return normalize_presenter(value) == HIDDEN


def effective_layout(layout: Any, presenter: Any) -> str:
    """Layout actually used for a step/slide once the presenter switch is applied."""
    lay = str(layout or "SLIDE").strip().upper() or "SLIDE"
    if is_hidden(presenter) and lay in ("SCAM", "CAM"):
        return "SLIDE"
    return lay


def _first_sentence(text: str, limit: int = 90) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    clean = clean.replace("(pause)", "").strip()
    if not clean:
        return ""
    m = re.match(r"(.+?[.!?…])(\s|$)", clean)
    sent = m.group(1) if m else clean
    if len(sent) > limit:
        cut = sent[:limit].rsplit(" ", 1)[0]
        sent = cut.rstrip(",;:") + "…"
    return sent


def camera_fallback(slide: Dict[str, Any]) -> Dict[str, Any]:
    """Full-frame visual for a camera-only step when the presenter is hidden."""
    text = str(slide.get("hidden_text") or "").strip() or _first_sentence(str(slide.get("say") or ""))
    fb: Dict[str, Any] = {"template": "kinetic_text", "text": text or "…", "align": "center"}
    for k in ("hidden_eyebrow", "eyebrow"):
        if slide.get(k):
            fb["eyebrow"] = slide[k]
            break
    if slide.get("hidden_image"):
        fb["image"] = slide["hidden_image"]
    return fb


def apply_presenter_to_slide(slide: Dict[str, Any], presenter: Any) -> Dict[str, Any]:
    """Mutate + return one normalized slide dict (keeps the authored layout in ``_layout_authored``)."""
    raw = slide.get("presenter")
    if raw not in (None, "") and not isinstance(raw, (bool, dict)):
        # Presenter Studio layouts (presenter_studio.py): corner / side / full mean "visible" here and keep the layout
        from .presenter_studio import normalize_layout
        lay = normalize_layout(raw)
        if lay and lay != "off":
            slide.setdefault("presenter_layout", lay)
    mode = normalize_presenter(slide.get("presenter"), normalize_presenter(presenter))
    authored = str(slide.get("layout") or "SLIDE").strip().upper() or "SLIDE"
    slide["presenter"] = mode
    slide["_layout_authored"] = authored
    if mode != HIDDEN:
        return slide
    tpl = str(slide.get("template") or "").strip()
    if tpl in ("cam", "camera") or authored == "CAM" and tpl in ("", "cam", "camera"):
        original = dict(slide)
        keep = {k: v for k, v in slide.items() if k.startswith("_") or k in ("say", "act", "duration", "steps", "seed", "transition", "presenter")}
        slide.clear()
        slide.update(keep)
        slide.update(camera_fallback(original))
        slide["_presenter_fallback"] = True
    slide["layout"] = effective_layout(authored, HIDDEN)
    steps = slide.get("steps")
    if isinstance(steps, list):
        for st in steps:
            if isinstance(st, dict) and st.get("layout"):
                st["layout"] = effective_layout(st["layout"], HIDDEN)
    return slide


def apply_presenter(slides: Iterable[Dict[str, Any]], presenter: Any) -> List[Dict[str, Any]]:
    return [apply_presenter_to_slide(s, presenter) for s in slides]


def resolve_project_presenter(data: Dict[str, Any], override: Optional[str] = None) -> str:
    """CLI override (``--presenter``) wins over video.yaml ``presenter`` (default visible)."""
    if override:
        return normalize_presenter(override)
    return normalize_presenter((data or {}).get("presenter"))
