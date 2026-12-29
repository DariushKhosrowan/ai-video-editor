"""number_grid — the reusable template built for the Riemann-hypothesis video ("Did AI Just Solve Math's Biggest
Mystery?", Dec 2026): a 1…N grid whose primes (or a chosen list) light up on a spoken word, with a never-stalling
counter (PRINCIPLES #23) and an optional sieve strike-out. It is a real template folder (schema + deterministic
template.js), is in the viral-v2 catalog with a copy-paste example in MASTER-PROMPT.md, counts as a pattern interrupt,
gets an image fallback (#20), and its gallery deck examples/science-kit lints with 0 errors / 0 warnings."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import catalog as C  # noqa: E402
from khordegir import visuals  # noqa: E402
from khordegir.index import load_template_entries  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402

TPL = ROOT / "khordegir" / "templates" / "number_grid"
KIT = ROOT / "examples" / "science-kit"


def test_folder_schema_and_determinism():
    schema = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    js = (TPL / "template.js").read_text(encoding="utf-8")
    assert schema["name"] == "number_grid" and schema["example"].get("say")
    keys = {f["key"] for f in schema["fields"]}
    assert {"count", "highlight", "numbers", "highlight_at", "strike_at", "image"} <= keys
    assert 'name: "number_grid"' in js and "Math.random(" not in js and "Date.now(" not in js
    assert "number_grid" in {e["name"] for e in load_template_entries()}


def test_counter_never_waits_on_late_words():
    js = (TPL / "template.js").read_text(encoding="utf-8")
    # the lit cells cascade over at most ~1.4 s from highlight_at, so the count lands promptly (#23)
    assert "1.4 / (litList.length - 1)" in js and "cn.textContent" in js


def test_catalog_prompt_pacing_and_fallback():
    cat = C.build_catalog("viral-v2")
    assert cat["components"]["number_grid"]["tier"] == "core"
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert mp == C.master_prompt("viral-v2"), "MASTER-PROMPT.md drifted: run python3 -m khordegir prompt"
    assert "- template: number_grid" in mp
    assert "number_grid" in C.load_style("viral-v2")["pacing"]["interrupt_templates"]
    assert "number_grid" in visuals.FALLBACK_TEMPLATES
    assert C.check_lock("viral-v2") == [], "re-freeze: python3 -m khordegir catalog --style viral-v2 --freeze"


def test_gallery_lints_clean():
    import yaml
    doc = yaml.safe_load((KIT / "video.yaml").read_text(encoding="utf-8"))
    modes = {s.get("highlight") for s in doc["slides"] if s["template"] == "number_grid"}
    assert {"primes", "list"} <= modes
    bad = [i for i in lint_video(KIT) if i[1] in ("ERROR", "WARN")]
    assert bad == [], bad
