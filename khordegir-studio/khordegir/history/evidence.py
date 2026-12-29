"""Phase 5.1 — evidence and reconstruction provenance (HSD 1.12, engine 1.13.0).

A scene's ``evidence`` records say what each still on screen IS — an original object or document, a replica, a
restored original, a reconstruction, an artist's illustration or a synthetic fixture — with its registry asset, the
date of the thing (not of the image), where it is held, what a reconstruction is based on, and its sources. The
``history_evidence`` template shows one record (``evidence_view.show``) with an on-screen provenance tag that is part
of the image: it fades in and out with the image, so a reconstruction is never on screen unlabelled.

    evidence:
      - id: ev.caravanserai
        kind: site                        # object | document | inscription | manuscript | photograph | map | site | artwork | coin
        status: illustrative              # authentic | replica | restoration | reconstruction | illustrative | synthetic
        label: A caravanserai courtyard
        asset_ref: illus.synthetic.caravanserai
        basis: Plan after excavated Safavid caravanserais; people and goods imagined   # reconstruction / illustrative
        certainty: low
        source_refs: [src.editorial.evidence]
    evidence_view: {show: ev.caravanserai, provenance: shown, caption: shown}

Rules (``evidence_issues``; ERROR unless noted) — "no reconstruction is presented as archival evidence":
* ``status`` must agree with the asset's registry ``reconstruction`` (``ASSET_FOR_STATUS``): an asset recorded as an
  illustration can never be shown as an original; a ``synthetic``-rights asset (own fixture, no claim) only as
  ``synthetic`` / ``illustrative`` / ``reconstruction``;
* the asset's kind fits the status (``artifact_photo`` / ``document_scan`` for originals, replicas and restorations;
  ``illustration`` for reconstructions, illustrations and fixtures);
* ``kind: photograph`` only for an authentic / restored photograph (a reconstruction is never a photograph);
* authentic, restoration, replica: ``holder`` (where it is) and ``source_refs``; an ``accession`` number only with a
  ``museum_record`` / ``archive_record`` source (never an invented accession number);
* reconstruction, illustrative: ``basis`` (what it is based on) and ``source_refs``;
* ``evidence_view.provenance: hidden`` only for an authentic record (WARN there); a pending-rights asset is a WARN.

Python and the template's JS (``Stage.history.evidence`` in templates/history_evidence/template.js) compute the
same tag texts and layout boxes (tests/test_history_evidence.py runs both).
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .labels import text_width

KINDS = ("object", "document", "inscription", "manuscript", "photograph", "map", "site", "artwork", "coin")
STATUSES = ("authentic", "replica", "restoration", "reconstruction", "illustrative", "synthetic")
ORIGINALS = ("authentic", "restoration", "replica")      # a physical thing that exists and is held somewhere
MADE = ("reconstruction", "illustrative", "synthetic")   # an image made to show what is not there
# evidence status → the asset registry `reconstruction` values it may be shown from
ASSET_FOR_STATUS = {
    "authentic": ("authentic",), "restoration": ("authentic",), "replica": ("replica",),
    "reconstruction": ("reconstruction",), "illustrative": ("illustrative", "reconstruction"),
    "synthetic": ("synthetic", "illustrative"),
}
ASSET_KINDS_FOR_STATUS = {
    "authentic": ("artifact_photo", "document_scan"), "restoration": ("artifact_photo", "document_scan"),
    "replica": ("artifact_photo", "document_scan"),
    "reconstruction": ("illustration",), "illustrative": ("illustration",), "synthetic": ("illustration",),
}
ACCESSION_SOURCES = ("museum_record", "archive_record")
VIEW_KEYS = ("show", "provenance", "caption")
VIEW_MODES = ("shown", "hidden")

# the on-screen tag: a status word and a qualifier that says plainly what the image is (and is not)
TAG = {
    "authentic": ("ORIGINAL", ""),
    "restoration": ("RESTORED ORIGINAL", "later restoration"),
    "replica": ("REPLICA", "a copy, not the original"),
    "reconstruction": ("RECONSTRUCTION", "not an original record"),
    "illustrative": ("ILLUSTRATION", "imagined from sources, not a record"),
    "synthetic": ("SYNTHETIC FIXTURE", "not a historical image"),
}
PHOTO_TAG = "ARCHIVAL PHOTOGRAPH"
TAG_COLOR = {"authentic": "atlasInk", "restoration": "atlasInk", "replica": "atlasSea",
             "reconstruction": "atlasRust", "illustrative": "atlasRust", "synthetic": "atlasRust"}

# layout (px at 1080 p; k = min(W, H) / 1080)
LAYOUT = {
    "margin": 64.0, "top": 64.0, "gap": 28.0,
    "tag_size": 22.0, "tag_ls": 0.1, "tag_note_size": 18.0, "tag_pad_x": 14.0, "tag_pad_y": 9.0, "tag_inset": 18.0,
    "cap_title": 34.0, "cap_meta": 20.0, "cap_credit": 16.0, "cap_pad": 22.0, "cap_line": 1.3, "cap_max_w": 1100.0,
    "border": 2.0, "fade_s": 0.6,
}


def _view(slide: Mapping[str, Any]) -> Dict[str, Any]:
    v = slide.get("evidence_view")
    return dict(v) if isinstance(v, Mapping) else {}


def record(slide: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """The evidence record the slide shows (``evidence_view.show``, else the only record)."""
    items = [e for e in (slide.get("evidence") or []) if isinstance(e, Mapping)]
    sid = _view(slide).get("show")
    if sid is None:
        return dict(items[0]) if len(items) == 1 else None
    for e in items:
        if e.get("id") == sid:
            return dict(e)
    return None


def tag_text(ev: Mapping[str, Any]) -> Tuple[str, str]:
    """(status word, qualifier) of the on-screen provenance tag."""
    st = ev.get("status")
    word, note = TAG.get(st, ("UNKNOWN STATUS", ""))
    if ev.get("kind") == "photograph" and st in ("authentic", "restoration"):
        word = PHOTO_TAG if st == "authentic" else "RESTORED PHOTOGRAPH"
    return word, note


def caption_lines(ev: Mapping[str, Any], asset: Optional[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """The caption card's lines: title (label · date_label), the where / basis line, the credit line."""
    title = str(ev.get("label") or "")
    if ev.get("date_label"):
        title = title + " · " + str(ev["date_label"])
    lines = [{"role": "title", "text": title}]
    st = ev.get("status")
    if st in ORIGINALS and ev.get("holder"):
        meta = str(ev["holder"])
        if ev.get("accession"):
            meta = meta + ", " + str(ev["accession"])
        lines.append({"role": "meta", "text": meta})
    elif st in MADE and ev.get("basis"):
        lines.append({"role": "meta", "text": "Based on: " + str(ev["basis"])})
    if asset:
        credit = str(asset.get("attribution") or asset.get("creator") or "")
        lic = str(asset.get("license") or "")
        if lic:
            credit = (credit + " · " if credit else "") + lic
        if credit:
            lines.append({"role": "credit", "text": credit})
    return lines


