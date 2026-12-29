"""Automated Python tests for Wave-5 Templates (85 total) and project roundtrip."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from khordegir.index import load_template_entries
from khordegir.project import load_project

STUDIO_DIR = Path(__file__).resolve().parents[1]
TPL_DIR = STUDIO_DIR / "khordegir" / "templates"

WAVE5_TEMPLATES = [
    "timeline_milestone",
    "matrix_swot",
    "pyramid_stack",
    "mind_map_tree",
    "chat_messenger",
    "podcast_guest_card",
    "book_excerpt",
    "phone_app_mockup",
    "corkboard_evidence",
    "kanban_board",
]


class Wave5TemplatesTests(unittest.TestCase):
    def test_85_templates_indexed_with_zero_duplicate_aliases(self) -> None:
        entries = load_template_entries()
        self.assertGreaterEqual(len(entries), 85)
        by_name = {e["name"]: e for e in entries}

        for name in WAVE5_TEMPLATES:
            self.assertIn(name, by_name, f"Wave-5 template missing from index: {name}")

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
        for name in WAVE5_TEMPLATES:
            self.assertIn(f'"name": "{name}"', idx_src)

    def test_wave5_templates_schemas_fields_aspect_scam_and_determinism(self) -> None:
        for name in WAVE5_TEMPLATES:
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
            self.assertGreaterEqual(len(editable), 2, f"{name} must expose >=2 editable fields")

            js_src = jp.read_text(encoding="utf-8")
            self.assertIn(f'name: "{name}"', js_src)
            self.assertIn("Stage.T.aspect", js_src, f"{name} must support 16:9 / 9:16 / 1:1")
            self.assertNotIn("Math.random(", js_src, f"{name} must never use Math.random()")
            for ef in editable:
                key = ef["key"]
                self.assertIn(f'A.field("{key}"', js_src, f"{name} must bind A.field for editable key '{key}'")

    def test_project_loader_roundtrips_all_wave5_templates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pdir = Path(td)
            lines = [
                'title: "آزمون موج پنجم قالب‌ها"',
                'theme: "vox-documentary"',
                'format: "16:9"',
                'motionPersonality: "explainer-slow"',
                "slides:",
            ]
            for name in WAVE5_TEMPLATES:
                schema = json.loads((TPL_DIR / name / "schema.json").read_text(encoding="utf-8"))
                lines.append(f'  - template: "{name}"')
                for k, v in schema["example"].items():
                    if k == "template":
                        continue
                    lines.append(f"    {k}: {json.dumps(v, ensure_ascii=False)}")
            (pdir / "video.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

            loaded = load_project(pdir, auto_lipsync=False)
            self.assertEqual(len(loaded["slides"]), len(WAVE5_TEMPLATES))
            for idx, name in enumerate(WAVE5_TEMPLATES):
                self.assertEqual(loaded["slides"][idx]["template"], name)


if __name__ == "__main__":
    unittest.main()
