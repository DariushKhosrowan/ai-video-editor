"""v4 retention layer: word slams / tease tags must quote the narration; montage panels resolve their photos."""
from pathlib import Path

from khordegir.lint import lint_video
from khordegir.project import load_project

DECK = Path(__file__).resolve().parents[1] / "videos" / "english-convey-video1"


def _write(tmp, body):
    (tmp / "video.yaml").write_text("title: t\nedit_style: cinematic\nslides:\n" + body, encoding="utf-8")
    return [i for i in lint_video(tmp) if i[1] == "ERROR"]


def test_slam_and_tease_must_be_spoken(tmp_path):
    ok = _write(tmp_path, '  - template: kinetic_text\n    text: "x"\n    say: "So why do some rooms still freeze?"\n'
                          '    cine_slam: [{word: freeze}]\n    cine_tease: "why do some rooms"\n')
    assert ok == []
    bad = _write(tmp_path, '  - template: kinetic_text\n    text: "x"\n    say: "So why do some rooms still freeze?"\n'
                           '    cine_slam: [{word: shocking}]\n    cine_tease: "here is the twist"\n')
    msgs = " ".join(m for _, _, m in bad)
    assert "cine_slam word 'shocking'" in msgs and "cine_tease" in msgs


def test_deck_montage_panels_resolve_and_lint_clean():
    # retention-storytelling WARNs are script advice for the next narration pass (narration is frozen for now)
    assert [i for i in lint_video(DECK) if i[1] in ("ERROR", "WARN") and not str(i[2]).startswith(("retention:", "visual density:", "opening (first"))] == []
    proj = load_project(DECK, auto_lipsync=False)
    montages = [s for s in proj["slides"] if s["template"] == "montage"]
    assert len(montages) >= 10
    for s in montages:
        for p in s["panels"]:
            assert p.get("_photo_path") and Path(p["_photo_path"]).is_file(), p
    g = proj["slides"][63]  # v9 beat 64: Asch bars with the plateau note
    assert g["template"] == "asch_lines" and g.get("plateau_label") and g.get("plateau_at") == "bigger"
    assert [i for i in lint_video(DECK) if i[1] in ("ERROR", "WARN") and not str(i[2]).startswith(("visual density:", "opening (first"))] == []  # v9: retention-clean too