def _size(role: str) -> Tuple[float, int]:
    L = LAYOUT
    return {"title": (L["cap_title"], 600), "meta": (L["cap_meta"], 400), "credit": (L["cap_credit"], 400)}[role]


def _fit_text(text: str, size: float, weight: int, max_w: float) -> str:
    """The text, cut with an ellipsis at a word boundary when wider than max_w (deterministic, same in JS)."""
    if text_width(text, size, weight) <= max_w:
        return text
    words = text.split(" ")
    while len(words) > 1:
        words = words[:-1]
        t = " ".join(words) + " …"
        if text_width(t, size, weight) <= max_w:
            return t
    return words[0]


def plan(slide: Mapping[str, Any], asset: Optional[Mapping[str, Any]], width: float, height: float) -> Dict[str, Any]:
    """Layout of one evidence still: image box (fitted, aspect kept), provenance tag box (inside the image's top-left
    corner), caption card under the image. Boxes are [x, y, w, h] px; text sizes already scaled by k."""
    L = LAYOUT
    ev = record(slide)
    if ev is None:
        raise ValueError("evidence_view.show names no evidence record (or the slide has several and no show)")
    view = _view(slide)
    k = min(width, height) / 1080.0
    dims = (asset or {}).get("dimensions") or [1600, 900]
    iw, ih = float(dims[0]), float(dims[1])
    m, top, gap = L["margin"] * k, L["top"] * k, L["gap"] * k
    show_cap = view.get("caption", "shown") != "hidden"
    lines = caption_lines(ev, asset) if show_cap else []
    cap_max = min(width - 2 * m, L["cap_max_w"] * k)
    pad = L["cap_pad"] * k
    bd = L["border"] * k  # the card's and the tag's border (inside their border-box)
    out_lines = []
    cap_h = 0.0
    cap_w = 0.0
    for ln in lines:
        size, weight = _size(ln["role"])
        t = _fit_text(ln["text"], size * k, weight, cap_max - 2 * pad - 2 * bd)
        w = text_width(t, size * k, weight)
        h = size * k * L["cap_line"]
        out_lines.append({"role": ln["role"], "text": t, "size": size * k, "weight": weight, "w": w, "h": h})
        cap_h += h
        if w > cap_w:
            cap_w = w
    cap_box = None
    if out_lines:
        cap_w = cap_w + 2 * pad + 2 * bd
        cap_h = cap_h + 2 * pad + 2 * bd
    avail_h = height - top - m - ((cap_h + gap) if out_lines else 0.0)
    avail_w = width - 2 * m
    s = avail_w / iw
    if ih * s > avail_h:
        s = avail_h / ih
    w, h = iw * s, ih * s
    x = (width - w) / 2
    y = top + (avail_h - h) / 2
    img = [x, y, w, h]
    if out_lines:
        cap_box = [x, y + h + gap, cap_w, cap_h]
        if cap_w > w:  # a caption wider than the image is centred under it
            cap_box[0] = (width - cap_w) / 2
    word, note = tag_text(ev)
    tag_box = None
    tag = None
    if view.get("provenance", "shown") != "hidden" or ev.get("status") != "authentic":
        ts, ns = L["tag_size"] * k, L["tag_note_size"] * k
        ww = text_width(word, ts, 600, L["tag_ls"])
        nw = text_width(note, ns, 400) if note else 0.0
        px, py = L["tag_pad_x"] * k, L["tag_pad_y"] * k
        tw = (ww if ww > nw else nw) + 2 * px + 2 * bd
        th = ts * 1.2 + (ns * 1.25 if note else 0.0) + 2 * py + 2 * bd
        ins = L["tag_inset"] * k
        tag_box = [x + ins, y + ins, tw, th]
        tag = {"word": word, "note": note, "size": ts, "note_size": ns, "ls": L["tag_ls"],
               "color": TAG_COLOR.get(ev.get("status"), "atlasRust"),
               "dashed": ev.get("status") in MADE}
    return {"id": ev.get("id"), "status": ev.get("status"), "k": k, "image": img, "tag_box": tag_box, "tag": tag,
            "caption_box": cap_box, "lines": out_lines, "fade_s": L["fade_s"]}


