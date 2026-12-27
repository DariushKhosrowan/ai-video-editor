"""Historical documentary visual system — engine foundation (Phases 1.1–1.2).

Modules
* ``contract``     — HSD contract version, id rules, controlled vocabularies, atlas token defaults.
* ``determinism``  — canonical JSON, fingerprints, fx.js-identical seeded RNG.
* ``registry``     — asset registry (stable ids → local, licensed, hashed files).
* ``themes``       — theme registration as the Stage sees it (themes/*.js → Stage.defineTheme).
* ``dates``        — historical dates & ranges: BCE/CE, precision, calendars (never converted), ordering.
* ``validate``     — semantic validation, wired into ``lint.lint_video`` (the pre-render gate).
* ``coverage``     — per-claim source coverage report.

``project_report`` backs ``python3 -m khordegir history <project>``: validation plus a reproducibility
fingerprint of everything that determines the historical output.
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path
from typing import Any, Dict, List

from . import contract
from .contract import CONTRACT_VERSION, ENGINE_VERSION

__all__ = ["contract", "CONTRACT_VERSION", "ENGINE_VERSION", "project_report"]


def _plain(obj: Any) -> Any:
    """YAML may yield dates; make the data JSON-plain the same way on every machine."""
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, (_dt.date, _dt.datetime)):
        return obj.isoformat()
    return obj


def _asset_ids(doc: Dict[str, Any]) -> List[str]:
    ids: List[str] = []
    hist = doc.get("history") if isinstance(doc.get("history"), dict) else {}
    ids += [a for a in (hist.get("assets") or []) if isinstance(a, str)]
    for s in doc.get("slides") or []:
        if not isinstance(s, dict):
            continue
        if isinstance(s.get("map_asset"), str):
            ids.append(s["map_asset"])
        ids += [a for a in (s.get("asset_refs") or []) if isinstance(a, str)]
        for coll in contract.SCENE_COLLECTIONS:
            for it in s.get(coll) or []:
                if isinstance(it, dict) and isinstance(it.get("asset_ref"), str):
                    ids.append(it["asset_ref"])
    return sorted(set(ids))


def project_report(project: str | Path) -> Dict[str, Any]:
    import yaml

    from .determinism import fingerprint
    from .themes import registered_themes
    from .coverage import source_coverage
    from .validate import history_scene_slides, project_context
    from ..lint import lint_video, load_schemas

    p = Path(project)
    vdir = p.parent if p.is_file() else p
    ypath = p if p.is_file() else vdir / "video.yaml"
    doc = _plain(yaml.safe_load(ypath.read_text(encoding="utf-8")) or {})
    issues = lint_video(vdir)
    hist_issues = [i for i in issues if "history" in i[2] or "theme" in i[2]]
    theme_name = str(doc.get("theme") or "khordegir-dark")
    th = registered_themes().get(theme_name)
    ctx, _ = project_context(vdir, doc) if isinstance(doc.get("history"), dict) else (None, [])
    used = _asset_ids(doc)
    schemas, aliases = load_schemas()
    slides = doc.get("slides") if isinstance(doc.get("slides"), list) else []
    coverage = source_coverage(doc, history_scene_slides(slides, schemas, aliases))
    assets = ctx.registry.fingerprint_entries(used) if ctx and ctx.registry else []
    basis = {
        "contract": CONTRACT_VERSION,
        "engine": ENGINE_VERSION,
        "theme": {"name": theme_name, "sha256": th.sha256 if th else None, "version": th.version if th else None},
        "assets": assets,
        "project": doc,
    }
    return {
        "project": str(vdir),
        "contract": f"{contract.CONTRACT_NAME}/{CONTRACT_VERSION}",
        "declared_contract": (doc.get("history") or {}).get("contract") if isinstance(doc.get("history"), dict) else None,
        "engine": ENGINE_VERSION,
        "theme": basis["theme"],
        "assets": assets,
        "unresolved_assets": [a for a in used if not any(e["id"] == a for e in assets)],
        "sources": sorted(ctx.sources) if ctx else [],
        "source_coverage": coverage,
        "errors": [list(i) for i in issues if i[1] == "ERROR"],
        "history_issues": [list(i) for i in hist_issues],
        "fingerprint": fingerprint(basis),
    }
