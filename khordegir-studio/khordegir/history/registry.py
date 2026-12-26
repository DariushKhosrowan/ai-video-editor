"""Historical asset registry: stable IDs → local, licensed, hashed files.

Registry file format (``registry_version`` 1.x, schema in
docs/historical-visual-system/schemas/asset-registry.schema.json)::

    {"registry_version": "1.0.0",
     "assets": [{"id": "map.synthetic.open_valley", "name": "...", "kind": "map_base",
                 "file": "synthetic/open-valley.svg", "format": "svg", "sha256": "…",
                 "license": "…", "creator": "…", "rights_status": "synthetic",
                 "attribution": "…", "reconstruction": "synthetic", "period": "…", ...}]}

Rules (brief Part 9.1, SCENE-DATA-CONTRACT §8):
* ``file`` is relative to the registry file's folder, local only (no URL, no absolute path, no ``..``).
* the file must exist and match its pinned ``sha256`` — an edited asset is a new asset version.
* an unknown / unacceptable licence or ``rights_status: rejected`` is a blocking error.
* resolution is exact: an unknown ID is an error with a suggestion, never a silent substitute.
* the built-in registry (``khordegir/assets/history/registry.json``) and an optional project registry are
  merged; the same ID in both is a blocking error, never an override.
* every listing is sorted by ID, so output never depends on file order.
"""
from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

from . import contract as C
from .determinism import file_sha256

PKG_ROOT = Path(__file__).resolve().parents[1]
BUILTIN_REGISTRY = PKG_ROOT / "assets" / "history" / "registry.json"

ASSET_REQUIRED = ("id", "name", "kind", "file", "format", "sha256", "license", "creator",
                  "rights_status", "attribution", "reconstruction", "period")
ASSET_OPTIONAL = ("region", "culture", "category", "themes", "source_url", "license_url",
                  "historical_refs", "dimensions", "notes")

Issue = Tuple[str, str]  # (level, message)


@dataclass(frozen=True)
class Asset:
    id: str
    record: Dict[str, Any]
    path: Path
    registry: Path

    @property
    def production_ready(self) -> bool:
        return self.record.get("rights_status") == "verified"


@dataclass
class AssetRegistry:
    assets: Dict[str, Asset] = field(default_factory=dict)
    issues: List[Issue] = field(default_factory=list)
    sources: List[Path] = field(default_factory=list)

    def ids(self) -> List[str]:
        return sorted(self.assets)

    def resolve(self, asset_id: str) -> Tuple[Optional[Asset], Optional[str]]:
        """Exact lookup. Returns (asset, None) or (None, error message with a suggestion)."""
        a = self.assets.get(asset_id)
        if a is not None:
            return a, None
        close = difflib.get_close_matches(str(asset_id), self.ids(), n=1, cutoff=0.6)
        hint = f" (did you mean '{close[0]}'? assets are never substituted automatically)" if close else ""
        return None, f"unknown asset id '{asset_id}'{hint}"

    def fingerprint_entries(self, ids) -> List[Dict[str, str]]:
        out = []
        for i in sorted(set(ids)):
            a = self.assets.get(i)
            if a:
                out.append({"id": i, "sha256": str(a.record.get("sha256", "")).lower()})
        return out


def _safe_rel(file_value: str) -> Optional[str]:
    if not isinstance(file_value, str) or not file_value.strip():
        return "file must be a non-empty relative path"
    v = file_value.strip()
    if "://" in v or v.startswith(("data:", "//")):
        return f"file '{v}' is a URL; assets must be local (no runtime network)"
    p = PurePosixPath(v.replace("\\", "/"))
    if p.is_absolute() or (len(v) > 1 and v[1] == ":"):
        return f"file '{v}' is absolute; use a path relative to the registry folder"
    if ".." in p.parts:
        return f"file '{v}' leaves the registry folder"
    return None


