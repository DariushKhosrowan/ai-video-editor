"""Per-claim source coverage (HSD 1.1, Phase 1.2).

Every factual item of every historical scene is a *claim* (a place, route, territory, edge or chronology entry, or a
map feature of a historical kind — a physical feature such as a river or a sea label is a claim only when it states a
certainty).
The report says, for each claim, which sources back it and whether that is enough for the certainty it states;
and, for each source, which claims cite it. It is part of ``python3 -m khordegir history <project> --json``.

Claim status
* ``sourced``        — cites at least one declared source.
* ``uncertain``      — cites none, and its certainty (low / disputed / unknown) says so explicitly. Allowed.
* ``unsupported``    — certainty high/medium without a source (a lint ERROR).
* ``unresolved``     — cites only ids that are not declared sources (a lint ERROR).
* ``invalid``        — no valid certainty value (a lint ERROR).

Pure function of the parsed video.yaml; output is sorted, so it is deterministic.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from . import contract as C
from . import dates as DT

STATUSES = ("sourced", "uncertain", "unsupported", "unresolved", "invalid")


def _date_text(item: Dict[str, Any]) -> Any:
    for k in C.DATE_FIELDS:
        if item.get(k) is not None:
            try:
                return DT.format_temporal(DT.parse_temporal(item[k]))
            except DT.DateError:
                return None
    return None


def _physical_without_claim(it: Dict[str, Any]) -> bool:
    from .cartography import KINDS
    spec = KINDS.get(it.get("kind")) if isinstance(it.get("kind"), str) else None
    return spec is not None and not spec["historical"] and it.get("certainty") is None


def claim_status(certainty: Any, refs: List[str], declared: set) -> str:
    known = [r for r in refs if r in declared]
    if certainty not in C.CERTAINTY:
        return "invalid"
    if known:
        return "sourced"
    if refs:
        return "unresolved"
    return "unsupported" if certainty in C.ASSERTIVE_CERTAINTY else "uncertain"


def nested_claims(scene: Dict[str, Any], sid: str, slide_no: int, declared: set) -> List[Dict[str, Any]]:
    """Claims that live inside other items (Phase 3.2): a unit's or side's ``strength`` (``<id>.strength``), and the
    battle events that assert something — ``unit_state`` / ``engage`` (the event id) and ``unit_strength``'s
    ``strength`` / ``casualties`` figures (the event id, collection ``strength`` / ``casualties``)."""
    from .battle import ENGAGE, STATE, STRENGTH
    out: List[Dict[str, Any]] = []

    def add(coll: str, cid: Any, cert: Any, refs: Any) -> None:
        refs = [r for r in refs if isinstance(r, str)] if isinstance(refs, list) else []
        out.append({"claim": f"{sid}/{cid}", "slide": slide_no, "scene": sid, "collection": coll, "id": cid,
                    "certainty": cert if isinstance(cert, str) else None, "date": None,
                    "source_refs": sorted(set(refs)), "status": claim_status(cert, refs, declared)})
    for coll in ("sides", "units"):
        for it in scene.get(coll) or [] if isinstance(scene.get(coll), list) else []:
            if isinstance(it, dict) and isinstance(it.get("strength"), dict):
                st = it["strength"]
                add("strength", f"{it.get('id')}.strength", st.get("certainty"), st.get("source_refs"))
    for ev in scene.get("events") or [] if isinstance(scene.get("events"), list) else []:
        if not isinstance(ev, dict):
            continue
        if ev.get("action") in (STATE, ENGAGE):
            add("events", ev.get("id"), ev.get("certainty"), ev.get("source_refs"))
        elif ev.get("action") == STRENGTH:
            for k in ("strength", "casualties"):
                if isinstance(ev.get(k), dict):
                    add(k, ev.get("id"), ev[k].get("certainty"), ev[k].get("source_refs"))
    return out


def source_coverage(doc: Dict[str, Any], scene_slides: List[Tuple[int, Dict[str, Any]]]) -> Dict[str, Any]:
    from .validate import scene_of, source_meta

    hist = doc.get("history") if isinstance(doc.get("history"), dict) else {}
    types, supports = source_meta(hist.get("sources"))
    titles = {s["id"]: s.get("title") for s in (hist.get("sources") or [])
              if isinstance(s, dict) and s.get("id") in types}
    declared = set(types)
    claims: List[Dict[str, Any]] = []
    for slide_no, slide in scene_slides:
        scene = scene_of(slide)
        sid = scene.get("id") if isinstance(scene.get("id"), str) else f"slide-{slide_no}"
        for coll, spec in C.SCENE_COLLECTIONS.items():
            if not spec.get("factual"):
                continue
            for it in scene.get(coll) or []:
                if not isinstance(it, dict):
                    continue
                if coll == "features" and _physical_without_claim(it):
                    continue  # land, rivers, sea names … are not historical claims unless they state a certainty
                refs = it.get("source_refs") or []
                refs = [r for r in refs if isinstance(r, str)] if isinstance(refs, list) else []
                cert = it.get("certainty")
                claims.append({
                    "claim": f"{sid}/{it.get('id')}",
                    "slide": slide_no, "scene": sid, "collection": coll, "id": it.get("id"),
                    "certainty": cert if isinstance(cert, str) else None,
                    "date": _date_text(it),
                    "source_refs": sorted(set(refs)),
                    "status": claim_status(cert, refs, declared),
                })
        claims.extend(nested_claims(scene, sid, slide_no, declared))  # Phase 3.1 / 3.2: figures, states, engagements
    claims.sort(key=lambda c: (c["slide"], c["scene"], c["collection"], str(c["id"])))
    sources = []
    for s in sorted(declared):
        cited = sorted({c["claim"] for c in claims if s in c["source_refs"]})
        cited_ids = {str(c["id"]) for c in claims if s in c["source_refs"]}
        sup = supports.get(s)
        sources.append({
            "id": s, "type": types[s], "title": titles.get(s),
            "cited_by": cited,
            "supports": list(sup) if sup is not None else None,
            # declared as supported by the source but no claim with that id cites it
            "supports_uncited": sorted(x for x in sup if x not in cited_ids) if sup is not None else [],
        })
    counts = {k: sum(1 for c in claims if c["status"] == k) for k in STATUSES}
    return {
        "scenes": len(scene_slides),
        "claims": claims,
        "sources": sources,
        "summary": dict(counts, claims=len(claims),
                        unused_sources=sorted(s["id"] for s in sources if not s["cited_by"]),
                        covered=counts["sourced"] + counts["uncertain"] == len(claims)),
    }