# ------------------------------------------------------------------------------------------------ validation
def evidence_issues(scene: Mapping[str, Any], registry: Any, source_types: Mapping[str, str],
                    sources_known: bool) -> List[Tuple[str, str, str]]:
    """Provenance rules for the scene's evidence records and its evidence_view (see the module docstring)."""
    out: List[Tuple[str, str, str]] = []
    items = scene.get("evidence")
    ids = []
    if isinstance(items, list):
        for i, ev in enumerate(items):
            if not isinstance(ev, Mapping):
                continue
            p = f"evidence[{i}]"
            ids.append(ev.get("id"))
            st, kind = ev.get("status"), ev.get("kind")
            refs = [r for r in (ev.get("source_refs") or []) if isinstance(r, str)]
            if kind == "photograph" and st in MADE + ("replica",):
                out.append(("ERROR", f"{p}.kind", f"a {st} is never a photograph — an image made or copied later "
                                                  "must not pass as an archival photograph (use kind object / site / artwork …)"))
            if st in ORIGINALS:
                if not ev.get("holder"):
                    out.append(("ERROR", f"{p}.holder", f"a {st} record says where it is held (holder: museum, archive, "
                                                        "site) — the on-screen caption shows it"))
                if not refs:
                    out.append(("ERROR", f"{p}.source_refs", f"a {st} record needs source_refs (the collection record)"))
            elif "holder" in ev and st in MADE:
                out.append(("WARN", f"{p}.holder", f"holder is not shown for a {st} (it is not an object anyone holds)"))
            if ev.get("accession") is not None:
                if st not in ORIGINALS:
                    out.append(("ERROR", f"{p}.accession", f"an accession number belongs to a held object, not a {st}"))
                elif sources_known and not any(source_types.get(r) in ACCESSION_SOURCES for r in refs):
                    out.append(("ERROR", f"{p}.accession", "an accession number needs a museum_record or archive_record "
                                                           "source among source_refs (never invent one)"))
            if st in ("reconstruction", "illustrative"):
                if not (isinstance(ev.get("basis"), str) and ev["basis"].strip()):
                    out.append(("ERROR", f"{p}.basis", f"a {st} says what it is based on (basis) — shown on screen"))
                if not refs:
                    out.append(("ERROR", f"{p}.source_refs", f"a {st} needs source_refs for its basis"))
            if st == "authentic" and ev.get("certainty") in ("low", "disputed", "unknown"):
                out.append(("WARN", f"{p}.certainty", "an authentic record with low / disputed / unknown certainty: say "
                                                      "what is uncertain (attribution, date) in date_label or the narration"))
            aid = ev.get("asset_ref")
            if registry is None or not isinstance(aid, str) or st not in STATUSES:
                continue
            a, err = registry.resolve(aid)
            if err or a is None:
                continue  # reported by the generic asset_ref check
            rec = a.record
            if rec.get("reconstruction") not in ASSET_FOR_STATUS[st]:
                out.append(("ERROR", f"{p}.status", f"'{ev.get('id')}' is shown as {st} but its asset '{aid}' is recorded "
                                                    f"as {rec.get('reconstruction')} — an image is never presented as more "
                                                    f"authentic than it is (allowed: {', '.join(ASSET_FOR_STATUS[st])})"))
            if rec.get("kind") not in ASSET_KINDS_FOR_STATUS[st]:
                out.append(("ERROR", f"{p}.asset_ref", f"asset '{aid}' is a {rec.get('kind')}; a {st} record is shown from "
                                                       f"{' or '.join(ASSET_KINDS_FOR_STATUS[st])}"))
            if rec.get("rights_status") == "synthetic" and st in ORIGINALS:
                out.append(("ERROR", f"{p}.status", f"asset '{aid}' is a synthetic fixture (rights_status synthetic): "
                                                    f"it makes no historical claim and cannot be shown as {st}"))
            if rec.get("rights_status") == "pending":
                out.append(("WARN", f"{p}.asset_ref", f"asset '{aid}' rights are pending: development only, blocks a "
                                                      "production export"))
    v = scene.get("evidence_view")
    if v is not None:
        if not isinstance(v, Mapping):
            out.append(("ERROR", "evidence_view", "evidence_view must be a mapping {show, provenance, caption}"))
            return out
        for k2 in v:
            if k2 not in VIEW_KEYS:
                out.append(("ERROR", f"evidence_view.{k2}", f"unknown key '{k2}' (expected {', '.join(VIEW_KEYS)})"))
        for k2 in ("provenance", "caption"):
            if k2 in v and v[k2] not in VIEW_MODES:
                out.append(("ERROR", f"evidence_view.{k2}", f"{k2} must be shown or hidden"))
        if "show" in v and v["show"] not in ids:
            out.append(("ERROR", "evidence_view.show", f"'{v['show']}' is not an evidence id of this scene"))
        ev = None
        for e in items if isinstance(items, list) else []:
            if isinstance(e, Mapping) and e.get("id") == v.get("show"):
                ev = e
        if ev is not None and v.get("provenance") == "hidden":
            if ev.get("status") != "authentic":
                out.append(("ERROR", "evidence_view.provenance", f"a {ev.get('status')} is always labelled on screen "
                                                                 "(provenance: hidden only for an authentic original)"))
            else:
                out.append(("WARN", "evidence_view.provenance", "the provenance tag is hidden: the narration must say "
                                                                "what the object is and where it is held"))
    return out


def slide_issues(slide: Mapping[str, Any]) -> List[Tuple[str, str]]:
    """history_evidence slide-level checks: it shows exactly one record."""
    items = [e for e in (slide.get("evidence") or []) if isinstance(e, Mapping)] if isinstance(slide.get("evidence"), list) else []
    if not items:
        return [("ERROR", "history_evidence needs an evidence record (evidence: [...])")]
    if record(slide) is None:
        return [("ERROR", "history_evidence shows one record: set evidence_view.show to one of "
                          + ", ".join(str(e.get("id")) for e in items))]
    return []


def stage_payload() -> Dict[str, Any]:
    """Constants the template's JS twin reads from HISTORY_CONTRACT.evidence."""
    return {"tag": {k: list(v) for k, v in TAG.items()}, "photo_tag": PHOTO_TAG, "tag_color": dict(TAG_COLOR),
            "layout": dict(LAYOUT), "originals": list(ORIGINALS), "made": list(MADE), "statuses": list(STATUSES),
            "kinds": list(KINDS)}


__all__: Sequence[str] = ("KINDS", "STATUSES", "plan", "record", "tag_text", "caption_lines", "evidence_issues",
                          "slide_issues", "stage_payload")
