"""Semantic validation for historical scene data (SCENE-DATA-CONTRACT §10).

Structure alone is not validity: these checks resolve references, enforce the certainty/source rule,
check normalised coordinates, controlled vocabularies and deterministic timing, and resolve assets in the
registry. They run inside ``lint.lint_video`` — the gate ``build`` / ``render`` call before any frame is
rendered and the Studio's "Lint deck" tool runs — so an invalid historical scene blocks rendering.

Entry points
* ``theme_issues(doc, slides)`` — every project: theme registration (no silent fallback).
* ``project_issues(vdir, doc)`` — projects with a ``history:`` block: contract version, sources, registry.
* ``validate_scene(scene, ctx)`` — one scene payload → list of (level, path, message).
* ``slide_scene_issues(...)`` — lint hook for slides whose template schema declares ``"history_scene": true``.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from . import contract as C
from . import dates as DT
from .registry import AssetRegistry, load_for_project
from .themes import PSEUDO_THEMES, registered_themes

Issue3 = Tuple[str, str, str]  # (level, path, message)


@dataclass
class SceneContext:
    sources: Set[str] = field(default_factory=set)
    registry: Optional[AssetRegistry] = None
    # source id → type / declared `supports` ids (empty when the caller only knows the ids)
    source_types: Dict[str, str] = field(default_factory=dict)
    source_supports: Dict[str, Tuple[str, ...]] = field(default_factory=dict)
    # the contract the project declares (scene-level `contract:` overrides it); None = the Studio's own
    contract: Optional[Tuple[int, int, int]] = None


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _point_ok(p) -> bool:
    return isinstance(p, (list, tuple)) and len(p) == 2 and all(C.is_unit(x) for x in p)


# ------------------------------------------------------------------------------------------------ themes
def theme_issues(doc: Dict[str, Any], slides: Iterable[Any], pkg_root: Optional[Path] = None) -> List[Tuple[int, str, str]]:
    themes = registered_themes(pkg_root) if pkg_root else registered_themes()
    out: List[Tuple[int, str, str]] = []
    if not themes:  # a package root without themes/ (custom pkg_root): nothing to check against
        return out
    name = doc.get("theme")
    if name is None or str(name).strip() == "":
        return out
    name = str(name).strip()
    if name in PSEUDO_THEMES:
        out.append((0, "WARN", f"theme '{name}' is resolved only by the editor preview; build/render use khordegir-dark — "
                               "name a registered theme so preview and export match"))
    elif name not in themes:
        close = difflib.get_close_matches(name, list(themes), n=1, cutoff=0.5)
        hint = f" (did you mean '{close[0]}'?)" if close else ""
        out.append((0, "ERROR", f"unknown theme '{name}'{hint} — the stage would silently fall back to khordegir-dark; "
                                f"registered: {', '.join(themes)}"))
    return out


# ------------------------------------------------------------------------------------------------ sources
def source_issues(sources: Any, where: str = "history.sources") -> Tuple[Set[str], List[Issue3]]:
    out: List[Issue3] = []
    ids: Set[str] = set()
    if sources is None:
        return ids, out
    if not isinstance(sources, list):
        return ids, [("ERROR", where, "must be a list of source records")]
    for i, s in enumerate(sources):
        p = f"{where}[{i}]"
        if not isinstance(s, dict):
            out.append(("ERROR", p, "source must be a mapping"))
            continue
        for k in C.SOURCE_KEYS_REQUIRED:
            if s.get(k) in (None, ""):
                out.append(("ERROR", p, f"missing required field '{k}'"))
        for k in s:
            if k not in C.SOURCE_KEYS_REQUIRED and k not in C.SOURCE_KEYS_OPTIONAL:
                out.append(("ERROR", p, f"unknown field '{k}'"))
        sid = s.get("id")
        if sid is not None:
            if not C.is_id(sid):
                out.append(("ERROR", p, f"invalid source id '{sid}' (lowercase slug)"))
            elif sid in ids:
                out.append(("ERROR", p, f"duplicate source id '{sid}'"))
            else:
                ids.add(sid)
        if s.get("type") is not None and s.get("type") not in C.SOURCE_TYPES:
            out.append(("ERROR", p, f"invalid type '{s.get('type')}' (expected {', '.join(C.SOURCE_TYPES)})"))
        url = s.get("url")
        if url is not None and not (isinstance(url, str) and url.startswith(("https://", "http://"))):
            out.append(("ERROR", p, "url must be an http(s) address (metadata only; never fetched at render time)"))
        sup = s.get("supports")
        if sup is not None and not (isinstance(sup, list) and all(isinstance(x, str) for x in sup)):
            out.append(("ERROR", p, "supports must be a list of ids"))
        if s.get("year") not in (None, ""):
            try:
                DT.parse_temporal(s["year"])
            except DT.DateError as e:
                out.append(("ERROR", f"{p}.year", f"invalid publication date: {e}"))
    return ids, out


def source_meta(sources: Any) -> Tuple[Dict[str, str], Dict[str, Tuple[str, ...]]]:
    """(id → type, id → supports) for well-formed source records (errors are reported by source_issues)."""
    types: Dict[str, str] = {}
    supports: Dict[str, Tuple[str, ...]] = {}
    for s in sources if isinstance(sources, list) else []:
        if isinstance(s, dict) and C.is_id(s.get("id")) and s["id"] not in types:
            types[s["id"]] = str(s.get("type") or "")
            sup = s.get("supports")
            if isinstance(sup, list) and all(isinstance(x, str) for x in sup):
                supports[s["id"]] = tuple(sup)
    return types, supports


# ------------------------------------------------------------------------------------------------ dates
def _temporal(value: Any, p: str, out: List[Issue3]) -> Optional[DT.Temporal]:
    try:
        return DT.parse_temporal(value)
    except DT.DateError as e:
        out.append(("ERROR", p, f"invalid date {value!r}: {e}"))
        return None


def _label_vs_date(label: Any, value: DT.Temporal, p: str, out: List[Issue3]) -> None:
    """A date_label that itself reads as a date must say the same thing as the machine date."""
    if not isinstance(label, (str, int)) or isinstance(label, bool):
        return
    try:
        shown = DT.parse_temporal(label)
    except DT.DateError:
        return  # free text such as "Period 1" or "Late Achaemenid" — nothing to compare
    if shown == value:
        return
    if value.is_approximate and not shown.is_approximate:
        out.append(("WARN", f"{p}.date_label", f"uncertain fact shown as exact: label '{label}' but the date is "
                                               f"'{DT.format_temporal(value)}' — show the uncertainty in the label"))
    else:
        out.append(("WARN", f"{p}.date_label", f"label '{label}' does not match the date '{DT.format_temporal(value)}'"))


def _certainty_vs_sources(iid: Any, cert: Any, srcs: List[str], ctx: SceneContext, p: str, out: List[Issue3]) -> None:
    known = [s for s in srcs if s in ctx.sources]
    if cert == "high" and known and ctx.source_types and \
            all(ctx.source_types.get(s) in C.EDITORIAL_SOURCE_TYPES for s in known):
        out.append(("WARN", p, f"'{iid}' has certainty 'high' but cites only editorial notes — cite the evidence or "
                               "lower the certainty"))
    # disputed with no source is the explicit "uncertain, unsourced" marker (1.0 rule); with sources, cite both sides
    if cert == "disputed" and 0 < len(set(known)) < C.DISPUTED_MIN_SOURCES:
        out.append(("WARN", p, f"'{iid}' is disputed but cites a single source — cite the sources that disagree"))
    for s in known:
        sup = ctx.source_supports.get(s)
        if sup is not None and iid not in sup:
            out.append(("WARN", f"{p}.source_refs", f"source '{s}' lists what it supports ({', '.join(sup) or 'nothing'}) "
                                                   f"and '{iid}' is not among them"))


def _since(where: str, key: str, contract: Optional[Tuple[int, int, int]], p: str, out: List[Issue3]) -> None:
    need = C.FIELD_SINCE.get((where, key))
    if need and contract is not None and contract[:2] < need and contract[0] == need[0]:
        out.append(("ERROR", p, f"'{key}' needs contract {C.CONTRACT_NAME}/{need[0]}.{need[1]} or newer; this data declares "
                                f"{C.CONTRACT_NAME}/{contract[0]}.{contract[1]}"))


def chronology_issues(items: List[Tuple[str, DT.Temporal]], p: str = "chronology") -> List[Issue3]:
    """Items (path, date) a scene says are in chronological order. ERROR when a later-listed item certainly
    ends before an earlier one starts; WARN when approximate dates or mixed calendars leave it undecidable."""
    out: List[Issue3] = []
    for j in range(1, len(items)):
        pj, dj = items[j]
        worst = None
        for i in range(j):
            rel = DT.order_relation(items[i][1], dj)
            if rel == "reversed":
                worst = ("ERROR", items[i])
                break
            if rel == "uncertain" and worst is None:
                worst = ("WARN", items[i])
        if worst:
            lvl, (pi, di) = worst
            what = "is listed after" if lvl == "ERROR" else "may be out of order after"
            out.append((lvl, pj, f"chronology_order is chronological but '{DT.format_temporal(dj)}' {what} "
                                 f"'{DT.format_temporal(di)}' ({pi})" +
                        (" — approximate dates or different calendars, check the order" if lvl == "WARN" else "")))
    return out


# ------------------------------------------------------------------------------------------------ scene
def _refs(item: Dict[str, Any], key: str, valid: Set[str], what: str, p: str, out: List[Issue3]) -> List[str]:
    v = item.get(key)
    if v is None:
        return []
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        out.append(("ERROR", f"{p}.{key}", f"must be a list of {what} ids"))
        return []
    for x in v:
        if x not in valid:
            close = difflib.get_close_matches(x, sorted(valid), n=1, cutoff=0.6)
            hint = f" (did you mean '{close[0]}'?)" if close else ""
            out.append(("ERROR", f"{p}.{key}", f"unresolved {what} id '{x}'{hint}"))
    return v


def _asset(aid: Any, ctx: SceneContext, p: str, out: List[Issue3], kinds: Optional[Tuple[str, ...]] = None) -> None:
    if not isinstance(aid, str) or not aid:
        out.append(("ERROR", p, "asset reference must be a non-empty id"))
        return
    if ctx.registry is None:
        out.append(("ERROR", p, f"asset '{aid}' cannot be resolved: no asset registry loaded"))
        return
    a, err = ctx.registry.resolve(aid)
    if err:
        out.append(("ERROR", p, err))
    elif kinds and a.record.get("kind") not in kinds:
        out.append(("ERROR", p, f"asset '{aid}' is a {a.record.get('kind')}, expected {' or '.join(kinds)}"))


def validate_scene(scene: Any, ctx: Optional[SceneContext] = None, strict_keys: bool = True) -> List[Issue3]:
    ctx = ctx or SceneContext()
    out: List[Issue3] = []
    if not isinstance(scene, dict):
        return [("ERROR", "$", "scene must be a mapping")]
    if strict_keys:
        for k in scene:
            if k not in C.SCENE_TOP_KEYS:
                close = difflib.get_close_matches(str(k), C.SCENE_TOP_KEYS, n=1, cutoff=0.6)
                out.append(("ERROR", str(k), f"unknown scene field '{k}'" + (f" (did you mean '{close[0]}'?)" if close else "")))
    declared = ctx.contract
    if "contract" in scene:
        ok, msg = C.compatibility(scene["contract"])
        if not ok:
            out.append(("ERROR", "contract", msg))
        else:
            declared = C.parse_version(scene["contract"])
    for k in scene:
        _since("scene", str(k), declared, str(k), out)
    period = _temporal(scene["period"], "period", out) if scene.get("period") is not None else None
    if period is not None and scene.get("period_label") is not None:
        _label_vs_date(scene["period_label"], period, "$", out)
    order = scene.get("chronology_order")
    if order is not None and order not in C.CHRONOLOGY_ORDERS:
        out.append(("ERROR", "chronology_order", f"invalid chronology_order '{order}' (expected {', '.join(C.CHRONOLOGY_ORDERS)})"))
    elif order is not None and not scene.get("chronology"):
        out.append(("WARN", "chronology_order", "chronology_order is set but the scene has no chronology items"))
    sid = scene.get("id")
    if sid is None:
        out.append(("ERROR", "id", "scene needs a stable id"))
    elif not C.is_id(sid):
        out.append(("ERROR", "id", f"invalid scene id '{sid}' (lowercase slug: a-z 0-9 . _ -)"))
    if "seed" in scene and not (isinstance(scene["seed"], int) and not isinstance(scene["seed"], bool)):
        out.append(("ERROR", "seed", "seed must be an integer (all variation repeats from it)"))
    cs = scene.get("coordinate_space")
    if cs is not None and cs not in C.COORDINATE_SPACES:
        out.append(("ERROR", "coordinate_space", f"unsupported coordinate space '{cs}' (expected {', '.join(C.COORDINATE_SPACES)})"))
    if "map_asset" in scene:
        _asset(scene["map_asset"], ctx, "map_asset", out, kinds=("map_base", "map_overlay"))
    if "asset_refs" in scene:
        ar = scene["asset_refs"]
        if not isinstance(ar, list):
            out.append(("ERROR", "asset_refs", "must be a list of asset ids"))
        else:
            for i, aid in enumerate(ar):
                _asset(aid, ctx, f"asset_refs[{i}]", out)
    _refs(scene, "source_refs", ctx.sources, "source", "$", out)

    # pass 1: ids across every collection (one namespace per scene)
    ids: Dict[str, str] = {}
    for coll in C.SCENE_COLLECTIONS:
        items = scene.get(coll)
        if items is None:
            continue
        if not isinstance(items, list):
            out.append(("ERROR", coll, "must be a list"))
            continue
        for i, it in enumerate(items):
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                iid = it["id"]
                if iid in ids:
                    out.append(("ERROR", f"{coll}[{i}].id", f"duplicate id '{iid}' (already a {ids[iid]})"))
                else:
                    ids[iid] = coll
    places = {i for i, c in ids.items() if c == "places"}
    lanes = {i for i, c in ids.items() if c == "lanes"}
    targets = {i for i, c in ids.items() if c != "events"}
    ordered: List[Tuple[str, DT.Temporal]] = []

    # pass 2: every item
    for coll, spec in C.SCENE_COLLECTIONS.items():
        items = scene.get(coll)
        if not isinstance(items, list):
            continue
        allowed = set(spec["required"]) | set(spec["optional"])
        for i, it in enumerate(items):
            p = f"{coll}[{i}]"
            if not isinstance(it, dict):
                out.append(("ERROR", p, "item must be a mapping"))
                continue
            for k in spec["required"]:
                if k not in it or it[k] is None or (isinstance(it[k], str) and not it[k].strip()):
                    out.append(("ERROR", p, f"missing required field '{k}'"))
            for k in it:
                if k not in allowed:
                    out.append(("ERROR", f"{p}.{k}", f"unknown field '{k}' for {coll}"))
                else:
                    _since(coll, str(k), declared, f"{p}.{k}", out)
            when = None
            for k in C.DATE_FIELDS:
                if k in allowed and it.get(k) is not None:
                    when = _temporal(it[k], f"{p}.{k}", out)
            if when is not None:
                if it.get("date_label") is not None:
                    _label_vs_date(it["date_label"], when, p, out)
                if period is not None and DT.order_relation(period, when) == "reversed" or \
                        period is not None and DT.order_relation(when, period) == "reversed":
                    out.append(("WARN", f"{p}.date", f"'{DT.format_temporal(when)}' lies outside the scene period "
                                                     f"'{DT.format_temporal(period)}'"))
                if coll == "chronology":
                    ordered.append((f"{p}.date", when))
            if "lane" in it and not C.is_id(it["lane"]):
                out.append(("ERROR", f"{p}.lane", f"lane must be a slug id, got {it['lane']!r}"))
            elif "lane" in it and lanes and it["lane"] not in lanes:
                close = difflib.get_close_matches(it["lane"], sorted(lanes), n=1, cutoff=0.6)
                out.append(("ERROR", f"{p}.lane", f"'{it['lane']}' is not a declared lane id" +
                            (f" (did you mean '{close[0]}'?)" if close else "")))
            iid = it.get("id")
            if iid is not None and not C.is_id(iid):
                out.append(("ERROR", f"{p}.id", f"invalid id '{iid}' (lowercase slug; never the visible label)"))
            for (c2, key), allowed_vals in C.ENUMS.items():
                if c2 == coll and key in it and it[key] not in allowed_vals:
                    out.append(("ERROR", f"{p}.{key}", f"invalid {key} '{it[key]}' (expected {', '.join(allowed_vals)})"))
            if spec.get("xy"):
                for k in ("x", "y"):
                    if k in it and not C.is_unit(it[k]):
                        out.append(("ERROR", f"{p}.{k}", f"{k} must be a normalised map-viewBox value in [0, 1], got {it[k]!r}"))
            for k in spec.get("points", ()):
                pts = it.get(k)
                if pts is None:
                    continue
                need = spec.get("min_points", {}).get(k, 2)
                if not isinstance(pts, list) or len(pts) < need:
                    out.append(("ERROR", f"{p}.{k}", f"needs at least {need} points"))
                    continue
                for j, pt in enumerate(pts):
                    if not _point_ok(pt):
                        out.append(("ERROR", f"{p}.{k}[{j}]", f"point must be [x, y] with both in [0, 1], got {pt!r}"))
            for k in spec.get("refs", ()):
                if k in it and it[k] not in places:
                    out.append(("ERROR", f"{p}.{k}", f"'{it[k]}' is not a declared place id"))
            if "asset_ref" in it:
                _asset(it["asset_ref"], ctx, f"{p}.asset_ref", out)
            srcs = _refs(it, "source_refs", ctx.sources, "source", p, out)
            if spec.get("factual"):
                cert = it.get("certainty")
                if cert is not None and cert not in C.CERTAINTY:
                    out.append(("ERROR", f"{p}.certainty", f"invalid certainty '{cert}' (expected {', '.join(C.CERTAINTY)})"))
                elif cert in C.ASSERTIVE_CERTAINTY and not srcs:
                    out.append(("ERROR", p, f"'{iid}' asserts certainty '{cert}' without source_refs — add a source "
                                            "or mark the uncertainty (low, disputed or unknown)"))
                else:
                    _certainty_vs_sources(iid, cert, srcs, ctx, p, out)
            if coll == "events":
                _event_checks(it, p, targets, out)
    if scene.get("chronology_order") == "chronological":
        out.extend(chronology_issues(ordered))
    out.extend(map_issues(scene, ctx, declared))
    if scene.get("evidence") is not None or scene.get("evidence_view") is not None:  # Phase 5.1 provenance
        from . import evidence as EV
        out.extend(EV.evidence_issues(scene, ctx.registry, ctx.source_types, bool(ctx.source_types)))
    if scene.get("evidence_annotations") is not None:  # Phase 5.2 annotations on evidence stills
        from . import annotate as AN
        out.extend(AN.annotation_issues(scene, ctx.registry))
    from .units import unit_issues  # Phase 3.1: sides, units, unit packs, strengths, formations
    out.extend(unit_issues(scene, ctx))
    if any(k in scene for k in ("polities", "features", "events")):  # Phase 2.3: polities, territory states + events
        from .territories import territory_issues
        out.extend(territory_issues(scene, _map_frame(scene), declared or ctx.contract))
    from .battle import battle_issues  # Phase 3.2: unit movements, states, strengths, engagements, phases
    out.extend(battle_issues(scene, ctx))
    if declared is not None:  # HSD 1.7: battle event actions in data that declares an older minor
        for i, ev in enumerate(scene.get("events") if isinstance(scene.get("events"), list) else []):
            need = C.ACTION_SINCE.get(ev.get("action")) if isinstance(ev, dict) else None
            if need and declared[0] == need[0] and declared[:2] < need:
                out.append(("ERROR", f"events[{i}].action", f"'{ev['action']}' needs contract {C.CONTRACT_NAME}/{need[0]}.{need[1]} "
                                                            f"or newer; this data declares {C.CONTRACT_NAME}/{declared[0]}.{declared[1]}"))
    return out


def _map_frame(scene: Dict[str, Any]) -> Any:
    from .projection import MapFrame, ProjectionError
    try:
        return MapFrame(scene["map"]) if isinstance(scene.get("map"), dict) else None
    except ProjectionError:
        return None


def map_issues(scene: Dict[str, Any], ctx: SceneContext, declared: Optional[Tuple[int, int, int]] = None) -> List[Issue3]:
    """HSD 1.2 map mode (Phase 2.1): the `map` frame, `features`, `layers`, `legend` (history/cartography.py)."""
    from . import cartography as K
    from .projection import MapFrame, ProjectionError
    out: List[Issue3] = []
    spec = scene.get("map")
    if spec is None:
        for k in ("features", "layers", "legend", "network", "hubs", "links"):
            if scene.get(k) is not None:
                out.append(("ERROR", k, f"'{k}' needs a map: frame (projection + bounds) in the same scene"))
        return out
    out.extend(K.frame_issues(spec))
    if scene.get("map_asset") is not None:
        out.append(("ERROR", "map", "give either map_asset (a registry image) or map (a projected vector frame), not both"))
    frame = None
    try:
        frame = MapFrame(spec) if isinstance(spec, dict) else None
    except ProjectionError:
        frame = None
    if isinstance(spec, dict) and spec.get("basemap") is not None:
        _asset(spec["basemap"], ctx, "map.basemap", out, kinds=("map_base",))
        if ctx.registry is not None:
            a, _ = ctx.registry.resolve(spec["basemap"]) if isinstance(spec["basemap"], str) else (None, None)
            if a is not None:
                out.extend(("ERROR", "map.basemap", m) for m in K.basemap_issues(a.record))
    feats = scene.get("features")
    if isinstance(feats, list):
        for i, it in enumerate(feats):
            if isinstance(it, dict):
                fi = K.feature_issues(it, f"features[{i}]", spec if isinstance(spec, dict) else None)
                out.extend(fi)
                if frame is not None and not any(lv == "ERROR" and ".geometry" in p for lv, p, _ in fi):
                    w = K.outside_frame_issue(it, frame, f"features[{i}]")
                    if w:
                        out.append(w)
    if scene.get("layers") is not None:
        out.extend(K.layer_issues(scene["layers"]))
    if scene.get("legend") is not None:
        out.extend(K.legend_issues(scene["legend"]))
    from . import routes as R  # HSD 1.4 (Phase 2.2): reveal_route / follow_route, segments, waypoints
    out.extend(R.route_issues(scene, frame, sorted(ctx.sources) if ctx.sources else None, declared or ctx.contract))
    from . import network as NW  # Phase 4.2: hubs, links, flows, reveal_network / highlight_path
    out.extend(NW.network_issues(scene, frame, sorted(ctx.sources) if ctx.sources else None, declared or ctx.contract))
    return out


def _event_checks(ev: Dict[str, Any], p: str, targets: Set[str], out: List[Issue3]) -> None:
    d = ev.get("duration_s")
    if d is not None and not (_num(d) and 0 < d <= C.MAX_EVENT_DURATION_S):
        out.append(("ERROR", f"{p}.duration_s", f"duration_s must be > 0 and <= {C.MAX_EVENT_DURATION_S:g} seconds"))
    t = ev.get("target")
    if t is not None and t not in targets:
        out.append(("ERROR", f"{p}.target", f"target '{t}' is not a declared scene element"))
    has_cue = ev.get("cue") not in (None, "")
    if has_cue and not (_num(ev.get("fallback_s")) and ev["fallback_s"] >= 0):
        out.append(("ERROR", f"{p}.fallback_s", "a cue needs a numeric fallback_s >= 0 so timing stays deterministic without speech alignment"))
    if "fallback_s" in ev and not has_cue:
        out.append(("WARN", f"{p}.fallback_s", "fallback_s without a cue is ignored; use at_s"))
    if "at_s" in ev and not (_num(ev["at_s"]) and ev["at_s"] >= 0):
        out.append(("ERROR", f"{p}.at_s", "at_s must be a number >= 0"))
    if "at" in ev and not C.is_unit(ev["at"]):
        out.append(("ERROR", f"{p}.at", "at must be a scene-progress value in [0, 1]"))
    timings = [k for k in ("cue", "at_s", "at") if ev.get(k) not in (None, "")]
    if not timings:
        out.append(("ERROR", p, "event has no timing: give cue + fallback_s, at_s or at (no hidden default start)"))
    elif "at_s" in timings and "at" in timings:
        out.append(("ERROR", p, "give either at_s or at, not both"))


# ------------------------------------------------------------------------------------------------ project
def project_context(vdir: Path, doc: Dict[str, Any], verify_hash: bool = True) -> Tuple[SceneContext, List[Issue3]]:
    hist = doc.get("history")
    out: List[Issue3] = []
    if not isinstance(hist, dict):
        return SceneContext(), [("ERROR", "history", "history must be a mapping")]
    for k in hist:
        if k not in C.PROJECT_KEYS:
            close = difflib.get_close_matches(str(k), C.PROJECT_KEYS, n=1, cutoff=0.6)
            out.append(("ERROR", f"history.{k}", f"unknown field '{k}'" + (f" (did you mean '{close[0]}'?)" if close else "")))
    if hist.get("contract") in (None, ""):
        out.append(("ERROR", "history.contract", f"missing contract version (add contract: {C.CONTRACT_NAME}/{C.CONTRACT_VERSION})"))
    else:
        ok, msg = C.compatibility(hist["contract"])
        if not ok:
            out.append(("ERROR", "history.contract", msg))
    sids, sissues = source_issues(hist.get("sources"))
    out.extend(sissues)
    reg = load_for_project(Path(vdir), hist, verify_hash=verify_hash)
    out.extend((lvl, "history.asset_registry", msg) for lvl, msg in reg.issues)
    types, supports = source_meta(hist.get("sources"))
    ok, _ = C.compatibility(hist.get("contract"))
    ctx = SceneContext(sources=sids, registry=reg, source_types=types, source_supports=supports,
                       contract=C.parse_version(hist.get("contract")) if ok else None)
    fmts = hist.get("formats")  # Phase 2.4 (HSD 1.9): the export formats lint checks each map layout at
    if fmts is not None:
        from .layout import FORMATS
        if ctx.contract is not None and ctx.contract[:2] < C.FIELD_SINCE[("project", "formats")]:
            out.append(("ERROR", "history.formats", f"needs contract {C.CONTRACT_NAME}/1.9.0 or newer"))
        if not (isinstance(fmts, list) and fmts and all(f in FORMATS for f in fmts)):
            out.append(("ERROR", "history.formats", f"must be a non-empty list of {', '.join(FORMATS)}"))
    assets = hist.get("assets")
    if assets is not None:
        if not isinstance(assets, list):
            out.append(("ERROR", "history.assets", "must be a list of asset ids"))
        else:
            for i, aid in enumerate(assets):
                _asset(aid, ctx, f"history.assets[{i}]", out)
    return ctx, out


def project_issues(vdir: Path, doc: Dict[str, Any], pkg_root: Optional[Path] = None) -> List[Tuple[int, str, str]]:
    """Lint items (slide 0 = project) for a video.yaml that has a ``history:`` block."""
    if "history" not in doc:
        return []
    _, issues = project_context(vdir, doc)
    res = [(0, lvl, f"history: {path}: {msg}") for lvl, path, msg in issues]
    themes = registered_themes(pkg_root) if pkg_root else registered_themes()
    t = themes.get(str(doc.get("theme") or "khordegir-dark"))
    if t is not None:
        fb = t.atlas_fallbacks()
        if fb:
            res.append((0, "INFO", f"history: theme '{t.name}' defines {len(C.ATLAS_TOKENS) - len(fb)}/{len(C.ATLAS_TOKENS)} "
                                   f"atlas tokens; the contract defaults are used for the rest (mazda-living-atlas defines all)"))
    return res


def history_scene_slides(slides: List[Any], schemas: Dict[str, Dict[str, Any]],
                         aliases: Dict[str, str]) -> List[Tuple[int, Dict[str, Any]]]:
    """(1-based slide number, slide) for slides whose template schema declares ``"history_scene": true``."""
    flagged = []
    for idx, s in enumerate(slides, start=1):
        if not isinstance(s, dict):
            continue
        name = aliases.get(str(s.get("template", "")).strip())
        if name and (schemas.get(name) or {}).get("history_scene") is True:
            flagged.append((idx, s))
    return flagged


def scene_of(slide: Dict[str, Any]) -> Dict[str, Any]:
    """The scene payload of a history-scene slide (its HSD keys)."""
    return {k: slide[k] for k in C.SCENE_TOP_KEYS if k in slide}


def slide_scene_issues(vdir: Path, doc: Dict[str, Any], slides: List[Any], schemas: Dict[str, Dict[str, Any]],
                       aliases: Dict[str, str]) -> List[Tuple[int, str, str]]:
    """Validate the scene payload of every slide whose template schema declares ``"history_scene": true``.
    No template declares it yet (Phase 2 adds the first); the hook is exercised by tests with a test template."""
    flagged = history_scene_slides(slides, schemas, aliases)
    if not flagged:
        return []
    res: List[Tuple[int, str, str]] = []
    if "history" not in doc:
        ctx = SceneContext()
        res.append((0, "ERROR", "history: slides use a historical scene template but video.yaml has no history: block "
                                f"(add history: {{contract: {C.CONTRACT_NAME}/{C.CONTRACT_VERSION}}})"))
    else:
        ctx, _ = project_context(vdir, doc)  # its own issues are reported once by project_issues
    seen: Dict[str, int] = {}
    for idx, s in flagged:
        scene = scene_of(s)
        for lvl, path, msg in validate_scene(scene, ctx, strict_keys=False):
            res.append((idx, lvl, f"history scene: {path}: {msg}"))
        if aliases.get(str(s.get("template", "")).strip()) == "history_map" and s.get("map_asset") is None and s.get("map") is None:
            res.append((idx, "ERROR", "history scene: give map_asset (a registry base image) or map (a projected frame)"))
        if s.get("units") and s.get("map") is None and aliases.get(str(s.get("template", "")).strip()) == "history_map":
            res.append((idx, "WARN", "history scene: units are drawn in map mode only (map: frame); with map_asset they "
                                     "are validated but not drawn"))
        if aliases.get(str(s.get("template", "")).strip()) == "history_map" and s.get("map") is None \
                and any(s.get(k) not in (None, [], {}) for k in ("network", "hubs", "links")):
            # Phase 2.4: a network is planned on the map frame's projection (hub sites are places with lon/lat or frame
            # coordinates, links are arc-length curves in map pixels); an image base map has no projection, so the
            # image mode cannot draw it — an ERROR rather than a slide that silently shows no network
            res.append((idx, "ERROR", "history scene: networks (network / hubs / links) are drawn in map mode only — "
                                      "image mode (map_asset) has no projection to place hubs and links on; give a "
                                      "map: frame (projection + bounds, optionally basemap) instead of map_asset"))
        if s.get("map") is not None:  # Phase 2.4: at every export format the project is authored for — labels the
            # placer cannot fit are dropped (never overlapped); fixed boxes that leave the frame or overlap are reported
            from .layout import layout_issues, framing_issues
            fmts = export_formats(doc, s)
            ref = "16:9" if "16:9" in fmts else fmts[0]  # Phase 2.4 framing lint: what the reference format shows
            for fmt in fmts:
                try:
                    res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in layout_issues(s, fmt))
                except Exception:  # invalid data is reported by validate_scene above
                    pass
                res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in framing_issues(s, fmt, ref))
        if aliases.get(str(s.get("template", "")).strip()) == "history_evidence":  # Phase 5.1: one record on screen
            from . import evidence as EV
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in EV.slide_issues(s))
            if s.get("evidence_annotations"):  # Phase 5.2: placement / honesty per export format
                from . import annotate as AN
                for fmt in export_formats(doc, s):
                    fw, fh = {"9:16": (1080, 1920), "1:1": (1080, 1080)}.get(fmt, (1920, 1080))
                    seen_msgs = set()
                    for lvl, msg in AN.slide_issues(s, fmt, fw, fh, ctx.registry):
                        if (lvl, msg) not in seen_msgs:
                            seen_msgs.add((lvl, msg))
                            res.append((idx, lvl, f"history scene: {msg}"))
        elif s.get("evidence_view") is not None:
            res.append((idx, "WARN", "history scene: evidence_view is drawn by the history_evidence template only"))
        if s.get("evidence_annotations") and aliases.get(str(s.get("template", "")).strip()) != "history_evidence":
            res.append((idx, "WARN", "history scene: annotations are drawn by the history_evidence template only"))
        if s.get("doc_transition") is not None:  # Phase 5.3: documentary scene transitions (doc_transitions.py)
            from .doc_transitions import field_issues as _dt_issues
            res.extend((idx, lvl, f"history scene: {msg}")
                       for lvl, msg in _dt_issues(s, aliases.get(str(s.get("template", "")).strip(), "")))
        if s.get("map_transition") is not None:  # Phase 2.4: transitions between map beats (transitions.py)
            from .transitions import field_issues as _mt_issues
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _mt_issues(s))
        if aliases.get(str(s.get("template", "")).strip()) == "history_map":  # Phase 2.4: beats end a hold before the slide ends
            from .timing import theme_hold, timing_issues as _clip_timing
            hold = theme_hold(s.get("theme") or doc.get("theme"))
            w, h = _slide_size(s, doc)
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _clip_timing(s, _slide_duration(s), hold, w, h))
        follows = any(isinstance(e, dict) and e.get("action") == "follow_route" for e in (s.get("events") or [])
                      if isinstance(s.get("events"), list))
        if s.get("map") is not None and isinstance(s.get("events"), list):  # Phase 2.2: routes run inside the slide
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _route_timing_lint(s))
            from .territories import timing_issues as _territory_timing  # Phase 2.3
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _territory_timing(scene_of(s), _slide_duration(s)))
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _network_timing_lint(s))
        if s.get("phases") is not None or isinstance(s.get("events"), list):  # Phase 3.2: battle inside the slide
            from .battle import timing_issues as battle_timing
            try:
                res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in battle_timing(scene, _slide_duration(s)))
            except Exception:  # malformed battle data is reported by battle_issues
                pass
        if s.get("camera_formats") is not None:  # Phase 2.4 (HSD 1.10): a camera per export format
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _camera_formats_lint(s, doc, follows))
        if s.get("label_formats") is not None:  # Phase 2.4 (HSD 1.11): label text / priority per export format
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _label_formats_lint(s, doc))
        if "camera" in s or follows:  # history_map camera: Phase 1.3 single move, or Phase 2.2 choreography (choreo.py)
            from . import choreo as CH
            if CH.is_choreography(s.get("camera")) or follows:
                res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in _choreography_lint(s, doc))
            else:
                from .stage_math import camera_issues
                res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in camera_issues(s["camera"]))
        if aliases.get(str(s.get("template", "")).strip()) == "history_timeline":  # Phase 4.1 (timeline_math)
            from .timeline_math import timeline_issues
            dur = s.get("duration")
            dur = float(dur) if isinstance(dur, (int, float)) and not isinstance(dur, bool) and dur > 0 else None
            if dur is None:
                res.append((idx, "INFO", "history scene: no explicit duration — reveal / camera times are not checked "
                                         "against the slide length (set duration: to check them)"))
            fmt = str(s.get("format") or doc.get("format") or "16:9")
            w, h = {"9:16": (1080, 1920), "1:1": (1080, 1080)}.get(fmt, (1920, 1080))
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in timeline_issues(scene, dur, w, h))
        sid = s.get("id")
        if isinstance(sid, str):
            if sid in seen:
                res.append((idx, "ERROR", f"history scene: id '{sid}' is already used by slide {seen[sid]}"))
            else:
                seen[sid] = idx
    if any(isinstance(s, dict) and s.get("map_transition") is not None for _, s in flagged):
        from .layout import FORMAT_SIZES
        from .transitions import sequence_issues
        sizes = [FORMAT_SIZES.get(f, FORMAT_SIZES["16:9"]) for f in export_formats(doc)]
        numbered = [(i, s) for i, s in enumerate(slides, start=1) if isinstance(s, dict)]
        res.extend((no, lvl, f"history scene: {msg}") for no, lvl, msg in sequence_issues(numbered, sizes))
    if any(isinstance(s, dict) and (s.get("doc_transition") is not None or s.get("map_transition") is not None)
           for _, s in flagged) and any(isinstance(s, dict) and s.get("doc_transition") is not None for s in slides):
        from .layout import FORMAT_SIZES
        from .doc_transitions import sequence_issues as _dt_sequence
        sizes = [FORMAT_SIZES.get(f, FORMAT_SIZES["16:9"]) for f in export_formats(doc)]
        numbered = []
        for i, s in enumerate(slides, start=1):
            if isinstance(s, dict):
                c = dict(s)
                c["template"] = aliases.get(str(s.get("template", "")).strip(), str(s.get("template", "")))
                numbered.append((i, c))
        res.extend((no, lvl, f"history scene: {msg}") for no, lvl, msg in _dt_sequence(numbered, sizes, doc.get("theme")))
    return res


def export_formats(doc: Dict[str, Any], s: Optional[Dict[str, Any]] = None) -> List[str]:
    """Formats a history slide is checked at: ``history.formats`` (HSD 1.9, Phase 2.4: the formats the project is
    authored and exported for, e.g. [16:9, 9:16]), else the slide's / project's ``format`` (16:9 by default)."""
    from .layout import FORMATS
    h = doc.get("history") if isinstance(doc.get("history"), dict) else {}
    fs = h.get("formats")
    if isinstance(fs, list) and fs and all(f in FORMATS for f in fs):
        return list(dict.fromkeys(fs))
    return [str((s or {}).get("format") or doc.get("format") or "16:9")]


def _slide_size(s: Dict[str, Any], doc: Dict[str, Any]) -> Tuple[int, int]:
    fmt = str(s.get("format") or doc.get("format") or "16:9")
    return {"9:16": (1080, 1920), "1:1": (1080, 1080)}.get(fmt, (1920, 1080))


def _slide_duration(s: Dict[str, Any]) -> Optional[float]:
    d = s.get("duration")
    return float(d) if isinstance(d, (int, float)) and not isinstance(d, bool) and d > 0 else None


def _choreography_lint(s: Dict[str, Any], doc: Dict[str, Any], camera: Any = None,
                       size: Optional[Tuple[int, int]] = None) -> List[Tuple[str, str]]:
    """Phase 2.2: camera keyframes (+ follow_route segments) resolved for the slide's frame and export size.
    Phase 2.4: ``camera`` / ``size`` lint a camera_formats entry at its own format (zoom floor, free band)."""
    from . import choreo as CH
    from . import stage_math as M
    from .projection import MapFrame, ProjectionError
    scene = scene_of(s)
    frame = vp = None
    if isinstance(s.get("map"), dict):
        try:
            frame = MapFrame(s["map"])
        except ProjectionError:
            frame = None
    if frame is None:
        return [("ERROR", "camera keyframes need map mode (a valid map: frame)")]
    w, h = size if size is not None else _slide_size(s, doc)
    from . import map_plan as MP
    if size is None:
        camera = s.get("camera")
    vp = MP.slide_viewport(camera, w, h, frame)
    free = None
    if MP._uses_inset(camera):
        try:
            one = {k: v for k, v in s.items() if k != "camera_formats"}
            one["camera"] = camera
            free = (MP.plan(one, w, h) or {}).get("free")
        except Exception:  # noqa: BLE001 — malformed data is reported elsewhere
            free = None
    dur = _slide_duration(s)
    out = []
    if dur is None:
        out.append(("INFO", "no explicit duration — camera keyframes are not checked against the slide length"))
    from . import routes as R
    follow = None
    try:  # follow_route events join the track as camera segments (overlaps with keyframes are errors)
        follow = R.follow_segments(scene, R.plan_routes(scene, frame, frame.width, frame.height)) or None
    except Exception:  # malformed route data is reported by route_issues
        follow = None
    if follow and not CH.is_choreography(camera):
        from .stage_math import camera_issues
        out.extend(camera_issues(camera) if camera is not None else [])
        camera = MP.legacy_as_choreography(camera)
    hooks = MP.battle_hooks(MP.battle_plan(s, frame))  # Phase 3.2: focus / fit on units, keyframes "on" a phase
    return out + CH.choreography_issues(camera, scene, dur, frame, vp, follow, free=free, **hooks)


def _camera_formats_lint(s: Dict[str, Any], doc: Dict[str, Any], follows: bool) -> List[Tuple[str, str]]:
    """camera_formats: {<format>: <camera>} — known formats, map mode, each camera linted at its format's size."""
    from . import choreo as CH
    from .layout import FORMAT_SIZES
    from .stage_math import camera_issues
    cf = s.get("camera_formats")
    if not isinstance(cf, dict):
        return [("ERROR", "camera_formats must be a mapping {<format>: <camera>} (formats: " + ", ".join(FORMAT_SIZES) + ")")]
    out: List[Tuple[str, str]] = []
    if s.get("map") in (None, ""):
        out.append(("ERROR", "camera_formats needs map mode (a map: frame); image mode has one camera"))
        return out
    fmts = export_formats(doc, s)
    for k, cam in cf.items():
        if k not in FORMAT_SIZES:
            out.append(("ERROR", f"camera_formats: unknown format '{k}' (expected {', '.join(FORMAT_SIZES)})"))
            continue
        if k not in fmts:
            out.append(("WARN", f"camera_formats.{k}: the project is not authored for {k} (history.formats: "
                                f"{', '.join(fmts)}), so this camera is not checked"))
        if not isinstance(cam, dict):
            out.append(("ERROR", f"camera_formats.{k} must be a camera mapping (choreography or single move)"))
            continue
        if CH.is_choreography(cam) or follows:
            out.extend((lvl, f"camera_formats.{k}: {msg}") for lvl, msg in
                       _choreography_lint(s, doc, cam, FORMAT_SIZES[k]))
        else:
            out.extend((lvl, f"camera_formats.{k}: {msg}") for lvl, msg in camera_issues(cam))
    return out


