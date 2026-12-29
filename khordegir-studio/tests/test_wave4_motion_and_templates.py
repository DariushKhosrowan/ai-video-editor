"""Automated Python tests for Wave-4 Templates (76 total) and Stage motion contracts."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from khordegir.index import load_template_entries
from khordegir.project import load_project

STUDIO_DIR = Path(__file__).resolve().parents[1]
TPL_DIR = STUDIO_DIR / "khordegir" / "templates"
CORE_JS = STUDIO_DIR / "khordegir" / "stage" / "core.js"

WAVE4_TEMPLATES = [
    "myth_vs_fact",
    "percentage_ring",
    "waffle_chart",
    "slope_chart",
    "dumbbell_range",
    "waterfall_chart",
    "gauge_meter",
    "radar_spider",
    "unit_icon_array",
    "formula_equation",
]


class Wave4MotionAndTemplatesTests(unittest.TestCase):
    def test_76_templates_indexed_with_zero_duplicate_aliases(self) -> None:
        entries = load_template_entries()
        self.assertGreaterEqual(len(entries), 76)
        by_name = {e["name"]: e for e in entries}

        for name in WAVE4_TEMPLATES:
            self.assertIn(name, by_name, f"Wave-4 template missing from _index.js / index: {name}")

        seen_aliases = {}
        for entry in entries:
            for al in entry.get("schema", {}).get("aliases", []) or []:
                self.assertNotIn(
                    al,
                    seen_aliases,
                    f"Duplicate alias '{al}' shared between '{seen_aliases.get(al)}' and '{entry['name']}'",
                )
                seen_aliases[al] = entry["name"]

        idx_src = (TPL_DIR / "_index.js").read_text(encoding="utf-8")
        for name in WAVE4_TEMPLATES:
            self.assertIn(f'"name": "{name}"', idx_src)

    def test_wave4_templates_schemas_fields_aspect_scam_and_determinism(self) -> None:
        for name in WAVE4_TEMPLATES:
            sp = TPL_DIR / name / "schema.json"
            jp = TPL_DIR / name / "template.js"
            self.assertTrue(sp.is_file(), f"Missing schema.json for {name}")
            self.assertTrue(jp.is_file(), f"Missing template.js for {name}")

            schema = json.loads(sp.read_text(encoding="utf-8"))
            self.assertEqual(schema["name"], name)
            self.assertTrue(schema.get("label"))
            self.assertTrue(schema.get("description"))
            self.assertTrue(schema.get("category"))
            self.assertIsInstance(schema.get("example"), dict)

            editable = [f for f in schema.get("fields", []) if f.get("editable") is True]
            self.assertGreaterEqual(len(editable), 3, f"{name} must expose >=3 editable fields")

            js_src = jp.read_text(encoding="utf-8")
            self.assertIn(f'name: "{name}"', js_src)
            self.assertIn("Stage.T.aspect", js_src, f"{name} must support 16:9 / 9:16 / 1:1")
            self.assertIn("A.scam", js_src, f"{name} must adapt cleanly to SCAM safe-zone layout")
            self.assertNotIn("Math.random(", js_src, f"{name} must never use Math.random()")
            for ef in editable:
                key = ef["key"]
                bound = (
                    f'A.field("{key}"' in js_src
                    # Stage.T.header(...) binds eyebrow/title itself when asked to
                    or (key == "eyebrow" and "fieldEyebrow: true" in js_src)
                    or (key == "title" and "fieldTitle: true" in js_src)
                    # a local helper that calls A.field(key, el) with the literal key as an argument
                    or ("A.field(key," in js_src and f'"{key}"' in js_src)
                )
                self.assertTrue(bound, f"{name} must bind A.field for editable key '{key}'")

    def test_core_js_exposes_wave4_motion_primitives(self) -> None:
        core_src = CORE_JS.read_text(encoding="utf-8")
        self.assertNotIn("Math.random(", core_src)
        for fn_name in ["springReveal(", "connectorLine(", "meterArc(", "highlightSpan(", "pulseHalo("]:
            self.assertIn(fn_name, core_src, f"Missing motion primitive {fn_name} in stage/core.js")

    def test_project_loader_roundtrips_all_10_wave4_templates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pdir = Path(td)
            lines = [
                'title: "آزمون موج چهارم قالب‌ها"',
                'theme: "vox-documentary"',
                'format: "16:9"',
                'motionPersonality: "explainer-slow"',
                "slides:",
            ]
            for name in WAVE4_TEMPLATES:
                schema = json.loads((TPL_DIR / name / "schema.json").read_text(encoding="utf-8"))
                lines.append(f'  - template: "{name}"')
                for k, v in schema["example"].items():
                    if k == "template":
                        continue
                    lines.append(f"    {k}: {json.dumps(v, ensure_ascii=False)}")
            (pdir / "video.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

            loaded = load_project(pdir, auto_lipsync=False)
            self.assertEqual(len(loaded["slides"]), len(WAVE4_TEMPLATES))
            for idx, name in enumerate(WAVE4_TEMPLATES):
                self.assertEqual(loaded["slides"][idx]["template"], name)


if __name__ == "__main__":
    unittest.main()
