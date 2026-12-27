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
from .registry import AssetRegistry, load_for_project
from .themes import PSEUDO_THEMES, registered_themes

Issue3 = Tuple[str, str, str]  # (level, path, message)


@dataclass
class SceneContext:
    sources: Set[str] = field(default_factory=set)
    registry: Optional[AssetRegistry] = None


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
    return ids, out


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
    if "contract" in scene:
        ok, msg = C.compatibility(scene["contract"])
        if not ok:
            out.append(("ERROR", "contract", msg))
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
    declared: Dict[str, str] = {}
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
                if iid in declared:
                    out.append(("ERROR", f"{coll}[{i}].id", f"duplicate id '{iid}' (already a {declared[iid]})"))
                else:
                    declared[iid] = coll
    places = {i for i, c in declared.items() if c == "places"}
    targets = {i for i, c in declared.items() if c != "events"}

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
            if coll == "events":
                _event_checks(it, p, targets, out)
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
    ctx = SceneContext(sources=sids, registry=reg)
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


def slide_scene_issues(vdir: Path, doc: Dict[str, Any], slides: List[Any], schemas: Dict[str, Dict[str, Any]],
                       aliases: Dict[str, str]) -> List[Tuple[int, str, str]]:
    """Validate the scene payload of every slide whose template schema declares ``"history_scene": true``.
    No template declares it yet (Phase 2 adds the first); the hook is exercised by tests with a test template."""
    flagged = []
    for idx, s in enumerate(slides, start=1):
        if not isinstance(s, dict):
            continue
        name = aliases.get(str(s.get("template", "")).strip())
        if name and (schemas.get(name) or {}).get("history_scene") is True:
            flagged.append((idx, s))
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
        scene = {k: s[k] for k in C.SCENE_TOP_KEYS if k in s}
        for lvl, path, msg in validate_scene(scene, ctx, strict_keys=False):
            res.append((idx, lvl, f"history scene: {path}: {msg}"))
        if "camera" in s:  # history_map camera move (template field, Phase 1.3; stage_math.camera_issues)
            from .stage_math import camera_issues
            res.extend((idx, lvl, f"history scene: {msg}") for lvl, msg in camera_issues(s["camera"]))
        sid = s.get("id")
        if isinstance(sid, str):
            if sid in seen:
                res.append((idx, "ERROR", f"history scene: id '{sid}' is already used by slide {seen[sid]}"))
            else:
                seen[sid] = idx
    return res
