"""Calm-format episodes (PRINCIPLES: Mazda Media calm night-time history) are exempt from #20's fast-cut opening rule,
but still get the no-repeat density WARNs."""
from khordegir.density import density_issues, is_calm


def _beats(n, words=60, same=False):
    say = " ".join(["word"] * words)
    return [{"template": "viral_podcast", "say": say, "photo": "img/a.jpg" if same else f"img/b{i:03d}.jpg"}
            for i in range(n)]


def test_is_calm_detection():
    assert is_calm({"edit": "calm"})
    assert is_calm({"music": {"profile": "sleep"}})
    assert is_calm({"music": {"profile": "Sleep"}})
    assert not is_calm({"music": {"profile": "podcast"}})
    assert not is_calm({})
    assert not is_calm(None)


def test_fast_format_warns_on_long_opening_shots():
    msgs = [m for _, _, m in density_issues(_beats(4))]
    assert any("opening" in m for m in msgs)


def test_calm_format_skips_opening_rule_only():
    assert not [m for _, _, m in density_issues(_beats(4), calm=True) if "opening" in m]
    # the same picture on consecutive beats still warns in a calm episode
    msgs = [m for _, _, m in density_issues(_beats(3, same=True), calm=True)]
    assert any("in a row" in m for m in msgs)
    assert any("max 2 per video" in m for m in msgs)
