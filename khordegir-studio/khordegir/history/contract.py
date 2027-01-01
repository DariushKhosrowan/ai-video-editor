"""Historical Scene Data (HSD) contract — versions, identifiers and controlled vocabularies.

This module is the single machine-readable statement of the contract described in
docs/historical-visual-system/SCENE-DATA-CONTRACT.md. Everything that validates, fingerprints or
(later) renders historical scene data imports its constants from here, so a vocabulary is never
spelt twice. Pure stdlib, no I/O.

Versioning (semantic):
* ``CONTRACT_VERSION`` — the HSD contract a project declares in ``video.yaml → history.contract``.
  A project is accepted when its MAJOR equals ours and its MINOR is not newer than ours.
  A newer minor or another major is a blocking error (never silently reinterpreted).
* ``REGISTRY_VERSION`` — the asset-registry file format (``registry_version`` in registry.json).
* ``ENGINE_VERSION`` — the Python/stage implementation of the contract; part of every scene
  fingerprint so a change in engine behaviour changes the fingerprint.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

CONTRACT_NAME = "hsd"
CONTRACT_VERSION = "1.14.0"  # 1.1: historical dates & uncertainty (Phase 1.2); 1.2: map frame, features, layers, legend (Phase 2.1); 1.3: timeline lanes + timeline (Phase 4.1); 1.4: route animation events, segments, waypoints (Phase 2.2); 1.5: sides, units, unit_pack (Phase 3.1); 1.6: territory polities, states, territory events (Phase 2.3); 1.7: battle phases + move_unit / unit_state / unit_strength / engage events (Phase 3.2); 1.8: network, hubs, links, reveal_network / highlight_path (Phase 4.2); 1.9: map_transition + history.formats (Phase 2.4); 1.10: camera_formats (per-format cameras, Phase 2.4 9:16 framing); 1.11: label_formats (per-format label text / priority, Phase 2.4); 1.12: evidence records + evidence_view (Phase 5.1); 1.13: annotations + reveal_annotation / hide_annotation (Phase 5.2); 1.14: doc_transition (documentary scene transitions, Phase 5.3); additive
REGISTRY_VERSION = "1.0.0"
ENGINE_VERSION = "1.15.0"  # 1.2.0: Phase 1.3 Stage history core + history_map; 1.3.0: Phase 2.1 cartographic layers; 1.4.0: Phase 4.1 history_timeline; 1.5.0: Phase 2.2 camera choreography + route animation; 1.6.0: Phase 3.1 units drawn in history_map; 1.7.0: Phase 2.3 territory states + transitions; 1.8.0: Phase 3.2 battle movements, states, engagements, phase card; 1.9.0: Phase 4.2 networks drawn in history_map; 1.10.0: Phase 2.4 vertical layouts, engagement-label placer, map transitions, pinned x264 threads; 1.11.0: Phase 2.4 per-format cameras, camera min_zoom (inset map + paper mat), inset: boxes views; 1.12.0: Phase 2.4 per-format labels (label_formats); 1.13.0: Phase 5.1 history_evidence template (evidence stills + provenance tag); 1.14.0: Phase 5.2 annotations drawn on history_evidence stills; 1.15.0: Phase 5.3 documentary scene transitions (doc paper, carry / push / match cut) on history_map / history_evidence / history_timeline. Bump on any behaviour change that can alter output

# Phase 2.4: libx264's output bytes depend on its thread count (and perf.decide picks it from the core count and the
# current load), so history renders pin it: same frames → same MP4 on every machine. 1 = what every reference hash
# in docs/historical-visual-system/HANDOFF.md was encoded with (perf: max(1, cores - 2) on the 2-core sandbox).
# Overridable (recorded in the render manifest): env KHORDEGIR_X264_THREADS=<n>; n = 0 lets perf decide (unpinned).
X264_THREADS = 1
X264_THREADS_ENV = "KHORDEGIR_X264_THREADS"


def x264_threads(env=None):
    """The pinned libx264 thread count for history renders (None = unpinned: perf decides as for other projects)."""
    import os
    raw = (env if env is not None else os.environ).get(X264_THREADS_ENV, "")
    if str(raw).strip() == "":
        return X264_THREADS
    try:
        n = int(str(raw).strip())
    except ValueError:
        raise ValueError(f"{X264_THREADS_ENV} must be a whole number (0 = unpinned), got {raw!r}")
    if n < 0:
        raise ValueError(f"{X264_THREADS_ENV} must be >= 0, got {n}")
    return n or None

# Stable identifiers: lowercase slug, dots / dashes / underscores allowed between segments.
# Visible labels are never identifiers (SCENE-DATA-CONTRACT §3).
ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9_.-]{0,94}[a-z0-9])?$")

CERTAINTY = ("high", "medium", "low", "disputed", "unknown")
# certainty levels that assert a fact and therefore need at least one source reference
ASSERTIVE_CERTAINTY = frozenset({"high", "medium"})

VISUAL_ACTIONS = ("reveal", "draw", "place", "move", "fill", "shift", "highlight", "connect", "compare", "settle",
                  "reveal_route", "follow_route",  # HSD 1.4 route animation (history/routes.py)
                  "reveal_territory", "transition_territory",  # Phase 2.3 territory states (history/territories.py)
                  "move_unit", "unit_state", "unit_strength", "engage",  # Phase 3.2 battle events (history/battle.py)
                  "reveal_network", "highlight_path",  # HSD 1.8 networks (history/network.py; Phase 4.2)
                  "reveal_annotation", "hide_annotation")  # HSD 1.13 annotations (history/annotate.py; Phase 5.2)
# easing tokens AI / authors may use; each maps to an existing Stage ease name (stage/core.js S.ease)
EASE_TOKENS = {
    "linear": "none",
    "soft_in_out": "sine.inOut",
    "soft_out": "power2.out",
    "slow_in_out": "power3.inOut",
    "gentle_settle": "power4.out",
}
MAX_EVENT_DURATION_S = 30.0

SOURCE_TYPES = ("primary_source", "secondary_source", "scholarly_source", "museum_record",
                "archive_record", "dataset", "editorial_note")

# Asset registry vocabularies (docs/historical-visual-system/schemas/asset-registry.schema.json mirrors these)
ASSET_KINDS = ("map_base", "map_overlay", "terrain", "unit_symbol", "unit_pack", "building_part", "artifact_photo",
               "document_scan", "illustration", "texture", "sound", "font")  # unit_pack: Phase 3.1 (history/units.py)
ASSET_FORMATS = ("svg", "png", "jpg", "webp", "json", "geojson", "woff2", "wav", "ogg")
# rights status gates use: verified → production; synthetic → development fixtures (own vector work, no claim);
# pending → development only, blocks production export; rejected → never usable.
RIGHTS_STATUS = ("verified", "synthetic", "pending", "rejected")
# what an asset *is*, so a reconstruction is never presented as archival evidence (brief Part 9.1)
RECONSTRUCTION_STATUS = ("authentic", "replica", "reconstruction", "illustrative", "synthetic")
UNACCEPTABLE_LICENSES = frozenset({"", "unknown", "unspecified", "all rights reserved", "none"})

# Atlas design tokens a historical scene reads from the theme. A theme that does not define one gets the
# explicit default below (the mazda-living-atlas value) — documented, never hidden. Keep in sync with
# khordegir/themes/mazda-living-atlas.js (tests/test_history_foundation.py checks it).
ATLAS_TOKENS = {
    "atlasPaper": "#E9E1D2", "atlasPaperDeep": "#D8CBB6", "atlasPaperLight": "#F5F0E7",
    "atlasInk": "#292923", "atlasInkSoft": "#5D5A50", "atlasRust": "#965447", "atlasSea": "#607A83",
    "atlasOlive": "#788064", "atlasGold": "#B99A61", "atlasNight": "#252A2A", "atlasLine": "#8A8173",
    "atlasGrid": "rgba(41,41,35,.12)", "atlasUncertain": "#858174", "atlasWater": "#CBD6D3",
    "atlasLand": "#E9E1D2", "atlasHighlight": "#D4A52A",
}

# Timeline lanes (Phase 4.1): what a lane is, and the atlas colour token it is drawn in (never a raw colour).
LANE_KINDS = ("civilization", "empire", "state", "dynasty", "ruler", "war", "politics", "economy", "culture",
              "religion", "other")
LANE_COLORS = ("atlasRust", "atlasSea", "atlasOlive", "atlasGold", "atlasInk", "atlasInkSoft", "atlasNight",
               "atlasLine", "atlasUncertain", "atlasHighlight")

# Scene payload collections: name → (required keys, optional keys, flags). Table-driven so later phases
# extend the contract by data. "factual": the item is a historical claim (needs certainty + sources rule).
# "point": keys holding one normalised [x, y]; "points": keys holding a list of them; "xy": separate x/y keys.
SCENE_COLLECTIONS = {
    "places": {"required": ("id", "label", "x", "y", "certainty"),
               "optional": ("kind", "priority", "source_refs", "asset_ref"),
               "factual": True, "xy": True},
    "routes": {"required": ("id", "points", "style", "certainty"),
               "optional": ("label", "direction", "source_refs"),
               "factual": True, "points": ("points",)},
    "territories": {"required": ("id", "date_label", "geometry", "certainty"),
                    "optional": ("label", "source_refs", "date"),
                    "factual": True, "points": ("geometry",), "min_points": {"geometry": 3}},
    "edges": {"required": ("id", "from", "to", "style", "certainty"),
              "optional": ("flow", "source_refs"),
              "factual": True, "refs": ("from", "to")},
    # historical events (dated claims) — not animation cues; a scene's `events` are cues (SCENE-DATA-CONTRACT §4)
    "chronology": {"required": ("id", "label", "date", "certainty"),
                   "optional": ("date_label", "lane", "source_refs"),
                   "factual": True},
    # map features (HSD 1.2, Phase 2.1): kind / geometry / label / style rules live in history/cartography.py
    "features": {"required": ("id", "kind", "geometry"),
                 "optional": ("label", "label_at", "priority", "certainty", "date", "date_label", "source_refs", "style",
                              "segments", "waypoints",  # HSD 1.4: per-stretch certainty + sites a route reveals (routes.py)
                              "polity", "valid", "status", "boundary"),  # Phase 2.3: territory states (territories.py)
                 "factual": True},
    # timeline lanes (Phase 4.1, history_timeline): parallel tracks a chronology item names in `lane`; not a claim
    "lanes": {"required": ("id", "label"),
              "optional": ("color", "kind"),
              "factual": False},
    # military sides and units (Phase 3.1, history/units.py): a side is a grouping, not a claim; a unit is a claim
    # (it was there, of that type); a `strength` (a unit's, or a side's army total) is a separate claim with its own
    # certainty and sources
    "sides": {"required": ("id", "label"),
              "optional": ("color", "strength", "source_refs"),
              "factual": False},
    "units": {"required": ("id", "side", "type", "anchor", "certainty"),
              "optional": ("label", "unit_pack", "formation", "facing", "strength", "placement", "source_refs"),
              "factual": True},
    # territory polities (Phase 2.3, history/territories.py): who a territory state belongs to; colour, hatch angle and
    # the one label per polity. A grouping, not a claim (each state is the claim)
    "polities": {"required": ("id", "label"),
                 "optional": ("color", "label_at", "priority"),
                 "factual": False},
    # historical networks (Phase 4.2, history/network.py): a hub is a site's role in a network (its importance is a
    # claim); a link is a connection between two hubs (a claim), with goods / migrating groups, a direction and an
    # ordinal volume that is a claim of its own (never an invented number)
    "hubs": {"required": ("id", "site", "importance", "certainty"),
             "optional": ("kind", "source_refs", "note"),
             "factual": True},
    "links": {"required": ("id", "from", "to", "certainty"),
              "optional": ("kind", "direction", "goods", "groups", "volume", "via", "curve", "date", "date_label",
                           "label", "source_refs", "note"),
              "factual": True},
    "events": {"required": ("id", "action", "duration_s"),
               "optional": ("target", "cue", "fallback_s", "at_s", "at", "ease",
                            # HSD 1.4 route animation (reveal_route / follow_route; history/routes.py)
                            "targets", "stagger_s", "route_style", "zoom", "offset", "smooth", "blend_s",
                            # Phase 2.3 territory events (reveal_territory / transition_territory; territories.py)
                            "from", "to", "change", "mode", "hold_s", "date_label",
                            # Phase 3.2 battle events (move_unit / unit_state / unit_strength / engage; history/battle.py;
                            # `to` is shared with the 2.3 territory events above); state / engagement / strength claims carry their own certainty + sources (battle_issues)
                            "path", "formation", "facing", "state", "strength", "casualties", "certainty",
                            "source_refs", "note", "label", "against",
                            # Phase 4.2 networks (reveal_network / highlight_path; history/network.py; `path` is shared
                            # with the 3.2 move_unit above: a list of hub ids in highlight_path)
                            "order"),
               "factual": False},
    # battle phases (Phase 3.2, history/battle.py): named time windows of a battle scene; a phase is a claim (this
    # happened, in this order) — certainty + sources like any other claim
    "phases": {"required": ("id", "label", "at_s", "duration_s", "certainty"),
               "optional": ("caption", "source_refs"),
               "factual": True},
    # evidence records (Phase 5.1, history/evidence.py): what a still on screen IS — original, replica, restoration,
    # reconstruction, illustration or synthetic fixture — its asset, the date of the thing, where it is held / what a
    # reconstruction is based on; a claim (attribution, date) with certainty + sources
    "evidence": {"required": ("id", "kind", "status", "label", "asset_ref", "certainty"),
                 "optional": ("date", "date_label", "holder", "accession", "basis", "source_refs"),
                 "factual": True},
    # annotations (Phase 5.2, history/annotate.py): a sourced claim drawn in image space on an evidence record —
    # point / circle / box / polygon / underline / detail inset, optional transcription / translation strip; geometry
    # is normalised to the image and checked by annotations.annotation_issues
    "evidence_annotations": {"required": ("id", "record", "shape", "label", "certainty"),
                    "optional": ("point", "r", "box", "points", "zoom", "reading", "transcription", "translation",
                                 "credit", "callout", "source_refs"),
                    "factual": True},
}
SCENE_TOP_KEYS = ("id", "contract", "seed", "period_label", "period", "chronology_order", "coordinate_space",
                  "map_asset", "source_refs", "asset_refs", "map", "layers", "legend", "timeline", "unit_pack",
                  "network", "map_transition", "doc_transition", "camera_formats", "label_formats", "evidence_view") + tuple(SCENE_COLLECTIONS)  # network: Phase 4.2 settings (history/network.py)
# keys holding a machine date or range (khordegir/history/dates.py); `period` is the scene-level one
DATE_FIELDS = ("date",)
# chronology_order: "chronological" = the scene states its chronology items are listed in time order (checked);
# "editorial" = listed for narrative reasons (not checked). Absent = no ordering claim (not checked).
CHRONOLOGY_ORDERS = ("chronological", "editorial")
# Contract minor that introduced a field. A scene/project declaring an older minor may not use it.
FIELD_SINCE = {
    ("scene", "period"): (1, 1), ("scene", "chronology_order"): (1, 1), ("scene", "chronology"): (1, 1),
    ("territories", "date"): (1, 1),
    ("scene", "map"): (1, 2), ("scene", "features"): (1, 2), ("scene", "layers"): (1, 2), ("scene", "legend"): (1, 2),
    ("scene", "lanes"): (1, 3), ("scene", "timeline"): (1, 3),
    ("features", "segments"): (1, 4), ("features", "waypoints"): (1, 4),
    ("events", "targets"): (1, 4), ("events", "stagger_s"): (1, 4), ("events", "route_style"): (1, 4),
    ("events", "zoom"): (1, 4), ("events", "offset"): (1, 4), ("events", "smooth"): (1, 4), ("events", "blend_s"): (1, 4),
    ("scene", "sides"): (1, 5), ("scene", "units"): (1, 5), ("scene", "unit_pack"): (1, 5),
    ("scene", "polities"): (1, 6),
    ("features", "polity"): (1, 6), ("features", "valid"): (1, 6), ("features", "status"): (1, 6), ("features", "boundary"): (1, 6),
    ("events", "from"): (1, 6), ("events", "to"): (1, 6), ("events", "change"): (1, 6), ("events", "mode"): (1, 6),
    ("events", "hold_s"): (1, 6), ("events", "date_label"): (1, 6),
    # HSD 1.7 = Phase 3.2 battle (history/battle.py): phases + the battle event keys (`to` is 1.6, shared with 2.3)
    ("scene", "phases"): (1, 7),
    **{("events", k): (1, 7) for k in ("path", "formation", "facing", "state", "strength", "casualties",
                                       "certainty", "source_refs", "note", "label", "against")},
    # HSD 1.8 = Phase 4.2 networks (history/network.py); events `path` is 1.7 (3.2 battle), reused by highlight_path
    ("scene", "network"): (1, 8), ("scene", "hubs"): (1, 8), ("scene", "links"): (1, 8),
    ("events", "order"): (1, 8),
    # HSD 1.9 = Phase 2.4 map integration & export: slide-level map_transition (history_map beats that hand over to the
    # next map slide; history/transitions.py) and the project's history.formats (export formats lint checks the layout at)
    ("scene", "map_transition"): (1, 9), ("project", "formats"): (1, 9),
    # HSD 1.10 = Phase 2.4 9:16 framing: camera_formats (a history_map camera per export format, map_plan.active_camera)
    ("scene", "camera_formats"): (1, 10),
    # HSD 1.11 = Phase 2.4 9:16 labels: label_formats (a label's text / priority per export format, map_plan.apply_label_formats)
    ("scene", "label_formats"): (1, 11),
    # HSD 1.12 = Phase 5.1 evidence / reconstruction provenance (history/evidence.py, template history_evidence)
    ("scene", "evidence"): (1, 12), ("scene", "evidence_view"): (1, 12),
    # HSD 1.13 = Phase 5.2 annotations on images and documents (history/annotate.py)
    ("scene", "evidence_annotations"): (1, 13),
    # HSD 1.14 = Phase 5.3 documentary scene transitions (history/doc_transitions.py)
    ("scene", "doc_transition"): (1, 14),
}
# event actions added after 1.0 that validate_scene dates here (routes.py and territories.ACTIONS_SINCE date their own)
ACTION_SINCE = {"move_unit": (1, 7), "unit_state": (1, 7), "unit_strength": (1, 7), "engage": (1, 7),
                "reveal_annotation": (1, 13), "hide_annotation": (1, 13)}
ENUMS = {
    ("evidence_annotations", "shape"): ("point", "circle", "box", "polygon", "underline", "detail"),
    ("evidence_annotations", "reading"): ("observation", "interpretation"),
    ("evidence_annotations", "callout"): ("near", "paper"),
    ("evidence", "kind"): ("object", "document", "inscription", "manuscript", "photograph", "map", "site", "artwork", "coin"),
    ("evidence", "status"): ("authentic", "replica", "restoration", "reconstruction", "illustrative", "synthetic"),
    ("places", "kind"): ("city", "settlement", "port", "fort", "camp", "landmark", "region"),
    ("places", "priority"): ("primary", "secondary", "minor"),
    ("routes", "style"): ("solid", "dashed", "dotted", "corridor", "uncertainty_band"),
    ("routes", "direction"): ("forward", "reverse", "both", "unknown"),
    ("edges", "style"): ("solid", "dashed", "dotted", "corridor"),
    ("events", "action"): VISUAL_ACTIONS,
    ("lanes", "kind"): LANE_KINDS,
    ("lanes", "color"): LANE_COLORS,
    ("sides", "color"): LANE_COLORS,
    ("units", "placement"): ("schematic", "approximate", "attested"),
    ("polities", "color"): LANE_COLORS,
    ("polities", "priority"): ("primary", "secondary", "minor"),
    ("features", "status"): ("controlled", "claimed"),
    ("features", "boundary"): ("defined", "approximate", "conjectural"),
    ("events", "change"): ("expansion", "loss", "fragmentation", "merge", "replace"),
    ("events", "mode"): ("crossfade", "morph"),
    ("events", "ease"): tuple(EASE_TOKENS),
}
# certainty ↔ sources (beyond "high/medium need a source"): a high-certainty claim should rest on more than an
# editorial note; a disputed claim should cite the sources that disagree.
EDITORIAL_SOURCE_TYPES = frozenset({"editorial_note"})
DISPUTED_MIN_SOURCES = 2
COORDINATE_SPACES = ("map_viewbox",)

# video.yaml → history: (project block)
PROJECT_KEYS = ("contract", "asset_registry", "sources", "assets", "notes", "formats")  # formats: HSD 1.9 (Phase 2.4)
SOURCE_KEYS_REQUIRED = ("id", "title", "type", "note")
SOURCE_KEYS_OPTIONAL = ("author", "year", "page", "url", "access_date", "supports")


def parse_version(text) -> Optional[Tuple[int, int, int]]:
    """'hsd/1.0', '1.0', '1.0.0' → (1, 0, 0). Anything else → None (never guessed)."""
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        text = str(text)
    if not isinstance(text, str):
        return None
    s = text.strip()
    if s.lower().startswith(CONTRACT_NAME + "/"):
        s = s[len(CONTRACT_NAME) + 1:]
    m = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?", s)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)


def compatibility(declared, supported: str = CONTRACT_VERSION) -> Tuple[bool, str]:
    """(ok, message). Same major and a minor no newer than ours is accepted."""
    want = parse_version(declared)
    have = parse_version(supported)
    if want is None:
        return False, f"invalid contract version '{declared}' (expected e.g. '{CONTRACT_NAME}/{supported}')"
    assert have is not None
    if want[0] != have[0]:
        return False, (f"contract {CONTRACT_NAME}/{'.'.join(map(str, want))} has another major version than this "
                       f"Studio ({CONTRACT_NAME}/{supported}); migrate the project or update the Studio")
    if want[1] > have[1]:
        return False, (f"contract {CONTRACT_NAME}/{'.'.join(map(str, want))} is newer than this Studio "
                       f"({CONTRACT_NAME}/{supported}); update the Studio")
    return True, ""


def is_id(value) -> bool:
    return isinstance(value, str) and bool(ID_RE.match(value))


def is_unit(value) -> bool:
    """A normalised map-viewBox coordinate: a real number in [0, 1] (bools are not numbers)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0.0 <= float(value) <= 1.0