def _label_formats_lint(s: Dict[str, Any], doc: Dict[str, Any]) -> List[Tuple[str, str]]:
    """label_formats: {<format>: {<label id>: {label?, priority?}}} — known formats, ids that are labelled here
    (features, places, polities, network links), a non-empty label and / or a known priority."""
    from .cartography import PRIORITY_RANK
    from .layout import FORMAT_SIZES
    lf = s.get("label_formats")
    if not isinstance(lf, dict):
        return [("ERROR", "label_formats must be a mapping {<format>: {<label id>: {label, priority}}}")]
    if s.get("map") in (None, ""):
        return [("ERROR", "label_formats needs map mode (a map: frame)")]
    ids = set()
    for coll in ("features", "places", "polities", "links"):
        for it in s.get(coll) or []:
            if isinstance(it, dict) and it.get("id") is not None:
                ids.add(str(it["id"]))
    fmts = export_formats(doc, s)
    out: List[Tuple[str, str]] = []
    for k, over in lf.items():
        if k not in FORMAT_SIZES:
            out.append(("ERROR", f"label_formats: unknown format '{k}' (expected {', '.join(FORMAT_SIZES)})"))
            continue
        if k not in fmts:
            out.append(("WARN", f"label_formats.{k}: the project is not authored for {k} (history.formats: {', '.join(fmts)})"))
        if not isinstance(over, dict):
            out.append(("ERROR", f"label_formats.{k} must be a mapping {{<label id>: {{label, priority}}}}"))
            continue
        for lid, o in over.items():
            where = f"label_formats.{k}.{lid}"
            if str(lid) not in ids:
                out.append(("ERROR", f"{where}: no feature, place, polity or link with this id in the scene"))
            if not isinstance(o, dict) or not ({"label", "priority"} & set(o)):
                out.append(("ERROR", f"{where} must be a mapping with label and / or priority"))
                continue
            extra = set(o) - {"label", "priority"}
            if extra:
                out.append(("ERROR", f"{where}: unknown key(s) {', '.join(sorted(extra))} (label, priority)"))
            if "label" in o and not (isinstance(o["label"], str) and o["label"].strip()):
                out.append(("ERROR", f"{where}.label must be non-empty text"))
            if "priority" in o and o["priority"] not in PRIORITY_RANK:
                out.append(("ERROR", f"{where}.priority must be one of {', '.join(PRIORITY_RANK)}"))
    return out


def _route_timing_lint(s: Dict[str, Any]) -> List[Tuple[str, str]]:
    from . import routes as R
    from .projection import MapFrame, ProjectionError
    try:
        frame = MapFrame(s["map"]) if isinstance(s.get("map"), dict) else None
    except ProjectionError:
        frame = None
    try:
        return R.route_timing_issues(scene_of(s), frame, _slide_duration(s))
    except Exception:  # malformed route data is reported by route_issues
        return []


def _network_timing_lint(s: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Phase 4.2: links finish drawing and highlights end inside the slide."""
    from . import network as NW
    from .projection import MapFrame, ProjectionError
    try:
        frame = MapFrame(s["map"]) if isinstance(s.get("map"), dict) else None
    except ProjectionError:
        frame = None
    try:
        return NW.network_timing_issues(scene_of(s), frame, _slide_duration(s))
    except Exception:  # malformed network data is reported by network_issues
        return []
