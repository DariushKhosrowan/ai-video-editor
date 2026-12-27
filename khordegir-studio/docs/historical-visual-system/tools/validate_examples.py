#!/usr/bin/env python3
"""Validate historical visual-system schemas and illustrative data fixtures.

This checks structure only. It does not prove history, rights, assets, calibration,
registered Studio templates, deterministic rendering, or preview/export parity.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT.parents[1]  # khordegir-studio/
SCHEMAS = ROOT / "schemas"
EXAMPLES = ROOT / "examples"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def main() -> None:
    schemas = {}
    for path in sorted(SCHEMAS.glob("*.schema.json")):
        schema = read_json(path)
        jsonschema.Draft202012Validator.check_schema(schema)
        schemas[path.name] = schema
        print("SCHEMA OK", path.name)

    # Current Studio templates: smoke-check only the actual registered fields.
    route = read_yaml(EXAMPLES / "route.yaml")
    assert isinstance(route, list) and route[0]["template"] == "flight_route"
    assert 2 <= len(route[0]["stops"]) <= 5
    assert route[0]["mode"] in {"plane", "car", "ship"}
    assert route[0]["unit"] in {"km", "mi"}
    assert route[0]["show_distance"] in {"true", "false"}
    print("DATA OK route.yaml (current flight_route smoke check)")

    timeline = read_yaml(EXAMPLES / "parallel-timeline.yaml")
    assert isinstance(timeline, list) and timeline[0]["template"] == "timeline"
    assert timeline[0]["events"]
    assert all({"date", "text"} <= set(event) for event in timeline[0]["events"])
    print("DATA OK parallel-timeline.yaml (current timeline smoke check)")

    # Future template proposal: validate its declared payload, not the unregistered template name.
    battle = read_yaml(EXAMPLES / "battle-proposal.yaml")[0]
    payload = {
        key: value for key, value in battle.items()
        if key not in {"id", "template", "duration", "say", "theme", "seed"}
    }
    jsonschema.validate(payload, schemas["history-map-data.schema.json"])
    print("DATA OK battle-proposal.yaml (future history_map data)")

    proposal = read_yaml(EXAMPLES / "parallel-timeline-proposal.yaml")
    jsonschema.validate(proposal, schemas["timeline-extension.schema.json"])
    print("DATA OK parallel-timeline-proposal.yaml")

    fixtures = [
        ("asset-registry.example.json", "asset-registry.schema.json"),
        ("map-asset.example.json", "map-asset.schema.json"),
        ("unit-pack.example.json", "unit-pack.schema.json"),
    ]
    for fixture_name, schema_name in fixtures:
        jsonschema.validate(read_json(EXAMPLES / fixture_name), schemas[schema_name])
        print("DATA OK", fixture_name)

    # Real engine data (Phase 1.1): the built-in registry and the fixture project's history: block.
    jsonschema.validate(read_json(STUDIO / "khordegir" / "assets" / "history" / "registry.json"),
                        schemas["asset-registry.schema.json"])
    print("DATA OK khordegir/assets/history/registry.json (built-in asset registry)")
    # Phase 3.1: the built-in unit packs follow the implemented unit-pack format
    for pack in sorted((STUDIO / "khordegir" / "assets" / "history" / "units").glob("*.json")):
        jsonschema.validate(read_json(pack), schemas["unit-pack.schema.json"])
        print("DATA OK khordegir/assets/history/units/" + pack.name + " (built-in unit pack)")
    fixture = read_yaml(STUDIO / "examples" / "history-foundation" / "video.yaml")
    jsonschema.validate(fixture["history"], schemas["history-project.schema.json"])
    print("DATA OK examples/history-foundation/video.yaml history: block")

    # Phase 1.2: the canonical data form of khordegir/history/dates.py matches historical-date.schema.json.
    import sys
    sys.path.insert(0, str(STUDIO))
    from khordegir.history import dates as DT
    samples = ["480 BCE", "c. 480 BCE", "480s BCE", "5th century BCE", "331 BCE-10-01", "1066-10-14 [julian]",
               "480 BCE/479 BCE", "../479 BCE", "c. 480 BCE/?", {"century": 5, "era": "BCE"}]
    for sample in samples:
        jsonschema.validate(sample, schemas["historical-date.schema.json"])
        jsonschema.validate(DT.to_data(DT.parse_temporal(sample)), schemas["historical-date.schema.json"])
    print(f"DATA OK historical-date.schema.json ({len(samples)} samples, text and canonical data form)")

    print("\nAll schema and example structure checks passed.")
    print("Semantic checks (file existence, sha256, licences, references) run in `python3 -m khordegir lint`.")
    print("Not tested here: historical accuracy, rights clearance, local file existence, projection quality,")
    print("Studio template registration, or preview/export parity.")


if __name__ == "__main__":
    main()