def _check_record(rec: Any, where: str, base: Path, verify_hash: bool) -> Tuple[Optional[Asset], List[Issue]]:
    issues: List[Issue] = []
    if not isinstance(rec, dict):
        return None, [("ERROR", f"{where}: asset entry must be a mapping")]
    aid = rec.get("id")
    label = f"{where} asset '{aid}'" if aid else f"{where} asset"
    for k in ASSET_REQUIRED:
        if k not in rec or rec[k] is None or (isinstance(rec[k], str) and not rec[k].strip()):
            issues.append(("ERROR", f"{label}: missing required field '{k}'"))
    for k in rec:
        if k not in ASSET_REQUIRED and k not in ASSET_OPTIONAL:
            issues.append(("ERROR", f"{label}: unknown field '{k}'"))
    if aid is not None and not C.is_id(aid):
        issues.append(("ERROR", f"{label}: invalid id (lowercase slug: a-z 0-9 . _ -)"))
    def enum(key, allowed):
        v = rec.get(key)
        if v is not None and v not in allowed:
            issues.append(("ERROR", f"{label}: invalid {key} '{v}' (expected {', '.join(allowed)})"))
    enum("kind", C.ASSET_KINDS)
    enum("format", C.ASSET_FORMATS)
    enum("rights_status", C.RIGHTS_STATUS)
    enum("reconstruction", C.RECONSTRUCTION_STATUS)

    lic = str(rec.get("license", "")).strip().lower()
    if "license" in rec and lic in C.UNACCEPTABLE_LICENSES:
        issues.append(("ERROR", f"{label}: licence '{rec.get('license')}' is unknown or unacceptable; the asset cannot be used"))
    rs = rec.get("rights_status")
    if rs == "rejected":
        issues.append(("ERROR", f"{label}: rights_status is 'rejected'; the asset cannot be used"))
    elif rs == "pending":
        issues.append(("WARN", f"{label}: rights not verified yet (rights_status: pending) — development only, blocks production export"))
    if rs == "synthetic" and rec.get("reconstruction") not in ("synthetic", "illustrative"):
        issues.append(("ERROR", f"{label}: a synthetic asset must be marked reconstruction: synthetic or illustrative"))
    if rec.get("reconstruction") in ("authentic",) and rs == "synthetic":
        issues.append(("ERROR", f"{label}: a synthetic asset cannot be labelled authentic"))
    sha = rec.get("sha256")
    if sha is not None and not (isinstance(sha, str) and len(sha) == 64 and all(c in "0123456789abcdefABCDEF" for c in sha)):
        issues.append(("ERROR", f"{label}: sha256 must be 64 hex characters"))
    themes = rec.get("themes")
    if themes is not None and not (isinstance(themes, list) and all(isinstance(t, str) for t in themes)):
        issues.append(("ERROR", f"{label}: themes must be a list of theme names"))

    bad = _safe_rel(rec.get("file")) if "file" in rec else None
    path = None
    if bad:
        issues.append(("ERROR", f"{label}: {bad}"))
    elif "file" in rec:
        path = (base / str(rec["file"]).strip()).resolve()
        fmt = rec.get("format")
        if fmt and path.suffix.lower().lstrip(".") != str(fmt).lower() and not (fmt == "jpg" and path.suffix.lower() == ".jpeg"):
            issues.append(("ERROR", f"{label}: file extension '{path.suffix}' does not match format '{fmt}'"))
        if not path.is_file():
            issues.append(("ERROR", f"{label}: missing local file '{rec['file']}'"))
        elif verify_hash and isinstance(sha, str) and len(sha) == 64:
            actual = file_sha256(path)
            if actual.lower() != sha.lower():
                issues.append(("ERROR", f"{label}: sha256 mismatch for '{rec['file']}' (registry {sha[:12]}…, file {actual[:12]}…); "
                                        "an edited asset needs a new version/id and an updated hash"))
    if any(lvl == "ERROR" for lvl, _ in issues) or not C.is_id(aid) or path is None:
        return None, issues
    return Asset(id=aid, record=dict(rec), path=path, registry=base), issues


def load_registry_file(path: Path, verify_hash: bool = True) -> AssetRegistry:
    reg = AssetRegistry(sources=[path])
    where = path.name
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        reg.issues.append(("ERROR", f"asset registry not found: {path}"))
        return reg
    except Exception as exc:
        reg.issues.append(("ERROR", f"asset registry {where} is not valid JSON: {exc}"))
        return reg
    if not isinstance(doc, dict):
        reg.issues.append(("ERROR", f"asset registry {where} must be a JSON object"))
        return reg
    for k in doc:
        if k not in ("registry_version", "assets", "notes"):
            reg.issues.append(("ERROR", f"asset registry {where}: unknown top-level field '{k}'"))
    ok, msg = C.compatibility(doc.get("registry_version"), C.REGISTRY_VERSION)
    if not ok:
        reg.issues.append(("ERROR", f"asset registry {where}: {msg.replace('contract', 'registry format')}"))
        return reg
    assets = doc.get("assets")
    if not isinstance(assets, list):
        reg.issues.append(("ERROR", f"asset registry {where}: 'assets' must be a list"))
        return reg
    base = Path(path).resolve().parent
    for i, rec in enumerate(assets):
        asset, iss = _check_record(rec, f"{where}[{i}]", base, verify_hash)
        reg.issues.extend(iss)
        if asset is None:
            continue
        if asset.id in reg.assets:
            reg.issues.append(("ERROR", f"{where}: duplicate asset id '{asset.id}'"))
            continue
        reg.assets[asset.id] = asset
    return reg


def merge(*regs: AssetRegistry) -> AssetRegistry:
    out = AssetRegistry()
    for r in regs:
        out.issues.extend(r.issues)
        out.sources.extend(r.sources)
        for aid in r.ids():
            if aid in out.assets:
                out.issues.append(("ERROR", f"asset id '{aid}' is defined in both {out.assets[aid].registry} and "
                                            f"{r.assets[aid].registry}; ids are never overridden — rename one"))
                continue
            out.assets[aid] = r.assets[aid]
    return out


def load_for_project(vdir: Path, history: Optional[Dict[str, Any]] = None, verify_hash: bool = True,
                     builtin: Path = BUILTIN_REGISTRY) -> AssetRegistry:
    """The built-in registry plus the project's own (``history.asset_registry``, relative to the project)."""
    regs = [load_registry_file(builtin, verify_hash)]
    rel = (history or {}).get("asset_registry")
    if rel not in (None, "", "builtin"):
        bad = _safe_rel(str(rel))
        if bad:
            r = AssetRegistry()
            r.issues.append(("ERROR", f"history.asset_registry: {bad.replace('file ', 'path ')}"))
            regs.append(r)
        else:
            regs.append(load_registry_file((Path(vdir) / str(rel)).resolve(), verify_hash))
    return merge(*regs)
