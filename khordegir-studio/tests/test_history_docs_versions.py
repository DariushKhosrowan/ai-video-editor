"""The versions the history docs state must be the versions the code ships.

Regression: after Phase 5.1 (contract hsd/1.12.0, engine 1.13.0) the SCENE-DATA-CONTRACT §11.1 version table still
said engine `1.11.0`, two bumps behind `contract.ENGINE_VERSION`. Nothing checked the table, so the drift survived the
merge to master. These tests tie the table, the Stage-side contract constants and the newest HANDOFF checkpoint to
`khordegir/history/contract.py`."""
import json
import re
from pathlib import Path

from khordegir.history import contract as C

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "historical-visual-system"


def _version_table_row(name):
    text = (DOCS / "SCENE-DATA-CONTRACT.md").read_text(encoding="utf-8")
    sect = text.split("### 11.1 Versions", 1)[1].split("### 11.2", 1)[0]
    for line in sect.splitlines():
        if line.startswith(f"| {name} |"):
            m = re.match(r"\| [^|]+ \| `([0-9.]+)`", line)
            assert m, line[:120]
            return m.group(1), line
    raise AssertionError(f"no '{name}' row in SCENE-DATA-CONTRACT §11.1")


def test_contract_doc_version_table_matches_the_code():
    hsd, hsd_row = _version_table_row("HSD contract")
    eng, eng_row = _version_table_row("Engine")
    assert hsd == C.CONTRACT_VERSION, f"§11.1 HSD contract says {hsd}, code ships {C.CONTRACT_VERSION}"
    assert eng == C.ENGINE_VERSION, f"§11.1 Engine says {eng}, code ships {C.ENGINE_VERSION}"
    # the history list inside each row must reach the current version too
    major, minor, _ = C.parse_version(C.CONTRACT_VERSION)
    assert f"{major}.{minor} = " in hsd_row
    assert f"{C.ENGINE_VERSION} = " in eng_row


def test_stage_contract_constants_match_python():
    js = (ROOT / "khordegir" / "stage" / "history-contract.js").read_text(encoding="utf-8")
    m_c = re.search(r'"contract_version":\s*"([0-9.]+)"', js)
    m_e = re.search(r'"engine_version":\s*"([0-9.]+)"', js)
    assert m_c and m_e
    assert m_c.group(1) == C.CONTRACT_VERSION and m_e.group(1) == C.ENGINE_VERSION


def test_newest_handoff_checkpoint_states_the_shipped_versions():
    text = (DOCS / "HANDOFF.md").read_text(encoding="utf-8")
    head = text.split("\n## ", 2)
    first_checkpoint = head[1] if len(head) > 1 else text
    preamble = head[0]
    want_c, want_e = f"hsd/{C.CONTRACT_VERSION}", f"`{C.ENGINE_VERSION}`"
    assert want_c in preamble + first_checkpoint, "HANDOFF preamble/newest checkpoint does not name the shipped contract"
    assert want_e in preamble + first_checkpoint, "HANDOFF preamble/newest checkpoint does not name the shipped engine"


def test_roadmap_names_the_shipped_versions():
    text = (DOCS / "IMPLEMENTATION-ROADMAP.md").read_text(encoding="utf-8")
    assert f"hsd/{C.CONTRACT_VERSION}" in text and f"`{C.ENGINE_VERSION}`" in text


def test_schema_examples_do_not_declare_a_newer_contract_than_the_code():
    newest = C.parse_version(C.CONTRACT_VERSION)
    for p in sorted((DOCS / "examples").rglob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        found = re.findall(r'"hsd/([0-9]+\.[0-9]+(?:\.[0-9]+)?)"', json.dumps(data))
        for v in found:
            parts = tuple(int(x) for x in v.split(".")) + (0,) * (3 - len(v.split(".")))
            assert parts[:2] <= newest[:2], f"{p.name} declares hsd/{v}, newer than {C.CONTRACT_VERSION}"
